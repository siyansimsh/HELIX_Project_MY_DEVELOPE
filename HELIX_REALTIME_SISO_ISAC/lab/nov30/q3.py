"""Q3 sample and ADC analysis. Transport exists only as an in-memory model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from protocol import encode, word

FS = 61_440_000  # BW_LOW RX8 reference. TX fixture uses an index clock of the same value.
TONE = 960_000
N = 1024
AMPLITUDE = 1024  # signed int16 counts
ADC_BYTES = 65536


def write_json(path,value):
    with path.open("x") as f:
        json.dump(value,f,indent=2,allow_nan=False)


def samples():
    phase = 2*np.pi*(np.arange(N)%64)/64  # TONE / FS = 1/64
    i=np.rint(AMPLITUDE*np.cos(phase)).astype("<i2").reshape(-1,8)
    q=np.rint(AMPLITUDE*np.sin(phase)).astype("<i2").reshape(-1,8)
    return np.concatenate((i[:,::-1],q[:,::-1]),axis=1).astype("<i2").tobytes()


def generate(dst):
    dst.mkdir()
    raw=samples()
    with (dst/"lbm.bin").open("xb") as f:
        f.write(raw)
    cfg=dict(identity="Q3_LBM_SYNTHETIC_V1",scope="OFFLINE_PARTIAL",index_clock_hz=FS,
             element_tone_hz=TONE,samples=N,amplitude_int16=AMPLITUDE,phase0_rad=0,
             storage="LE s16 I7..I0 Q7..Q0",bytes=len(raw),sha256=sha256(raw).hexdigest(),
             rf_reference_hz=4900000000,physical_rx_expected_hz=None,
             interpretation="complex LBM elements, clock hypothetical for fixture; grid/OFDM intervenes")
    write_json(dst/"samples.json",cfg)
    return cfg


class MockTransfer:
    """No networking methods. Never issues triggerTX or repeats loadSSB."""
    def __init__(self,ack=b"\x10\0\0\0",error=None):
        self.ack,self.error=ack,error
        self.events=[]

    def run(self,raw,expected_sha):
        try:
            digest=sha256(raw).hexdigest()
            if digest!=expected_sha or raw!=samples():
                raise ValueError("sample digest or deterministic fixture mismatch")
            cmd=encode("loadSSB",len(raw))
            self.events.append(dict(action="command",port="control",payload=cmd.hex()))
            if self.ack is None:
                raise TimeoutError("mock initial ACK timeout")
            self.events.append(dict(action="initial_ACK",raw=self.ack.hex()))
            if word(self.ack)!=16:
                raise ValueError("initial ACK refused")
            # A single control datagram avoids any multipart DMA assumption.
            self.events.append(dict(action="control_payload_intent",bytes=len(raw),sha256=digest))
            if self.error:
                raise OSError(self.error)
            self.events.append(dict(action="mock_payload_accepted",bytes=len(raw)))
            return dict(verdict="MOCK_TRANSFER_ONLY",ledger=self.events,load_completion="UNKNOWN",rf="UNKNOWN")
        except (ValueError,OSError) as err:
            return dict(verdict="FAIL",ledger=self.events,error=repr(err),load_completion="UNKNOWN",rf="UNKNOWN")


def spectrum(raw,expected_hz,fs=FS):
    report=dict(scope="HOST_SPECTRAL_METRIC",rf="UNKNOWN",bytes=len(raw),raw_sha256=sha256(raw).hexdigest(),
                fft_samples=ADC_BYTES//4,sample_rate_hz=fs,expected_hz=expected_hz,
                window="periodic Hann; power=(abs(FFT)/sum(window))^2",threshold_db=20,
                peak_tolerance_bins=1,dc_guard_bins=4,peak_guard_bins=4)
    def finish(verdict,reason):
        return dict(**report,verdict=verdict,reason=reason)
    if len(raw)!=ADC_BYTES:
        return finish("UNKNOWN","expected exactly 65536 bytes")
    n=ADC_BYTES//4
    df=fs/n
    if not np.isfinite(expected_hz) or not 6*df < abs(expected_hz) < fs/2-6*df:
        return finish("UNKNOWN","reference outside analyzable signed frequency band")
    lanes=np.frombuffer(raw,dtype="<i2").reshape(-1,4)
    z=(lanes[:,:2].astype(float)+1j*lanes[:,2:]).reshape(-1)
    dc=z.mean()
    report.update(dc_i=dc.real,dc_q=dc.imag,bin_hz=df,
                  rail_words=int(np.count_nonzero((lanes==-32768)|(lanes==32767))),
                  near_rail_words=int(np.count_nonzero(np.abs(lanes.astype(int))>=32752)))
    if report["near_rail_words"]:
        return finish("FAIL","signed sample at or within 16 counts of a rail")
    z-=dc
    if not np.any(z):
        return finish("FAIL","zero AC power")
    window=np.hanning(n+1)[:-1]
    freq=np.fft.fftfreq(n,1/fs)
    power=(np.abs(np.fft.fft(z*window))/window.sum())**2
    searchable=np.abs(freq)>4*df
    target=np.abs(freq-expected_hz)<=df
    pk=int(np.argmax(np.where(target,power,-1)))
    dominant=int(np.argmax(np.where(searchable,power,-1)))
    noise_mask=searchable & (np.abs(freq-freq[pk])>4*df)
    # Numerical/quantization floor keeps a noiseless constructed signal finite.
    floor=max(float(np.median(power[noise_mask])),1/(12*n))
    ratio=float(10*np.log10(max(float(power[pk]),np.finfo(float).tiny)/floor))
    report.update(peak_hz=float(freq[pk]),dominant_hz=float(freq[dominant]),
                  offset_hz=float(freq[pk]-expected_hz),peak_power=float(power[pk]),
                  noise_median_or_floor=floor,noise_bins=int(noise_mask.sum()),peak_over_noise_db=ratio)
    if ratio<20:
        return finish("FAIL","expected band below 20 dB")
    if not target[dominant]:
        return finish("FAIL","dominant non-DC peak outside expected band")
    return finish("PASS","expected-band spectral criterion only")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="op",required=True)
    g=sub.add_parser("generate");g.add_argument("out",type=Path)
    t=sub.add_parser("mock");t.add_argument("fixture",type=Path);t.add_argument("out",type=Path)
    a=sub.add_parser("analyze");a.add_argument("raw",type=Path);a.add_argument("out",type=Path)
    a.add_argument("--expected-hz",type=float,required=True)
    args=ap.parse_args()
    if args.op=="generate":
        r=generate(args.out)
    elif args.op=="mock":
        cfg=json.loads((args.fixture/"samples.json").read_text())
        r=MockTransfer().run((args.fixture/"lbm.bin").read_bytes(),cfg["sha256"])
        write_json(args.out,r)
    else:
        if not np.isfinite(args.expected_hz):
            ap.error("finite frequency required")
        r=spectrum(args.raw.read_bytes(),args.expected_hz)
        write_json(args.out,r)
    print(json.dumps(r,indent=2))
    return 2 if r.get("verdict") in ("UNKNOWN","FAIL") else 0


if __name__=="__main__":
    sys.exit(main())
