# HELIX Direct-RF BOOT Progress

This note records the current state of the second HELIX track: ZCU208 + XM655
direct-RF bring-up. It is intentionally separate from the stable I/Q
cable-loopback baseline.

## Status

As of 2026-07-05, a direct-RF `BOOT.bin` has been generated and hash-checked in
the external build tree:

```text
/home/tron-rd/HELIX_directrf_build_backup/BOOT_directrf_with_pmufw.bin
SHA256: 0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c
```

The build artifact reportedly contains:

```text
FSBL + PMUFW + direct-RF bitstream + HELIX FreeRTOS application ELF
```

Build-time work is complete for now. The remaining work is runtime validation on
the board:

- SD-card boot with the direct-RF image renamed to `BOOT.bin`
- UART boot log check
- HELIX host/server connection check
- 10GbE control/data-plane check
- XM655 direct-RF conducted loopback check

Do not rerun Vivado implementation, XSA export, Vitis platform generation, or
bootgen unless the runtime test shows the current image cannot boot or cannot run.

## Source Context

GitHub issue:

```text
https://github.com/IMDEANetworksWNG/HELIX/issues/2
```

The author confirmed that the public HELIX bitstream does not use direct-RF
conversion by default. Their direct-RF guidance was:

- modify RFDC settings in Vivado
- comment out `NCO_init()` in `arm_baremetal_app/main.c`
- then regenerate the boot image

The reason for commenting `NCO_init()` is that the ARM application otherwise
overwrites the NCO settings configured in Vivado.

Important author-provided XM655 mapping:

```text
ADC Tile 226 / ADC 0 -> P0_226 and N01_226
DAC Tile 228 / DAC 1 -> P0_228 and N01_228
```

This must be checked against the actual Vivado RFDC selection before connecting
cables. The progress report says the generated design used:

```text
ADC Tile 226 / ADC 0
DAC Tile 228 / DAC 0 / DUC 0
```

That DAC block mismatch is the highest-priority item to verify before RF
connection.

## Intended Direct-RF Path

Target signal flow:

```text
TX: digital I/Q -> RFDC I/Q-to-Real -> one real DAC RF output
RX: one real ADC RF input -> RFDC Real-to-I/Q -> digital I/Q
```

Initial RFDC NCO plan:

```text
DAC NCO: +0.4 GHz
ADC NCO: -0.4 GHz
```

Expected conducted-loopback topology:

```text
real DAC output -> attenuator / DC block as needed -> real ADC input
```

This is not the same as the stable two-cable I/Q loopback:

```text
DAC I -> ADC I
DAC Q -> ADC Q
```

## Reported RFDC Settings

ADC:

```text
ADC Tile 226 / ADC 0
Digital Output Data: I/Q
Decimation: 8x
Samples per AXI4-Stream Cycle: 2
Fabric Clock: 245.760 MHz
Mixer Type: Fine
Mixer Mode: Real -> I/Q
NCO Frequency: -0.4 GHz
Nyquist Zone: Zone 1
Calibration Mode: Mode2
Sampling Rate: 3.93216 GSPS
```

DAC:

```text
DAC Tile 228 / DAC 0 / DUC 0
Analog Output Data: Real
Interpolation: 8x
Samples per AXI4-Stream Cycle: 4
Fabric Clock: 245.760 MHz
Mixer Type: Fine
Mixer Mode: I/Q -> Real
NCO Frequency: +0.4 GHz
Nyquist Zone: Zone 1
Decoder Mode: SNR Optimized
Sampling Rate: 3.93216 GSPS
```

## Vitis Build Notes

The app is not a pure standalone app even though the source directory is named
`arm_baremetal_app`. It uses FreeRTOS APIs:

```text
xTaskCreate(...)
vTaskStartScheduler()
vTaskDelete(NULL)
```

The successful build used a FreeRTOS domain on `psu_cortexa53_0` and enabled
`xilffs`.

Two build issues were identified:

- Vitis 2022.2 bundled CMake on Ubuntu 22.04 needed `libidn.so.11`.
- FatFs string functions had to be enabled with `use_strfunc 2` so `f_gets()`
  links correctly.

Reported app output:

```text
Finished building target: HELIX_freertos_directrf.elf
text    data    bss     dec     hex     filename
386836  31800   110020  528656  81110   HELIX_freertos_directrf.elf
```

## BOOT Packaging

Reported BIF order:

```bif
the_ROM_image:
{
  [bootloader, destination_cpu=a53-0] fsbl.elf
  [pmufw_image] pmufw.elf
  [destination_device=pl] HELIX_directrf.bit
  [destination_cpu=a53-0] HELIX_freertos_directrf.elf
}
```

Use [scripts/pack_directrf_boot.sh](/home/lab609/HELIX_Project_My_Develope/scripts/pack_directrf_boot.sh)
to repackage already-built artifacts if needed. The script does not build Vivado
or Vitis outputs; it only writes a BIF and invokes `bootgen`.

## Runtime Test Checklist

Before writing the SD card:

- Preserve the original working SD card.
- Back up the original SD-card `BOOT.bin`.
- Confirm the direct-RF `BOOT.bin` SHA256.
- Confirm which physical XM655 ports match the actual enabled DAC/ADC blocks.
- Add attenuation before connecting DAC output to ADC input.

Boot test:

- Copy the direct-RF image to the SD boot partition as `BOOT.bin`.
- Boot ZCU208.
- Capture UART log.
- Confirm FSBL starts.
- Confirm RFDC initialization does not fail.
- Confirm converter datapath clock status.
- Confirm GPIO, SD driver, DMA, and UDP init messages.
- Confirm the HELIX host can connect.

Host-side test:

- Apply the normal 10GbE tuning from
  [docs/HELIX_experiment_commands.md](/home/lab609/HELIX_Project_My_Develope/docs/HELIX_experiment_commands.md).
- Run a minimal capture.
- Check whether `Packet_*.bin` files are created.
- Run raw sanity checks before treating BER/constellation as meaningful.

RF validation:

- Start with conducted loopback only.
- Do not call this OTA yet.
- Record exact SMA labels, attenuator chain, NCO values, split, packet count,
  and BER/raw sanity result.

## Current Repo Caveat

This working tree still contains the original ARM app call:

```c
status = NCO_init();
```

The direct-RF image described above was built from another tree where that call
was reportedly commented out. Do not assume this repository can reproduce the
direct-RF image until the source patch and Vivado RFDC changes are synchronized.

Also note that the current `fpga/HELIX.tcl` appears to contain the public HELIX
RFDC settings for the I/Q cable-loopback baseline. Treat direct-RF Vivado changes
as external until a dedicated direct-RF branch or project export is added.

## Next Actions

1. Verify the DAC block/channel mismatch before cabling:
   `DAC Tile 228 / DAC 0` in the progress report versus `DAC Tile 228 / DAC 1`
   in the author's issue reply.
2. Copy the direct-RF image to a separate SD card and boot it.
3. Capture and save UART logs.
4. Confirm HELIX host connection.
5. Run conducted-loopback capture with attenuation.
6. Save exact hardware connection and result files.
7. Only after runtime validation, decide whether to synchronize the direct-RF
   source changes into this repo.
