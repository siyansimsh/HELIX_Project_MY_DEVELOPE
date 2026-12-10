"""AGC gain survey: derive the required AGC gain and PSS-entry level from committed level receipts.

Read-only. Input: results/ota_next_20261210_001/LEVELS_AND_GAPS.json (grid power, post-AGC/FFT, dB).
Output: ESTIMATE.json next to this script's parent directory.

Model (RTL, see REPORT.md section 1):
  gain_q8 = min(Vref * 256 / L1_in, 2047)   (P3PDUA)
  output  = input * gain_q8 / 256
In range (Vref/L1_in <= 7.996) the output level is set by Vref; at the ceiling it follows the input 1:1.
"""
import hashlib
import json
import math
from pathlib import Path

SUB = Path(__file__).resolve().parents[3]
SRC = SUB / 'results/ota_next_20261210_001/LEVELS_AND_GAPS.json'
OUT = Path(__file__).resolve().parents[1] / 'ESTIMATE.json'
CAP = 2047 / 256                      # P3PDUA gain ceiling
RMS_AT_VREF800 = 708.0                # complex RMS into the two decimation stages when L1 = 800 (p3pd_snr_pss_model_001 section 1)
FAIL_LO, FAIL_HI = 90.0, 100.0        # RTL model: 90 codes always fails, 100 codes opens (same report, section 2)
QMC_MAX = 16383 / 16384 * 2.0         # RFDC QMC gain register is 14 bit, factor in [0, 2)
DB = lambda x: 20 * math.log10(x)


def rng(v):
    return [min(v), max(v)]


def main():
    d = json.loads(SRC.read_text())
    ab = d['agc_ab_20261203']
    a800 = [ab[k]['signal_db'] for k in ('A2', 'A3', 'S4')]          # A1 excluded: sign-inverted windows
    b512 = [ab[k]['signal_db'] for k in ('B1', 'B2', 'B3')]
    theory = DB(800 / 512)
    diffs = [a - b for a in a800 for b in b512]
    p3pdua = [d['conducted'][k]['signal_db'] for k in ('S4_BOOT01', 'S4_BOOT02')]
    p3pdua_noise = [d['conducted'][k]['noise_db'] for k in ('S4_BOOT01', 'S4_BOOT02')]
    ota = {k: v['signal_db'] for k, v in d['ota'].items()}
    ota_noise = [v['noise_db'] for v in d['ota'].values()]
    ota_main = [v for k, v in ota.items() if 'book' not in k]
    book = [v for k, v in ota.items() if 'book' in k]

    # In-range Vref-800 level predicted from the Vref-512 runs (same card, same 10 dB path, AGC in range at 512).
    pred800 = [b + theory for b in b512]
    deficit_p3pdua = [pr - m for pr in pred800 for m in p3pdua]
    g_cond = [CAP * 10 ** (max(x, 0.0) / 20) for x in deficit_p3pdua]
    ota_below_inrange = [pr - o for pr in pred800 for o in ota_main]
    ota_below_same_boot = [c - o for c in p3pdua for o in ota_main]
    g_ota = [CAP * 10 ** ((pr - o) / 20) for pr in pred800 for o in ota_main]
    pss_ota = [RMS_AT_VREF800 * 10 ** (-x / 20) for x in ota_below_inrange + ota_below_same_boot]
    pss_book = [RMS_AT_VREF800 * 10 ** (-(pr - b) / 20) for pr in pred800 for b in book] + \
               [RMS_AT_VREF800 * 10 ** (-(c - b) / 20) for c in p3pdua for b in book]
    loss_05m = DB(50 / 13)

    def margin(codes):
        return [DB(min(codes) / FAIL_HI), DB(max(codes) / FAIL_LO)]

    def capped(codes, cap, extra=1.0):
        """PSS entry if the ceiling becomes `cap` (and/or a pre-AGC digital gain `extra`)."""
        out = []
        for c in codes:
            need = RMS_AT_VREF800 / c * CAP          # gain needed to reach Vref with the present input
            out.append(RMS_AT_VREF800 * min(1.0, cap * extra / need))
        return out

    scen = {}
    for name, codes in (('ota_13cm', pss_ota), ('book', pss_book),
                        ('ota_0p5m', [c * 10 ** (-loss_05m / 20) for c in pss_ota])):
        row = {'now_codes': rng(codes), 'now_margin_db': margin(codes)}
        q = capped(codes, CAP, QMC_MAX)
        row['qmc_x2_codes'] = rng(q)
        row['qmc_x2_margin_db'] = margin(q)
        for cap in (16, 32, 64, 128, 256):
            c = capped(codes, cap)
            row[f'cap_{cap}_codes'] = rng(c)
            row[f'cap_{cap}_margin_db'] = margin(c)
        row['required_gain'] = rng([RMS_AT_VREF800 / c * CAP for c in codes])
        scen[name] = row

    # P3PD (pre-fix) magnitude for a quotient just above 8: signed 12-bit reinterpretation.
    def p3pd_gain(q):
        if (q >> 8) > 8:
            q = 8 << 8
        g = q & 0xFFF
        return (g - 4096 if g >= 2048 else g) / 256

    result = dict(
        schema='AGC_GAIN_SURVEY_ESTIMATE_V1',
        source=dict(path=str(SRC.relative_to(SUB)), sha256=hashlib.sha256(SRC.read_bytes()).hexdigest()),
        script=dict(path=str(Path(__file__).resolve().relative_to(SUB)),
                    sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
        constants=dict(cap=CAP, rms_at_vref800=RMS_AT_VREF800, fail_codes=[FAIL_LO, FAIL_HI], qmc_max=QMC_MAX,
                       loss_0p5m_db=loss_05m),
        vref_ab_20261203=dict(vref800_db=a800, vref512_db=b512, theory_db=theory, measured_diff_db=rng(diffs),
                              deficit_db=rng([theory - x for x in diffs])),
        conducted_p3pdua_20261210=dict(level_db=p3pdua, predicted_inrange_db=rng(pred800),
                                       deficit_db=rng(deficit_p3pdua), required_gain=rng(g_cond),
                                       noise_db=p3pdua_noise),
        ota=dict(level_db=ota, below_inrange_prediction_db=rng(ota_below_inrange),
                 below_same_boot_conducted_db=rng(ota_below_same_boot), required_gain=rng(g_ota),
                 required_gain_over_cap_db=rng([DB(g / CAP) for g in g_ota]), noise_db=rng(ota_noise)),
        scenarios=scen,
        p3pd_gain_examples={str(q): p3pd_gain(q) for q in (2047, 2048, 2150, 2200, 2303, 2304, 4096)},
    )
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({k: result[k] for k in ('vref_ab_20261203', 'conducted_p3pdua_20261210', 'ota')}, indent=1))
    print(json.dumps(scen, indent=1))


if __name__ == '__main__':
    main()
