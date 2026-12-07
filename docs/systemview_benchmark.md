# CogniPilot SystemView Latency Benchmark

This bench procedure records how the RDD2 firmware on the NXP MR-VMU-Tropic services interrupts, schedules its control thread, and launches motor output. Use it alongside the [GPIO and oscilloscope procedure](gpio_timing.md) for the Purdue PURT-UAS comparison with Betaflight. Use equivalent start and end boundaries when comparing the two firmwares.

## Baseline capture

The saved recording identifies the target as `RDD2 [Zephyr] on mr_vmu_tropic` with an MIMXRT1064 and a 600 MHz trace clock. It contains 618,351 events across 14.643442507 seconds.

| File | Purpose |
| --- | --- |
| `~/Desktop/cognipilot1.SVDat` | Native recording for replay and timeline inspection |
| `~/Desktop/cognipilot_measurement1.csv` | Full event export for analysis |

The recorded firmware was built from RDD2 commit `9febcd5` with a local Zephyr ICM45686 fix that moves the stream-request dereference after validation. The matching binary and ELF are under `build-mr_vmu_tropic-9febcd5-imu-fix/zephyr/`. Keep the Zephyr patch and build metadata with any archived run. The GPIO timing snippet was disabled. Board revision, arming state, flight mode, and workload were unrecorded for this baseline.

All timings below are in microseconds. SD is the sample standard deviation, and percentiles are linearly interpolated.

| Measurement | Pairs | Min | Mean | Median | SD | P95 | P99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `main` ready to run | 23,405 | 10.078 | 30.283 | 27.292 | 11.911 | 55.619 | 73.194 | 496.147 |
| ISR 101 entry to exit | 23,412 | 17.463 | 43.679 | 41.689 | 9.826 | 61.517 | 71.027 | 101.490 |
| ISR 50 entry to exit | 46,824 | 8.745 | 29.065 | 28.314 | 11.072 | 47.832 | 69.418 | 118.738 |
| ISR 106 entry to exit | 56,993 | 0.747 | 9.850 | 6.208 | 7.634 | 25.250 | 26.757 | 31.785 |

The analysis excluded 64 `main` runs without a matching ready event and one unmatched ISR exit. The CSV contains no explicit overflow event. ISR durations are inclusive of nested interrupts. The device-tree mapping for this target places the IMU interrupt on GPIO3 pin 18 (IRQ 85, SystemView exception 101), LPSPI3 on IRQ 34 (exception 50), and FlexIO1 on IRQ 90 (exception 106). These are peripheral interrupt contexts. Individual entries can have multiple causes within a peripheral and cannot identify the exact sample or motor frame on their own.

## Firmware path and measurement boundaries

The ICM45686 FIFO interrupt enters `icm45686_gpio_callback()` and `icm45686_event_handler()` in Zephyr's ICM45686 stream driver. The driver submits asynchronous LPSPI3 transactions and signals the RTIO completion. The RDD2 [IMU stream](../src/imu_stream.c) consumes and decodes the result. The [main loop](../src/main.c) resumes after `rdd2_control_input_wait()`, runs the controller, mixes the four motor values with `rdd2_mix_quad_x()`, and hands them to [motor output](../src/motor_output.c). The [FlexIO DShot driver](../drivers/nxp_flexio_dshot/nxp_flexio_dshot.c) initiates transmission by writing the first segment into `SHIFTBUF` in `nxp_flexio_dshot_hw_trigger()`.

| Interval | Start | End | Interpretation |
| --- | --- | --- | --- |
| IMU acquisition | `IMU_ACQUISITION_START` on an accepted IMU GPIO callback | `IMU_ACQUISITION_END` at successful driver completion, immediately before the RTIO success notification | Includes the asynchronous transfer and driver completion. Application-side decoding happens afterward. |
| Control processing | `CONTROL_PROCESSING_START` immediately after `rdd2_control_input_wait()` returns | `CONTROL_PROCESSING_END` immediately after `rdd2_mix_quad_x()` | Start aligns with J7 rising. To compare with the full J7 high pulse, also mark the end of `finalize_cycle()`. Skip or separately label bypass paths that never run the mixer. |
| DShot software launch | `DSHOT_SUBMISSION_START` at the handoff of computed values to motor output | `DSHOT_HW_START` at the first active-channel `SHIFTBUF` write for that frame | Includes software preparation through hardware launch. Use the first wire edge after the inter-frame gap for a scope comparison and the physical frame endpoint for transmission duration. |
| IMU to motor launch | Accepted IMU callback | Corresponding frame's `DSHOT_HW_START` | Report only when a sample or FIFO batch can be traced through decode, control-cycle selection, and output. |

The six custom markers are enabled by the `systemview-latency` snippet. The baseline predates those markers and supports ISR durations and ready-to-run scheduling delay. See the [IMU acquisition instrumentation record](imu_acquisition_instrumentation.md) for the Zephyr patch, opt-in build, and [CSV analyzer](../tools/analyze_systemview_latency.py). Use J7 and the scope for electrical output timing.

