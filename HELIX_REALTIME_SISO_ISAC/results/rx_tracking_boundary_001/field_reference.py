"""Verify archived transmitted PSS coordinates and one separately matched N=64 capture."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from pcap_bounds import LAB, MIN_RAW_AGE, SLOT, SUB, grids, packet_bursts


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def pss(raw):
    words = np.frombuffer(raw, "<i2").reshape(-1, 4)
    symbols = (words[:, :2] + 1j * words[:, 2:]).reshape(14, 1740)
    return symbols[8, 806:933]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output
    folder = Path(__file__).resolve().parent
    historical = SUB.parent / "research/helix_tx_idle_rx_shadow"
    audit = json.loads((historical / "source_audit/grid_pss.json").read_text())
    p = next(Path(name) for name in audit["pins"] if name.endswith("/tx_payload.bin"))
    assert audit["nid2_0_pss_all127_exact"] and sha(p) == audit["pins"][str(p)]
    expected = pss(p.read_bytes())

    with (folder / "CAPTURE_BOUNDS.tsv").open() as f:
        rows = {int(r["upload_last_packet"]): r for r in csv.DictReader(f, delimiter="\t")}
    roles = {"SENSE": 0, "COMM": 0}
    seen = set()
    for group in packet_bursts(LAB):
        up = group["up"]
        if not up or up[-1][1] not in rows:
            continue
        r = rows[up[-1][1]]
        data = b"".join(q[2] for q in up)
        assert np.array_equal(pss(data), expected)
        seen.add(up[-1][1])
        roles[r["role"]] += 1
    assert seen == set(rows)

    boot = SUB / "results/p3_lab_20261207_P3PDUA_boot1"
    s5 = boot / "S5/p3_run"
    rows64 = [json.loads((s5 / f"Grid_{i}.json").read_text()) for i in range(64)]
    sha64 = [g["raw"]["sha256"] for g in rows64]
    ticks = [int(g["stamp"]["tick"]) for g in rows64]
    assert all(b - a == SLOT for a, b in zip(ticks, ticks[1:]))
    matches = []
    for group in packet_bursts(boot / "session.pcap"):
        if len(group["down"]) != 64 * 12 or len(group["up"]) != 12:
            continue
        down = grids(group["down"])
        if [q[0] for q in down] != sha64:
            continue
        raw_sha, _, end = grids(group["up"])[0]
        assert raw_sha == rows64[0]["tx_waveform"]["sha256"]
        assert np.array_equal(pss(b"".join(q[2] for q in group["up"])), expected)
        minimum, ordinal, packet = min(
            (math.ceil((last[0] - end[0] + 1) * 245760 / 1000) - MIN_RAW_AGE
             - (ticks[i] - ticks[0]), i, last[1])
            for i, (_, _, last) in enumerate(down))
        matches.append(dict(upload_last_packet=end[1], best_raw_ordinal=ordinal, iq_last_packet=packet,
                            first_center_upper_ticks=minimum, raw_matches=64, tx_sha256=raw_sha))
    if len(matches) != 1:
        raise ValueError(f"expected one byte-matched 64-grid capture, observed {len(matches)}")
    with output.open("x") as f:
        json.dump(dict(scope="ARCHIVED_P3PDUA_CONDUCTED_OFF", pss_nid2=0, bins=[806, 932],
                       symbol_zero_based=8, correct_pss_in_uploaded_grids=roles,
                       known_tx_pss_start_baseband_samples=8*2048+400+7*144,
                       note="Coordinates bind the transmitted PSS, not the identity of an arbitrary noise crossing.",
                       s5=matches[0], capture_sha256={str(LAB):sha(LAB),str(boot/"session.pcap"):sha(boot/"session.pcap")}),
                  f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
