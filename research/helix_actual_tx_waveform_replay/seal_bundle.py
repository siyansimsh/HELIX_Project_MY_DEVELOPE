#!/usr/bin/env python3
"""Seal this completed research bundle without modifying any previous evidence."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main():
    seal = HERE / "SHA256SUMS"
    summary = HERE / "SEAL_SUMMARY.json"
    if seal.exists() or summary.exists():
        raise RuntimeError("refuse to overwrite a seal")
    integrity = json.loads((HERE / "INTEGRITY_FINAL.json").read_text())
    assert integrity["pass"]
    comparison = json.loads((HERE / "REPEATABILITY.json").read_text())
    # Functional failures are legitimate evidence and must still be preserved.
    for label in ("a", "b"):
        path = Path(comparison[label])
        if not path.is_absolute():
            path = HERE.parents[1] / path
        receipt = json.loads((path / "receipts/process.json").read_text())
        assert receipt["returncode"] == 0 and receipt["receipt"]
    files = sorted(p for p in HERE.rglob("*") if p.is_file())
    info = {"scope": "offline digital TX evidence, no hardware/RF validation",
            "sealed_files_including_this_summary": len(files) + 1,
            "payload_bytes_excluding_this_summary": sum(p.stat().st_size for p in files),
            "preserved_failed_setup_attempts": ["waveform_001", "waveform_002", "waveform_003"],
            "completed_runs": [comparison["a"], comparison["b"]],
            "repeatability_is_not_functional_acceptance": True}
    summary.write_text(json.dumps(info, indent=2) + "\n")
    files.append(summary)
    files.sort()
    seal.write_text("".join(f"{digest(p)}  {p.relative_to(HERE)}\n" for p in files))
    print(json.dumps({**info, "sha256sums_sha256": digest(seal)}, indent=2))


if __name__ == "__main__":
    main()
