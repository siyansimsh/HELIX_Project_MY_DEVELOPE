"""Run a matched ADC vector through the actual closed-loop RX components."""
import argparse
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from boundary_capture import HERE, SUB, rx
from guard32 import FIFO_RTL, dump, sha
from raw_pack import pack_frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=["SENSE", "COMM"])
    parser.add_argument("mode", choices=["OFF", "ON"])
    parser.add_argument("output", type=Path)
    parser.add_argument("--shift", type=int, choices=[-32, 0, 32])
    parser.add_argument("--adc", type=Path, required=True)
    a = parser.parse_args()
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    wrk = Path(tempfile.mkdtemp(prefix="claude-rxtrack-a2-full-"))
    (out / "work.txt").write_text(str(wrk) + "\n")
    old = SUB / "results/rx_tracking_boundary_003" / ("comm_front" if a.role == "COMM" else "frame101_front")
    rec = json.loads((old / "RECEIPT.json").read_bytes())
    if sha(a.adc) != rec["adc_sha256"]:
        raise ValueError("ADC identity")
    (wrk / "adc.bin").symlink_to(a.adc.resolve())
    rtl = SUB / "src/rtl/rx_tracking"
    sources = rx.compile_sim(wrk, HERE / "a2_full_tb.sv", "a2_full_tb",
                             extra_vhdl=[rtl / "a2_tracker.vhd", rtl / "a2_packet_sync.vhd"], extra_verilog=FIFO_RTL)
    (wrk / "run.tcl").write_text("run all\nquit\n")
    args = [f"CYCLES={rec['ticks']}", f"RISE={rec['tx_source_rise']+3}", f"FALL={rec['tx_source_fall']+3}",
            f"MODE={int(a.mode=='ON')}", f"PERTURB={int(a.shift is not None)}", f"SHIFT={a.shift or 0}"]
    rx.sim(wrk, "xsim", "rx", "-tclbatch", "run.tcl", *[x for arg in args for x in ("-testplusarg", arg)])
    for name in ["xvhdl.stdout", "xvlog.stdout", "xelab.stdout", "xsim.stdout", "events.tsv"]:
        shutil.copyfile(wrk / name, out / name)
    if "A2_FULL_END " not in (out / "xsim.stdout").read_text():
        raise ValueError(f"simulation did not reach clean terminal: {out}")
    raw = []
    oracle = old if a.role == "COMM" else SUB / "results/rx_tracking_boundary_002/frame101_tail"
    with (wrk / "fft.hex").open() as f:
        for i in range(2):
            payload = pack_frame(bytes.fromhex("".join(f.readline().strip() for _ in range(12180))))
            assert len(payload) == 97440
            (out / f"Packet_{i}.bin").write_bytes(payload)
            raw.append(dict(wire_sha256=hashlib.sha256(payload).hexdigest(),
                            baseline_equal=payload == (oracle / f"Packet_{i}.bin").read_bytes()))
        assert not f.read()
    events = [line.split() for line in (out / "events.tsv").read_text().splitlines()]
    ticks = lambda key: [int(row[1]) for row in events if row[0] == key]
    inputs = ticks("C_IN")
    opens = ticks("AGC_START")
    assert len(inputs) == len(opens) == 2
    if a.shift is not None:
        assert inputs[1]-inputs[0] == 123776+a.shift
    if a.mode == "ON":
        assert opens[1]-opens[0] == 123776
    if a.mode == "OFF":
        assert all(x["baseline_equal"] for x in raw)
    fifo = [int(row[2]) for row in events if row[0] == "FIFO"]
    assert len(fifo)==len(opens) and fifo[1]-fifo[0] == opens[1]-opens[0]
    dump(out/"RECEIPT.json", dict(status="PASS", role=a.role, mode=a.mode, injected_second_C_offset=a.shift,
        tx_sha256=rec["waveform_sha256"], adc_sha256=rec["adc_sha256"], baseline_receipt_sha256=sha(old/"RECEIPT.json"),
        source_hashes=sources, inputs=inputs, agc_starts=opens, agc_finishes=ticks("AGC_FINISH"), stamps=fifo, raw=raw,
        observed_open=2, missing_window=0, missing_iq=0, degraded_bursts=0, xsim_stdout_sha256=sha(out/"xsim.stdout")))
    print(a.role, a.mode, raw, flush=True)


if __name__ == "__main__":
    main()
