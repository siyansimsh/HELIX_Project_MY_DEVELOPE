"""Assemble the design decision from saved observations (no simulation)."""
import argparse
import csv
from datetime import datetime
from collections import Counter, defaultdict
import hashlib
import io
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parent
SUB=ROOT.parent.parent
T=123776


def h(path):
    dig=hashlib.sha256()
    with Path(path).open("rb") as f:
        for data in iter(lambda:f.read(1024*1024),b""): dig.update(data)
    return dig.hexdigest()


def read(name):
    return json.loads((ROOT/name).read_text())


def keep(path,data):
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("Existing evidence differs: "+str(path))
    else:
        with path.open("xb") as f: f.write(data)


def role_bindings():
    with (ROOT/"slot_identity/POP.tsv").open() as f:
        pops=list(csv.DictReader(f,delimiter="\t"))
    table=io.StringIO()
    writer=csv.writer(table,delimiter="\t",lineterminator="\n")
    writer.writerow(("archive_burst","role","tx_sha256","ordinal","archive_seq","archive_tick","archive_raw_sha256",
                     "mode","skew","xsim_seq","xsim_tick","logical_from_gate"))
    runs=[]; last_seq=None
    for bid in (119,120,121):
        dst=SUB/"results/tdm3_20261208_195713/p3_run"/f"Burst_{bid}"
        b=json.loads((dst/"BURST.json").read_text()); idx=json.loads((dst/"Grid.index.json").read_text())
        ws=json.loads((dst/"WINDOWS.json").read_text())["stamps"]
        assert h(dst/"Grid.index.json")==b["grid_index"]["sha256"] and b["status"]=="COMPLETE"
        assert h(dst/"raw/iq.bin")==idx["container"]["sha256"]
        with (dst/"raw/iq.bin").open("rb") as raw:
            for j,(row,stamp) in enumerate(zip(idx["rows"],ws,strict=True)):
                iq=row["raw"]; tx=row["tx_waveform"]; seq=int(stamp["seq"]);tick=int(stamp["tick"])
                assert int(iq["offset"])==raw.tell() and int(iq["size_bytes"])==97440
                assert hashlib.sha256(raw.read(97440)).hexdigest()==iq["sha256"] and h(tx["path"])==tx["sha256"]
                assert (int(row["stamp"]["seq"]),int(row["stamp"]["tick"]))==(seq,tick)
                assert int(row["stamp"]["lost"])==0 and (last_seq is None or last_seq+1==seq)
                last_seq=seq
                mapped=[v for v in pops if v["case"]==f"archived_{bid}" and int(v["source_slot_0based"])==j]
                assert {(v["method"],int(v["skew"])) for v in mapped}=={(method,skew) for method in ("A1","A2") for skew in (-1,0,1)}
                assert len(mapped)==6
                for v in mapped:
                    writer.writerow((bid,b["role"],tx["sha256"],j,seq,tick,iq["sha256"],
                                    v["method"],v["skew"],v["seq"],v["fifo_tick"],v["logical_from_gate"]))
            assert not raw.read()
        runs.append(dict(burst=bid,n=len(ws),role=b["role"],seq=[int(ws[0]["seq"]),int(ws[-1]["seq"])],
               tx_sha256=tx["sha256"],index_sha256=h(dst/"Grid.index.json"),container_sha256=h(dst/"raw/iq.bin")))
    assert runs[0]["tx_sha256"]==runs[2]["tx_sha256"]!=runs[1]["tx_sha256"]
    keep(ROOT/"ROLE_BINDINGS.tsv",table.getvalue().encode())
    return runs


