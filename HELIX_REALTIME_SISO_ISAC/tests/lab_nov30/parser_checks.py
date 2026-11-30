"""Use only in an exclusive new receipt root. Build native stubs in a temporary directory."""
import ctypes as C
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
FW = Path("/home/lab609/HELIX_a1_firmware_wt") / SUB.name / "firmware/a1"
sys.path.insert(0, str(SUB/"lab/nov30"))
from protocol import encode, word


def run(out):
    out.mkdir()
    src = FW/"app/src"
    stubs = FW/"tests/host/stubs"
    repo = SUB.parent
    inputs = [src / p for p in ("cmd_parser.c","cmd_parser.h","a1_cmd.c","a1_pfs1.c",
              "a1_config.h","udp_driver.c","udp_dma_driver.c")]
    for p in inputs:
        built = subprocess.check_output(["git","-C",str(FW),"show",
                    "4b708dca683d6882bd199cdea7c4cdfaf424bfe5:"+str(p.relative_to(FW.parents[2]))])
        assert built == p.read_bytes(), p
    sha = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    (out/"sources.json").write_text(json.dumps(sha,indent=2))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        header = tmp/"types.h"
        header.write_text("#include <stdint.h>\ntypedef uint8_t u8;\n")
        builds = [
            ["cc","-std=gnu11","-DA1_TEST_COMMANDS","-shared","-fPIC","-include",str(header),
             "-I"+str(SUB/"tests/ascii_host"),"-I"+str(stubs),"-I"+str(src),
             *map(str,[src/"cmd_parser.c",src/"a1_cmd.c",src/"a1_pfs1.c",HERE/"parser_fixture.c"]),
             "-o",str(tmp/"parser.so")],
            ["c++","-I"+str(repo/"include"),str(repo/"lib/cmd_manager.cpp"),str(HERE/"sdk_fixture.cpp"),
             "-o",str(tmp/"sdk")]]
        with (out/"build.log").open("x") as log:
            for argv in builds:
                print(argv,file=log,flush=True)
                subprocess.run(argv,stdout=log,stderr=log,check=True)
        lib = C.CDLL(str(tmp/"parser.so"))
        lib.observe.argtypes = [C.POINTER(C.c_char)]
        rows = []
        with (out/"dispatch.jsonl").open("x") as ledger:
            def check(label, raw, dispatch, status, expected_reply=None, tail=b""):
                if len(raw) > 64:
                    raise ValueError("unbounded parser fixture")
                # Guaranteed bounded C string even for the legacy SDK comparison.
                mem = C.create_string_buffer(raw+tail+b"\0", 128)
                code = lib.observe(mem)
                handler = bytes((C.c_char*256).in_dll(lib,"observed")).split(b"\0")[0].decode()
                count = C.c_uint.in_dll(lib,"reply_count").value
                reply = C.c_uint.in_dll(lib,"reply").value if count else None
                ok = (code,handler,reply) == (status,dispatch,expected_reply)
                row = dict(case=label,payload_hex=raw.hex(),initialized_tail=tail.hex(),status=code,
                           dispatch=handler,reply=reply,pass_case=ok)
                rows.append(row)
                print(json.dumps(row),file=ledger,flush=True)
                assert ok, row
            for args, handler, reply in [
                (("wdArm",),"wdArm",0),(("wdStat",2),"wdStat",123),
                (("wdPauseTest",60),"wdPauseTest 60",0),
                (("readReg",0xb0030000),"readReg b0030000",0x12345678),
                (("enableRX",1),"enableRX 1",None),(("changeRXsplit",4),"changeRXsplit 4",None),
                (("triggerRX",65536,0,0,0,1),"triggerRX 65536 0 0 0 1",16),
                (("loadSSB",4096),"loadSSB 4096",None)]:
                name,*params=args
                sdk=subprocess.check_output([str(tmp/"sdk"),name,*[
                    f"0x{v:08X}" if name=="readReg" else str(v) for v in params]])
                raw=encode(*args)
                assert raw == sdk+b"\0"
                check("sdk_"+name,sdk,handler,0,reply)
                check("bounded_"+name,raw,handler,0,reply,tail=b"old DMA suffix")
            check("old_probe",b"wdArm\n","",1)
            check("CRLF_without_space",b"wdArm\r\n","",1)
            check("CRLF_with_space",b"wdArm \r\n","wdArm",0,0)
            check("NUL_only",b"wdArm\0","wdArm",0,0)
            check("decimal_address",b"readReg 2952986624\n","readReg b0030000",0,0x12345678)
            check("unknown",b"unlisted \n","",1)
            check("missing_argument",b"wdStat \n","",2)
            check("firmware_nonnumeric_becomes_zero",b"wdStat abc \n","wdStat",0,1)
            check("firmware_extra_ignored",b"wdStat 2 99 \n","wdStat",0,123)
            check("64_byte_bounded",b"wdArm"+b" "*58+b"\0","wdArm",0,0)
        print(len(rows),"actual parser cases PASS")


if __name__=="__main__":
    run(Path(sys.argv[1]))
