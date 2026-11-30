"""One fixed B4.1 read per invocation. All previous wire receipts must exist."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "results/lab_readiness_20261129_001/kit"
BOOT = "97083f926d833b6ddb7a535c61ee08c5ebc212f0e72654033b8d5da7a0b41f71"
for file, digest in (
    ("probe.py", "95fa2e5355565e33a14d459cfd4c1c7af17ecab7bd4143cd5b9023957100318f"),
    ("protocol.py", "4ab9a9a2d3041c3a72b2734d75ae084f12c133ad646d0b4278e99485baa695e6"),
):
    if hashlib.sha256((KIT / file).read_bytes()).hexdigest() != digest:
        raise SystemExit(f"kit changed: {file}")
sys.path.insert(0, str(KIT))
from probe import BoardUDP, Evidence, Gate, Probe, save

READS = ("pfs1_id", "pfs1_id", "pfs1_version", "pfs1_status", "pfs1_faults",
         "pfs1_nonce_lo", "pfs1_nonce_hi", "pfs1_masks", "pfs1_words", "pfs1_startup",
         "udp_ip", "udp_gw", "udp_ifg", "udp_pkt", "rfdc_adc2_state", "rfdc_adc2_status",
         "rfdc_dac0_state", "rfdc_dac0_status")
UDP = {"udp_ip": 0xc0a80580, "udp_gw": 0xc0a805ff, "udp_ifg": 512, "udp_pkt": 1024}


def read_one(probe, n):
    name = READS[n-1]
    value = probe.read([name], check=n <= 16)[name]
    if name in UDP and value != UDP[name]:
        raise Gate(f"{name}={value:#x}, expected {UDP[name]:#x}")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", required=True, action="store_true")
    parser.add_argument("session", type=Path)
    parser.add_argument("index", type=int, choices=range(1, 19))
    args = parser.parse_args()
    session, n = args.session.resolve(), args.index
    if json.loads((session / "put.json").read_text())["readback"] != BOOT:
        raise SystemExit("missing verified B4.1 card readback")
    if (session / "restore.json").exists():
        raise SystemExit("session restored")
    for prev in range(1, n):
        prior = json.loads((session / f"read_{prev:02}/result.json").read_text())
        if (prior["index"], prior["boot"], prior["wire"]) != (prev, BOOT, "PASS"):
            raise SystemExit("previous read incomplete")
    e = Evidence(session / f"read_{n:02}")
    result = dict(boot=BOOT, index=n, register=READS[n-1], wire="FAIL")
    try:
        with ExitStack() as stack:
            result["value"] = read_one(Probe(BoardUDP(stack), e), n)
        result["wire"] = "PASS"
    except (OSError, ValueError, KeyboardInterrupt) as exc:
        result["error"] = repr(exc)
    save(e.path / "result.json", result)
    print(json.dumps(result))
    return int(result["wire"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
