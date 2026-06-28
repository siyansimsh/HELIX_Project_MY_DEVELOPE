# HELIX Experiment Runner

This directory contains host-side experiment orchestration. It intentionally does
not modify FPGA, RFSoC ARM firmware, or low-level HELIX library behavior.

Build:

```bash
cmake --build build --target experiment_runner
```

Dry-run manifest check without RFSoC hardware:

```bash
./build/experiment_runner --dry-run --mode loopback --name loopback_manifest_check
```

Loopback capture with hardware:

```bash
./build/experiment_runner --mode loopback --packets 5 --rx-split 6 --tx-split 7.3 --mod QPSK --n-re 145 --rate 490/1024
```

Sensing channel-estimation capture:

```bash
./build/experiment_runner --mode sensing-ce --packets 40000 --rx-split 6 --tx-split 7.2 --n-re 100 --rate 490/1024
```

Each run creates `results/<timestamp>_<name>/` with raw packet files,
`run.log`, and a `manifest.json` describing the exact parameters and git state.
