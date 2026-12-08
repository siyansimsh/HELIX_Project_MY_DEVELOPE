"""Verify the reused RX simulation IPs and coefficients against the build trees."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("compiled_in", type=Path, help="XSim working directory with the actual MIFs")
    p.add_argument("output", type=Path)
    args = p.parse_args()
    sub = Path(__file__).resolve().parents[3]
    ref = sub / "results/p3pduA_agc_fix_001/RX_normal16.json"
    parent = next((sub / "results/p3p_build_001").glob("*/*.gen/sources_1/bd/design_1"))
    older = next((sub.parent / "research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/candidate/project").glob(
        "*/*.gen/sources_1/bd/design_1/ip"))
    ssb = parent / "ip/design_1_SSB_TOP_v3_0_0/src"
    checks = []
    for source, saved_hash in json.loads(ref.read_text())["sources"].items():
        path = Path(source)
        if "/ipshared/f7d3/hdl/" in source:
            target = parent / "ipshared/f7d3/hdl" / path.name
        elif "/ip_generated/" in source:
            block = path.parent.parent.name
            target = ssb / block / "sim" / path.name
            if not target.is_file():
                target, = older.glob(f"*/src/{block}/sim/{path.name}")
        else:
            continue
        assert sha(path) == saved_hash
        checks.append((path, target))
    for mif in sorted(args.compiled_in.glob("*.mif")):
        checks.append((mif, ssb / mif.stem / mif.name))
    assert len(checks) == 41
    rows = []
    for src, target in checks:
        assert src.read_bytes() == target.read_bytes(), f"RX source differs: {src} versus {target}"
        rows.append((src, target, sha(target)))
    with args.output.open("x") as stream:
        out = csv.writer(stream, delimiter="\t", lineterminator="\n")
        out.writerow(("simulation_path", "build_path", "equal_sha256"))
        out.writerows(rows)


if __name__ == "__main__":
    main()
