"""Apply the operator's physical-word acceptance to the measured demod-input steps."""
import argparse
import json
import math
from pathlib import Path

from a2_measure_gains import digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    root=parser.parse_args().root.resolve()
    path=root/"gain_data_words_002/RECEIPT.json"
    data=json.loads(path.read_bytes())
    delays=data["ram_input_to_demod_rf_ticks"]
    q8_unit=256
    physical_offset=delays["ON"]-delays["OFF"]
    if data["status"]!="MEASURED" or physical_offset!=32 or physical_offset%8:
        raise ValueError("Unexpected measured RAM configuration or clock cadence")
    rows=[]
    for episode in data["episodes"]:
        old,new=[episode[m]["first_changed"] for m in ("off","on")]
        observed=new["slot_word"]-old["slot_word"]
        delta=observed-physical_offset//8
        rows.append(dict(ordinal=episode["ordinal"],off=old,on=new,
            raw_difference_paired_words=observed,residual_paired_words=delta,
            symbol_equal=old["ofdm_symbol"]==new["ofdm_symbol"],residual_within_one=abs(delta)<=1,
            multiplier_changes_db={m:episode[m+"_steps_db"] for m in ("off","on")},
            data_plateau_rms_db={m:episode[m]["plateau_rms_ratio_db"] for m in ("off","on")}))
    # The operator accepted the measured +0.06 / -0.17 dB scale. Bind that
    # decision to these actual gain transitions without inventing a new limit.
    approved=[[(142,143),(143,144)],[(158,157),(157,155)]]
    measured=[[(old,new) for ep in data["episodes"] for _,old,new in ep[m+"_steps"]] for m in ("off","on")]
    magnitude_accepted=measured==approved
    passed=(len(rows)==2 and magnitude_accepted and all(r["symbol_equal"] and r["residual_within_one"] for r in rows))
    verdict=dict(status="PASS" if passed else "FAIL",scope="data-end step position and magnitude only",
        rule="Same zero-based OFDM symbol. Absolute residual <= 1 paired word after subtracting the known +4; retain raw positions.",
        rf_ticks_per_paired_word=8,measured_ram_delays_rf_ticks=delays,known_physical_offset_rf_ticks=physical_offset,
        same_order_of_magnitude_accepted=magnitude_accepted,measured_q8_by_mode=dict(zip(("OFF","ON"),measured)),q8_unity=q8_unit,
        off_143_to_144_db=20*math.log10(144/143),on_158_to_155_total_db=20*math.log10(155/158),
        assessment="The baseline already steps inside the accepted data window. A2 shifts the existing feedback by 32 RF ticks.",
        windows=rows,measurement_file=str(path.relative_to(root)),measurement_sha256=digest(path))
    with (root/"DATA_END_ASSESSMENT.json").open("x") as stream:
        json.dump(verdict,stream,indent=2)
        stream.write("\n")
    print(verdict["status"],[(r["raw_difference_paired_words"],r["residual_paired_words"]) for r in rows])


if __name__=="__main__":
    main()
