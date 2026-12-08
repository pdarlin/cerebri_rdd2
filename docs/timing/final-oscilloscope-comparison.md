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

Both Keysight BIN files contain two continuous voltage waveforms with 2,000,000 samples per channel. The accompanying settings exports record normal real-time acquisition and a 165 mV rising-edge trigger on CH1. The analysis used the waveform headers for each channel's time origin and sample interval and used the exported voltage scale directly.

1. Mark a threshold transition at the time of the first sample on the new side of 165 mV on either channel, without interpolation. On CH1, measure period between consecutive rising crossings and HIGH duration between each rise and its following fall. Use only complete pulses for the width statistics.
2. On CH2, group rising edges separated by at most 10 µs into bursts. Verify that each retained burst starts after more than 10 µs of observed idle and contains 16 rising and 16 falling crossings within the record. Use its first rise as the packet start. This is a timing and pulse-count check. Payload and checksum validation are outside these measurements.
3. Subtract adjacent packet-start timestamps. Report their mean, range and sample standard deviation (divide the sum of squared deviations from the mean by the number of intervals minus one before taking the square root). Apply the same calculation to acquisition-marker periods. Compute cadence as the reciprocal of the mean period. The Betaflight count over the full record gives a similar estimate of 1,279 / 0.200 s = 6,395 packets/s.
4. Pair each CH1 rise with the next retained CH2 start and confirm that each match uses a distinct packet. Compute the mean and sample standard deviation of those elapsed times. This gave 159 CogniPilot pairs and 1,279 Betaflight pairs. One CogniPilot packet preceded the first in-record marker and is included in packet cadence only.

The source captures can be identified by SHA-256:

| File | SHA-256 |
| --- | --- |
| `scope_5.bin` | `7a6920b06818466fa9ed09668e477967bc3f59601b5a0e5c7e6b42edad8690a0` |
| `scope_7.bin` | `b1ab5168ec1064ee06980f2c5d98e6803dbf8f761ec34e4575bd607f52bebece` |

## Results

| Measurement | CogniPilot | Betaflight |
| --- | ---: | ---: |
| Acquisition-marker frequency | ~1,599 Hz | ~6,395 Hz |
| Mean acquisition-marker period | 625.47 µs | 156.37 µs |
| Acquisition-marker period standard deviation | 1.814 µs | 0.053 µs |
| Mean acquisition-marker HIGH duration | 100.98 µs | 4.236 µs |
| DShot bursts with 16 complete pulses | 160 | 1,279 |
| DShot packet intervals | 159 | 1,278 |
| Mean DShot packet period | 625.43 µs | 156.37 µs |
| DShot packet update frequency | ~1,599 Hz | ~6,395 Hz |
| DShot packet-period standard deviation | 36.11 µs | 0.60 µs |
| DShot packet-period range | 530.20–755.05 µs | 154.3–158.9 µs |
| Mean acquisition-marker rising edge to DShot start | 206.33 µs | 19.66 µs |
| Marker-to-packet delay standard deviation | 40.01 µs | 0.44 µs |
| DShot packet-period standard deviation / mean period | ~5.77% | ~0.38% |

The first analysis reported approximately 1.82 µs for the CogniPilot marker-period standard deviation and 4.23 µs for the Betaflight mean marker width. The table gives the values reproduced with first-sample threshold timing. The absolute packet-period standard deviation was approximately 60 times greater in the CogniPilot capture. The normalized comparison divides each standard deviation by its own mean packet period, approximately 625 µs for CogniPilot and 156 µs for Betaflight. The acquisition-marker cadence was comparatively stable in both captures.

One CogniPilot burst at 46.508 ms had a 6.95 µs gap between its eighth and ninth rising edges. It had all 16 pulses and its start is included in the cadence statistics. Omitting the two intervals adjacent to that burst, without bridging across it, changes the packet-period standard deviation to 36.03 µs (157 intervals).

![Packet and acquisition-marker periods relative to their means across each capture](figures/final-period-variation.png)

Each panel uses its own vertical scale. Points are consecutive periods plotted at the later edge.

![Example acquisition-marker and DShot waveforms from both captures](figures/final-marker-and-dshot.png)

Each waveform shows the middle acquisition-marker pulse in its capture and the associated DShot burst. The dashed line marks the detected packet start. Voltage is shown on the scope export's scale.

## Interpretation and limitations

- Betaflight ran at approximately 6,400 Hz and CogniPilot at approximately 1,600 Hz. Betaflight has yet to be measured at the 1,600 Hz PID rate.
- The Betaflight acquisition marker covers its seven-byte gyro SPI request, from acceptance through completion notification. CogniPilot's marker includes additional application and RTIO-related work. The widths reflect different execution boundaries and cannot establish relative SPI driver efficiency.
- Neither capture verifies execution of a complete normal PID and motor-mixing path with valid RC input. Marker-to-packet delays measure the separation between two observed edges. The captures cannot establish equivalent end-to-end sensor-to-motor latency or trace a specific sample into a motor command.
- The 0.053 µs Betaflight acquisition-period standard deviation is close to the 0.10 µs sample spacing. Threshold choice, sampling quantization and crossing interpolation can affect estimates at this scale. The capture lengths also limit conclusions about rare timing excursions and run-to-run repeatability.
- The observed period variation does not establish the intrinsic speed of either PID algorithm or any individual driver.

## Partial diagnosis and research history

CogniPilot's physical DShot packet period varied substantially more than its acquisition-marker period (36.11 µs versus approximately 1.82 µs standard deviation). This suggests that substantial timing variation becomes visible downstream of the acquisition marker. The earlier SystemView analysis implicated the IMU acquisition-to-control-thread wakeup path as a possible contributor. Custom SystemView instrumentation measured a median ICM45686 driver acquisition latency of approximately 84.97 µs and a P95 of 117.10 µs. SystemView repeatedly lost events, limiting the completeness and reliability of the affected traces. [SystemView benchmark](../systemview_benchmark.md) · [IMU acquisition instrumentation](../imu_acquisition_instrumentation.md)

The scope comparison observes electrical edges, the earlier SystemView work observes scheduler and interrupt behavior, and the custom acquisition instrumentation measures accepted driver acquisition through completion. Those boundaries leave the root cause unresolved. Acquisition/RTIO handoff, control-thread scheduling, application processing and motor-output submission remain candidate contributors.

This continuous comparison extends the earlier GPIO experiments and the segmented CogniPilot `scope_1.bin` DShot600 baseline, which reported a 40.49 µs packet-period standard deviation over 999 trigger intervals. Segmented acquisition can have dead time between records. Keep that baseline distinct from the new continuous-run results. [Historical GPIO timing bench](../gpio_timing.md)

## Next steps

1. Measure Betaflight at a 1,600 Hz PID frequency while keeping the gyro ODR at 6,400 Hz. Verify the runtime divider and the physical packet cadence.
2. Obtain an RC receiver and verify that the normal control and mixing path executes with valid input.
3. Repeat PID and physical motor-output measurements at matched rates, workloads and marker boundaries.
4. Instrument CogniPilot at IMU completion, RTIO publication, control-thread readiness and dispatch, application processing and physical DShot start. Carry a sample or cycle identifier through the path and account for trace loss and unmatched events.
5. Use the resulting data to prioritize driver optimization next semester.
