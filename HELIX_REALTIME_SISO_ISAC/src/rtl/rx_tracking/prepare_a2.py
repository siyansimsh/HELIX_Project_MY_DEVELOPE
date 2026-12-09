"""Apply the source-pinned A2 wrapper changes on an isolated copy of P3P's SSB."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
LEGACY = HERE.parent / "p3plus"
sys.path.insert(0, str(LEGACY))
from prepare_rx import NAME, TOP, prepare


PINS = {
    "SSB_AXI_LITE.vhd": "ea2cdbca21193c1ddb29226b2a4a77cd17e93a72ca83d4d909c526e7e22fb7db",
    "SSB_TOP_v2_wrp.vhd": "65e0d142616491e3ccc631dca4ea72a4123b8b22a39a6b01da86f612a25687eb",
    TOP + ".vhd": "f343079e74a228544d71afb49c1c2e027ca32b4721e10efd53f3e26dd0a57a34",
    "telemetry.sv": "1870f6e7a95c02c3eb0400519102d2aad9215cd4de344f039ecd989bc1e77feb",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def overlay(out):
    out.mkdir(parents=True, exist_ok=False)
    for name, expected in PINS.items():
        source = LEGACY / name
        if sha(source) != expected:
            raise ValueError(f"P3P parent identity changed: {source}")
        (out / name).write_text(source.read_text())
    subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i",
                    str(HERE / "ssb_overlay.patch")], cwd=out, check=True)
    after = {name: sha(out / name) for name in PINS}
    (out / "WRAPPERS.json").write_text(json.dumps(
        {"before": PINS, "after": after, "patch_sha256": sha(HERE / "ssb_overlay.patch")},
        indent=2) + "\n")


def board_sources(out):
    wrappers = out / "wrappers"
    overlay(wrappers)
    prepare(out)
    design = out / NAME / (NAME + ".gen") / "sources_1/bd/design_1"
    for name, dest in {
        "SSB_AXI_LITE.vhd": design / "ipshared/9ecb/src",
        "SSB_TOP_v2_wrp.vhd": design / "ipshared/9ecb/src",
        TOP + ".vhd": design / "ip" / TOP / "synth",
    }.items():
        target = dest / name
        if target.stat().st_nlink != 1 or sha(target) != PINS[name]:
            raise ValueError(f"Refusing to replace an unverified private source copy: {target}")
        shutil.copyfile(wrappers / name, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["wrappers", "board"])
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    (board_sources if args.kind == "board" else overlay)(args.output.resolve())
