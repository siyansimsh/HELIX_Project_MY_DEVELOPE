"""Classify archived opens and IQ separately and check the baseline RAM witness."""
import csv
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/"results/rx_tracking_boundary_003"
OUT=ROOT/"results/rx_tracking_a2_impl_001"


def digest(path):
    return hashlib.file_digest(path.open("rb"),"sha256").hexdigest() if hasattr(hashlib,"file_digest") else hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    archive=json.loads((BASE/"archive_replay/RECEIPT.json").read_bytes())
    history=json.loads((BASE/"reset_history/RECEIPT.json").read_bytes())
    rows=history["rows"]
    pair_tags={(r["lane"], r["pairs"]):r["tag"] for r in rows}
    assert [pair_tags[k] for k in [(0,10392),(0,10393),(1,10396),(1,10397)]]==[0x51,0xc2,0x51,0xc2]
    counters={}
    with (OUT/"BASELINE_CENSUS.tsv").open("x") as f:
        out=csv.writer(f,delimiter="\t",lineterminator="\n")
        out.writerow(["run","burst","role","requested","stamp","iq","missing_window","missing_iq","degraded","windows_sha256"])
        for run,b,h in archive["windows_sha256"]:
            path=ROOT/"results"/run/"p3_run"/f"Burst_{b}"/"WINDOWS.json"
            assert digest(path)==h
            r=json.loads(path.read_bytes())
            n,s,q=map(int,(r["requested"],r["stamp_count"],r["raw_count"]))
            assert s==len(r["stamps"]) and int(r["missing_iq"])==s-q and 0<=q<=s<=n
            v=counters.setdefault(r["role"],dict(bursts=0,requested=0,stamps=0,raw=0,missing_window=0,missing_iq=0,degraded=0))
            v["bursts"]+=1;v["requested"]+=n;v["stamps"]+=s;v["raw"]+=q
            v["missing_window"]+=n-s;v["missing_iq"]+=s-q;v["degraded"]+=int(q<s)
            out.writerow([run,b,r["role"],n,s,q,n-s,s-q,int(q<s),h])
    ram=next((ROOT/"results/p3p_build_001").glob("*/*gen/sources_1/bd/design_1/ipshared/9ecb/src/packet_sync.vhd"))
    assert digest(ram)=="3bf8f186c46808101a2d95341f7d559a44d5943b0eb005b0a4c8db626575089c"
    receipt=dict(baseline_packet_sync_sha256=digest(ram),reset_witness_sha256=digest(BASE/"reset_history/RECEIPT.json"),
        original_last_stale_pair=10392,original_first_new_pair=10393,on_last_stale_pair=10396,on_first_new_pair=10397,
        direct_observability="The 12/08 wire records contain seq/tick and post-FFT IQ, without write-epoch or RAM producer tags.",
        observed_attributable_incidents=0, physical_occurrence="UNKNOWN",extra_epoch_qualifier=False,
        evidence_20261208=counters,ledger_sha256=digest(OUT/"BASELINE_CENSUS.tsv"),
        physical_tail_right_margin_ticks={k:v["minimum_right_margin_ticks"] for k,v in archive["roles"].items()},
        margin_scope="Bounds from archived stamps and pcap, conditional on true first PSS.",
        tail_proof="E first source low, F first synchronized low. M+32<F and F-E<=32 imply M<E. F=E+33 admits M=E if C and paired data exist.",
        xpm_observed_fall_ticks=[3,4], prior_analysis_fall_range=[2,5],
        timestamp_definition="Keep the original stamp_from_trigger physical edge convention. In ON, the output marker and FIFO tick both move +32 relative to the corresponding aligned legacy marker. No PL subtraction.",
        inter_burst_origin="Each burst independently acquires its first accepted C; absolute range origin across bursts is a report-only measurement.")
    (OUT/"BASELINE.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(counters)


if __name__=="__main__":
    main()
