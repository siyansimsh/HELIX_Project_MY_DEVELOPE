"""Check retimed marker, actual packet RAM/FFT data and FIFO on matched frame101."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from boundary_capture import HERE, SUB, rx
from compare_models import RxDescriptor, evaluate
from guard32 import FIFO_RTL, dump, rows, sha
from raw_pack import pack_frame


def read_trace(path):
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"rt") as stream:
        return [(int(t),word,*[int(v) for v in flags]) for t,word,*flags in
                (line.split() for line in stream)]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("front",type=Path);p.add_argument("cdc",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=False)
    work=Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-tail-"));print(work,flush=True)
    ref=json.loads((a.front/"RECEIPT.json").read_text())
    cdc=json.loads(a.cdc.read_text())["rows"]
    role=ref.get("role","SENSE")
    reference_dir=a.front if role=="COMM" else SUB/"results/rx_tracking_boundary_002/frame101_tail"
    assert ref["status"]=="PASS"
    for name,f in ref["artifacts"].items():
        assert sha(a.front/(name+".gz"))==f["gzip_sha256"]
    with gzip.open(a.front/"front.tsv.gz","rb") as src, (work/"front.tsv").open("xb") as dst:
        shutil.copyfileobj(src,dst)
    assert sha(work/"front.tsv")==ref["artifacts"]["front.tsv"]["sha256"]
    rtl=HERE/"compare_packet_tb.sv"
    bench=work/"matched.sv"
    bench.write_bytes(b"\n".join(x.read_bytes() for x in [*FIFO_RTL,rtl]))
    sources=rx.compile_sim(work,bench,"compare_packet_tb")
    (work/"run.tcl").write_text("run all\nquit\n")
    # Use a sampled -1-width CDC envelope. TX and RX share a simulation tick axis.
    view=next(r for r in cdc if r["n"]==2 and r["phase"]==9)
    s=ref["tx_source_rise"]; end=ref["tx_source_fall"]
    rise=s+view["r"]-view["s"]; fall=end+view["fall"]-view["endtick"]
    d=s+view["d"]-view["s"]
    args=[f"CYCLES={ref['ticks']}",f"RISE={rise}",f"FALL={fall}",f"DESC={d}","COPIES=2"]
    rx.sim(work,"xsim","rx","-tclbatch","run.tcl",*[x for arg in args for x in ("-testplusarg",arg)])
    for name in ("xvhdl","xvlog","xelab","xsim"):
        shutil.copyfile(work/(name+".stdout"),out/(name+".stdout"))
    log=(out/"xsim.stdout").read_text()
    assert "MATCHED_PACKET_COMPARISON_END" in log and "Fatal:" not in log
    packets=read_trace(a.front/"packet.tsv.gz");fft_ref=read_trace(a.front/"fft.tsv.gz")
    centers=[t for t,word,marker,last in packets if marker]
    assert len(centers)==2 and centers[1]-centers[0]==123776
    ca=[centers[0],centers[1]+32]; desc=RxDescriptor(d,2,1)
    report=[]
    for j,(name,expected_lag) in enumerate((("A1",0),("A2",32),("A2_after_close_RAM4",40),("A2_after_close_RAM5",40))):
        packet=read_trace(work/f"packet{j}.tsv")
        opens=[t for t,word,mark,last in packet if mark]
        observed=[t-m for t,m in zip(opens,centers)]
        assert observed==[expected_lag]*2 and len(packet)==len(packets)==30944,(name,observed,len(packet))
        assert all(x[0]==y[0]+expected_lag and x[2:]==y[2:] for x,y in zip(packet,packets))
        mismatch=sum(x[1]!=y[1] for x,y in zip(packet,packets))
        assert (mismatch>0)==(j==2),(name,mismatch)
        result=dict(mode=name,offset=expected_lag,actual_opens=opens,packet_compared=len(packet),packet_IQ_differences=mismatch,
                    after_gate_fall=sum(t>=fall for t,*v in packet),
                    packet_tail=[dict(t=t,iq=word) for t,word,m,z in packet if z])
        if j<2:
            approval,_=evaluate(name,rise,fall,ca,centers[0]%8,desc=desc)
            assert [(m,p) for m,p in zip(centers,opens)]==approval
            stamps=[r["tick"] for r in rows(log,"TAIL_POP") if r["path"]==j]
            assert stamps==[t-1 for t in opens]
            arr=read_trace(work/f"fft{j}.tsv")
            assert len(arr)==len(fft_ref)==24360
            assert all(x[0]==y[0]+expected_lag and x[1:]==y[1:] for x,y in zip(arr,fft_ref)),name
            assert [i for i,r in enumerate(arr) if r[2]]==[12179,24359]
            frames=[]
            for ordinal in range(2):
                part=arr[ordinal*12180:(ordinal+1)*12180]
                raw=pack_frame(bytes.fromhex("".join(word for t,word,last in part)))
                digest=hashlib.sha256(raw).hexdigest()
                parent=reference_dir/f"Packet_{ordinal}.bin"
                assert raw==parent.read_bytes() and digest==ref["wire_sha256"][ordinal]
                frames.append(dict(source_slot_0based=ordinal,fifo_tick=stamps[ordinal],logical_center=centers[ordinal],
                                   fft_last_tick=part[-1][0],fft_last_word=part[-1][1],wire_bytes=len(raw),
                                   wire_sha256=digest,last8=raw[-8:].hex()))
            result.update(fft_compared=len(arr),fft_differences=0,frames=frames)
        report.append(result)
    release=rows(log,"A2_RELEASE");assert release[-1]["current_C"]==1 and release[-1]["at"]==ca[-1]
    dump(out/"RECEIPT.json",dict(status="PASS",scope="matched two-copy; actual packet/RAM, FIFO, demod",role=role,waveform_sha256=ref["waveform_sha256"],
        from_front_sha256=sha(a.front/"RECEIPT.json"),from_cdc_sha256=sha(a.cdc),tx=[s,end],rx_gate=[rise,fall],
        last_confirmation=ca[-1],inclusive_right_margin_to_last_high=fall-1-ca[-1],physical_stamps_preedge_offset=-1,
        spec_ram_extra_words=4,release_at_close=True,branches=report,observed_release=release,
        bench_sha256=sha(rtl),packet_sync_sha256=sources[str(rx.BUILD/"ipshared/9ecb/src/packet_sync.vhd")],
        runner_sha256=sha(Path(__file__)),log_sha256=sha(out/"xsim.stdout")))
    print([(r["mode"],r["offset"],r["packet_IQ_differences"]) for r in report],flush=True)

if __name__=="__main__":
    main()
