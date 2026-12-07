#!/usr/bin/env python3
"""Pair RDD2 latency markers from a SEGGER SystemView Events CSV export."""

import argparse
import csv
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

METRICS = {
    "imu_acquisition": ("IMU_ACQUISITION_START", "IMU_ACQUISITION_END"),
    "control_processing": ("CONTROL_PROCESSING_START", "CONTROL_PROCESSING_END"),
    "dshot_software": ("DSHOT_SUBMISSION_START", "DSHOT_HW_START"),
}
MARKERS = {
    name: (metric, side)
    for metric, names in METRICS.items()
    for side, name in zip(("start", "end"), names)
}
MARKERS["IMU_ACQUISITION_ERROR"] = ("imu_acquisition", "error")
# The pinned SEGGER library caps encoded strings at 20 characters.
MARKERS.update({name[:20]: marker for name, marker in list(MARKERS.items())})
ZEPHYR_NAMED_EVENT = 163


def read_u32(data, offset):
    value = 0
    for shift in range(0, 35, 7):
        byte = data[offset]
        offset += 1
        value |= (byte & 127) << shift
        if byte < 128 and value <= 0xFFFFFFFF:
            return value, offset
    raise ValueError("invalid SystemView unsigned integer")


def decode_marker(raw):
    packet = bytes.fromhex(raw)
    event, offset = read_u32(packet, 0)
    if event != ZEPHYR_NAMED_EVENT:
        raise ValueError("unexpected event packet")
    payload_size, offset = read_u32(packet, offset)
    end = offset + payload_size
    if end >= len(packet):
        raise ValueError("incomplete event packet")
    size = packet[offset]
    offset += 1
    name = packet[offset:offset + size].decode("ascii")
    if name not in MARKERS:
        return None
    sequence, offset = read_u32(packet, offset + size)
    _, offset = read_u32(packet, offset)
    if offset != end:
        raise ValueError("unexpected marker payload length")
    return name, sequence


def read_trace(path):
    frequency = None
    previous_row = None
    trace_segment = 0
    markers = defaultdict(list)
    issues = Counter()
    with path.open(newline="", encoding="utf-8-sig") as source:
        rows = csv.DictReader(source)
        required = {"sequencenum", "timestampint", "event", "detail", "eventint", "eventdata"}
        if not required.issubset(rows.fieldnames or ()):
            raise ValueError("expected the full SystemView Events CSV export")
        for row in rows:
            event = row["event"]
            row_number = int(row["sequencenum"])
            if previous_row is not None and row_number != previous_row + 1:
                issues["sequence_discontinuities"] += 1
                trace_segment += 1
            previous_row = row_number
            if event == "Init":
                match = re.search(r"Cycle Freq\.:\s*(\d+)", row["detail"])
                if match:
                    new_frequency = int(match[1])
                    if frequency is not None and new_frequency != frequency:
                        raise ValueError("trace contains multiple clock frequencies")
                    frequency = new_frequency
            if str(row["eventint"]) == "1" or "overflow" in event.lower():
                issues["overflow_events"] += 1
                trace_segment += 1
            if str(row["eventint"]) != str(ZEPHYR_NAMED_EVENT):
                continue
            try:
                marker = decode_marker(row["eventdata"])
            except (IndexError, ValueError):
                issues["malformed_named_events"] += 1
                trace_segment += 1
                continue
            if marker is not None:
                name, sequence = marker
                metric, side = MARKERS[name]
                markers[metric, sequence].append((side, int(row["timestampint"]), trace_segment))
    if not frequency:
        raise ValueError("missing cycle frequency in the Init event")
    return frequency, markers, issues


def pair_markers(frequency, markers):
    measurements = {metric: [] for metric in METRICS}
    issues = {metric: Counter() for metric in METRICS}
    for (metric, sequence), events in markers.items():
        counts = Counter(side for side, _, _ in events)
        if any(count > 1 for count in counts.values()):
            issues[metric]["duplicate_sequence"] += 1
        elif counts["error"]:
            issues[metric]["acquisition_error"] += 1
        elif not counts["start"]:
            issues[metric]["missing_start"] += 1
        elif not counts["end"]:
            issues[metric]["missing_end"] += 1
        else:
            (first_side, start, start_segment), (_, end, end_segment) = events
            if first_side != "start" or end < start:
                issues[metric]["reversed_pair"] += 1
            elif start_segment != end_segment:
                issues[metric]["trace_gap"] += 1
            else:
                measurements[metric].append((start, sequence, (end - start) * 1e6 / frequency))
    for samples in measurements.values():
        samples.sort()
    return measurements, issues


def summarize(values):
    if not values:
        return {"count": 0}
    percentiles = statistics.quantiles(values, n=100, method="inclusive") if len(values) > 1 else [values[0]] * 99
    return {
        "count": len(values), "min": min(values), "max": max(values),
        "mean": statistics.mean(values), "median": statistics.median(values),
        "sample_sd": statistics.stdev(values) if len(values) > 1 else None,
        "p95": percentiles[94], "p99": percentiles[98],
    }


def plot_metric(output, metric, values):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, (histogram, series, box) = plt.subplots(1, 3, figsize=(12, 4))
    figure.suptitle(metric.replace("_", " ").title())
    histogram.hist(values, bins="auto")
    histogram.set(xlabel="Latency (µs)", ylabel="Count")
    series.plot(range(1, len(values) + 1), values, linewidth=0.7)
    series.set(xlabel="Matched sample", ylabel="Latency (µs)")
    box.boxplot(values)
    box.set(ylabel="Latency (µs)", xticks=[])
    figure.tight_layout()
    figure.savefig(output / f"{metric}.png", dpi=160)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events_csv", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args()
    try:
        frequency, markers, trace_issues = read_trace(args.events_csv)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    measurements, pairing_issues = pair_markers(frequency, markers)
    args.output.mkdir(parents=True, exist_ok=True)
    report = {
        "cycle_frequency_hz": frequency,
        "latency_unit": "us",
        "trace_issues": trace_issues,
        "metrics": {
            metric: {
                **summarize([sample[2] for sample in samples]),
                "pairing_issues": pairing_issues[metric],
            }
            for metric, samples in measurements.items()
        },
    }
    with (args.output / "samples.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(("metric", "sequence", "start_tick", "latency_us"))
        for metric, samples in measurements.items():
            for start, sequence, latency in samples:
                writer.writerow((metric, sequence, start, latency))
    text = json.dumps(report, indent=2)
    (args.output / "summary.json").write_text(text + "\n", encoding="utf-8")
    print(text)
    if not args.no_plots:
        for metric, samples in measurements.items():
            if samples:
                plot_metric(args.output, metric, [sample[2] for sample in samples])


if __name__ == "__main__":
    main()