def saved_burst_gaps():
    """Conservative lower bound in one RF epoch, using the saved pcap bound on w0."""
    bounds = ROOT.parent / "rx_tracking_boundary_001" / "CAPTURE_BOUNDS.tsv"
    previous = {}
    samples = []
    masked_first = defaultdict(Counter)
    with bounds.open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            run = row["run"]
            burst = int(row["burst"])
            window = ROOT.parent / run / "p3_run" / f"Burst_{burst}" / "WINDOWS.json"
            record = json.loads(window.read_text())
            stamps = record["stamps"]
            first = int(stamps[0]["tick"])
            n = int(row["stamp_count"])
            assert len(stamps) == n == int(record["requested"])
            seq = [int(v["seq"]) for v in stamps]
            assert seq == list(range(seq[0], seq[0]+n))
            next_anchor = int(stamps[1]["tick"])
            for j,stamp in enumerate(stamps[1:]):
                delta = int(stamp["tick"])-next_anchor-j*T
                masked_first[row["role"]][delta] += 1
            prior = previous.get(run)
            if prior is not None and prior["burst"] + 1 == burst:
                # S_next >= w0_next-U_next; E_prev <= w0_prev + N_prev*T.
                # Allow two additional five-clock endpoint uncertainties.
                low = first - int(row["w0_minus_tx_start_upper_ticks"]) - prior["end_upper"] - 10
                assert low > 0
                samples.append(dict(run=run, before=prior["burst"], after=burst,
                                    roles=prior["role"]+"-"+row["role"], lower_ticks=low))
            previous[run] = dict(burst=burst, role=row["role"], end_upper=first+n*T)
    assert samples
    assert masked_first["SENSE"] == Counter({0:3359,-32:24,32:7})
    assert masked_first["COMM"] == Counter({0:225})
    return dict(with_first_archived_PSS_masked={k:dict(v) for k,v in masked_first.items()},
                n=len(samples), minimum=min(samples,key=lambda x:x["lower_ticks"]),
                roles={role: min(row["lower_ticks"] for row in samples if row["roles"]==role)
                       for role in sorted({row["roles"] for row in samples})},
                assumes="saved w0 at or after DAC start; finite DAC-valid of N*T ticks; pcap w0 upper; 10 extra ticks allowed")


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--bindings-only",action="store_true")
    a=p.parse_args(); roles=role_bindings()
    if a.bindings_only:
        print(roles); return
    old=json.loads((ROOT.parent/"rx_tracking_boundary_002/REVIEW.json").read_text())
    boot=old["baseline_image_sha256"]
    parent = ROOT.parent / "p3pduA_agc_fix_001"
    assert h(parent / "BOOT_P3PDUA.bin") == boot
    assert h(parent / "p3pdua_routed.dcp") == old["baseline_routed_sha256"]
    paths=["cdc/ATTEMPT.json","role_gap/ATTEMPT.json",*[f"{name}/RECEIPT.json" for name in ("tx_start","cdc_002","slot_identity","abort","ram_edges","tagged_iq","archive_replay","reset_history","tail_witness","tight_frame101",
           "role_gap_002","frame101_front","frame101_payload","tx_comm2","comm_front","comm_payload")]]
    rec={p:read(p) for p in paths}
    slot=rec["slot_identity/RECEIPT.json"];abort=rec["abort/RECEIPT.json"]
    assert len(slot["rows"])==117 and slot["real_fifo_pops"]==dict(A1=1035,A2=1026)
    assert abort["rows"][1]["A1"]["quiet"]==[2*T] and not abort["rows"][1]["A2"]["quiet"]
    assert rec["cdc/ATTEMPT.json"]["status"].startswith("FAILED") and len(rec["cdc_002/RECEIPT.json"]["rows"])==80
    assert rec["tx_start/RECEIPT.json"]["row"]["lead"]==9338
    comm_tx = rec["tx_comm2/RECEIPT.json"]
    assert comm_tx["fixture_sha256"] == roles[1]["tx_sha256"]
    assert h(ROOT / "tx_comm2/dac_capture.bin") == comm_tx["dac_capture_sha256"]
    assert h(ROOT / "tx_comm2/idle_bus.rle") == comm_tx["idle_bus_sha256"]
    tails={}
    for role,stem in (("SENSE","frame101"),("COMM","comm")):
        front=rec[f"{stem}_front/RECEIPT.json"]; data=rec[f"{stem}_payload/RECEIPT.json"]
        assert data["status"]=="PASS" and data["role"]==role
        assert front["waveform_sha256"]==roles[0 if role=="SENSE" else 1]["tx_sha256"]
        raw_root = (ROOT / "comm_front") if role=="COMM" else (ROOT.parent / "rx_tracking_boundary_002/frame101_tail")
        for i, digest in enumerate(front["wire_sha256"]):
            assert h(raw_root / f"Packet_{i}.bin") == digest
        for name,obj in front["artifacts"].items():
            assert h(ROOT/(stem+"_front")/(name+".gz"))==obj["gzip_sha256"]
        paths2=data["branches"]
        assert [(x["mode"],x["offset"]) for x in paths2]==[("A1",0),("A2",32),("A2_after_close_RAM4",40),("A2_after_close_RAM5",40)]
        assert [x["packet_IQ_differences"]==0 for x in paths2]==[True,True,False,True]
        for x in paths2[:2]:
            assert x["fft_differences"]==0 and x["packet_compared"]==30944 and x["fft_compared"]==24360
            assert [r["wire_sha256"] for r in x["frames"]]==front["wire_sha256"]
        tails[role]=dict(tx_sha256=front["waveform_sha256"],wire_sha256=front["wire_sha256"],
                         close=data["last_confirmation"],right_margin=data["inclusive_right_margin_to_last_high"],
                         late_sync_only_mismatched_words=paths2[2]["packet_IQ_differences"],
                         A2_last=paths2[1]["frames"][-1])
    wit=rec["tail_witness/RECEIPT.json"];tight=rec["tight_frame101/RECEIPT.json"]
    assert (wit["trials"],wit["physical_POPS"])==(130,1048)
    for row in wit["rows"]:
        if row["case"] in ("late_C_after_fall_-16","late_C_after_fall_-4"): assert row["ordinals"]==[0,1]
        if row["case"]=="unannounced_TX_abort": assert row["ordinals"]==[1]
    assert tight["logical_centers"][-1]==tight["TX_interval"][1]-16
    assert tight["witness"]["current_C"]==1 and tight["witness"]["gate"]==0
    gap_trial=rec["role_gap_002/RECEIPT.json"]
    assert gap_trial["gaps_ticks"]==[4,8,48] and gap_trial["pops"]==20
    assert rec["role_gap/ATTEMPT.json"]["xpm_assertions"]==2
    gap_evidence = saved_burst_gaps()
    history=rec["reset_history/RECEIPT.json"]["rows"]
    assert [(v["pairs"],v["tag"],v["accept"]) for v in history if v["lane"]==1]==[(21,81,0),(10396,81,0),(10397,194,1),(10398,194,1)]
    tags=rec["tagged_iq/RECEIPT.json"]
    assert (tags["pops"],tags["total_checked_words"])==(161,2490992)
    arch=rec["archive_replay/RECEIPT.json"]["roles"]
    assert (arch["SENSE"]["stamps"],arch["SENSE"]["missing_iq"],arch["COMM"]["stamps"])==(3616,20,450)
    q=rec["ram_edges/RECEIPT.json"];assert [r["admitted"] for r in q["rows"]]==[1,1,0,0,0,1,1]
    for pth,d in rec.items():
        directory = ROOT / Path(pth).parent
        for field in ("log_sha256", "xsim_sha256"):
            if field in d:
                assert h(directory / "xsim.stdout") == d[field], pth
        if "pop_sha256" in d:
            table = "IQ_SLOT_POP.tsv" if directory.name == "tagged_iq" else "POP.tsv"
            assert h(directory / table) == d["pop_sha256"], pth
    # On either side of E, enumerate all relevant integer offsets and every
    # admitted falling-edge latency. Beyond these offsets the inequality is monotone.
    offsets = range(-40, 41)
    tail_allowed = {m: [lag for lag in range(2, 6) if m + 5 < lag] for m in offsets}
    assert all(not lags for m,lags in tail_allowed.items() if m >= 0)
    assert all(len(lags)==4 for m,lags in tail_allowed.items() if m <= -4)
    assert [m for m,lags in tail_allowed.items() if 0 < len(lags) < 4] == [-3,-2,-1]
    final_log = (ROOT / "comm_payload/xsim.stdout").read_text()
    finish = re.search(r"Exiting xsim at (.+?)\.\.\.", final_log)
    if finish is None:
        raise ValueError("Missing completion time in final XSim log")
    completed = datetime.strptime(finish.group(1), "%a %b %d %H:%M:%S %Y").replace(tzinfo=ZoneInfo("Asia/Taipei"))
    intermediate = datetime.fromisoformat("2026-12-10T12:00:00+08:00")
    assert completed <= intermediate
    result=dict(boundary_xsim_completed_local=completed.isoformat(),stage="DESIGN_EVALUATION_BOUNDARY_ONLY",selected="A2",
        grade="PASS_SLOT_IDENTITY_FOR_TESTED_FINITE_BURSTS",stop_before="production tracking RTL",
        baseline_boot_sha256=boot,baseline_routed_sha256=old["baseline_routed_sha256"],t0=old["t0"],
        intermediate_deadline="2026-12-10T12:00:00+08:00",final_deadline=old["deadline"],
        condition="acquire after 32 prior high; own the same envelope through M+5 with bounded fall latency <=5, distinct finite bursts have an observable intervening low; invalidate pending on a new observed rise through inclusive PSS close; current-epoch RAM history (10397 paired writes in LOW after reset); four aligned pair advances; one issue per logical slot; K2 skips every unconfirmed slot",
        trials=slot["trials"],real_fifo_pops=slot["real_fifo_pops"],claimed_stable_interval_ticks=T,
        extra_A1_on_unannounced_abort=abort["rows"][1]["A1"]["quiet"],extra_A2_on_same_abort=[],
        A2_center_gate_uncertain_last_ticks=[-3,-2,-1],
        outside_budget_example="M=E, F=E+6 permits high at M+5; ownership no longer follows",
        negative_control_A2_only_check_at_center=[2*T],
        A2_strict_last_center_16_before_end="skipped; static gate must outlast inclusive aperture",
        A2_selected_last_center_16_before_end="retained; matched original frame101 raw; PSS only at M+32",
        A2_interburst_XPM_gap=gap_trial["gaps_ticks"],archived_RF_idle_lower_bound=gap_evidence,
        A2_tail_witness_trials=wit["trials"],A2_tail_witness_POPS=wit["physical_POPS"],
        closed_loop_AGC_with_retimed_feedback="UNTESTED",new_route="NOT_RUN",board="NOT_RUN",
        tracked_mode_300_contiguous_sense="NOT_RUN",range_origin_across_bursts="report-only",
        role_bindings=roles,tail_payload=tails,tagged_IQ_words=tags["total_checked_words"],archive_replay=arch,
        receipts_sha256={name:h(ROOT/name) for name in paths},pop_sha256=h(ROOT/"slot_identity/POP.tsv"),
        role_table_sha256=h(ROOT/"ROLE_BINDINGS.tsv"))
    keep(ROOT/"REVIEW.json",(json.dumps(result,indent=2)+"\n").encode())
    print(result["selected"],result["real_fifo_pops"],{k:v["wire_sha256"] for k,v in tails.items()})

if __name__=="__main__":
    main()
