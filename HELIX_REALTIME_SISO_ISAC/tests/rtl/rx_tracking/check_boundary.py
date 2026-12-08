"""Grade TX aperture feasibility against observed RX centers on the same RF tick axis."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

SLOT = 123776
RADIUS = 32


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def margins(rise, fall, first, last, quiet):
    """Gate is [rise, fall). A zero edge margin still keeps the whole aperture."""
    return (first - RADIUS - rise, fall - 1 - (last + RADIUS), quiet - RADIUS - fall)


def predict(candidates, rise, fall, stop):
    """Timing-only feasibility oracle. N is deliberately absent from its inputs.

    RX stays enabled until stop. At the center K=2 still permits a prediction
    before the missing confirmation is resolved at the right edge.
    """
    markers = []
    until = rise
    limit = min(fall, stop)
    while until < limit:
        anchor = next((c for c in candidates if until <= c < limit), None)
        if anchor is None:
            break
        marker = anchor
        markers.append(marker)
        misses = 0
        while marker + SLOT < limit:
            marker += SLOT
            markers.append(marker)
            if any(marker - RADIUS <= c <= marker + RADIUS for c in candidates):
                misses = 0
            else:
                misses += 1
                if misses == 2:
                    break
        until = marker + SLOT
    return markers


def gate_sweep(markers, centers, quiet, stop, rise, fall):
    # Exercise both closed endpoints and interior positions for the *same* IQ
    # and detector events. Between events the oracle decision is constant.
    latest_rise = centers[0] - RADIUS
    earliest_fall = centers[-1] + RADIUS + 1
    latest_fall = quiet - RADIUS
    rises = sorted({rise, (rise + latest_rise) // 2, latest_rise - 1, latest_rise})
    falls = sorted({earliest_fall, earliest_fall + 1, fall,
                    (earliest_fall + latest_fall) // 2, latest_fall - 1, latest_fall})
    nuisance = [quiet - RADIUS, quiet, quiet + RADIUS]
    for start in rises:
        for end in falls:
            assert min(margins(start, end, centers[0], centers[-1], quiet)) >= 0
            assert predict(markers + nuisance, start, end, stop) == centers
    return dict(rise_ticks=rises, fall_ticks=falls, cases=len(rises) * len(falls),
                injected_post_burst_candidates=nuisance)


def inspect(path, earliest, latest):
    c = json.loads(path.read_text())
    n = c["n"]
    tx, end = c["first_tx_valid"], c["first_tx_invalid"]
    assert end - tx == n * SLOT
    markers = c["events"]["MARKER"]
    packets = c["events"]["PACKET_LAST"]
    grids = c["events"]["GRID_LAST"]
    if len(markers) != n or len(packets) != n or len(grids) != n:
        raise ValueError(f"{path}: {len(markers)} centers, {len(packets)} packet ends, {len(grids)} grid ends for N={n}")
    anchor = markers[0]
    centers = [anchor + j * SLOT for j in range(n)]
    residuals = [m - t for m, t in zip(markers, centers)]
    if max(map(abs, residuals)) > RADIUS:
        raise ValueError(f"{path}: detector event outside the expected slot aperture: {residuals}")
    for marker, packet, grid in zip(markers, packets, grids):
        if not marker < packet < grid:
            raise ValueError(f"{path}: incomplete receive ordering")
    # The delayed RX grid may finish after the transmitter and after the next
    # nominal center. Only starting a new window is conditioned on the gate.
    quiet = centers[-1] + SLOT
    # 25 ms of additional RX activity, independent of the transmitted length.
    stop = quiet + 6_144_000
    tail_grids_after_close = grids[-1] - (end + latest)
    if tail_grids_after_close <= 0:
        raise ValueError(f"{path}: did not exercise late receive completion")
    rows = []
    for rise in range(earliest, latest + 1):
        for fall in range(earliest, latest + 1):
            # Cover both the last predicted center and the last genuine C,
            # including the whole confirmation aperture of either center.
            row = margins(tx + rise, end + fall, centers[0], max(centers[-1], markers[-1]), quiet)
            rows.append(row)
            if min(row) < 0:
                raise ValueError(f"{path}: gate crosses a required aperture: {row}")
            if predict(markers, tx + rise, end + fall, stop) != centers:
                raise ValueError(f"{path}: timing-only predictor did not reproduce the expected centers")
    # A late first acquisition uses the physical selected center as its own
    # anchor. Try each observed C. At most the remaining real slots can open.
    for dropped, first_real in enumerate(markers):
        remaining = n - dropped
        last = first_real + (remaining - 1) * SLOT
        for rise, fall in [(latest, earliest), (earliest, latest)]:
            assert min(margins(tx + rise, end + fall, first_real, last, last + SLOT)) >= 0
            assert predict(markers[dropped:], tx + rise, end + fall, stop) == [
                first_real + j * SLOT for j in range(remaining)]
    assert predict([], tx + latest, end + earliest, stop) == []
    if n > 1:
        assert predict(markers[:-1], tx + latest, end + earliest, stop) == centers
    # Removing the finite TX boundary while leaving the same RX confirmation
    # list must produce the first quiet ghost. This detects an N-limited oracle.
    no_fall = predict(markers, tx + latest, stop, stop)
    assert no_fall[:n] == centers and no_fall[n] == quiet
    assert min(margins(tx + latest, centers[-1] + RADIUS, centers[0], centers[-1], quiet)) < 0
    assert min(margins(tx + latest, quiet + 1, centers[0], centers[-1], quiet)) < 0
    sweep = gate_sweep(markers, centers, quiet, stop, tx + latest, end + earliest)
    return dict(capture=str(path), capture_sha256=digest(path), n=n, anchor=anchor,
                tx_rise=tx, tx_fall=end, marker_residual_ticks=residuals, last_center=centers[-1],
                first_quiet_center=quiet, last_packet_tlast=packets[-1], last_grid_tlast=grids[-1],
                minimum_edge_margins=dict(zip(["head", "tail", "quiet"], map(min, zip(*rows)))),
                last_grid_ticks_after_latest_fall=tail_grids_after_close,
                qualified_raw_bytes_per_grid=97440, late_acquisition_positions=n,
                rx_enabled_after_quiet_ticks=stop - quiet, no_fall_counterexample_marker=no_fall[n],
                gate_sweep=sweep)


def replay_archives(run, earliest, latest):
    pcap = run / "CAPTURE_BOUNDS.tsv"
    with pcap.open() as stream:
        field = list(csv.DictReader(stream, delimiter="\t"))
    roles = {}
    for role, n in (("SENSE", 16), ("COMM", 2)):
        group = [r for r in field if r["role"] == role]
        last_bounds = []
        residuals = []
        comparisons = 0
        missing = 0
        for row in group:
            win = run.parent / row["run"] / "p3_run" / ("Burst_" + row["burst"]) / "WINDOWS.json"
            ticks = [int(s["tick"]) for s in json.loads(win.read_text())["stamps"]]
            assert len(ticks) == int(row["stamp_count"]) == n
            missing += n - int(row["iq_count"])
            observed = [t - ticks[0] for t in ticks]
            offsets = [t - j * SLOT for j, t in enumerate(observed)]
            assert max(map(abs, offsets)) <= RADIUS
            residuals.append(offsets[-1])
            upper = int(row["w0_minus_tx_start_upper_ticks"])
            last_bounds.append(upper + max(0, offsets[-1]))
            # The pcap supplies only the upper bound on d. Replay both ends
            # of the feasible interval; neither is a measured TX edge.
            for d in (RADIUS + latest, upper):
                candidates = [d + t for t in observed]
                centers = [d + j * SLOT for j in range(n)]
                quiet = d + n * SLOT
                for rise, fall_latency in ((earliest, latest), (latest, earliest)):
                    fall = n * SLOT + fall_latency
                    assert min(margins(rise, fall, d, max(centers[-1], candidates[-1]), quiet)) >= 0
                    for events in (candidates, candidates[:-1]):
                        assert predict(events, rise, fall, quiet + 6144000) == centers
                        comparisons += 1
        margin = SLOT + earliest - 1 - max(last_bounds) - RADIUS
        assert margin >= 0
        roles[role] = dict(bursts=len(group), stamps=len(group) * n, historically_missing_iq=missing,
                           normalized_replays=comparisons, max_first_center_upper_ticks=max(
                           int(r["w0_minus_tx_start_upper_ticks"]) for r in group),
                           observed_last_residual_ticks=sorted(set(residuals)),
                           min_last_aperture_margin_ticks=margin)
    return dict(scope="OFF_STAMP_REPLAY_CONDITIONAL_ON_GENUINE_FIRST_CENTER",
                source_sha256=digest(pcap), roles=roles)


def tx_trace(path, n):
    receipt = json.loads((path / "RECEIPT.json").read_text())
    assert receipt["status"] == "PASS" and receipt["n"] == n and receipt["post_burst_clocks"] >= 2*SLOT
    source = path / "idle_bus.rle"
    assert digest(source) == receipt["idle_bus_sha256"]
    start, last = map(int, re.search(r"first=(\d+) last=(\d+) holes=0", receipt["evidence"][0]).groups())
    end = last + 1
    assert end - start == n * SLOT
    rows = source.read_text().splitlines()
    assert int(rows.pop().split()[1]) >= end + 2*SLOT - 1
    points = [(int(t), reset, valid, data) for t, reset, valid, data in (x.split() for x in rows)]
    origin = next(t for t, reset, _, _ in points if reset == "1")
    before, after, asserted = [], [], []
    for t, reset, valid, data in points:
        if t < origin or t >= end + 2*SLOT:
            continue
        assert reset == "1" and valid == ("1" if start <= t < end else "0")
        if valid == "1":
            asserted.append(t)
        else:
            assert not set(data.lower()) & {"x", "z"}
            if t < start:
                before.append((t-origin, data))
            else:
                after.append((t-end, data))
    assert asserted == [start] and after and after[0][0] == 0
    return (start-origin, end-origin, before, after, receipt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--archives-only", action="store_true")
    args = parser.parse_args()
    cdc_file = args.run / "cdc_host/RECEIPT.json"
    cdc = json.loads(cdc_file.read_text())
    assert cdc["result"] == "PASS" and len(cdc["latency_edges_ps"]) == 16
    # Include both phase extrema and one additional sample of edge uncertainty
    # on each side. XSim cannot measure metastability resolution probability.
    period = cdc["source_clock_period_ps"]
    delays = [int(t) for _, _, t in cdc["latency_edges_ps"]]
    earliest, latest = min(delays) // period - 1, (max(delays) + period - 1) // period + 1
    archives = replay_archives(args.run, earliest, latest)
    if args.archives_only:
        with args.output.open("x") as out:
            out.write(json.dumps(archives, indent=2) + "\n")
        return
    cases = []
    reference = tx_trace(args.run / "tx1_allbus", 1)
    runs = [(n, "frame101", f"tx{n}_allbus", "rx1_recorded" if n == 1 else f"rx{n}_allbus")
            for n in (1, 2, 16, 64)]
    runs.append((2, "archived_COMM", "tx_comm2_allbus", "rx_comm2_allbus"))
    for n, waveform, tx_dir, rx_dir in runs:
        tx = tx_trace(args.run / tx_dir, n)
        path = args.run / rx_dir / "CAPTURE.json"
        data = json.loads(path.read_text())
        assert data["registered_cfo_bypass"] and data["idle_stimulus"].startswith("sampled invalid-cycle TDATA")
        idle_hash = data.get("idle_trace_sha256")
        if idle_hash is None:
            assert n == 1 and Path(data["source"]).resolve() == (args.run / "tx1_allbus").resolve()
        elif idle_hash != tx[4]["idle_bus_sha256"]:
            assert idle_hash == reference[4]["idle_bus_sha256"]
            assert tx[0] == reference[0] and tx[2:4] == reference[2:4], "replay the distinct actual idle trace"
        assert (data["first_tx_valid"], data["first_tx_invalid"]) == tx[:2]
        assert data["dac_frame_sha256"] == tx[4]["dac_frame_sha256"]
        miter = data["packet_miter"]
        assert miter["matched_iq_words"] == 15472*n and miter["matched_after_fall"] > 0 and miter["quiet_requests"] == 1
        measured = inspect(path, earliest, latest)
        measured.update(waveform=waveform, input_grid_sha256=tx[4]["fixture_sha256"],
                        packet_miter=miter, tx_idle_rle_sha256=tx[4]["idle_bus_sha256"])
        cases.append(measured)
    receipt = dict(scope="MATCHED_BASEBAND_XSIM_AND_SEPARATE_CAPTURE_BOUNDS",
                   result="PASS_FOR_THESE_MEASURED_CENTER_APERTURES",
                   unconditional_window_limit="separate admission-edge experiment",
                   cdc_sha256=digest(cdc_file), cdc_edges_in_ticks=[earliest, latest],
                   cases=cases, archives=archives)
    with args.output.open("x") as out:
        out.write(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
