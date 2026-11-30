"""Deterministic packet-boundary integration. No sockets or hardware."""
import argparse
import json
from pathlib import Path
import struct
import sys
from contextlib import contextmanager
from collections import Counter

LAB=Path(__file__).resolve().parents[2]/"lab/nov30"
sys.path.insert(0,str(LAB))
import probe as m
from protocol import encode, word


class Clock:
    def __init__(self):
        self.t=0
    def monotonic(self):
        return self.t
    def sleep(self,s):
        assert s>=0
        self.t+=s


class Board:
    ctrl="control"
    def __init__(self,clock):
        self.clock=clock
        self.reg={addr: (expected[0] if expected else 0) for addr,expected in m.REG.values()}
        self.reg[m.REG["pfs1_startup"][0]]=0x53470121
        self.stats={0:1,17:12500000}
        self.sent=[]
        self.reply=None
        self.left=0
        self.split=None
        self.data_lengths=[]
        self.count=Counter()
        self.inject=lambda key,i,value:value

    def armed(self):
        self.stats.update({0:3,2:1,3:0x53470127,1:10000})
        self.reg[m.REG["pfs1_startup"][0]]=0x53470127

    @contextmanager
    def data_channel(self):
        yield "data"

    def pending(self,sock):
        return False

    def send(self,raw):
        assert self.reply is None, "pending control reply"
        assert raw.endswith(b" \n\0") and len(raw)<=64
        name,*values=raw[:-1].decode().split()
        args=[int(v,0) for v in values]
        self.sent.append([name,*args])
        if name=="readReg":
            v=self.reg[args[0]]
            key=(name,args[0])
        elif name=="wdStat":
            v=self.stats.get(args[0],0)
            if args==[2] and self.stats[0]==3:
                v+=int(self.clock.t*100)
            key=(name,args[0])
        elif name=="wdArm":
            self.armed()
            v=0
            key=name
        elif name=="enableRX":
            return
        elif name=="changeRXsplit":
            self.split=args[0]
            return
        elif name=="triggerRX":
            self.left=args[0]
            v=16
            key=name
        elif name=="wdPauseTest":
            self.stats[14]=self.stats.get(14,0)+1
            v=0
            key=name
        else:
            raise AssertionError(name)
        self.count[key]+=1
        self.reply=self.inject(key,self.count[key],struct.pack("<I",v))

    def receive(self,sock,timeout):
        assert 0 < timeout <= 2
        src=(m.BOARD,m.PORTS[sock])
        if sock=="control":
            raw,self.reply=self.reply,None
        else:
            n=min(self.left,8192)
            self.left-=n
            self.count["data"]+=1
            raw=self.inject("data",self.count["data"],bytes([self.count["data"]%256])*n)
        if isinstance(raw,BaseException):
            if isinstance(raw,TimeoutError):
                self.clock.sleep(timeout)
            raise raw
        return raw if isinstance(raw,tuple) else (raw,src)


