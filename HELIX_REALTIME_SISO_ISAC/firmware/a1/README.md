# A1 firmware (Direct-RF legacy app + PFS1 watchdog owner)

Plan: `results/a1_plan_001/A1_PLAN.md` (not in git; results/ is ignored).

## Origin of app/src

Imported unchanged from the Direct-RF Vitis workspace archive
`HELIX_vitis_directrf_ws_noboot-20260819T214942Z-1-001.zip`
(sha256 9092f3f3310885dcf32b18b2d9fdb2879fc665abf289e1e7f3786e407d5a0d4d),
directory `HELIX_freertos_directrf/src`, excluding the two `*.before_*` backup files.
`SOURCES_IMPORT.tsv` lists each imported file with its sha256. Line endings are kept as in the archive.

That source built with the archive's own BSP reproduces the P3 application ELF 75bc63fc...: identical symbols and
identical .text/.rodata/.data and every other loadable section; the only difference in the loadable image is the
20-byte `.note.gnu.build-id`, which hashes the debug information containing absolute paths.

## Working rules

- XSCT/hsi (`hsi::open_hw_design`, `platform create`) extracts the XSA next to the XSA file and overwrites files
  there. Always copy the XSA to a private work directory (e.g. `/home/lab609/HELIX_fw/xsa/`) and open the copy;
  never open an XSA inside `results/`. `platform/generate_bsp.tcl` refuses such paths. Background:
  `results/stage0b_bitstream_001/INCIDENT_20261125_HSI_EXTRACT.md`.
- Inputs from results/ are read only and checked by SHA before use; the PL bitstream for BOOT packaging is the
  `boot/boot_inputs/` copy BOOT-B was built from.
- No SD write, board access or RF from this branch's work without a separate authorization.

## Branch rules

- Work only under `HELIX_REALTIME_SISO_ISAC/firmware/a1/` on branch `feature/a1-firmware`.
- v8 components under `src/helix_isac/transport/native/` are referenced read-only; changes go through the main line.
- Whitelist `git add` only; no push, no merge into the main line from this branch.
