"""Independent signed-lane fixtures for Q3 and USB-UART timing."""
import json
from pathlib import Path
import sys
import numpy as np

LAB=Path(__file__).resolve().parents[2]/"lab/nov30"
sys.path.insert(0,str(LAB))
import q3
from uart_review import analyze


def run(root):
    root.mkdir()
    rows=[]
    def check(name,ok,detail):
        q3.write_json(root/(name+".json"),dict(case=name,pass_case=bool(ok),detail=detail))
        rows.append([name,bool(ok)])
    cfg=q3.generate(root/"new_tone")
    raw=(root/"new_tone/lbm.bin").read_bytes()
    vals=np.frombuffer(raw,"<i2").reshape(-1,16)
    z=(vals[:,7::-1]+1j*vals[:,15:7:-1]).reshape(-1)
    check("tone_profile",len(z)==1024 and len(raw)==4096 and abs(z).max()<1025 and
          z[0]==1024 and np.argmax(abs(np.fft.fft(z)))==16 and raw==q3.samples(),cfg)
    for name,ack,data,digest,error,verdict,expected_sends in [
        ("mock_success",bytes([16,0,0,0]),raw,cfg["sha256"],None,"MOCK_TRANSFER_ONLY",1),
        ("reject_owner",bytes([3,0,0,0]),raw,cfg["sha256"],None,"FAIL",0),
        ("ack_timeout",None,raw,cfg["sha256"],None,"FAIL",0),
        ("ack_short",b"\x10",raw,cfg["sha256"],None,"FAIL",0),
        ("bad_hash",bytes(4),raw,"0"*64,None,"FAIL",0),
        ("bad_length",bytes(4),raw[:-1],cfg["sha256"],None,"FAIL",0),
        ("payload_error",bytes([16,0,0,0]),raw,cfg["sha256"],"fixture send error","FAIL",1)]:
        r=q3.MockTransfer(ack,error).run(data,digest)
        check(name,r["verdict"]==verdict and sum(e["action"]=="control_payload_intent" for e in r["ledger"])==expected_sends and
              sum(e["action"]=="command" for e in r["ledger"])<=1,r)
    n=16384
    t=np.arange(n)/q3.FS
    def sinus(f):
        return np.exp(2j*np.pi*t*f)
    rng=np.random.default_rng(11320261129)
    noise=200*(rng.normal(size=n)+1j*rng.normal(size=n))
    tone=sinus(q3.TONE)
    def rxwords(x):
        i=np.rint(x.real).reshape(-1,2)
        q=np.rint(x.imag).reshape(-1,2)
        return np.column_stack((i,q)).astype("<i2").tobytes()
    for name,data,verdict in [
        ("tone_clean",rxwords(1024*tone),"PASS"),("tone_noise",rxwords(1024*tone+noise),"PASS"),
        ("weak",rxwords(noise+5*tone),"FAIL"),("wrong_signed",rxwords(1024*tone.conjugate()),"FAIL"),
        ("noise_only",rxwords(noise),"FAIL"),("zero",bytes(65536),"FAIL"),
        ("bad_adc_length",bytes(65528),"UNKNOWN"),("near_rail",rxwords(32767*tone),"FAIL"),
        ("DC_only",rxwords(np.full(n,3000+200j)),"FAIL"),
        ("DC_and_harmonic",rxwords(3000+1024*sinus(2*q3.TONE)),"FAIL"),
        ("off_one_bin",rxwords(1024*sinus(q3.TONE+q3.FS/n)),"PASS"),
        ("off_two_bins",rxwords(1024*sinus(q3.TONE+2*q3.FS/n)),"FAIL")]:
        (root/(name+".bin")).write_bytes(data)
        r=q3.spectrum(data,q3.TONE)
        check(name,r["verdict"]==verdict,r)
    for target in (19.9,20.1):
        lo,hi=0,200
        for _ in range(20):
            a=(lo+hi)/2
            r=q3.spectrum(rxwords(noise+a*tone),q3.TONE)
            if r["peak_over_noise_db"]<target:lo=a
            else:hi=a
        data=rxwords(noise+hi*tone)
        r=q3.spectrum(data,q3.TONE)
        key=f"threshold_{target}"
        (root/(key+".bin")).write_bytes(data)
        check(key,abs(target-r["peak_over_noise_db"])<0.02 and r["verdict"]==("PASS" if target>=20 else "FAIL"),r)

    banner="A1 firmware: WATCHDOG_TIMEOUT_CYCLES=12500000"
    head="t_first_byte_s\tt_newline_s\twall\ttext\n"
    legacy=["First Stage Boot Loader","Exit from FSBL","","Set config from ID on LMK Pass","Initializing GPIO Driver"]
    a1=legacy[:2]+[banner,"A1 ATB OK"]+legacy[2:]
    for name,image,lines,dt,verdict in [
        ("legacy_uart","B",legacy,.040,"OK_MARGIN"),("a1_uart","A1",a1,.02,"OK_MARGIN"),
        ("usb_low","A",legacy,.003,"LOW_MARGIN_REPORT"),("missing_a1","A1",legacy,.04,"MISSING_MARKERS"),
        ("double_boot","A1",a1+a1,.04,"MISSING_MARKERS"),("inverted","A1",list(reversed(a1)),.03,"MISSING_MARKERS"),
        ("no_handoff","A1",[s for s in a1 if "Exit" not in s],.03,"OK_MARGIN"),
        ("uart_errors","A1",a1+["ERROR: Failed to run RFDC Driver initialization","A1 FATAL observed reason=8"],.02,"OK_MARGIN")]:
        path=root/(name+".tsv")
        path.write_text(head+"".join(f"{i*dt:.5f}\t{i*dt:.5f}\tUTC\t{s}\n" for i,s in enumerate(lines)))
        r=analyze(path,image)
        ok=r["verdict"]==verdict
        if name=="no_handoff":ok=ok and r["fsbl_explicit_handoff_s"] is None
        if name=="a1_uart":ok=ok and r["application_marker"]==banner and r["fsbl_explicit_handoff_s"]==.02
        if name=="uart_errors":ok=ok and len(r["error_lines"])==2
        check(name,ok,r)
    q3.write_json(root/"summary.json",dict(cases=rows,pass_count=sum(ok for _,ok in rows),total=len(rows)))
    print(rows)
    assert all(ok for _,ok in rows)


if __name__=="__main__":
    run(Path(sys.argv[1]))