For instrumentation, make tracing opt-in and preserve the GPIO markers. Use Zephyr's existing SystemView named-event facility or register a module with a non-conflicting event range. Include sequence IDs across asynchronous stages and carry the selected sample ID through to output for end-to-end timing. Keep logging and allocation out of the measured paths. Account for failed submissions, discarded FIFO samples, bypass paths, duplicate boundaries, and trace loss.

## Capture procedure

1. Bench the board with propellers removed. Record firmware and Zephyr revisions and local patches, board revision, arming state, flight mode, input workload, DShot settings, enabled instrumentation, trace clock, and capture duration.
2. Power the Tropic and connect J-Link over USB and SWD. In SystemView on macOS, choose **Target → Recorder Configuration**. Select USB, target `MIMXRT1064XXX6A`, and SWD at 4000 kHz. Enter the probe serial when selecting a specific probe. The baseline used `261010118`.
3. Get the RTT control-block address from the ELF built with the flashed image.

   ```sh
   nm build-mr_vmu_tropic-9febcd5-imu-fix/zephyr/zephyr.elf | grep ' _SEGGER_RTT$'
   ```

   For the baseline ELF the address is `0x20008D70`. In SystemView, use **Read from ELF file** with the matching application ELF or **Search Range** with `0x20008D70 0x100` for this build. Recheck the address after each build.
4. Select **Target → Start Recording**. Verify that the title says `RDD2 [Zephyr]` and the event count increases. Record a steady interval under the chosen workload and select **Target → Stop Recording**.
5. Save the `.SVDat` and export the complete Events CSV. Keep ISR, scheduler, overflow, and custom-marker events together. Export the context CSV when available. For a paired scope run, save the waveforms and scope settings.

The repository's Nix workflow can build and flash on Linux and provides SystemView launch and capture helpers on x86-64 Linux. The macOS baseline used a Linux container for the build and native SEGGER tools for flashing and capture. Apply and record the local ICM45686 fix in the Zephyr workspace before reproducing the baseline. The following are the repository's normal commands, with the baseline driver fix supplied separately. [Repository build and recording instructions](../README.md)

```sh
nix run .#west-update
nix run .#build
nix run .#flash
nix run .#systemview-capture
```

The capture helper writes a recording, Events CSV, and context CSV under `traces/` by default. If SystemView shows zero events, verify the active recording, matching ELF and RTT address, probe connection, and firmware execution. Successful flash verification confirms the image bytes, while a running trace confirms the firmware can service the recorder. For the baseline bring-up, SWD inspection identified an IMU UsageFault before the local fix. A later USB synchronization error required reconnecting the J-Link USB cable.

## CSV analysis and reporting

- Use `timestampint` and the cycle frequency from the export's `Init` row. Convert elapsed ticks to microseconds with `delta_ticks * 1_000_000 / cycle_frequency_hz`. The baseline used 600 ticks per microsecond.
- Pair ISR events with a nesting stack. Pair `Task Ready` for `main` with the next matching `Task Run`. For custom markers, pair by metric and sequence ID. Reject duplicate, reversed, and incomplete pairs. Exclude measurements spanning a known trace gap and report the exclusion counts.
- Report valid sample count, minimum, maximum, mean, median, sample standard deviation, P95, and P99. Plot a histogram, latency versus sample index, and a box plot for each metric.
- Measure elapsed time across the marker interval. With complete context transitions, intersect that interval with control-thread execution and nested ISR intervals to estimate CPU time and preemption. Distinguish the ready-to-run interval from time blocked on input. Leave portions unclassified when events are missing or the timing boundaries cannot support the distinction.
- Record trace configuration when comparing runs. Instrumentation adds work on the measured paths. Compare traced and untraced scope runs under the same conditions to estimate the effect.

## Controller-only control processing

Use the `bench-synthetic-rc` snippet alongside `systemview-latency` when
there is no receiver. Apply the [Zephyr IMU patch](imu_acquisition_instrumentation.md#reproduce-and-capture)
before building.

```sh
west build -b mr_vmu_tropic/mimxrt1064 -d build-systemview-synthetic-rc \
  -S systemview-latency -S bench-synthetic-rc .
west flash -d build-systemview-synthetic-rc --runner jlink
```

After each real IMU acquisition, the input boundary supplies fresh synthetic
channels with centered sticks, minimum throttle, the arm switch low, and Acro
selected. The bench build skips both motor-test overrides and the normal output
path sends disarmed DShot frames. SystemView identifies this variant as
`RDD2 Synthetic RC`. To return to a receiver-based setup, flash a build without
the bench snippet.

Pair `CONTROL_PROCESSING_S` and `CONTROL_PROCESSING_E` by `arg0`. The interval
covers elapsed time from the end of input acquisition through the normal
controller and motor mixer, including any preemption between the markers.
The controller uses its disarmed behavior, including controller resets.
Receiver processing and real radio link latency are outside this benchmark.
