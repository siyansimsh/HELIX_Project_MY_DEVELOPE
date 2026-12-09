"""Grade actual RTL against the conservative A2 rule shipped in bd826f51c."""
import csv
import hashlib
import json
import subprocess
from pathlib import Path
from a2_edges import PRIOR, cases, golden
from compare_models import evaluate

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"results/rx_tracking_a2_impl_001"
COMMIT="bd826f51cab60ec11daeece00737480111a74ab6"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter="\t"))


def main():
    src=Path(__file__).with_name("compare_models.py")
    pin=subprocess.check_output(["git","show",f"{COMMIT}:HELIX_REALTIME_SISO_ISAC/tests/rtl/rx_tracking/compare_models.py"],cwd=ROOT)
    assert src.read_bytes()==pin
    matrix=cases()
    observed=table(OUT/"edges_130/POP.tsv")
    archived=table(PRIOR/"slot_identity/POP.tsv")
    archived=[r for r in archived if r["method"]=="A2"]
    assert len(archived)==1026
    results=[]
    for i,v in enumerate(matrix):
        predicted,_=evaluate("A2",0,v["fall"],v["candidates"],v["phase"],v["controls"],invalid_iq=v["bad"])
        expected=[(m, (m-v["source"])//123776) for m,p in predicted]
        assert all(p==m+32 for m,p in predicted)
        measured=[(int(r["center"]),int(r["ordinal"])) for r in observed if int(r["case_id"])==i]
        assert measured==expected,(i,measured,expected)
        if i<117:
            saved=[(int(r["logical_from_gate"]),int(r["source_slot_0based"])) for r in archived if int(r["burst"])==i]
            assert measured==saved,(i,measured,saved)
        results.append(dict(id=i,name=v["name"],skew=v["skew"],centers_and_tx_ordinals=measured,
                            matches_preexisting_strict_XSim_receipt=True if i<117 else None))
    assert sum(len(r["centers_and_tx_ordinals"]) for r in results)==1039
    rec=dict(status="PASS",prior_commit=COMMIT,prior_unchanged_rule='compare_models.evaluate("A2")',
             prior_rule_sha256=digest(src),actual_rtl_pop_sha256=digest(OUT/"edges_130/POP.tsv"),
             previously_archived_strict_XSim_pop_sha256=digest(PRIOR/"slot_identity/POP.tsv"),
             fresh_production_rtl_cases=len(results),fresh_actual_pops=len(observed),strict_rule_matching_cases=130,
             separately_saved_strict_XSim_cases=117,separately_saved_strict_XSim_pops=len(archived),
             extension_cases=13,extension_pops=13,rows=results)
    (OUT/"PRIOR_STRICT_COMPARISON.json").write_text(json.dumps(rec,indent=2)+"\n")
    print("prior strict A2: 130/130; stored strict XSim: 117/117 and 1026/1026")


if __name__=="__main__":
    main()
