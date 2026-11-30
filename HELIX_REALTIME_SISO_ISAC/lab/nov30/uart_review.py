"""Offline timing review of the four-column timestamp logger. One cold boot per input."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys


def analyze(path,image):
    rows=[]
    raw=path.read_bytes()
    lines=raw.decode("utf-8","replace").splitlines()
    res=dict(image=image,source=str(path),sha256=sha256(raw).hexdigest(),uncertainty_ms=16,
             f2_window_ms=4.3,verdict="MISSING_MARKERS")
    if not lines or lines[0].split("\t")!=["t_first_byte_s","t_newline_s","wall","text"]:
        return res
    for line in lines[1:]:
        try:
            start,end,_,text=line.split("\t",3)
            a,b=float(start),float(end)
            if not math.isfinite(a) or not math.isfinite(b) or b<a or (rows and a<rows[-1][1]):
                raise ValueError("non-monotonic UART timestamps")
            rows.append((a,b,text))
        except ValueError as err:
            return dict(res,error=str(err))
    def matches(pattern):
        return [i for i,r in enumerate(rows) if re.search(pattern,r[2],re.I)]
    errors=matches(r"\bERROR\b|RFdc Init Failure|A1 FATAL")
    res["error_lines"]=[dict(line=i+2,text=rows[i][2],time=rows[i][0]) for i in errors]
    sets=[matches(r"First Stage Boot Loader"),
          matches(r"A1 firmware: WATCHDOG_TIMEOUT_CYCLES=" if image=="A1" else r"Set config from ID on LMK"),
          matches(r"Initializing GPIO Driver")]
    if any(len(indices)!=1 for indices in sets):
        return res
    fsbl,app,gpio=(indices[0] for indices in sets)
    if not fsbl<app<gpio:
        return res
    # Explicit identifying line, ignoring preceding blank lines. A later-than-first
    # known application byte still gives a conservative lower bound.
    lb=(rows[gpio][0]-rows[app][0])*1000
    exits=[i for i in matches(r"exit from fsbl|fsbl.*hand.?off|handing off") if fsbl<=i<app]
    last=rows[exits[-1]][0] if exits else None
    return dict(res,application_marker=rows[app][2],application_line=app+2,
                fsbl_explicit_handoff_s=last,ms_estimate_handoff_to_gpio=None if last is None else (rows[gpio][0]-last)*1000,
                ms_fsbl_banner_to_gpio=(rows[gpio][0]-rows[fsbl][0])*1000,
                observed_app_marker_to_gpio_ms=lb,conservative_lower_bound_ms=max(0,lb-16),
                margin_ratio=(lb-16)/4.3,verdict="OK_MARGIN" if lb-16>=8.6 else "LOW_MARGIN_REPORT")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--image",required=True,choices=["A","B","A1"])
    ap.add_argument("tsv",type=Path);ap.add_argument("out",type=Path)
    a=ap.parse_args()
    r=analyze(a.tsv,a.image)
    with a.out.open("x") as f:
        json.dump(r,f,indent=2)
    print(json.dumps(r,indent=2))


if __name__=="__main__":
    main()
