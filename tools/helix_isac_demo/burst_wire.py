"""Host-only finite N=2 RX transfer collector and negative wire checks.

The CLI concatenates two *different, separately acquired* saved grids. This
exercises byte framing only; it does not qualify a continuous RF burst or its
pilot timebase. A live caller must supply its own P3 completion/fault gate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .export_dmrs import checked, sha256

GRID_BYTES = 97_440
UDP_MSS = 8_192


class FiniteTransferCollector:
    """Collect one whole transfer, retaining UDP boundaries and failing closed.

    RX7.2x has no datagram sequence number or per-grid delimiter. ``feed``
    records Host receive order only; it cannot detect equal-size reorder or
    substitution without an independent expected identity or PHY sideband.
    """

    def __init__(self, grid_count: int, expected_grid_sha256: list[str] | None = None):
        if not 1 <= grid_count <= 12:
            raise ValueError("grid_count must be 1..12")
        if expected_grid_sha256 is not None and len(expected_grid_sha256) != grid_count:
            raise ValueError("one expected SHA is required for each grid")
        self.grid_count = grid_count
        self.total_bytes = grid_count * GRID_BYTES
        self.expected_lengths = [UDP_MSS] * (self.total_bytes // UDP_MSS)
        if self.total_bytes % UDP_MSS:
            self.expected_lengths.append(self.total_bytes % UDP_MSS)
        self.expected_grid_sha256 = expected_grid_sha256
        self.datagrams: list[bytes] = []
        self.received_bytes = 0

    def feed(self, datagram: bytes) -> None:
        index = len(self.datagrams)
        if index >= len(self.expected_lengths):
            raise ValueError("extra datagram after finite transfer completion")
        if len(datagram) != self.expected_lengths[index]:
            raise ValueError(
                f"datagram {index} has {len(datagram)} bytes; expected {self.expected_lengths[index]}"
            )
        self.datagrams.append(bytes(datagram))
        self.received_bytes += len(datagram)

    def finish(self) -> list[bytes]:
        if len(self.datagrams) != len(self.expected_lengths) or self.received_bytes != self.total_bytes:
            raise ValueError(
                f"incomplete finite transfer: {len(self.datagrams)}/{len(self.expected_lengths)} "
                f"datagrams, {self.received_bytes}/{self.total_bytes} bytes"
            )
        stream = b"".join(self.datagrams)
        grids = [stream[i * GRID_BYTES : (i + 1) * GRID_BYTES] for i in range(self.grid_count)]
        if self.expected_grid_sha256 is not None:
            observed = [hashlib.sha256(value).hexdigest() for value in grids]
            if observed != self.expected_grid_sha256:
                raise ValueError("finite transfer grid order/content differs from expected saved identities")
        return grids


def split_finite_transfer(
    datagrams: list[bytes], grid_count: int, expected_grid_sha256: list[str] | None = None
) -> list[bytes]:
    collector = FiniteTransferCollector(grid_count, expected_grid_sha256)
    for datagram in datagrams:
        collector.feed(datagram)
    return collector.finish()


def must_reject(datagrams: list[bytes], expected_grid_sha256: list[str], reason: str) -> bool:
    try:
        split_finite_transfer(datagrams, 2, expected_grid_sha256)
    except ValueError:
        return True
    raise ValueError(f"{reason} was incorrectly accepted")


def offline_check(archive: Path, first: int, second: int, output: Path) -> Path:
    archive, output = archive.resolve(), output.resolve()
    manifest_path = archive / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("contract") != "HELIX_RUN_ARCHIVE_V1" or manifest["phy"]["rx_split"] != "SPLIT7_2x":
        raise ValueError("expected saved RX7.2x archive")
    rows = {int(row["index"]): row for row in manifest["inputs"]}
    if first == second or first not in rows or second not in rows:
        raise ValueError("choose two distinct complete saved grids")
    sources = [rows[first], rows[second]]
    raw = [checked(archive, source["raw"]).read_bytes() for source in sources]
    if any(len(value) != GRID_BYTES for value in raw):
        raise ValueError("saved grid byte count is not 97,440")
    raw_sha = [hashlib.sha256(value).hexdigest() for value in raw]
    if raw_sha[0] == raw_sha[1]:
        raise ValueError("G0 and G1 must have different raw content")
    plan = json.loads(checked(archive, manifest["plan"]).read_text())
    tx_tbs = manifest.get("application", {}).get("tbs", [])
    if tx_tbs != plan.get("application", {}).get("tbs", []):
        raise ValueError("archive TX TB identities differ from bound plan")
    if len(tx_tbs) <= max(first, second):
        raise ValueError("source archive lacks two bound TX TB identities")
    tx_tb_sha = [tx_tbs[first]["sha256"], tx_tbs[second]["sha256"]]
    if tx_tb_sha[0] == tx_tb_sha[1]:
        raise ValueError("G0 and G1 must originate from different TX TBs")
    combined = b"".join(raw)
    datagrams = [combined[i:i + UDP_MSS] for i in range(0, len(combined), UDP_MSS)]
    recovered = split_finite_transfer(datagrams, 2, raw_sha)
    if recovered != raw:
        raise ValueError("byte-boundary reconstruction disagrees with source grids")
    boundary_datagram_index, first_grid_bytes_in_boundary = divmod(GRID_BYTES, UDP_MSS)
    assert first_grid_bytes_in_boundary == 7328
    boundary = datagrams[boundary_datagram_index]
    if boundary[:first_grid_bytes_in_boundary] != raw[0][-first_grid_bytes_in_boundary:]:
        raise ValueError("G0 tail differs at cross-grid datagram")
    if boundary[first_grid_bytes_in_boundary:] != raw[1][:UDP_MSS - first_grid_bytes_in_boundary]:
        raise ValueError("G1 head differs at cross-grid datagram")
    swapped = raw[1] + raw[0]
    swapped_datagrams = [swapped[i:i + UDP_MSS] for i in range(0, len(swapped), UDP_MSS)]
    swapped_accepted_without_prior_raw_identity = split_finite_transfer(swapped_datagrams, 2) == raw[::-1]
    if not swapped_accepted_without_prior_raw_identity:
        raise ValueError("expected byte-only wire ambiguity was not reproduced")
    negative_checks = {
        "missing_middle_datagram": must_reject(datagrams[:5] + datagrams[6:], raw_sha, "middle loss"),
        "missing_tail_datagram": must_reject(datagrams[:-1], raw_sha, "tail loss"),
        "truncated_datagram": must_reject(datagrams[:5] + [datagrams[5][:-1]] + datagrams[6:], raw_sha, "truncation"),
        "extra_datagram": must_reject(datagrams + [datagrams[-1]], raw_sha, "extra datagram"),
        "swapped_grid_identity": must_reject(swapped_datagrams, raw_sha, "G1/G0 reversal"),
        "reordered_full_datagrams_with_known_sha": must_reject(
            datagrams[:3] + [datagrams[4], datagrams[3]] + datagrams[5:], raw_sha, "full datagram reorder"
        ),
    }
    output.mkdir(parents=True, exist_ok=False)
    receipt = {
        "contract": "HELIX_ISAC_FINITE_BURST_WIRE_HOST_CHECK_V2",
        "status": "HOST_N2_BYTE_FRAMING_PASS_ONLY",
        "source_kind": "SYNTHETIC_CONCATENATION_OF_TWO_SEPARATE_SAVED_ACQUISITIONS",
        "source_archive": str(archive),
        "source_manifest_sha256": sha256(manifest_path),
        "hardware_accessed": False, "rf_tx": 0,
        "grid_count": 2, "grid_bytes": GRID_BYTES, "udp_mss": UDP_MSS,
        "combined_bytes": len(combined),
        "grid_boundary_inside_datagram": True,
        "cross_grid_datagram_index_zero_based": boundary_datagram_index,
        "cross_grid_datagram_g0_tail_bytes": first_grid_bytes_in_boundary,
        "cross_grid_datagram_g1_head_bytes": UDP_MSS - first_grid_bytes_in_boundary,
        "datagram_lengths": [len(part) for part in datagrams],
        "source_grids": [
            {"burst_grid_id": f"G{i}", "archive_index": int(source["index"]),
             "acquisition_id": source["attempt_id"], "source_tx_tb_sha256": tx_tb_sha[i],
             "raw_sha256": raw_sha[i]}
            for i, source in enumerate(sources)
        ],
        "recovered_grid_sha256": [hashlib.sha256(value).hexdigest() for value in recovered],
        "negative_checks": negative_checks,
        "swapped_accepted_without_prior_raw_identity": swapped_accepted_without_prior_raw_identity,
        "identity_check_basis": "known saved raw SHA for Host-only test; unavailable before a new RF acquisition",
        "airtime_or_phase_qualified": False,
        "rf_symbol2_interval_seconds": None,
        "rf_symbol2_time_source": "UNAVAILABLE_NO_SHARED_RF_SAMPLE_COUNTER_OR_VALIDATED_FIXED_SPACING",
        "sync_epoch": "UNKNOWN_IN_RAW_GRID",
        "nco_epoch": "UNKNOWN_IN_RAW_GRID",
        "limitations": [
            "Sources were separate acquisitions; no two-grid RF burst was made.",
            "P3 multi-grid TX preload and output completion have not been qualified.",
            "There is no RF sample timestamp, slot identifier, or overflow/drop sequence in these bytes.",
            "Equal-size datagram reorder/substitution and lost/replaced slot cannot be detected from transfer length alone.",
        ],
    }
    receipt_path = output / "RECEIPT.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("first_index", type=int)
    parser.add_argument("second_index", type=int)
    parser.add_argument("output", type=Path, help="new output root; must not exist")
    args = parser.parse_args()
    print(offline_check(args.archive, args.first_index, args.second_index, args.output))


if __name__ == "__main__":
    main()
