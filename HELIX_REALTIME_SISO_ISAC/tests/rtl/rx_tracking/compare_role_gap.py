"""Check consecutive SENSE and COMM epochs using actual XPM and the deployed stamp FIFO."""
import argparse
from pathlib import Path
import tempfile

from guard32 import HERE, T, dump, rows, run, sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=False)
    work = Path(tempfile.mkdtemp(prefix="claude-rxtrack-ab-role-gap-"))
    print(work, flush=True)
    bench = HERE / "compare_role_gap_tb.sv"
    log = run(work, out, "compare_role_gap_tb", bench)
    assert "CONTINUOUS_HANDOFF_DONE" in log
    cases = sorted(rows(log, "HANDOFF"), key=lambda row: row["id"])
    pops = rows(log, "HANDOFF_POP")
    assert len(cases) == 6
    results = []
    for case in cases:
        gap = case["gap"]
        pop = [row for row in pops if row["id"] == case["id"]]
        expected = [(0, 0), (0, 1), (1, 0), (1, 1)] if gap == 48 else [(0, 0), (1, 0), (1, 1)]
        assert [(r["role"], r["ordinal"]) for r in pop] == expected
        assert [r["seq"] for r in pop] == list(range(1, len(pop) + 1))
        assert len({r["close"] - r["tick"] for r in pop}) == 1
        assert all(r["close"] == r["center"] + 32 for r in pop)
        assert case["rise2"] - case["fall1"] == gap
        assert 2 <= case["fall1"] - (256 + 2*T) <= 5
        results.append(dict(edges=case,pops=pop))
    dump(out / "RECEIPT.json", dict(status="PASS", mode="A2_Mplus5",
         scope="independent SENSE to COMM TX-valid edges on real XPM; port epoch unchanged; actual FIFO POP",
         gaps_ticks=[4,8,48], receiver_phase_offsets_ps=[460,1540],
         cases=results, pops=len(pops), accepted_sense_tail_with_gap48=True,
         fast_transition_cancels_prior_pending=True,
         log_sha256=sha(out / "xsim.stdout"), bench_sha256=sha(bench), runner_sha256=sha(Path(__file__))))
    print(f"{len(cases)} transitions, {len(pops)} FIFO observations", flush=True)


if __name__ == "__main__":
    main()