def run(root):
    root.mkdir()
    rows=[]
    def case(name,fn):
        e=m.Evidence(root/name)
        clock=Clock()
        b=Board(clock)
        p=m.Probe(b,e,clock)
        try:
            info=fn(p,b) or {}
            verdict="PASS"
        except Exception as err:
            info=dict(error=repr(err))
            verdict="FAIL"
        row=dict(case=name,verdict=verdict,commands=b.sent,arm_sent=sum(cmd[0]=="wdArm" for cmd in b.sent),
                 simulated_seconds=clock.t,detail=info)
        m.save(e.path/"case.json",row)
        rows.append((name,verdict))
    def inject(b,key,n,value):
        b.inject=lambda k,i,v:value if (key,n)==(k,i) else v
    def rejected(fn):
        try:
            fn()
        except (ValueError,OSError) as err:
            return repr(err)
        raise AssertionError("operation unexpectedly accepted")
    for name,cmd,index,occ,value,expected,sends in [
        ("pre_faults","readReg",0xb003000c,1,8,"FAIL",0),
        ("pre_state","wdStat",0,1,2,"FAIL",0),
        ("pre_tag","readReg",0xb0030200,1,0x45450121,"FAIL",0),
        ("pre_no_low","readReg",0xb0030200,1,0x53470120,"FAIL",0),
        ("pre_first_hb","readReg",0xb0030200,1,0x53470125,"FAIL",0),
        ("pre_armed","readReg",0xb0030200,1,0x53470123,"FAIL",0),
        ("pre_startup_fault","readReg",0xb0030200,1,0x53470131,"FAIL",0),
        ("pre_id","readReg",0xb0030000,1,0,"FAIL",0),
        ("pre_version","readReg",0xb0030004,1,0,"FAIL",0),
        ("pre_timeout_constant","wdStat",17,1,96,"FAIL",0),
        ("pre_status","readReg",0xb0030008,1,2,"FAIL",0),
        ("pre_timeout","readReg",0xb003000c,1,TimeoutError("pre"),"FAIL",0),
        ("arm_nonzero","wdArm",None,1,0xffffffff,"FAIL",1),
        ("arm_timeout","wdArm",None,1,TimeoutError("arm"),"OUTCOME_UNKNOWN",1),
        ("arm_short","wdArm",None,1,b"\0","OUTCOME_UNKNOWN",1),
        ("arm_wrong_source","wdArm",None,1,(bytes(4),("127.0.0.1",9)),"OUTCOME_UNKNOWN",1),
        ("arm_long","wdArm",None,1,bytes(5),"OUTCOME_UNKNOWN",1),
        ("post_not_running","wdStat",0,2,1,"FAIL",1),
        ("post_no_first_hb","readReg",0xb0030200,2,0x53470123,"FAIL",1),
        ("post_timeout","readReg",0xb0030008,2,TimeoutError("post"),"OUTCOME_UNKNOWN",1),
        ("post_fault","readReg",0xb003000c,2,4,"FAIL",1)]:
        def test(p,b):
            key=(cmd,index) if index is not None else cmd
            inject(b,key,occ,struct.pack("<I",value) if type(value)==int else value)
            try:
                res=m.arm(p,p.e.path)
            except (ValueError,OSError) as err:
                res=dict(verdict="FAIL",error=repr(err))
            assert res["verdict"]==expected and b.sent.count(["wdArm"])==sends,res
            if sends:
                rejected(lambda:m.arm(p,p.e.path))
                assert b.sent.count(["wdArm"])==1
            return res
        case(name,test)
    def good_arm(p,b):
        result=m.arm(p,p.e.path)
        assert result["verdict"]=="PASS"
        assert "already" in rejected(lambda:m.arm(p,p.e.path))
        assert b.sent.count(["wdArm"])==1
        return result
    case("arm_and_duplicate",good_arm)
    def invalid(p,b):
        bad=[("unknown",),("wdArm",0),("wdStat",),("wdStat","0\r\n"),("wdStat","0\0"),
             ("wdStat",-1),("wdStat",19),("readReg",0xb0030020),("wdPauseTest",151),
             ("changeRXsplit",8),("triggerRX",1,0,0,0,1)]
        for cmd in bad:
            rejected(lambda:encode(*cmd))
        assert word(bytes.fromhex("78563412"))==0x12345678
        return dict(rejected=bad)
    case("host_validation",invalid)
    def reads(p,b):
        for key,(addr,_) in m.REG.items():
            if key.startswith("rfdc"):
                b.reg[addr]=15
        names=[k for k in m.REG if k!="pfs1_startup_armed"]
        assert len(p.read(names))==len(names)
        return dict(names=names)
    case("stage0b_read_table",reads)
    for when in ("before","after"):
        def stray(p,b):
            b.pending=lambda sock:sock=="data" and (when=="before" or b.count["data"]==8)
            if when=="before":
                b.left=8192
            else:
                inject(b,"data",9,b"extra")
            r=m.capture(p,p.e.path/"rx",5)
            assert r["verdict"]=="FAIL" and b.count["triggerRX"]==(0 if when=="before" else 1)
            return r
        case("stray_data_"+when,stray)
    for label,split,key,n,value,verdict,length in [
        ("rx8_full",5,None,1,None,"PASS",65536),("rx72_full",4,None,1,None,"PASS",97440),
        ("rx72_optional_empty",4,"data",1,TimeoutError("empty"),"UNKNOWN",0),
        ("rx72_partial",4,"data",2,TimeoutError("partial"),"FAIL",8192),
        ("rx8_empty",5,"data",1,TimeoutError("empty"),"FAIL",0),
        ("rx8_short_fragment",5,"data",1,b"123","FAIL",3),
        ("rx8_wrong_source",5,"data",1,(b"foreign",("127.0.0.1",9)),"FAIL",0),
        ("rx_bad_ack",5,"triggerRX",1,bytes(4),"FAIL",0),
        ("rx_ack_timeout",5,"triggerRX",1,TimeoutError("ack"),"FAIL",0),
        ("rx_post_lost",4,("readReg",0xb0030008),2,TimeoutError("post"),"FAIL",97440),
        ("rx_reset_history_changed",5,("readReg",0xb0030200),2,struct.pack("<I",0x53470101),"FAIL",65536)]:
        def test(p,b):
            inject(b,key,n,value)
            dst=p.e.path/"rx"
            r=m.capture(p,dst,split,optional=True)
            assert (r["verdict"],r["received_bytes"])==(verdict,length),r
            raw=(dst/"raw.bin").read_bytes()
            assert len(raw)==length and m.sha256(raw).hexdigest()==r["sha256"]
            sent=list(b.sent)
            assert "FileExistsError" in rejected(lambda:m.capture(p,dst,split))
            assert b.sent==sent and (dst/"raw.bin").read_bytes()==raw
            return r
        case(label,test)
    for name,stress,at,value,expected in [
        ("three_independent",False,0,None,(3,0,0,0)),("stress_ok",True,0,None,(60,0,0,0)),
        ("stress_first_failure",True,9,TimeoutError("data"),(1,1,0,58)),
        ("stress_ctrl_c",True,9,KeyboardInterrupt(),(1,0,1,58))]:
        def test(p,b):
            if stress:b.armed()
            inject(b,"data",at,value)
            r=m.series(p,60 if stress else 3,stress)
            assert tuple(r[k] for k in ("completed","failed","interrupted","unexecuted"))==expected,r
            ids=[json.loads(f.read_text())["acquisition_id"] for f in p.e.path.glob("rx_*/receipt.json")]
            assert len(set(ids))==len(ids)
            assert not any(c[0] in ("wdArm","loadSSB","triggerTX") for c in b.sent)
            if name=="stress_ok":
                assert r["elapsed_s"]==600 and len(r["snapshots"])==6 and r["verdict"]=="PASS"
                assert [s["elapsed"] for s in r["snapshots"]]==[0,120,240,360,480,600]
            return r
        case(name,test)
    for key,value in [(0,1),(1,20001),(12,1),(4,1),(5,8)]:
        def test(p,b):
            b.armed()
            b.stats[key]=value
            r=m.series(p,60,True)
            assert r["verdict"]=="FAIL" and r["unexecuted"]==60
            return r
        case(f"stress_refuse_stat_{key}",test)
    def tail_fault(p,b):
        b.armed()
        inject(b,("wdStat",5),6,struct.pack("<I",7))
        r=m.series(p,60,True)
        assert r["completed"]==60 and r["failed"]==0 and r["verdict"]=="FAIL"
        return r
    case("stress_fault_at_600s",tail_fault)
    def frozen(p,b):
        b.armed()
        inject(b,("wdStat",2),2,struct.pack("<I",1))
        r=m.series(p,60,True)
        assert r["verdict"]=="FAIL" and r["completed"]==12 and r["unexecuted"]==48
        return r
    case("stress_stalled_toggles",frozen)
    def tick(p,b):
        b.armed()
        r=m.heartbeat(p)
        assert r["delta"]==100
        return r
    case("tick",tick)
    for ms in (60,150):
        def test(p,b):
            b.armed()
            if ms==150:
                rejected(lambda:m.pause(p,150,p.e.path))
                assert not b.sent
                assert m.pause(p,60,p.e.path)["verdict"]=="PASS"
                inject(b,("readReg",0xb0030008),4,TimeoutError("fenced"))
            r=m.pause(p,ms,p.e.path)
            assert r["verdict"]==("PASS" if ms==60 else "UNKNOWN")
            rejected(lambda:m.pause(p,ms,p.e.path))
            assert b.sent.count(["wdPauseTest",ms])==1
            return r
        case(f"pause_{ms}",test)
    m.save(root/"summary.json",dict(cases=rows,pass_count=sum(v=="PASS" for _,v in rows),total=len(rows)))
    print(rows)
    assert all(v=="PASS" for _,v in rows)


if __name__=="__main__":
    run(Path(sys.argv[1]))
