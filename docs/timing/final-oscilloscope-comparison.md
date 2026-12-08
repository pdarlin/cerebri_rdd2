# Final oscilloscope comparison of CogniPilot and Betaflight

PURT-UAS measured the physical DShot600 output on the same MR-VMU-Tropic flight controller running each firmware. CogniPilot's packet-period standard deviation was 36.11 µs at approximately 1,599 updates/s. Betaflight's was 0.60 µs at approximately 6,395 updates/s. The comparison characterizes output cadence under the tested bench conditions.

## Hardware and captures

Both runs used an NXP i.MX RT1064 on the MR-VMU-Tropic and a Keysight MSO-X 3014A. CH1 recorded the IMU acquisition marker at J7 pin 4. CH2 recorded the physical DShot600 motor signal at J13 pin 5 (GPIO_EMC_06, FlexIO1 pin 6).

| | CogniPilot | Betaflight |
| --- | --- | --- |
| Raw scope export | `scope_5.bin` | `scope_7.bin` |
| Record duration | 100 ms | 200 ms |
| Sample rate | 20 MSa/s | 10 MSa/s |
| Sample spacing | 0.05 µs | 0.10 µs |
| Firmware | Bench records identify the GPIO timing build as `dc97bd462498d3cb18b00986079eb6817bdce125` | `tropic-gpio-timing` at `86d7cd376e9aa171618bbd77d42201c2257d52d7` |
| Configuration | Approximately 1,600 Hz observed cadence | Continuous acquisition, disarmed without a receiver, approximately 6,400 Hz gyro ODR and `pid_process_denom = 1` |

