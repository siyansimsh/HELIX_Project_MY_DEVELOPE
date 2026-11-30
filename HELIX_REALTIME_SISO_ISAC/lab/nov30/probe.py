"""Stage 0b/A1 operator probe. Each invocation reserves its own evidence directory."""
import argparse
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import select
import socket
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
from protocol import REG, STATS, encode, word

BOARD = "192.168.5.128"
LOCAL = "192.168.5.1"
PORTS = {"control": 10000, "data": 10001}


class Gate(ValueError):
    pass


def stamp():
    return datetime.now(timezone.utc).isoformat()


def save(path, data):
    with path.open("x") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


class Evidence:
    def __init__(self, path):
        path.mkdir()
        self.path = path
        self.log = path/"wire.jsonl"
        self.log.touch(exist_ok=False)

    def event(self, kind, **data):
        with self.log.open("a") as f:
            print(json.dumps(dict(time=stamp(), mono=time.monotonic(), event=kind, **data)),file=f)


class BoardUDP:
    def __init__(self, stack):
        self.stack = stack
        self.ctrl = self.open_socket("control")

    def open_socket(self, channel):
        sock = self.stack.enter_context(socket.socket(socket.AF_INET,socket.SOCK_DGRAM))
        sock.bind((LOCAL, PORTS[channel]))
        return sock

    @contextmanager
    def data_channel(self):
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,512*1024)
            sock.bind((LOCAL,PORTS["data"]))
            yield sock

    def send(self, payload):
        if self.ctrl.sendto(payload,(BOARD,PORTS["control"])) != len(payload):
            raise OSError("incomplete control send")

    def pending(self, sock):
        return bool(select.select([sock], [], [], 0)[0])

    def receive(self, sock, timeout):
        sock.settimeout(timeout)
        return sock.recvfrom(65535)


class Probe:
    def __init__(self, io, evidence, clock=time):
        self.io, self.e, self.clock = io, evidence, clock
        self.deadline = None
        self.synced = True

    def remaining(self, seconds=2):
        if self.deadline is not None:
            seconds = min(seconds, self.deadline-self.clock.monotonic())
        if seconds <= 0:
            raise TimeoutError("operation deadline")
        return seconds

    def packet(self, channel, sock, seconds):
        try:
            raw, source = self.io.receive(sock, self.remaining(seconds))
        except OSError as err:
            self.e.event("receive_error", channel=channel, error=repr(err))
            raise
        self.e.event("receive", channel=channel, source=source, size=len(raw),
                     raw=raw.hex() if channel=="control" else None,
                     sha256=sha256(raw).hexdigest() if channel=="data" else None)
        if source != (BOARD,PORTS[channel]):
            raise Gate(f"unexpected {channel} source {source}")
        return raw

    def cmd(self, name, *args, reply=True):
        if name == "loadSSB" or not self.synced:
            raise Gate("command outside RX/control session or reply stream desynchronized")
        raw = encode(name,*args)
        self.remaining()
        if self.io.pending(self.io.ctrl):
            self.synced = False
            stale = self.packet("control", self.io.ctrl, 0.1)
            raise Gate(f"unsolicited control packet before {name}: {stale.hex()}")
        self.e.event("send_intent", name=name, args=args, raw=raw.hex())
        try:
            self.io.send(raw)
            self.e.event("sent",name=name)
            if reply:
                return word(self.packet("control",self.io.ctrl,2))
        except (ValueError,OSError,KeyboardInterrupt) as err:
            self.synced = False
            self.e.event("control_error",name=name,error=repr(err))
            raise

    def read(self, names, check=True):
        values = {}
        for name in names:
            addr, expected = REG[name]
            value = self.cmd("readReg",addr)
            values[name] = value
            self.e.event("register",name=name,value=value,hex=f"0x{value:08x}")
            if check:
                if expected and value not in expected:
                    raise Gate(f"{name}={value:#x} expected {expected}")
                if name.startswith("rfdc_"):
                    mask = 15 if name.endswith("_state") else 8
                    if value & mask != mask:
                        raise Gate(f"{name}={value:#x}, mask {mask:#x} missing")
        return values

    def stats(self, indices):
        values = {}
        for i in indices:
            v = self.cmd("wdStat",i)
            values[STATS[i]] = v
            self.e.event("wdStat",index=i,name=STATS[i],value=v)
        return values

    def health(self, armed):
        return self.read(["pfs1_status","pfs1_faults","pfs1_startup_armed" if armed else "pfs1_startup"])


