"""Run the four small Host suites in a fresh evidence directory, preserving all exits."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys

HERE=Path(__file__).resolve().parent
SUB=HERE.parents[1]
FW=Path("/home/lab609/HELIX_a1_firmware_wt")/SUB.name/"firmware/a1"


def pins():
    files=[*HERE.glob("*.py"),*HERE.glob("*.c"),*HERE.glob("*.cpp"),*(SUB/"lab/nov30").glob("*.py"),
           *(SUB/"runbooks/lab_nov30").glob("*.md"),*(FW/"app/src").glob("*.h"),
           *(FW/"tests/host/stubs").glob("*.h"),SUB/"tests/ascii_host/xil_io.h",
           SUB.parent/"include/cmd_manager.h",SUB.parent/"include/udp_transport.h",
           SUB.parent/"lib/cmd_manager.cpp",SUB.parent/"lib/udp_transport.cpp",SUB.parent/"lib/streamer.cpp",
           SUB/"results/stage0b_prep_001/lab/uart_timestamp.py",
           Path("/home/lab609/HELIX_fw/logs/build_stage1_001.log")]
    files.extend(FW/"app/src"/f for f in ("cmd_parser.c","a1_cmd.c","a1_pfs1.c","a1_wd_owner.c",
                         "udp_driver.c","udp_dma_driver.c","tx_driver.c","tx_dma_driver.c","rx_driver.c"))
    return {str(p):sha256(p.read_bytes()).hexdigest() for p in sorted(set(files))}


def run(out):
    out=out.resolve()
    out.mkdir()
    before=pins()
    (out/"source_pins.json").write_text(json.dumps(before,indent=2))
    rows=[]
    for name in ("parser","probe","signal","kit"):
        cmd=[sys.executable,"-IB",str(HERE/(name+"_checks.py")),str(out/name)]
        with (out/(name+".log")).open("x") as f:
            result=subprocess.run(cmd,cwd=SUB,stdout=f,stderr=subprocess.STDOUT)
        if name=="parser":
            log=out/name/"dispatch.jsonl"
            cases=[json.loads(line)["pass_case"] for line in log.read_text().splitlines()] if log.exists() else []
            passed,total=sum(cases),len(cases)
        else:
            summary=out/name/"summary.json"
            data=json.loads(summary.read_text()) if summary.exists() else {}
            passed,total=data.get("pass_count",0),data.get("total",0)
        rows.append(dict(suite=name,command=cmd,exit=result.returncode,passed=passed,total=total))
    import numpy
    good=before==pins() and all(r["exit"]==0 and r["passed"]==r["total"] and r["total"]>0 for r in rows)
    receipt=dict(scope="HOST_OFFLINE_ONLY",status="PASS" if good else "FAIL",tests=rows,
                 inputs_stable=before==pins(),python=platform.python_version(),numpy=numpy.__version__,
                 cc=subprocess.check_output(["cc","--version"],text=True).splitlines()[0],
                 cxx=subprocess.check_output(["c++","--version"],text=True).splitlines()[0])
    (out/"RESULT.json").write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2))
    return 0 if good else 1


if __name__=="__main__":
    sys.exit(run(Path(sys.argv[1])))
