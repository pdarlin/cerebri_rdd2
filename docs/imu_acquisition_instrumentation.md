# ICM45686 Acquisition Timing for SystemView

The Tropic benchmark measures the elapsed time between acceptance of an ICM45686
FIFO interrupt and publication of the corresponding successful Zephyr RTIO
completion. The existing J7 GPIO pulse begins later, after the application has
received and decoded its input. See the [benchmark guide](systemview_benchmark.md)
for the control and DShot boundaries.

## Driver changes

The Zephyr dependency is pinned at
`bf19ff6eb2cff5aac91242af56b514273cdf9a94`. The
[driver patch](../patches/zephyr-icm45686-systemview.patch) changes two files
under `drivers/sensor/tdk/icm45686/`.

- In `icm45686_stream.c`, `icm45686_event_handler()` checks that a streaming
  request exists, checks cancellation, and claims the stream by transitioning
  from `ON` to `BUSY` before dereferencing the request. This retains the local
  fix for the earlier UsageFault. After the successful claim, it assigns a
  sequence ID and emits `IMU_ACQUISITION_START`.
- In `icm45686.h`, the active operation stores its ID in the existing
  per-device stream data. The field is present only in the benchmark build.
  The sequence counter is shared across instances and zero is reserved for a
  completion without a recorded start.
- In `icm45686_stream_result()`, the sequence is saved before the stream data
  is cleared. The driver emits `IMU_ACQUISITION_END` immediately before
  `rtio_iodev_sqe_ok()`, or `IMU_ACQUISITION_ERROR` for a tracked failure.
  Both use the original sequence in `arg0`. On an error, `arg1` holds the
  positive errno.

The measured interval includes interrupt-side preparation and asynchronous
SPI/RTIO work. FIFO samples can have accumulated before the interrupt.
Application-side decoding, control-thread scheduling after notification, and
motor output occur later. The marker events use Zephyr's SystemView
`named_event` format, including the existing event ID 163.

## Reproduce and capture

Apply the patch once to a clean checkout of the pinned Zephyr revision.
A workspace with only the earlier guard fix already applied needs the
instrumentation hunks from the patch. The bench workspace used for this build
already has the full patch applied.

```sh
app_dir=$PWD
git -C /path/to/west-workspace/zephyr apply --check "$app_dir/patches/zephyr-icm45686-systemview.patch"
git -C /path/to/west-workspace/zephyr apply "$app_dir/patches/zephyr-icm45686-systemview.patch"
west build -b mr_vmu_tropic/mimxrt1064 -d build-systemview-latency -S systemview-latency .
west flash -d build-systemview-latency --runner jlink
```

The snippet enables `CONFIG_RDD2_SYSTEMVIEW_LATENCY`. Normal builds omit the
markers. Add `-S gpio-timing` to a fresh build if you want a simultaneous
scope comparison. On x86-64 Linux, use the repository capture helper with
`RDD2_BUILD_DIR="$PWD/build-systemview-latency" nix run .#systemview-capture`.
On macOS, open SystemView with the matching ELF or verified RTT address and
follow the [recorder procedure](systemview_benchmark.md#capture-procedure).

Save the native recording and full Events CSV. In SystemView, search the event
details for `IMU_ACQUISITION_START` and `IMU_ACQUISITION_END`. Match pairs on
`arg0`, or run the analyzer below. The tool uses the CSV's raw event packets
and trace clock. It produces paired samples, statistics, and plots if
`matplotlib` is available.

```sh
python3 tools/analyze_systemview_latency.py rdd2-events.csv --output build-systemview-latency/analysis
```

The analyzer reports failed acquisitions and rejects duplicate, missing,
reversed, or gap-spanning pairs. A missing control end can also be a loop
iteration that bypassed motor mixing. IMU, control, and DShot sequence IDs
identify transactions within their own metric. They do not link an IMU
sample to a specific motor frame.

## Bench verification

The instrumented Tropic image built successfully and J-Link verified a
362,756-byte readback at `0x70000000`. The flashed ELF reports
`_SEGGER_RTT` at `0x20008D70`. The binary SHA-256 is
`fa14395a5f78ff4e9df573702cafea668138521344abaab12bbd85ea25d64697`.
The analyzer decoded synthetic marker packets, rejected invalid pairs, and
generated plots for all three metrics. It found zero custom marker pairs in
the original baseline, as expected.

The first live recording attempt stalled at **Recorder starting…** and
produced no export. No live acquisition latency statistics are available from
that attempt.

A subsequent verified reflash and two-second direct J-Link RTT capture
produced a SystemView event export. The pinned build's encoder truncated
names to 20 characters, and the analyzer now accepts those wire names.

| Measurement | Valid pairs | Median | P95 |
| --- | ---: | ---: | ---: |
| IMU acquisition | 535 | 84.973 µs | 117.100 µs |
| DShot software launch | 537 | 17.978 µs | 39.331 µs |
| Control processing | 0 | — | — |

The trace contained 21 overflow events, so use these values as a bench check.
All 538 recorded control starts lacked the corresponding mixer-completion
marker. A valid IMU and fresh RC input are required to reach the mixer in
the normal loop. The capture did not establish which bypass condition
applied. Keep output disarmed when supplying valid RC for the next check.