def require(values, **expected):
    for name,value in expected.items():
        if values.get(name) != value:
            raise Gate(f"{name}={values.get(name)} expected {value}")


def arm(p, session):
    lock = session/"ARM_ATTEMPT.json"
    if lock.exists():
        raise Gate("ARM attempt already reserved for this session")
    p.read(["pfs1_id","pfs1_version"])
    before = p.health(False)
    stats = p.stats([0,4,5,17])
    require(stats,state=1,last_faults=0,fatal_reason=0,timeout_cycles=12500000)
    # O_EXCL and durable intent before sending. A crash may consume an unused attempt.
    with lock.open("x") as f:
        json.dump(dict(time=stamp(),run=str(p.e.path),pre=before,stats=stats),f)
        f.flush()
        os.fsync(f.fileno())
    directory = os.open(session, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    try:
        reply = p.cmd("wdArm")
    except (ValueError,OSError,KeyboardInterrupt) as err:
        return dict(verdict="OUTCOME_UNKNOWN",error=repr(err),arm_attempt_reserved=True)
    if reply != 0:
        raise Gate(f"wdArm reply {reply:#010x}")
    try:
        after = p.health(True)
        stats = p.stats([0,1,2,3,4,5,12,15,17])
        require(stats,state=3,last_faults=0,fatal_reason=0,last_status=0,timeout_cycles=12500000)
        if not stats["toggles"] or stats["last_startup"] not in REG["pfs1_startup_armed"][1]:
            raise Gate("owner first heartbeat statistics inconsistent")
    except (OSError,KeyboardInterrupt) as err:
        return dict(verdict="OUTCOME_UNKNOWN",reply=reply,error=repr(err))
    return dict(verdict="PASS",reply=reply,post=after,stats=stats)


def capture(p, dst, split, armed=False, optional=False):
    dst.mkdir()
    length = {5:65536,4:97440}[split]
    result = dict(acquisition_id=uuid.uuid4().hex, start=stamp(),split=split,expected_bytes=length,
                  args=[length,0,0,0,1],trigger_attempted=False,ack=None,received_bytes=0,datagrams=0,verdict="FAIL")
    digest = sha256()
    result["raw"] = str(dst/"raw.bin")
    with (dst/"raw.bin").open("xb") as raw:
        try:
            with p.io.data_channel() as sock:
                result["pre"] = p.health(armed)
                p.cmd("enableRX",1,reply=False)
                p.cmd("changeRXsplit",split,reply=False)
                p.clock.sleep(p.remaining(0.05))
                if p.io.pending(sock):
                    stale = p.packet("data",sock,0.1)
                    raise Gate(f"data queued before trigger: {len(stale)} bytes")
                result["trigger_attempted"] = True
                result["ack"] = p.cmd("triggerRX",*result["args"])
                if result["ack"] != 16:
                    raise Gate(f"triggerRX ACK={result['ack']}")
                until = p.clock.monotonic()+2
                while result["received_bytes"] < length:
                    chunk = p.packet("data",sock, until-p.clock.monotonic())
                    expected = min(8192,length-result["received_bytes"])
                    raw.write(chunk)
                    digest.update(chunk)
                    result["received_bytes"] += len(chunk)
                    result["datagrams"] += 1
                    if len(chunk) != expected:
                        raise Gate(f"received {len(chunk)}-byte fragment, expected {expected}")
                if p.io.pending(sock):
                    extra = p.packet("data",sock,0.1)
                    raw.write(extra)
                    digest.update(extra)
                    result["received_bytes"] += len(extra)
                    result["datagrams"] += 1
                    raise Gate("additional data already queued after expected final fragment")
                result["verdict"] = "PASS"
        except (ValueError,OSError,KeyboardInterrupt) as err:
            result["error"] = repr(err)
            if isinstance(err,KeyboardInterrupt):
                result["verdict"] = "INTERRUPTED"
            elif optional and split==4 and isinstance(err,TimeoutError) and result["ack"]==16 and not result["received_bytes"]:
                result["verdict"] = "UNKNOWN"
        finally:
            if p.synced and result["ack"] is not None and result["verdict"] != "INTERRUPTED":
                try:
                    result["post"] = p.health(armed)
                    key = "pfs1_startup_armed" if armed else "pfs1_startup"
                    if (result["pre"][key] ^ result["post"][key]) & 0x20:
                        raise Gate("F2 qualification-reset history changed across acquisition")
                except (ValueError,OSError,KeyboardInterrupt) as err:
                    result.setdefault("post","UNKNOWN")
                    result.update(post_error=repr(err),
                                  verdict="INTERRUPTED" if isinstance(err,KeyboardInterrupt) else "FAIL")
            else:
                result["post"] = "UNKNOWN"
            result.update(end=stamp(),sha256=digest.hexdigest())
            save(dst/"receipt.json",result)
    return result


def running(p, limit=20000):
    stats = p.stats(range(13))
    require(stats,state=3,hist_gt66p7ms=0,fatal_reason=0,last_faults=0)
    if stats["max_gap_us"] > limit or stats["toggles"] == 0:
        raise Gate(f"heartbeat statistics {stats}")
    return stats


def series(p, count, stress=False):
    start = p.clock.monotonic()
    result = dict(planned=count,completed=0,failed=0,interrupted=0,verdict="FAIL",snapshots=[])
    def snapshot():
        entry = dict(elapsed=p.clock.monotonic()-start, stats=running(p))
        previous = result["snapshots"][-1] if result["snapshots"] else None
        result["snapshots"].append(entry)
        p.e.event("watchdog_snapshot",**entry)
        if previous and entry["stats"]["toggles"] == previous["stats"]["toggles"]:
            raise Gate("heartbeat toggle count did not advance between snapshots")
    def wait_until(offset):
        delay = start+offset-p.clock.monotonic()
        if delay>0:
            p.clock.sleep(delay)
    try:
        if stress:
            p.deadline = start+600
        for i in range(count):
            if stress:
                wait_until(i*10)
                if i%12==0:
                    snapshot()
            rx = capture(p,p.e.path/f"rx_{i+1:03}",5,armed=stress)
            if rx["verdict"]!="PASS":
                if rx["verdict"]=="INTERRUPTED":
                    raise KeyboardInterrupt
                result["failed"] += 1
                raise Gate(f"RX {i+1} {rx.get('error',rx.get('post_error'))}")
            result["completed"] += 1
        if stress:
            wait_until(600)
            # Keep the trigger window bounded. A cumulative post-window read
            # catches faults in the final seconds without starting another RX.
            p.deadline = start+604
            snapshot()
        result["verdict"] = "PASS"
    except KeyboardInterrupt:
        result.update(verdict="INTERRUPTED",error="KeyboardInterrupt")
        result["interrupted"] = len(list(p.e.path.glob("rx_*/receipt.json")))-result["completed"]-result["failed"]
    except (ValueError,OSError) as err:
        result["error"] = repr(err)
    result.update(unexecuted=count-result["completed"]-result["failed"]-result["interrupted"],
                  elapsed_s=p.clock.monotonic()-start)
    return result


def heartbeat(p):
    t0 = p.clock.monotonic()
    first = p.stats([2])["toggles"]
    p.clock.sleep(1)
    last = p.stats([2])["toggles"]
    elapsed = p.clock.monotonic()-t0
    diff = (last-first) & 0xffffffff
    p.e.event("tick_window",first=first,last=last,difference=diff,elapsed=elapsed)
    if not 90 <= diff <= 110:
        raise Gate(f"toggles delta {diff} over {elapsed:.4f}s")
    return dict(verdict="PASS",elapsed_s=elapsed,delta=diff,stats=running(p,12000))


def pause(p, ms, session):
    if ms==150 and not (session/"PAUSE_60_PASS.json").is_file():
        raise Gate("150 ms requires a successful 60 ms observation in this boot directory")
    attempt=session/f"PAUSE_{ms}_ATTEMPT.json"
    if attempt.exists():
        raise Gate(f"{ms} ms pause already reserved for this boot")
    p.health(True)
    before = p.stats([0,1,2,4,5,14])
    require(before,state=3,last_faults=0,fatal_reason=0)
    t = p.clock.monotonic()
    save(attempt,dict(time=stamp(),run=str(p.e.path),requested_ms=ms))
    try:
        reply = p.cmd("wdPauseTest",ms)
    except (ValueError,OSError,KeyboardInterrupt) as err:
        return dict(verdict="OUTCOME_UNKNOWN",requested_ms=ms,requests=1,error=repr(err))
    if reply != 0:
        raise Gate(f"pause reply {reply}")
    p.clock.sleep(1)
    try:
        p.health(True)
    except TimeoutError as err:
        if ms!=150:
            raise
        return dict(verdict="UNKNOWN",requested_ms=ms,requests=1,before=before,firmware_pause_measured_ms=None,elapsed_host_s=p.clock.monotonic()-t,
                    evidence="NO_REPLY; correlate UART reason and actual observation window",error=repr(err))
    if ms==150:
        raise Gate("control still responds armed after 150 ms request")
    after=p.stats([0,1,2,4,5,14])
    require(after,state=3,last_faults=0,fatal_reason=0,pause_count=before["pause_count"]+1)
    save(session/"PAUSE_60_PASS.json",dict(time=stamp(),run=str(p.e.path),before=before,after=after))
    return dict(verdict="PASS",requested_ms=ms,requests=1,before=before,firmware_pause_measured_ms=None,
                elapsed_host_s=p.clock.monotonic()-t,stats=after)


def parser():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--session",type=Path,required=True,help="one existing directory per board boot")
    ap.add_argument("--step",required=True,help="new evidence directory name")
    ap.add_argument("--image",required=True,choices=["A","B","A1"])
    ap.add_argument("--live",action="store_true",help="operator-authorized physical session")
    sub=ap.add_subparsers(dest="op",required=True)
    sub.add_parser("table")
    r=sub.add_parser("read")
    r.add_argument("names",nargs="+",choices=REG)
    x=sub.add_parser("rx")
    x.add_argument("--split",type=int,choices=(4,5),required=True)
    for op in ("three-rx","stress","heartbeat"):
        sub.add_parser(op)
    a=sub.add_parser("wd-arm")
    a.add_argument("--authorize-arm",action="store_true",required=True)
    v=sub.add_parser("wd-stat")
    def stat_index(text):
        index = int(text)
        if not 0 <= index < len(STATS):
            raise argparse.ArgumentTypeError("wdStat index must be 0..18")
        return index
    v.add_argument("indices",type=stat_index,nargs="*")
    h=sub.add_parser("pause")
    h.add_argument("ms",choices=(60,150),type=int)
    h.add_argument("--authorize-pause",action="store_true",required=True)
    return ap


def main():
    a=parser().parse_args()
    if a.op=="table":
        print(json.dumps(REG,indent=1));return 0
    if not a.live or not a.session.is_dir() or not a.step or a.step in (".","..") or Path(a.step).name!=a.step:
        sys.exit("requires authorized --live, existing session and new step basename")
    if a.image=="A" and (a.op!="read" or set(a.names)-{"pfs1_id","pfs1_faults","pfs1_startup"}):
        sys.exit("BOOT-A observation only")
    if a.image!="A1" and a.op not in ("read","rx"):
        sys.exit("A1 only")
    e=Evidence(a.session/a.step)
    e.event("start",argv=sys.argv)
    try:
        with ExitStack() as stack:
            # Serialize invocations sharing one physical boot, including intent reservation.
            fd=os.open(a.session,os.O_RDONLY)
            stack.callback(os.close,fd)
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            p=Probe(BoardUDP(stack),e)
            if a.op=="read":
                result=dict(verdict="PASS" if a.image!="A" else "OBSERVED",
                            values=p.read(a.names,check=a.image!="A"))
            elif a.op=="rx":
                result=capture(p,e.path/"capture",a.split,optional=a.image=="B")
            elif a.op=="wd-stat":
                result=dict(verdict="OBSERVED",stats=p.stats(a.indices or range(19)))
            elif a.op=="wd-arm":
                result=arm(p,a.session)
            elif a.op=="heartbeat":
                result=heartbeat(p)
            elif a.op=="pause":
                result=pause(p,a.ms,a.session)
            else:
                stress=a.op=="stress"
                result=series(p,60 if stress else 3,stress)
    except (OSError,ValueError,KeyboardInterrupt) as err:
        result=dict(verdict="FAIL",error=repr(err))
    save(e.path/"result.json",result)
    print(json.dumps(result,indent=2))
    return 0 if result["verdict"] in ("PASS","OBSERVED") else 2


if __name__=="__main__":
    sys.exit(main())
