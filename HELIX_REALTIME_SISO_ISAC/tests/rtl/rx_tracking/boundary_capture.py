"""Join a real finite TX vector to the P3PDUA receiver on a common RF tick axis."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "p3pdua"))
import rx

SLOT = 123776
TX_FIXTURE_SHA = "1ad8311218a3e8c30b6138b7d371e2b2e12d48ff130a6a088a7b087e08afa5a2"


def tx_evidence(source, count):
    receipt = json.loads((source / "RECEIPT.json").read_text())
    assert receipt["status"] == "PASS"
    assert receipt["n"] == count and receipt["dac_words"] == count * SLOT
    interval = re.search(r"first=(\d+) last=(\d+) holes=0", receipt["evidence"][0])
    first, last = map(int, interval.groups())
    assert last - first + 1 == SLOT * count
    if receipt["mode"] == "P3PDU_COMM_CAPTURE":
        index = Path(receipt["archived_index"])
        assert count == 2 and rx.sha(index) == receipt["archived_index_sha256"]
        rows = json.loads(index.read_text())["rows"]
        assert all(row["tx_waveform"] == rows[0]["tx_waveform"] for row in rows)
        waveform = rows[0]["tx_waveform"]
        assert rx.sha(Path(waveform["path"])) == waveform["sha256"] == receipt["fixture_sha256"]
        reference = source / "dac_capture.bin"
        assert reference.stat().st_size == count*SLOT*8 and rx.sha(reference) == receipt["dac_capture_sha256"]
    else:
        assert receipt["fixture_sha256"] == TX_FIXTURE_SHA
        parent = SUB / "results/p3pdu_golden_001"
        assert rx.sha(parent / "RECEIPT.json") == receipt["golden_reference_sha256"]
        reference = parent / "dac_reference.bin"
    return first, last, receipt["dac_frame_sha256"], reference


def complex_iq(packed):
    pairs = np.frombuffer(packed, ">i2").reshape(-1, 4)[:, ::-1].reshape(-1, 2)
    return pairs[:, 0].astype(float) + 1j * pairs[:, 1]


def idle_samples(source, first, last, tail):
    """Reconstruct invalid-cycle TDATA from the source-domain RLE recording."""
    path = source / "idle_bus.rle"
    receipt = json.loads((source / "RECEIPT.json").read_text())
    assert rx.sha(path) == receipt["idle_bus_sha256"] and receipt["post_burst_clocks"] >= tail
    rows = path.read_text().splitlines()
    stop = int(rows.pop().split()[1]) + 1
    points = [line.split() for line in rows]
    origin = next(int(t) for t, reset, valid, word in points if reset == "1")
    data = np.empty(last + 1 + tail - origin, dtype=">u8")
    for i, (tick, reset, valid, word) in enumerate(points):
        lo = max(origin, int(tick))
        hi = min(last + 1 + tail, int(points[i+1][0]) if i+1 < len(points) else stop)
        if lo >= hi:
            continue
        if reset != "1" or valid not in ("0", "1"):
            raise ValueError(f"unknown enable in sampled DAC interval [{lo},{hi})")
        if valid == "1":
            assert first <= lo < hi <= last + 1
            continue
        if not (hi <= first or lo >= last + 1):
            raise ValueError("invalid-cycle data inside certified TX burst")
        if any(c.lower() in "xz" for c in word):
            raise ValueError(f"undefined post-reset DAC TDATA during TVALID=0 at tick {lo}: {word}")
        data[lo-origin:hi-origin] = int(word, 16)
    assert stop >= last + 1 + tail
    return (origin, complex_iq(data[:first-origin].tobytes()),
            complex_iq(data[last+1-origin:].tobytes()))


def make_stimulus(work, first, last, hashes, reference, delay, real_idle=None):
    # One matched I/Q transport model with an explicit integer latency.
    # Noise and Nyquist pilot use the qualified nominal AGC input convention.
    # No simultaneous physical DAC/ADC trace is implied by this model.
    rng = np.random.default_rng(2)
    tail_words = 2 * SLOT
    level = 15 / np.sqrt(2)
    def write(out, iq):
        noise = level * (rng.normal(size=iq.size) + 1j * rng.normal(size=iq.size))
        scaled = iq + noise
        scaled[::2] += 1400
        scaled[1::2] -= 1400
        i, q = np.rint(scaled.real), np.rint(scaled.imag)
        assert np.max(np.abs(i)) <= 32767 and np.max(np.abs(q)) <= 32767
        np.stack((i[1::2], i[::2], q[1::2], q[::2]), axis=1).astype(">i2").tofile(out)
    origin, initial, final = real_idle or (0, np.zeros(2*first), np.zeros(2*tail_words))
    # The frame101 reference contains the startup frame and two steady frames.
    # A captured two-copy COMM reference contains both actual frames.
    with reference.open("rb") as stream, (work / "adc.bin").open("xb") as out:
        for j, expected in enumerate(hashes):
            stream.seek(min(j, 2) * SLOT * 8)
            raw = stream.read(SLOT * 8)
            assert len(raw) == SLOT * 8 and hashlib.sha256(raw).hexdigest() == expected
            iq = complex_iq(raw)
            if j == 0:
                scale = 500 / np.sqrt(np.mean(abs(iq) ** 2))
                write(out, np.concatenate((np.zeros(2*delay), initial * scale)))
            write(out, iq * scale)
        write(out, final * scale)
    return last + 1 - origin + delay + tail_words


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("tx_source", type=Path)
    parser.add_argument("--count", required=True, type=int, choices=[1, 2, 16, 64])
    parser.add_argument("--delay", type=int, required=True)
    parser.add_argument("--recorded-idle", action="store_true",
                        help="use every sampled DAC word starting at TX reset release, including TVALID=0")
    parser.add_argument("--idle-template", type=Path,
                        help="start the RX run from another measured idle trace; the final grade independently compares both TX captures")
    args = parser.parse_args()
    if args.delay < 0:
        parser.error("negative transport latency")
    first, last, hashes, reference = tx_evidence(args.tx_source, args.count)
    args.output.mkdir(exist_ok=False, parents=True)
    work = Path(tempfile.mkdtemp(prefix="claude-rxtracking-rx-"))
    print(work, flush=True)
    sources = rx.compile_sim(work, HERE / "boundary_tb.sv", "boundary_tb")
    idle = None
    idle_source = args.idle_template or args.tx_source
    if args.idle_template and not args.recorded_idle:
        parser.error("--idle-template requires --recorded-idle")
    if args.recorded_idle:
        ref_n = json.loads((idle_source / "RECEIPT.json").read_text())["n"]
        ref_first, ref_last, _, _ = tx_evidence(idle_source, ref_n)
        assert first == ref_first
        idle = idle_samples(idle_source, ref_first, ref_last, 2*SLOT)
    origin = idle[0] if idle else 0
    clocks = make_stimulus(work, first, last, hashes, reference, args.delay, idle)
    (work / "run.tcl").write_text("run all\nquit\n")
    options = []
    if args.recorded_idle:
        options.extend(("RF_PERIOD", "CFO_BYPASS_REG", "GATE_MITER", f"EXPECTED={args.count}",
                        f"RISE={first-origin+5}", f"FALL={last+1-origin+2}"))
    rx.sim(work, "xsim", "rx", "-tclbatch", "run.tcl", "-testplusarg", f"CYCLES={clocks}",
           *[arg for opt in options for arg in ("-testplusarg", opt)])
    log = (work / "xsim.stdout").read_text()
    if "BOUNDARY_CAPTURE_END" not in log or "Fatal:" in log:
        raise RuntimeError(f"incomplete XSim capture: {work}")
    for name in ("rx_events.tsv", "xsim.stdout"):
        shutil.copyfile(work / name, args.output / name)
    events = {"PSS": [], "MARKER": [], "PACKET_LAST": [], "GRID_LAST": []}
    for line in (work / "rx_events.tsv").read_text().splitlines():
        kind, tick, words = line.split()
        events[kind].append(int(tick))
        if kind == "GRID_LAST":
            assert int(words) == 12180
    result = dict(
        scope="OFFLINE_XSIM_COMMON_TICK_MATCHED_DIGITAL_LOOP",
        source=str(args.tx_source), source_receipt_sha256=rx.sha(args.tx_source / "RECEIPT.json"),
        n=args.count, dac_frame_sha256=hashes, first_tx_valid=first-origin, tx_cycle_origin=origin,
        first_tx_invalid=last+1-origin, channel_delay_ticks=args.delay, adc_sha256=rx.sha(work / "adc.bin"),
        sources=sources, work=str(work), simulated_ticks=clocks, events=events,
        idle_stimulus=("sampled invalid-cycle TDATA plus noise and rejected Nyquist pilot" if idle else
                       "matched baseband signal zero plus noise and rejected Nyquist pilot"),
        registered_cfo_bypass=args.recorded_idle,
        rx_clock_period_ps=4069 if args.recorded_idle else 4000,
        idle_trace_sha256=rx.sha(idle_source / "idle_bus.rle") if idle else None,
    )
    if "GATE_MITER" in options:
        match = re.search(r"GATE_PACKET_PASS words=(\d+) after_fall=(\d+) quiet_requests=(\d+)", log)
        if not match:
            raise ValueError("missing packet RAM equivalence receipt")
        result["packet_miter"] = dict(zip(("matched_iq_words", "matched_after_fall", "quiet_requests"),
                                          map(int, match.groups())))
    (args.output / "CAPTURE.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
