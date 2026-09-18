#!/usr/bin/env python3
"""Seal completed two-slot research evidence; never touches older bundles."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    seal, summary = HERE / "SHA256SUMS", HERE / "SEAL_SUMMARY.json"
    if seal.exists() or summary.exists():
        raise RuntimeError("refuse to overwrite seal")
    assert json.loads((HERE / "INTEGRITY_FINAL.json").read_text())["pass"]
    assert json.loads((HERE / "COLD_COMPATIBILITY.json").read_text())["pass"]
    audit = json.loads((HERE / "INDEPENDENT_AUDIT.json").read_text())
    for label in ("a", "b"):
        arm = Path(audit[label])
        if not arm.is_absolute():
            arm = ROOT / arm
        receipt = json.loads((arm / "receipts/process.json").read_text())
        assert receipt["returncode"] == 0 and receipt["receipt"]
    files = sorted(p for p in HERE.rglob("*") if p.is_file())
    result = {"scope": "controlled two-slot offline evidence, not hardware acceptance",
              "sealed_files_including_summary": len(files) + 1,
              "payload_bytes_excluding_summary": sum(p.stat().st_size for p in files),
              "completed_runs": [audit["a"], audit["b"]],
              "same_lifecycle_repeatability": audit["all_five_traces_byte_equal"],
              "functional_failures_are_preserved_not_relabelled_pass": True}
    summary.write_text(json.dumps(result, indent=2) + "\n")
    files.append(summary)
    files.sort()
    seal.write_text("".join(f"{sha(p)}  {p.relative_to(HERE)}\n" for p in files))
    print(json.dumps({**result, "seal_sha256": sha(seal)}, indent=2))


if __name__ == "__main__":
    main()
