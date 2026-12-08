"""Causal upper bound from stored traffic. IQ download always follows FFT generation."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import struct

SUB = Path(__file__).resolve().parents[2]
LAB = SUB / "results/p3_lab_20261208_P3PDUA_boot1/control.pcap"
RUNS = ("tdm3_20261208_195713", "tdm3_phone_20261208_215813")
SLOT = 123776
MIN_RAW_AGE = (30944 - 72 - 2) * 4


def packet_bursts(path=LAB):
    group = None
    with path.open("rb") as f:
        header = f.read(24)
        assert header[:4] == bytes.fromhex("d4c3b2a1") and int.from_bytes(header[20:], "little") == 1
        index = 0
        while fields := f.read(16):
            sec, usec, cap, full = struct.unpack("<IIII", fields)
            frame = f.read(cap)
            index += 1
            assert len(frame) == full
            if frame[12:14] != b"\x08\x00" or frame[23] != 17:
                continue
            src, dst = frame[26:30], frame[30:34]
            if {src, dst} != {bytes([192,168,5,1]), bytes([192,168,5,128])}:
                continue
            start = 14 + 4 * (frame[14] & 15)
            _, port, length = struct.unpack_from("!HHH", frame, start)
            payload = frame[start+8:start+length]
            assert len(payload) == length-8
            outbound = src[-1] == 1
            if outbound and payload.startswith(b"triggerTX 97440"):
                if group:
                    yield group
                group = {"up": [], "down": [], "trigger_packet":index}
            if group is not None and port == 10001 and len(payload) in (8192,7328):
                group["up" if outbound else "down"].append((sec*1000000+usec,index,payload))
        if group:
            yield group


def grids(packets):
    assert len(packets) % 12 == 0
    result=[]
    for i in range(0,len(packets),12):
        chunk=packets[i:i+12]
        assert [len(p[2]) for p in chunk] == [8192]*11+[7328]
        result.append((hashlib.sha256(b"".join(p[2] for p in chunk)).hexdigest(),chunk[0][:2],chunk[-1][:2]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    dest = parser.parse_args().out
    matches={}
    for run in RUNS:
        for path in (SUB/"results"/run/"p3_run").glob("Burst_*/Grid.index.json"):
            iq=json.loads(path.read_text())["rows"]
            win=json.loads((path.parent/"WINDOWS.json").read_text())
            if not iq: continue
            key=tuple(row["raw"]["sha256"] for row in iq)
            assert key not in matches
            matches[key]=(run,win,iq[0]["tx_waveform"]["sha256"])
    fields=("run","burst","role","stamp_count","iq_count","upload_last_packet","best_raw_ordinal",
            "last_iq_packet","wire_elapsed_us","min_raw_age_ticks","w0_minus_tx_start_upper_ticks")
    rows=[]
    for group in packet_bursts():
        if not group["up"] or not group["down"] or len(group["down"])%12: continue
        down=grids(group["down"])
        key=tuple(v[0] for v in down)
        if key not in matches: continue
        run,w,tx=matches.pop(key)
        up=grids(group["up"])
        assert len(up)==1 and up[0][0]==tx
        ticks=[int(q["tick"]) for q in w["stamps"]]
        # Even with untagged missing IQ, raw ordinal r came no earlier than stamp r.
        # Round up the endpoints of the pcap's 1 us quantization conservatively.
        bounds=[]
        for i,(_,_,(end,number)) in enumerate(down):
            elapsed=end-up[0][2][0]
            upper=math.ceil((elapsed+1)*245760/1000)-MIN_RAW_AGE-(ticks[i]-ticks[0])
            bounds.append((upper,i,number,elapsed))
        upper,i,number,elapsed=min(bounds)
        rows.append((run,int(w["burst"]),w["role"],len(ticks),len(down),up[0][2][1],i,number,elapsed,MIN_RAW_AGE,upper))
    if matches:
        raise RuntimeError(f"{len(matches)} unmatched indexed bursts")
    with dest.open("x") as out:
        writer=csv.writer(out,delimiter="\t",lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(sorted(rows))


if __name__=="__main__":
    main()
