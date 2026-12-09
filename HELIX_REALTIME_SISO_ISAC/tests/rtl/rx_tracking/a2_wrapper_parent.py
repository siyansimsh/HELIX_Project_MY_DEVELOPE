"""Compare OFF to the original complete P3PDUA SSB AXI wrapper with identical RF release edge."""
import argparse
import json
import shutil
import tempfile
from pathlib import Path

from a2_wrapper import HERE, LEGACY, RTL, inputs, overlay, rx
from guard32 import dump, sha
from raw_pack import pack_frame


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Testbench anchor changed: {old!r}")
    return text.replace(old, new)


def simulate(work, bench, vhdl, verilog, plusargs):
    sources = rx.compile_sim(work, bench, "a2_wrapper_tb", extra_vhdl=vhdl, extra_verilog=verilog)
    (work / "run.tcl").write_text("run all\nquit\n")
    fields = [item for arg in plusargs for item in ("-testplusarg", arg)]
    rx.sim(work, "xsim", "rx", "-tclbatch", "run.tcl", *fields)
    return sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--role", choices=["COMM","SENSE"], default="COMM")
    parser.add_argument("--n", type=int, choices=[1,2,16,64], default=2)
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix="claude-a2-original-wrapper-"))
    pilot = work/"setup"
    pilot.mkdir()
    (out/"work.txt").write_text(str(work)+"\n")
    count, rise, fall, delay, _, identity = inputs(work,args.n,"matched",args.role)
    if identity != json.loads((candidate/"INPUTS.json").read_bytes()):
        raise ValueError("The two wrapper experiments do not have the same ADC/TX")
    (pilot/"adc.bin").symlink_to(work/"adc.bin")
    dump(out/"INPUTS.json",identity)
    base = (HERE/"a2_wrapper_tb.sv").read_text()
    edge = "@(negedge rf);epoch=1;rst=1;"
    setup = replace_once(base, edge, '@(negedge rf);$display("ORIGIN_PS %0d",$time);$finish;')
    w = pilot/"wrappers"
    overlay(w)
    sync = rx.BUILD/"ipshared/9ecb/src/vt_single_sync.vhd"
    stamp = LEGACY/"stamp_from_trigger.sv"
    (pilot/"a2_wrapper_tb.sv").write_text(setup)
    plus = [f"N={args.n}","MODE=0",f"RISE={rise}",f"FALL={fall}",f"DELAY={delay}",f"CYCLES={count}"]
    candidate_sources = simulate(pilot, pilot/"a2_wrapper_tb.sv",
        [sync, RTL/"a2_config_link.vhd", RTL/"a2_tracker.vhd", RTL/"a2_packet_sync.vhd",
         w/"SSB_AXI_LITE.vhd", w/"SSB_TOP_v2_wrp.vhd"], [stamp,RTL/"a2_snapshot.sv",w/"telemetry.sv",RTL/"a2_tx_envelope.sv"], plus)
    origins = [int(line.split()[1]) for line in (pilot/"xsim.stdout").read_text().splitlines() if line.startswith("ORIGIN_PS ")]
    if len(origins) != 1:
        raise ValueError("Cannot attest the RF reset release time")
    origin = origins[0]
    original = replace_once(base, ".tx_clock(tx),.tx_stream_valid(source_valid),.rx_capture_enable(1'b1),", "")
    start = base.index("write_word(0,delay_words)")
    end = base.index(edge)
    original = replace_once(original, base[start:end],
        "write_word(0,delay_words);write_word(4,30945);\n        ")
    original = replace_once(original, edge,
        f'@(negedge rf);while($time<{origin}) @(negedge rf);\n'
        f'        if($time!={origin}) $fatal(1,"unmatched RF reset release");\n'
        '        $display("ORIGIN_PS %0d",$time);epoch=1;rst=1;')
    original = "\n".join(line for line in original.split("\n") if
        "read_word('h30" not in line and "read_word('h34" not in line)
    bench = work/"a2_wrapper_tb.sv"
    bench.write_text(original)
    parent_sources = simulate(work, bench, [sync,LEGACY/"SSB_AXI_LITE.vhd",LEGACY/"SSB_TOP_v2_wrp.vhd"],
                              [stamp,LEGACY/"telemetry.sv"], plus)
    for directory, src, name in ((pilot,"xsim.stdout","candidate_setup.stdout"),
            (work,"xsim.stdout","xsim.stdout"),(work,"events.tsv","events.tsv"),
            (work,"effective_gain.tsv","effective_gain.tsv"),(work,"a2_wrapper_tb.sv","original_bench.sv")):
        shutil.copyfile(directory/src, out/name)
    if f"ORIGIN_PS {origin}" not in (out/"xsim.stdout").read_text() or "A2_WRAPPER_END" not in (out/"xsim.stdout").read_text():
        raise ValueError("Original wrapper did not finish the same-clock capture")
    grids=[]
    with (work/"fft.hex").open() as f:
        for i in range(args.n):
            raw=pack_frame(bytes.fromhex("".join(f.readline().strip() for _ in range(12180))))
            name=f"Packet_{i}.bin"
            (out/name).write_bytes(raw)
            compared=(candidate/name).read_bytes()
            if len(raw)!=97440 or len(compared)!=97440:
                raise ValueError("Incomplete wrapper raw")
            grids.append(dict(ordinal=i, bytes=len(raw), differences=sum(x!=y for x,y in zip(raw,compared,strict=True)),
                              parent_sha256=sha(out/name),a2_off_sha256=sha(candidate/name)))
        if f.read():
            raise ValueError("Unexpected additional FFT words")
    relevant={"DETECTOR","AGC_START","AGC_FINISH","GRID","FIFO"}
    def events(folder):
        return [line for line in (folder/"events.tsv").read_text().splitlines() if line.split()[0] in relevant]
    parent_events, candidate_events = events(out), events(candidate)
    passed = parent_events == candidate_events and all(row["differences"]==0 for row in grids)
    dump(out/"RECEIPT.json", dict(status="PASS" if passed else "FAIL",role=args.role,n=args.n,
         scope="Original SSB/AXI wrapper and candidate OFF SSB/AXI wrapper, same ADC, external reset edge in ps, natural PSS and closed-loop AGC",
         rf_reset_release_ps=origin, original_decoder_registers={"R0":delay,"R1":30945},
         input_adc_sha256=identity["adc"],candidate_off_comparison_sha256=sha(candidate/"RECEIPT.json"),
         raw=grids,same_events=parent_events==candidate_events,parent_events=parent_events,candidate_events=candidate_events,
         actual_old_wrapper_sha256=sha(LEGACY/"SSB_TOP_v2_wrp.vhd"),actual_old_packet_sha256=sha(rx.BUILD/"ipshared/9ecb/src/packet_sync.vhd"),
         parent_sources=parent_sources, candidate_setup_sources=candidate_sources,wrapper_harness_sha256=sha(HERE/"a2_wrapper_tb.sv")))
    if not passed:
        raise SystemExit("Original versus candidate OFF wrapper failure; see recorded differences")


if __name__ == "__main__":
    main()
