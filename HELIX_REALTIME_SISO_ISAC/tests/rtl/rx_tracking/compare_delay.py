"""Put the true frame101 tail 16 ticks before TX end with a known common delay."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from boundary_capture import HERE,rx
from compare_payload import read_trace
from guard32 import FIFO_RTL,dump,rows,sha
from raw_pack import pack_frame


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("front",type=Path);p.add_argument("cdc",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-tight-tail-"));print(work,flush=True)
    front=json.loads((a.front/"RECEIPT.json").read_text())
    assert front["status"]=="PASS"
    packet=read_trace(a.front/"packet.tsv.gz");fft=read_trace(a.front/"fft.tsv.gz")
    centers=[t for t,w,m,z in packet if m]
    s=front["tx_source_rise"];e=front["tx_source_fall"]
    delay=e-centers[-1]-16
    assert delay>0 and centers[-1]+delay==e-16
    for name in ("front.tsv","packet.tsv","fft.tsv"):
        assert sha(a.front/(name+".gz"))==front["artifacts"][name]["gzip_sha256"]
    with gzip.open(a.front/"front.tsv.gz","rt") as f,(work/"front.tsv").open("x") as dst:
        for line in f:
            t,dat=line.rstrip().split(" ",1)
            print(int(t)+delay,dat,file=dst)
    view=next(v for v in json.loads(a.cdc.read_text())["rows"] if v["n"]==2 and v["phase"]==9)
    rise=s+view["r"]-view["s"];fall=e+view["fall"]-view["endtick"];desc=s+view["d"]-view["s"]
    baseline=HERE/"compare_packet_tb.sv"
    src=baseline.read_text()
    old='if(release_ok!=(gate_at_five && hit)) $fatal(1,"distinct tail decisions on matched waveform");'
    assert src.count(old)==1
    src=src.replace(old,'''if(!release_ok && gate_at_five && hit)
            $display("RECOVERED_TAIL at=%0d gate=%0d witness=%0d current_C=%0d",cycle,gate,gate_at_five,confirmation);
          release_ok=gate_at_five && hit;''')
    bench=work/"matched_delayed.sv"
    bench.write_bytes(b"\n".join([*(f.read_bytes() for f in FIFO_RTL),src.encode()]))
    rx.compile_sim(work,bench,"compare_packet_tb")
    (work/"run.tcl").write_text("run all\nquit\n")
    args=[f"CYCLES={front['ticks']+delay}",f"RISE={rise}",f"FALL={fall}",f"DESC={desc}","COPIES=2"]
    rx.sim(work,"xsim","rx","-tclbatch","run.tcl",*[x for arg in args for x in ("-testplusarg",arg)])
    for tool in ("xvhdl","xvlog","xelab","xsim"):shutil.copyfile(work/(tool+".stdout"),out/(tool+".stdout"))
    log=(out/"xsim.stdout").read_text();assert "MATCHED_PACKET_COMPARISON_END" in log and "Fatal:" not in log
    witness,=rows(log,"RECOVERED_TAIL")
    assert witness==dict(at=e+16,gate=0,witness=1,current_C=1)
    result=[]
    for j,extra in enumerate((0,32)):
        packets=read_trace(work/f"packet{j}.tsv");grid=read_trace(work/f"fft{j}.tsv")
        assert len(packets)==len(packet)==30944 and len(grid)==len(fft)==24360
        assert all(x[0]==y[0]+delay+extra and x[1:]==y[1:] for x,y in zip(packets,packet))
        assert all(x[0]==y[0]+delay+extra and x[1:]==y[1:] for x,y in zip(grid,fft))
        stamps=[p["tick"] for p in rows(log,"TAIL_POP") if p["path"]==j]
        assert stamps==[t+delay+extra-1 for t in centers]
        frames=[]
        for k in range(2):
            raw=pack_frame(bytes.fromhex("".join(x[1] for x in grid[k*12180:(k+1)*12180])))
            digest=hashlib.sha256(raw).hexdigest()
            prior=a.front.parent.parent/"rx_tracking_boundary_002/frame101_tail"/f"Packet_{k}.bin"
            assert raw==prior.read_bytes() and digest==front["wire_sha256"][k]
            frames.append(digest)
        result.append(dict(method=("A1","A2_Mplus5")[j],fifo=stamps,packet_words=len(packets),fft_words=len(grid),
                           wire_sha256=frames,last_packet_tick=packets[-1][0],last_fft_tick=grid[-1][0]))
    dump(out/"RECEIPT.json",dict(status="PASS",scope="same measured TX source; synthetic common transport delay after real frontend",
         baseline_front_sha256=sha(a.front/"RECEIPT.json"),delay_after_front_ticks=delay,TX_interval=[s,e],
         receiver_gate=[rise,fall],logical_centers=[t+delay for t in centers],witness=witness,
         branches=result,actual_bench_sha256=sha(bench),parent_bench_sha256=sha(baseline),log_sha256=sha(out/"xsim.stdout")))
    print(delay,witness,result[-1])

if __name__=="__main__":
    main()
