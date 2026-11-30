"""Audit documented argv without invoking board commands. No real sockets or SD devices."""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
from unittest.mock import patch

SUB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(SUB/"lab/nov30"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import images
import probe
from probe_checks import Board,Clock


def run(out):
    out.mkdir()
    checks=[]
    def record(name,test,detail):
        checks.append(dict(name=name,passed=bool(test),detail=detail))
    book=(SUB/"runbooks/lab_nov30/COMBINED.md").read_text()
    quick=(SUB/"runbooks/lab_nov30/QUICK_START.md").read_text()
    for i,block in enumerate(re.findall(r"```bash\n(.*?)\n```",quick+book,re.S)):
        cmd=subprocess.run(["bash","-n"],input=block,text=True,capture_output=True)
        record("bash syntax "+str(i+1),cmd.returncode==0,cmd.stderr)
    for im,step,line in re.findall(r"(?:^|`)runp (A1|A|B) (\w+) ([^\n`]+)",book,re.M):
        argv=["--live","--image",im,"--session",str(out),"--step",step]+shlex.split(line)
        # Parse only; no socket can be opened here.
        args=probe.parser().parse_args(argv)
        record(step,args.op==line.split()[0],argv)
    record("all operator stages represented",all(any(c["name"]==s for c in checks) for s in
           ("A6","A7","A8","B3","B4","B5","B61","B63","B7","S15csr","S15wd","S16","S17","S18","S19","S111a","S111b")),
           "documented probe argv, S1.10 has no command")
    for image in images.IMAGES:
        r=images.verify(image); record("image "+image,r["match"],r)
    bad=out/"mock-card-file"
    bad.write_bytes(b"not an image")
    record("A1 mismatch does not invalidate A/B",not images.verify("A1",bad)["match"] and
           all(images.verify(v)["match"] for v in ("A","B")),"ordinary mock file, no device read")
    record("missing image stopped",not images.verify("B",out/"absent")["match"],"missing file")
    with patch.object(probe.socket,"socket",side_effect=AssertionError("unexpected socket")):
        for label,argv,expected in [
            ("table",["--image","B","table"],0),("default guard",["--image","A1","wd-stat"],1),
            ("invalid wdStat",["--image","A1","wd-stat","19"],2),
            ("missing ARM confirmation",["--image","A1","wd-arm"],2),
            ("missing pause confirmation",["--image","A1","pause","150"],2)]:
            stream=io.StringIO()
            with patch.object(sys,"argv",["probe","--session",str(out),"--step","guarded",*argv]),contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
                try: code=probe.main()
                except SystemExit as err: code=err.code if isinstance(err.code,int) else 1
            record(label,code==expected and not (out/"guarded").exists(),dict(exit=code,output=stream.getvalue()[:220]))
    # Run the production UDP adapter with in-process sockets, capturing all (virtual) binds/sends.
    clock=Clock()
    peer=Board(clock)
    packets=[]
    class MockSocket:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def bind(self,addr):
            assert addr[0]==probe.LOCAL
            self.channel={10000:"control",10001:"data"}[addr[1]]
            packets.append(["virtual_bind",*addr])
        def setsockopt(self,*args):pass
        def settimeout(self,t):self.timeout=t
        def sendto(self,raw,addr):
            assert addr==(probe.BOARD,10000)
            packets.append(["virtual_send",raw.hex(),*addr])
            peer.send(raw);return len(raw)
        def recvfrom(self,cap):
            assert cap>=8192
            return peer.receive(self.channel,self.timeout)
    with patch.object(probe.socket,"socket",side_effect=lambda *args:MockSocket()),patch.object(probe.select,"select",return_value=([],[],[])),contextlib.ExitStack() as stack:
        p=probe.Probe(probe.BoardUDP(stack),probe.Evidence(out/"udp_boundary"),clock)
        result=probe.capture(p,p.e.path/"rx",5)
        record("adapter data and control",result["verdict"]=="PASS",dict(result=result,packets=packets))
    # Confirm the unchanged timestamp logger supports the commands used by the operator.
    logger=SUB/"results/stage0b_prep_001/lab/uart_timestamp.py"
    for prog,args,keywords in [
        (logger,["log"],["--dev","--out"]),
        (SUB/"lab/nov30/uart_review.py",[],["--image","tsv","out"]),
        (SUB/"lab/nov30/images.py",[],["--readback","A1"]),
        (SUB/"lab/nov30/q3.py",["analyze"],["--expected-hz","raw","out"])]:
        help_text=subprocess.check_output([sys.executable,"-IB",str(prog),*args,"--help"],text=True)
        record(prog.name+" options",all(v in help_text for v in keywords),keywords)
    q3=SUB/"lab/nov30/q3.py"
    argv=[sys.executable,"-IB",str(q3)]
    for name,args,expected in [
        ("generate",["generate",str(out/"q3_fixture")],0),
        ("mock",["mock",str(out/"q3_fixture"),str(out/"mock.json")],0),
        ("analyze",["analyze",str(out/"udp_boundary/rx/raw.bin"),str(out/"adc.json"),"--expected-hz","960000"],2),
        ("refuse live",["--live"],2)]:
        cmd=subprocess.run(argv+args,capture_output=True,text=True)
        record("q3 CLI "+name,cmd.returncode==expected,dict(exit=cmd.returncode,stdout=cmd.stdout,stderr=cmd.stderr))
    data=dict(cases=checks,pass_count=sum(x["passed"] for x in checks),total=len(checks))
    probe.save(out/"summary.json",data)
    print(data["pass_count"],"/",data["total"])
    assert all(x["passed"] for x in checks),[x for x in checks if not x["passed"]]


if __name__=="__main__":
    run(Path(sys.argv[1]))
