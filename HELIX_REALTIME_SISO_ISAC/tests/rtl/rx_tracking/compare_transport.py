"""Measure source and destination edges independently of both admission models."""
import argparse
from pathlib import Path
import tempfile

from guard32 import HERE, SUB, T, dump, rows, run, sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    out=parser.parse_args().output
    out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-cdc-"))
    print(work,flush=True)
    bench=HERE/"compare_cdc_tb.sv"
    log=run(work,out,"compare_cdc_tb",bench)
    assert "CDC_COMPARISON_END" in log
    commits=rows(log,"COMMIT")
    starts=rows(log,"START")
    ends=rows(log,"END")
    source=[0,2,16,64,16,2,16,1]
    assert [r["proposed"] for r in commits]==source and len(starts)==len(ends)==len(source)
    output=rows(log,"CDC")
    assert len(output)==10*len(source)
    for i,requested in enumerate(source):
        n=max(1,requested)
        assert ends[i]["at_ps"]-starts[i]["at_ps"]==n*T*4069
        seen=sorted((r for r in output if r["id"]==i),key=lambda r:r["phase"])
        assert [r["phase"] for r in seen]==list(range(10))
        for row in seen:
            assert row["n"]==n and row["token"]==(i+1)%2 and row["endtick"]-row["s"]==n*T
            skew=row["fall"]-row["r"]-n*T
            assert skew==(1 if row["phase"]==8 else -1 if row["phase"]==9 else 0)
            assert 2<=row["r"]-row["s"]<=5 and 2<=row["fall"]-row["endtick"]<=5
            assert 3<=row["d"]-row["s"]<=10
    latency={k:sorted({r[k]-r["s" if k!="fall" else "endtick"] for r in output}) for k in ("r","d","fall")}
    tx=SUB/"src/rtl/p3plus/tx_buffer_top.v"
    dump(out/"RECEIPT.json",dict(status="PASS",scope="XSim real XPM; commit/start events are source stimuli",
         period_ps=4069,changes_after_commit="configuration overwritten before DAC start on every burst",
         sampled_latencies_ticks=latency,gate_bound=[2,5],descriptor_bound=[3,10],commits=commits,
         starts=starts,ends=ends,rows=output,bench_sha256=sha(bench),tx_capture_source_sha256=sha(tx),
         xsim_sha256=sha(out/"xsim.stdout")))
    print(len(output),"observations",latency,flush=True)


if __name__=="__main__":
    main()
