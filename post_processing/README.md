# HELIX Post-Processing

This directory contains host-side readers and analysis helpers for
`experiments/experiment_runner` output.

Inspect a new runner output:

```bash
python3 post_processing/helix_post_process.py summary --manifest results/<run>/manifest.json
```

Inspect legacy RX data without modifying it:

```bash
python3 post_processing/helix_post_process.py summary --rx-dir matlab/RX_data/SPLIT6 --split SPLIT6
```

Generate plots from a runner manifest:

```bash
python3 post_processing/helix_post_process.py plots --manifest results/<run>/manifest.json --kind all
```

Compute a generic bitwise BER between two raw files:

```bash
python3 post_processing/helix_post_process.py ber --rx results/<run>/raw/Packet_0.bin --ref reference.bin
```

Notes:

- C++ capture files are raw `uint8` byte streams. This tool only reinterprets
  them as `int16` or `uint16` for explicit plot/metric commands.
- The `ber` command is a generic byte-level comparison. NR transport-block BER
  should still use the MATLAB decoder until the `.mat` reference variables are
  fully mirrored in Python.
- Plotting requires `numpy` and `matplotlib`; summary and raw BER only use the
  Python standard library.
