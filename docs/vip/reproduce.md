# Reproduce, capture and restore

These are preparation instructions. The December cleanup does not connect to or
flash hardware. Use a separate checkout and build directory for each source pin.
Read the [branch guide](branches.md) before selecting a variant.

## Exact software inputs

- GPIO v2 firmware: `dc97bd462498d3cb18b00986079eb6817bdce125`.
- Zephyr: CogniPilot fork at `bf19ff6eb2cff5aac91242af56b514273cdf9a94`;
  its VERSION file says **4.4.99**. Do not substitute a similarly numbered release.
- Zephyr boards: `a21d0040d455e3520816e1a64335ae4a9b740cab`.
- Zephyr SDK **1.0.1**, GNU **14.3.0**; remaining dependencies are pinned in
  that firmware revision's `west.yml`. Record `west manifest --freeze` per build.
- Board: `mr_vmu_tropic/mimxrt1064`, physical MR-VMU-Tropic rev F.
- Rumoca: pinned v0.9.20 through CMake; Modelica dependency
  `d319854bcbe5758f8beace3c99c6068796585d3f`.

Linux or WSL, after installing the host packages in the upstream README:

```sh
mkdir cerebri-vip-ws
cd cerebri-vip-ws
git clone https://github.com/pdarlin/cerebri_rdd2.git cerebri_rdd2
git -C cerebri_rdd2 checkout --detach dc97bd462498d3cb18b00986079eb6817bdce125
python3 -m venv .venv
. .venv/bin/activate
python -m pip install west
west init -l cerebri_rdd2
west update
west packages pip --install
# Install SDK 1.0.1 separately; point at the extracted SDK directory.
export ZEPHYR_SDK_INSTALL_DIR=/path/to/zephyr-sdk-1.0.1
export ZEPHYR_TOOLCHAIN_VARIANT=zephyr
west build -b mr_vmu_tropic/mimxrt1064 -d build-gpio -S gpio-timing cerebri_rdd2 -- -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
west manifest --freeze > build-gpio/west-frozen.yml
python3 cerebri_rdd2/tests/test_gpio_timing.py
```

The venv activation path is `.venv/bin/activate`; the inherited upstream README
contains an older transposed path. Keep builds inside their application-owned
West workspace. If the application is outside the workspace, supply
`-DRDD2_WORKSPACE_ROOT=/path/to/that/workspace` after `--`.

The normal board overlay and `prj.conf` load automatically; the snippet appends
`snippets/gpio-timing/gpio-timing.conf` and `.overlay`. Verify
`CONFIG_RDD2_GPIO_TIMING=y`, `CONFIG_ICM45686_STREAM=y`, asynchronous sensor API,
and the explicit LPSPI DMA-disabled setting in `build-gpio/zephyr/.config`.
Check `zephyr.dts` for the 1600 Hz ODRs, watermark 0, 10 MHz SPI and DShot600.
The generated driver path must appear exactly once in `compile_commands.json`;
the original Zephyr driver file must remain unchanged. The integration rejects a
changed pinned driver hash. Do not bypass that check to accommodate a new driver.

For default-disabled comparison omit `-S gpio-timing` and choose `-d build-plain`.
For a pre-marker baseline use `5d8f389`, not the default branch with its pre-existing
teammate instrumentation. SystemView uses the separate `main` history plus its
documented Zephyr patch; the named snippets are absent at the v2 source pin.

## Hardware measurement

Rev F: CH1 processing J7-5 / GPIO1_IO14; CH2 acquisition J7-4 / GPIO1_IO15;
grounds J7-6. Physical Motor 1 DShot is J13-5 / GPIO_EMC_06 (FlexIO1 pin 6),
with the documented J13-2 ground. Verify actual board and harness orientation.
J7-1 supplies 5 V. Timing signals use nominal 3.3 V logic. Reserve J7 RTS/CTS;
the snippet leaves UART TX/RX available and disables hardware flow control.

Use x10 high-impedance probes, matching channel attenuation, DC coupling and short
grounds. Record scope model, timebase, sample rate, bandwidth/threshold, duration,
probe mapping, workload, RC validity, arm state, trace state and motor telemetry.
Read `gpio_timing status` before and after capture; reject windows with changed
aborted/ignored counters. Preserve original waveform/settings exports, image/ELF
hashes and separate counts for complete widths and adjacent periods. Report mean,
min/max, sample SD, P95/P99 when raw data supports them. Pure CPU execution time
requires scheduler context; GPIO width is elapsed time including preemption.

## Flash and restoration (future hardware session)

Retain the current flash readback, application/bootloader layout, matching ELF,
configuration and SHA-256 values before switching stacks. Cerebri and Betaflight
can use different boot layouts. Do not infer a Cerebri application address from
Betaflight's raw-NOR base. Inspect this build's `zephyr/runners.yaml` and select
the installed J-Link device that matches the actual RT1064.

After that review, the standard addressed build workflow is:

```sh
west flash -d build-gpio --runner jlink
```

Require verification in the programmer log and save a readback hash. Restoration
uses the previously saved matching image and bootloader/configuration through
its original verified procedure. A firmware rebuild alone does not recover device
settings. Full-NOR backups referenced in the handoff were not found here; their
existence and hashes must be confirmed before a cross-stack flash. No universal
restore command is asserted in their absence.