The CogniPilot bench build was verified by flash readback in the project notes. The link between that build and the specific `scope_5.bin` file still needs confirmation from the capture record. See the [dual-channel GPIO instrumentation at the recorded CogniPilot revision](https://github.com/pdarlin/cerebri_rdd2/blob/dc97bd462498d3cb18b00986079eb6817bdce125/docs/gpio_timing.md) and the [Betaflight FlexIO implementation](betaflight-flexio-dshot.md).

## Waveform measurements

The results were extracted offline from the raw Keysight BIN waveforms. For reproducibility, recover each channel's voltage scaling, sample interval and time origin from the export. The measurement boundaries and calculations are:

1. Identify CH1 rising and falling crossings between its LOW and HIGH levels. Use consecutive rising edges for the acquisition-marker period. Pair each rise with its corresponding fall for the HIGH duration and exclude pulses clipped by the record boundary.
2. On CH2, identify the first transition out of idle after the inter-packet gap. Use that edge as the packet start and check that the burst contains a complete 16-bit DShot frame. Edges inside a packet are bit transitions. Exclude partial packets at the capture boundaries and flag ambiguous bursts.
3. Subtract adjacent packet-start timestamps within the observed record. Report the minimum and maximum of these intervals and compute cadence as the reciprocal of their mean. A separate count-over-window estimate for Betaflight is 1,279 complete packets divided by 0.200 s, or approximately 6,395 Hz.
4. Measure the time from each acquisition-marker rise to its associated next packet start. For reproduction, check for unique, in-window pairs and report unmatched or ambiguous edges. This is a temporal association between channels.
5. Compute each standard deviation on its own series of elapsed times around that series' mean. For a repeat analysis, report sample standard deviation (squared deviations summed and divided by the interval count minus one before taking the square root), along with the sample count and rejection count.

The original extraction settings for voltage threshold, idle-gap cutoff, crossing interpolation, pairing exclusions and standard-deviation convention are unavailable in the local records. The procedure above describes the measurement boundaries and how to reproduce them. The reported values are the experiment's archived summaries. Both final BINs or their full-rate waveform exports and any original analysis settings are needed to verify them and publish interval or waveform plots.

## Results

| Measurement | CogniPilot | Betaflight |
| --- | ---: | ---: |
| Acquisition-marker frequency | ~1,599 Hz | ~6,395 Hz |
| Acquisition-marker period | | 156.37 µs |
| Acquisition-marker period standard deviation | 1.82 µs | 0.053 µs |
| Acquisition-marker HIGH duration | 100.98 µs | ~4.23 µs |
| Complete DShot packets | | 1,279 |
| DShot packet update frequency | ~1,599 Hz | ~6,395 Hz |
| DShot packet-period standard deviation | 36.11 µs | 0.60 µs |
| DShot packet-period range | | 154.3–158.9 µs |
| Mean acquisition-marker rising edge to DShot start | 206.33 µs | 19.66 µs |
| Marker-to-packet delay standard deviation | | 0.44 µs |
| DShot packet-period standard deviation / mean period | ~5.77% | ~0.38% |

Blank cells indicate unavailable values. The absolute packet-period standard deviation was approximately 60 times greater in the CogniPilot capture. The normalized comparison divides each standard deviation by its own mean packet period, approximately 625 µs for CogniPilot and 156 µs for Betaflight. The acquisition-marker cadence was comparatively stable in both captures.

## Interpretation and limitations

- Betaflight ran at approximately 6,400 Hz and CogniPilot at approximately 1,600 Hz. Betaflight has yet to be measured at the 1,600 Hz PID rate.
- The Betaflight acquisition marker covers its seven-byte gyro SPI request, from acceptance through completion notification. CogniPilot's marker includes additional application and RTIO-related work. The widths reflect different execution boundaries and cannot establish relative SPI driver efficiency.
- Neither capture verifies execution of a complete normal PID and motor-mixing path with valid RC input. Marker-to-packet delays measure the separation between two observed edges. The captures cannot establish equivalent end-to-end sensor-to-motor latency or trace a specific sample into a motor command.
- The 0.053 µs Betaflight acquisition-period standard deviation is close to the 0.10 µs sample spacing. Threshold choice, sampling quantization and crossing interpolation can affect estimates at this scale. The capture lengths also limit conclusions about rare timing excursions and run-to-run repeatability.
- The observed period variation does not establish the intrinsic speed of either PID algorithm or any individual driver.

## Partial diagnosis and research history

CogniPilot's physical DShot packet period varied substantially more than its acquisition-marker period (36.11 µs versus 1.82 µs standard deviation). This suggests that substantial timing variation becomes visible downstream of the acquisition marker. The earlier SystemView analysis implicated the IMU acquisition-to-control-thread wakeup path as a possible contributor. Custom SystemView instrumentation measured a median ICM45686 driver acquisition latency of approximately 84.97 µs and a P95 of 117.10 µs. SystemView repeatedly lost events, limiting the completeness and reliability of the affected traces. [SystemView benchmark](../systemview_benchmark.md) · [IMU acquisition instrumentation](../imu_acquisition_instrumentation.md)

The scope comparison observes electrical edges, the earlier SystemView work observes scheduler and interrupt behavior, and the custom acquisition instrumentation measures accepted driver acquisition through completion. Those boundaries leave the root cause unresolved. Acquisition/RTIO handoff, control-thread scheduling, application processing and motor-output submission remain candidate contributors.

This continuous comparison extends the earlier GPIO experiments and the segmented CogniPilot `scope_1.bin` DShot600 baseline, which reported a 40.49 µs packet-period standard deviation over 999 trigger intervals. Segmented acquisition can have dead time between records. Keep that baseline distinct from the new continuous-run results. [Historical GPIO timing bench](../gpio_timing.md)

## Next steps

1. Measure Betaflight at a 1,600 Hz PID frequency while keeping the gyro ODR at 6,400 Hz. Verify the runtime divider and the physical packet cadence.
2. Obtain an RC receiver and verify that the normal control and mixing path executes with valid input.
3. Repeat PID and physical motor-output measurements at matched rates, workloads and marker boundaries.
4. Instrument CogniPilot at IMU completion, RTIO publication, control-thread readiness and dispatch, application processing and physical DShot start. Carry a sample or cycle identifier through the path and account for trace loss and unmatched events.
5. Use the resulting data to prioritize driver optimization next semester.
