"""Replay the old candidate stimuli and check the identities of the popped windows."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "p3pdua"))
from check import TOOLS, sha, sim

T = 123776
OLD_SHA = "9dc103c264cc9070530cfb7ad5b9c7547c986f9f8503a01a0cb278736f3b9b57"
BASE = SUB / "results/rx_tracking_boundary_001"
FIFO_RTL = [SUB / "src/rtl/p3plus" / f for f in ("stamp_from_trigger.sv", "telemetry.sv")]


def dump(path, value):
    with path.open("x") as f:
        f.write(json.dumps(value, indent=2) + "\n")


def rows(log, tag):
    return [dict((k, int(v)) for k, v in re.findall(r"(\w+)=(-?\d+)", line))
            for line in log.splitlines() if line.startswith(tag + " ")]


def run(work, output, top, bench):
    sim(work, "xvlog", "--sv", *FIFO_RTL, bench, TOOLS.parent / "data/verilog/src/glbl.v")
    sim(work, "xelab", "work." + top, "work.glbl", "--timescale", "1ns/1ps",
        "--mt", "off", "-L", "xpm", "-s", "edge")
    (work / "run.tcl").write_text("run all\nquit\n")
    sim(work, "xsim", "edge", "-tclbatch", "run.tcl")
    for tool in ("xvlog", "xelab", "xsim"):
        shutil.copyfile(work / (tool + ".stdout"), output / (tool + ".stdout"))
    log = (output / "xsim.stdout").read_text()
    if "Fatal:" in log or "Error:" in log:
        raise RuntimeError("XSim did not complete cleanly: " + str(work))
    return log


def original(output):
    source = HERE / "admission_edge_tb.sv"
    assert sha(source) == OLD_SHA
    old = source.read_text()
    # Two print-only taps on automatic task locals; original checks still run.
    tap = '      if(candidate && !aligned) $fatal(1,"stimulus misaligned");'
    assert old.count(tap) == 1
    instrumented = old.replace(tap, tap + '''
      if(t==0) $display("ORIGIN n=%0d scenario=%0d",n,scenario);
      if(candidate) $display("C_EVENT t=%0d",t);''')
    work = Path(tempfile.mkdtemp(prefix="claude-rxtrack32-old-"))
    bench = work / source.name
    bench.write_text(instrumented)
    log = run(work, output, "admission_edge_tb", bench)
    assert "ADMISSION_EXPERIMENT_END" in log
    observed = []
    candidates = []
    for line in log.splitlines():
        if line.startswith("ORIGIN "):
            candidates = []
        elif line.startswith("C_EVENT "):
            candidates.append(int(line.split("=")[1]))
        elif line.startswith("ADMISSION "):
            observed.append(dict(rows(line, "ADMISSION")[0], candidates=candidates))
    parent = BASE / "admission_edges_003/RECEIPT.json"
    assert [{k:v for k,v in row.items() if k != "candidates"} for row in observed] == json.loads(parent.read_text())["rows"]
    dump(output / "FIXTURES.json", dict(original_sha256=OLD_SHA, tapped_sha256=sha(bench),
         parent_receipt_sha256=sha(parent), xsim_sha256=sha(output / "xsim.stdout"), rows=observed))


def case(name, role, n, stretch, phase, candidates, real, expected, controls=()):
    # 'real' are transmitted slot centers, declared externally by the fixture.
    # 'expected' excludes slots intentionally missed/rejected/truncated.
    # Neither is visible to the scheduling model.
    return dict(name=name, role=role, n=n, stretch=stretch, phase=phase,
                candidates=candidates, real_centers=real, expected_centers=expected,
                controls=[list(c) for c in controls])


def cases(original_path):
    fixtures = []
    for i, row in enumerate(json.loads(original_path.read_text())["rows"]):
        n, kind, a = row["n"], row["scenario"], row["anchor"]
        first = 83272 if kind == 1 else a
        real = [first+j*T for j in range(n)]
        expected = real[1:] if kind == 2 else real
        fixtures.append(case(f"original_{i+1}", "SENSE" if n>2 else "COMM", n,
                    row["stretch"], a%8, row["candidates"], real, expected))
    for a in (31,32,33):
        fixtures.append(case(f"age_{a}", "SENSE", 1, 1, a%8, [a], [a], [a] if a>=32 else []))
    a = 83266
    def centers(n):
        return [a+i*T for i in range(n)]
    sense, comm = centers(16), centers(2)
    # Same RF epoch and FIFO for the whole suite. The first SENSE deliberately
    # confirms at the inclusive right edge of the last legitimate window.
    fixtures += [
        case("sense_late_last", "SENSE", 16, 1, a%8, sense[:-1]+[sense[-1]+32], sense, sense),
        case("comm_early_last", "COMM", 2, 0, a%8, [a,comm[-1]-32], comm, comm),
        case("sense_missing_first", "SENSE", 16, 1, a%8, sense[1:], sense, sense[1:]),
        case("comm_missing_first", "COMM", 2, 1, a%8, comm[1:], comm, comm[1:]),
        case("rx_disabled_first", "COMM", 2, 1, a%8, comm, comm, comm[1:],
             [(0,0,1), (a+64,1,1)]),
        case("rx_soft_reset", "COMM", 2, 1, a%8, comm, comm, comm[1:],
             [(a-16,1,0), (a+1,1,1)]),
        case("soft_reset_after_open", "COMM", 2, 0, a%8, comm, comm, comm,
             [(a+64,1,0), (a+96,1,1)]),
        case("sense_after_reset", "SENSE", 16, 0, a%8, sense, sense, sense),
        case("quiet_after_only", "COMM", 2, 1, 0, [2*T+8], [0,T], []),
    ]
    # The original two-copy test also contained a later genuine C in slot 1.
    # Change only those C times to exercise the same edge-only pattern as 16/64.
    for stretch in (0, 1):
        fixtures.append(case(f"two_edge_only_width_plus_{stretch}", "COMM", 2,
                             stretch, 0, [0, T], [0, T], [T]))
    long_sense = centers(64)
    fixtures.append(case("long_sense_missing_first", "SENSE", 64, 1, a%8,
                         long_sense[1:], long_sense, long_sense[1:]))
    return fixtures


def width_and_role_controls(original_path):
    controls=[]
    for row in json.loads(original_path.read_text())["rows"]:
        if row["scenario"]==2:
            n=row["n"]
            real=row["candidates"]
            controls.append(case(f"fixed_width_{n}","SENSE",n,0,0,real,real,real[1:]))
    ref=SUB/"results/tdm3_20261208_195713/p3_run"
    prior_seq=None
    # V3 retains complete raw data for the most recent bursts of the run.
    for i,(role,n) in enumerate((("SENSE",16),("COMM",2),("SENSE",16)),start=119):
        root=ref/f"Burst_{i}"
        index=root/"Grid.index.json"
        manifest=json.loads((root/"BURST.json").read_text())
        assert manifest["role"]==role and manifest["status"]=="COMPLETE"
        assert sha(index)==manifest["grid_index"]["sha256"]
        gi=json.loads(index.read_text())
        windows=json.loads((root/"WINDOWS.json").read_text())["stamps"]
        container=root/"raw/iq.bin"
        assert sha(container)==gi["container"]["sha256"] and len(windows)==len(gi["rows"])==n
        tick=[int(x["tick"]) for x in windows]
        real=[83266+j*T for j in range(n)]
        cs=[83266+t-tick[0] for t in tick]
        item=case(f"archived_{i}",role,n,1,83266%8,cs,real,real)
        raw_tags=[]
        tx=gi["rows"][0]["tx_waveform"]
        assert sha(Path(tx["path"]))==tx["sha256"]
        with container.open("rb") as f:
            for j,(row,entry) in enumerate(zip(gi["rows"],windows)):
                raw=row["raw"]
                assert int(row["ordinal"])==j and row["tx_waveform"]==tx
                assert int(raw["offset"])==f.tell() and int(raw["size_bytes"])==97440
                data=f.read(97440)
                assert len(data)==97440 and hashlib.sha256(data).hexdigest()==raw["sha256"]
                seq=int(entry["seq"])
                assert int(row["stamp"]["seq"])==seq and int(row["stamp"]["tick"])==tick[j]
                assert int(row["stamp"]["lost"])==0 and (prior_seq is None or seq==prior_seq+1)
                prior_seq=seq
                raw_tags.append(dict(seq=seq,tick=tick[j],sha256=raw["sha256"],last8=data[-8:].hex()))
            assert not f.read()
        item["archive"]=dict(root=str(root.relative_to(SUB)),index_sha256=sha(index),
                windows_sha256=sha(root/"WINDOWS.json"),container_sha256=sha(container),
                tx_sha256=tx["sha256"],rows=raw_tags,
                mapping="relative physical C spacing; synthetic gate offset 83266, continuous simulation epoch, compressed inter-burst gaps")
        controls.append(item)
    assert controls[-3]["archive"]["tx_sha256"]==controls[-1]["archive"]["tx_sha256"]
    assert controls[-2]["archive"]["tx_sha256"]!=controls[-1]["archive"]["tx_sha256"]
    return controls


def revised(output, original_path, extra_controls=False):
    fixtures = width_and_role_controls(original_path) if extra_controls else cases(original_path)
    work = Path(tempfile.mkdtemp(prefix="claude-rxtrack32-guard-"))
    print(work, flush=True)
    with (work / "cases.txt").open("x") as f:
        print(len(fixtures), file=f)
        for v in fixtures:
            cs, controls = v["candidates"], v["controls"]
            assert cs == sorted(set(cs)) and all(t%8==v["phase"] for t in cs)
            print(v["n"],v["stretch"],v["phase"],len(cs),len(controls),file=f)
            for t in cs:
                print(t,file=f)
            for event in controls:
                print(*event,file=f)
    log = run(work, output, "guard32_tb", HERE / "guard32_tb.sv")
    assert "GUARD32_OBSERVATION_END" in log
    outcomes = rows(log, "OBS")
    assert len(outcomes) == len(fixtures)
    events = {tag:rows(log, tag) for tag in ("POP", "ACQUIRE", "CONFIRM", "SAMPLE_C", "CONTROL")}
    previous_seq = 0
    for i, (v,m) in enumerate(zip(fixtures,outcomes)):
        assert i==m["id"] and m["width"]==v["n"]*T+v["stretch"] and m["lost"]==0
        def take(tag):
            return [r for r in events[tag] if r["id"]==i]
        assert [r["t"] for r in take("SAMPLE_C")] == v["candidates"]
        assert [[r["t"],r["en"],r["srn"]] for r in take("CONTROL")] == v["controls"]
        pops = take("POP")
        assert [p["seq"] for p in pops] == list(range(previous_seq+1,previous_seq+1+len(pops)))
        previous_seq += len(pops)
        stamp = [p["tick"]-m["origin"] for p in pops]
        assert stamp==sorted(set(stamp)) and m["opens"]==len(pops)
        expected, real = v["expected_centers"], v["real_centers"]
        actual_last = real[-1]
        v.update(popped_centers=stamp, seq=[p["seq"] for p in pops], lost=m["lost"], gate_width=m["width"],
                 count_at_most_N=len(stamp)<=v["n"], count_equals_N=len(stamp)==v["n"],
                 unwanted_stamps=[t for t in stamp if t not in expected],
                 missing_expected=[t for t in expected if t not in stamp],
                 quiet_stamps=[t for t in stamp if t>=actual_last+T],
                 right_margin=m["width"]-1-(actual_last+32), origin_tick=m["origin"],
                 acquire=take("ACQUIRE"),confirm=take("CONFIRM"),fifo_order_ok=True)
    assert all(v["count_at_most_N"] for v in fixtures)
    # Verify the receipt collector detects the defect, independently of count.
    failures = [v["name"] for v in fixtures if v["unwanted_stamps"] or v["missing_expected"]]
    dump(output / "RECEIPT.json", dict(rule="32 prior sampled high RX clocks; r+32 first eligible",
         scope="aligned-C interface, K=2 reference scheduler, real XPM crossing and p1_rx_records FIFO",
         grade="FAIL_SLOT_IDENTITY" if failures else "PASS", failures=failures, rows=fixtures,
         input_sha256=sha(original_path), stimuli_sha256=sha(work/"cases.txt"),
         bench_sha256=sha(HERE/"guard32_tb.sv"), log_sha256=sha(output/"xsim.stdout")))
    print("guard32",len(fixtures),"cases; slot identity failures:", failures)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("original","revised","controls"))
    p.add_argument("output",type=Path)
    p.add_argument("--fixtures",type=Path)
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    if a.mode=="original":
        original(a.output)
    else:
        if not a.fixtures:
            p.error("--fixtures required for revised")
        revised(a.output,a.fixtures,extra_controls=(a.mode=="controls"))
