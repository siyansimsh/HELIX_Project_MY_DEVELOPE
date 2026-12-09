"""Compare the unshifted SENSE range and Doppler for a measured closed-loop ON/OFF pair."""
import argparse
import csv
import hashlib
import inspect
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

from a2_measure_gains import digest

SUB = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(SUB / "src"), str(SUB.parent)]
from helix_isac.sensing import p3p_replay as rd
from helix_isac.capture.p3 import rd_loop


def db_ratio(level, reference):
    return float(20 * np.log10(level / reference))


def verify_live_product(source, rec, rows, waveform, spectrum, peak_bin, peak_doppler):
    """Use the regular host product reader with the actual FIFO identities and XSim bytes."""
    event_rows = [line.split() for line in (source/"events.tsv").read_text().splitlines()]
    fifo = [(int(row[1]),int(row[2])) for row in event_rows if row[0] == "FIFO"]
    if len(fifo) != len(rows):
        raise ValueError("Missing physical POP")
    with tempfile.TemporaryDirectory(prefix="claude-a2-rd-input-") as scratch:
        folder = Path(scratch)
        for row, (seq, tick) in zip(rows, fifo, strict=True):
            i = row["ordinal"]
            if tick != rec["stamps"][i]:
                raise ValueError("Published stamp and hardware record differ")
            name = f"Packet_{i}.bin"
            path = folder / name
            shutil.copyfile(source/name, path)
            item = dict(ordinal=i, stamp=dict(seq=seq,tick=tick,lost=0),
                        tx_waveform=dict(sha256=digest(waveform)),
                        raw=dict(path=name,size_bytes=path.stat().st_size,sha256=row["raw_sha256"]))
            (folder / f"Grid_{i}.json").write_text(json.dumps(item))
        hdr = dict(burst=1, status="COMPLETE", drain_received=len(rows), drain_sent=len(rows))
        levels, meta = rd_loop.product(folder, hdr, rd_loop.waveform(waveform))
    expected = 20 * np.log10(np.maximum(np.roll(spectrum, rd.NSC//2-peak_bin, axis=1) / spectrum.max(), 1e-10))
    if (meta["peak_range_bin"] != peak_bin or meta["peak_doppler_hz"] != peak_doppler
            or not np.array_equal(levels, expected)):
        raise ValueError("Live product and closed-loop analysis differ")
    return {"identical_dB_values": int(levels.size), "fifo_seq": meta["seq"], "quality":meta["quality"]}


def measure(folder, identity, waveform, equalizer, pilots, gains):
    rec = json.loads((folder / "RECEIPT.json").read_bytes())
    if (rec["status"], rec["role"], rec["n"], rec["fixture"]["tx_receipt"]) != (
            "PASS", "SENSE", 16, digest(identity)):
        raise ValueError("Unexpected closed-loop receipt or TX instance")
    times = np.array(rec["stamps"], dtype=np.int64)
    if len(times) != 16 or not np.all(np.diff(times) == 123776):
        raise ValueError("The measured Doppler aperture is not a full uniform 16 slots")
    sparse = np.zeros((16, rd.NSC), np.complex128)
    rows = []
    for i, (frame, gain) in enumerate(zip(rec["frames"], gains, strict=True)):
        raw = folder / f"Packet_{i}.bin"
        if (gain["ordinal"] != i or gain["start"] != rec["agc_opens"][i] or
                gain["tlast"] != rec["agc_finishes"][i] or digest(raw) != frame["sha256"]):
            raise ValueError("Raw, markers or gain ordinal does not match")
        sparse[i, pilots] = rd.grid(raw, 1024)[pilots, 2] * equalizer
        rows.append(dict(mode=rec["mode"], ordinal=i, stamp=int(times[i]), start=gain["start"],
                         tlast=gain["tlast"], q8_before_start=gain["q8_before_start"],
                         q8_at_start=gain["q8_at_start"], q8_at_tlast=gain["q8_at_tlast"],
                         within_window_changes=gain["changes_inside_tick_old_new"], raw_sha256=frame["sha256"]))
    profile = np.fft.ifft(sparse, axis=1)
    for i, row in enumerate(rows):
        peak = int(np.argmax(abs(profile[i])))
        row.update(range_bin=peak, range_peak_abs=float(abs(profile[i,peak])))
    spectrum = abs(np.fft.fftshift(np.fft.fft(profile * np.hamming(16)[:,None], axis=0), axes=0))
    d, r = map(int, np.unravel_index(spectrum.argmax(), spectrum.shape))
    bins = [i for i in range(16) if min((i-d) % 16, (d-i) % 16) > 1]
    peak, floor = float(spectrum[d,r]), float(np.median(spectrum[bins,r]))
    hz = np.fft.fftshift(np.fft.fftfreq(16, 123776 / rd.HZ))
    verified = verify_live_product(folder, rec, rows, waveform, spectrum, r, float(hz[d]))
    return dict(mode=rec["mode"], source=str(folder.resolve().relative_to(SUB)), waveform_sha256=digest(waveform),
                adc_sha256=rec["fixture"]["adc"], raw_receipt_sha256=digest(folder/"RECEIPT.json"),
                range_peak_bin=r, peak_doppler_hz=float(hz[d]), peak_abs=peak,
                doppler_floor_abs=floor, doppler_floor_dbc=db_ratio(floor, peak),
                doppler_floor_bins=bins, live_product_parity=verified, windows=rows, stamps=times.tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("off", "on", "gains", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    reference = rd.historical_tx()
    identity = SUB / "results/p3pdu_tx16_001/RECEIPT.json"
    if json.loads(identity.read_bytes())["fixture_sha256"] != digest(reference):
        raise ValueError("Matched digital TX capture is not frame101")
    k, mat = rd.pilots()
    equalizer = np.hanning(rd.NSC)[k] / rd.transmit_pilots(reference, k, mat)
    gain = json.loads((args.gains/"RECEIPT.json").read_bytes())
    modes = {}
    for mode, source in (("OFF", args.off), ("ON", args.on)):
        if digest(source/"RECEIPT.json") != gain["modes"][mode]["receipt_sha256"]:
            raise ValueError("Gain record belongs to a different simulation")
        modes[mode] = measure(source, identity, reference, equalizer, k, gain["modes"][mode]["windows"])
    off, on = modes["OFF"], modes["ON"]
    if off["adc_sha256"] != on["adc_sha256"]:
        raise ValueError("Different ADC or RF clock origin")
    physical = [b-a for a,b in zip(off["stamps"],on["stamps"],strict=True)]
    equal = [x["range_bin"] == y["range_bin"] for x,y in zip(off["windows"],on["windows"],strict=True)]
    same_rd_peak = off["range_peak_bin"] == on["range_peak_bin"]
    result = dict(status="PASS" if same_rd_peak else "FAIL",
                  scope="actual closed-loop RTL and matched digital ADC fixture, unshifted range origin",
                  range_processing="580 physical DMRS on symbol 2; Y/1024, X/16384, Hann(1740) on pilots, IFFT(1740)",
                  doppler_processing="16 actual observations, Hamming(16), FFT16; raw stationary reflector retained",
                  floor_definition="median amplitude at the global peak range bin over 13 Doppler bins excluding peak and circular neighbours; dBc relative to that map peak",
                  floor_note="off-peak spectral floor on a deterministic digital loop; includes window sidelobes and gain modulation",
                  tx_instance_sha256=digest(identity), gain_receipt_sha256=digest(args.gains/"RECEIPT.json"),
                  source_sha256={str(p.relative_to(SUB)):digest(p) for p in
                      (Path(__file__).resolve(), Path(rd.__file__).resolve(), Path(rd_loop.__file__).resolve())},
                  host_product_function_sha256=hashlib.sha256(inspect.getsource(rd_loop.product).encode()).hexdigest(),
                  per_window_range_peak_equal=equal, burst_range_peak_equal=same_rd_peak,
                  acceptance="same unshifted range bin in the two 16-window RD maps; individual range profiles and both Doppler floors are reported",
                  on_minus_off_stamp_ticks=physical, floor_difference_dbc=on["doppler_floor_dbc"]-off["doppler_floor_dbc"],
                  floor_amplitude_ratio_db=db_ratio(on["doppler_floor_abs"],off["doppler_floor_abs"]), modes=modes)
    args.output.mkdir(parents=True, exist_ok=False)
    rows = [row for report in modes.values() for row in report["windows"]]
    with (args.output / "SENSE_WINDOWS.tsv").open("x",newline="") as f:
        table = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    (args.output/"RECEIPT.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
