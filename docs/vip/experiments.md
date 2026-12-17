# Experiment register and evidence

The [shared evidence collection](https://github.com/An1Sura/PURT-UAS_Autonomous_Drone_Racing_Workspace/tree/main/docs/research/hardware-timing)
is the existing numerical/graph archive. The new
[Fall register](https://github.com/An1Sura/PURT-UAS_Autonomous_Drone_Racing_Workspace/tree/docs/fall-2026-sensors-drivers/docs/sensors-and-drivers/fall-2026)
adds the locally recovered Expo PDF and four November screenshots without replacing
team material. No raw continuous voltage samples or SystemView event export was
found in the inspected local folders or that evidence archive.

| Experiment | Status / identity | What it establishes |
| --- | --- | --- |
| November GPIO/Expo | Completed and reported: 10,000 observations per statistic. Screenshots dated November 16. Firmware-to-capture identity unverified. | Reported CH1 means 20.62 us / 5.44 us and CH2 means 103.46 us / 4.24 us (CogniPilot / Betaflight); control rates differ. The actual recovered screenshots identify a Keysight MSO-X 3014T, despite the handoff's Rigol attribution. |
| Legacy SystemView baseline | Source-reported: `9febcd5` plus a local Zephyr request-validation fix; GPIO snippet disabled. | 618,351 events / 14.643442507 s; main ready-to-run mean 30.283 us, P95 55.619 us. Zhi Lin's report; raw recording missing locally. |
| Custom SystemView acquisition/output | Implemented and bench-reported on `main`; see pinned source documents below. | 535 IMU pairs: median 84.973 us, P95 117.100 us; 537 software-launch pairs: median 17.978 us, P95 39.331 us. 21 overflows; 538 unmatched control starts; zero valid control pairs. These are limited bench checks. |
| Continuous Keysight DShot | Reported in Ari's final report; CogniPilot bench source identified as `dc97bd4`, capture-to-image link still unconfirmed; Betaflight `86d7cd376`, divider 1. | 159 / 1,278 adjacent packet intervals; mean 625.43 / 156.37 us, sample SD 36.11 / 0.60 us. Marker-to-next-packet 206.33 / 19.66 us. These are edge separations at different rates. |
| Segmented DShot | Historical `scope_1.bin`, raw absent. | 40.49 us packet-period SD over 999 trigger intervals; segmented dead time prevents treating it as the continuous dataset. |
| Matched hardware control rate | Planned, not established by available captures. | Betaflight divider 4 targets PID 1.6 kHz while gyro remains 6.4 kHz; CogniPilot stays 1.6 kHz. |
| Matched hardware acquisition rate | Proposed separate source variant; not completed. | Requires changing the Betaflight gyro ODR and revalidation. |

Read the exact existing procedures at immutable revisions:

- [v2 GPIO implementation and error/token handling](https://github.com/pdarlin/cerebri_rdd2/blob/dc97bd462498d3cb18b00986079eb6817bdce125/docs/gpio_timing.md).
- [SystemView baseline and capture procedure](https://github.com/pdarlin/cerebri_rdd2/blob/4b0bd5bb6c9d32e5964f98056fdcc2a40cbad3a5/docs/systemview_benchmark.md).
- [Driver patch, custom markers and limited live results](https://github.com/pdarlin/cerebri_rdd2/blob/4b0bd5bb6c9d32e5964f98056fdcc2a40cbad3a5/docs/imu_acquisition_instrumentation.md).
- [Final continuous scope report and original plots](https://github.com/pdarlin/cerebri_rdd2/blob/8c78f97c3b29e3241043a8565e22a90ab5feee25/docs/timing/final-oscilloscope-comparison.md).

SPI/FIFO/DMA status: v2 retains the pinned Zephyr driver and generates one
instrumented translation unit at build time. It does not modify the Zephyr
checkout. The Tropic overlay sets 10 MHz SPI, gyro/accel ODR 1600 Hz and FIFO
watermark 0. `CONFIG_SPI_NXP_LPSPI_DMA=n`; an asynchronous API is not evidence of
DMA execution. FIFO batching, DMA optimization, timestamp propagation, direct
DRDY-to-wire latency, and a causal sample ID across stages remain investigations.

The v2 code marks accepted acquisition through completion before RTIO publication;
CH1 begins after application input delivery and ends after mixing. The final report
describes broader CogniPilot acquisition work. Preserve that wording as a source
claim, but resolve the capture's actual image and boundaries before attributing
the reported width to a particular driver path. Neither pulse sum nor next-edge
pairing proves sensor-to-motor causality. Intervening scheduling, bypass paths,
different bytes per read, preemption, instrumentation overhead and trace loss
limit comparisons. No intrinsic controller speed ranking follows.
