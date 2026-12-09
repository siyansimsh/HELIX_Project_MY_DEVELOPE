"""Compare both grading rules against the measured POPs and prove the tail bound."""
import csv
import hashlib
import json
from pathlib import Path
from a2_edges import PRIOR,cases,golden

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"results/rx_tracking_a2_impl_001"


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter="\t"))


def main():
    matrix=cases()
    _,expected_drops=golden(matrix)
    old=read(PRIOR/"tail_witness/POP.tsv")
    new=read(OUT/"edges_130/POP.tsv")
    differences=[]
    with (OUT/"TAIL_COMPARISON.tsv").open("x") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow(["case_id","case","skew","tx_source_end_E","rx_first_low_F","bd826_ordinals","observed_ordinals",
                         "bd826_centers","observed_centers","same_physical_slots"])
        for i,v in enumerate(matrix):
            pre=[(int(r["tx_ordinal"]),int(r["logical"])) for r in old if (r["case"],int(r["skew"]))==(v["name"],v["skew"])]
            post=[(int(r["ordinal"]),int(r["center"])) for r in new if int(r["case_id"])==i]
            assert set(post).issubset(pre)
            drops=[(i,v["name"],v["skew"],o,m,v["fall"]) for o,m in pre if (o,m) not in post]
            differences.extend(drops)
            writer.writerow([i,v["name"],v["skew"],v["end"],v["fall"],','.join(str(o) for o,m in pre),
                             ','.join(str(o) for o,m in post),','.join(str(m) for o,m in pre),
                             ','.join(str(m) for o,m in post),int(pre==post)])
    assert differences==expected_drops
    # E is 0 in this reference. An admitted quiet center refutes that assumed lag budget.
    quiet={d:[m for m in range(0,65) if m+32<d] for d in range(34)}
    assert all(not quiet[d] for d in range(33)) and quiet[33]==[0]
    out=dict(cases=len(matrix),identical=len(matrix)-len({r[0] for r in differences}),different=len({r[0] for r in differences}),
             previous_pops=len(old),actual_pops=len(new),conservative_expected_pops=len(old)-len(expected_drops),
             actual_extra_pops=0,literal_old_rule_status="FAIL",conservative_rtl_rule_status="PASS",
             difference_cases=differences,maximum_allowed_fall_lag_ticks=32,first_counterexample=dict(F_minus_E=33,M_minus_E=0),
             numeric_convention="E and F are the first low edges; F itself is low.",
             old_sha256=hashlib.sha256((PRIOR/"tail_witness/POP.tsv").read_bytes()).hexdigest(),
             actual_sha256=hashlib.sha256((OUT/"edges_130/POP.tsv").read_bytes()).hexdigest())
    (OUT/"TAIL_COMPARISON.json").write_text(json.dumps(out,indent=2)+"\n")


if __name__=="__main__":
    main()
