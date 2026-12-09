"""Replay archived PSS relative positions. Physical TX start is bounded, not observed."""
import argparse
import csv
import json
from pathlib import Path

from compare_models import T, RxDescriptor, evaluate
from guard32 import BASE, dump, sha


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path)
    out=p.parse_args().output;out.mkdir(parents=True,exist_ok=False)
    source=BASE/"CAPTURE_BOUNDS.tsv"
    with source.open() as f: ledger=list(csv.DictReader(f,delimiter="\t"))
    roles={}
    inputs=[]
    for row in ledger:
        path=BASE.parent/row["run"]/"p3_run"/("Burst_"+row["burst"])/"WINDOWS.json"
        rec=json.loads(path.read_text());ticks=[int(x["tick"]) for x in rec["stamps"]]
        n=len(ticks);assert n==int(row["stamp_count"])
        rel=[t-ticks[0] for t in ticks]
        err=[v-j*T for j,v in enumerate(rel)]
        upper=int(row["w0_minus_tx_start_upper_ticks"])
        stat=roles.setdefault(row["role"],dict(bursts=0,stamps=0,missing_iq=0,offset_counts={},
                                                minimum_right_margin_ticks=T,case_checks_per_method=0))
        stat["bursts"]+=1;stat["stamps"]+=n;stat["missing_iq"]+=n-int(row["iq_count"])
        for v in err: stat["offset_counts"][v]=stat["offset_counts"].get(v,0)+1
        for rise,fall_lag in ((2,5),(5,2)):
            for first in (rise+32,upper):
                assert first>=rise+32
                cs=[first+v for v in rel]; physical_end=n*T
                centers=[first+j*T for j in range(n)]
                for mode,lag in (("A1",0),("A2",32)):
                    outcome,_=evaluate(mode,rise,physical_end+fall_lag,cs,first%8,
                                       desc=RxDescriptor(rise+1,n,1))
                    assert outcome==[(m,m+lag) for m in centers],(row["run"],row["burst"],mode)
                stat["case_checks_per_method"]+=1
                stat["minimum_right_margin_ticks"]=min(stat["minimum_right_margin_ticks"],
                                                        physical_end+fall_lag-1-(centers[-1]+32))
        inputs.append([row["run"],int(row["burst"]),sha(path)])
    dump(out/"RECEIPT.json",dict(status="PASS",scope="PYTHON_REPLAY_OF_ARCHIVED_OFF_STAMPS_CONDITIONAL_ON_TRUE_FIRST_PSS",
        w0_actual_TX_phase="unmeasured; tested first permissible and pcap upper bound, at two envelope extrema",
        roles=roles,pcap_bounds_sha256=sha(source),windows_sha256=inputs))
    print(roles)

if __name__=="__main__":
    main()
