"""runbooks/p3_p0/boot_gate.py with a selectable threshold profile (scripts/demo-day-joint --gate-profile).

    boot_gate_profile.py --gate-profile standard|weak-atten run|score ...   (then boot_gate.py's own arguments)

The original runbooks/p3_p0/boot_gate.py is loaded unchanged from its file (SHA-256 pinned below) and runs as
itself (its PROJECT, RUNBOOK and images.json resolve as before). Only two things differ:
  * LIMITS: the module's threshold dict is replaced by the chosen profile before anything runs;
      standard   = the original values (median steady pilot SNR >= 23 dB, every steady window EVM <= 10 %,
                   tap phase within +-20 deg), so a standard verdict is the original one;
      weak-atten = median steady pilot SNR >= 20 dB, every steady window EVM <= 14 %, tap phase within +-20 deg.
    Every other check (S4 transport, stamps, coverage, K1, identities) is the original code.
  * Every JSON it saves (BOOT_GATE.json of `run`, the --output of `score`) also carries gate_profile,
    gate_limits and gate_statistics. weak-atten records gate_statistics='SEPARATE_NOT_IN_STANDARD_BOOT_STATISTICS':
    its PASS/FAIL is not counted with the standard boot-gate statistics.
weak-atten is a temporary measure for a degraded 10 dB conducted attenuator (docs/DECISIONS.md, 2026-12-24);
with a normal attenuator use standard.
"""
import hashlib
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SUB = HERE.parents[1]
ORIGINAL = SUB / 'runbooks/p3_p0/boot_gate.py'
ORIGINAL_SHA256 = '64926cae383b5bb127a633b8edb629d5546e8c224346aec6cb73f6eab964d0be'
PROFILES = {
    'standard': dict(min_median_pilot_snr_db=23, max_evm_pct=10, max_abs_phase_deg=20),
    'weak-atten': dict(min_median_pilot_snr_db=20, max_evm_pct=14, max_abs_phase_deg=20),
}
STATISTICS = {'standard': 'STANDARD', 'weak-atten': 'SEPARATE_NOT_IN_STANDARD_BOOT_STATISTICS'}
TEXT = {'standard': 'standard（SNR 中位數 ≥ 23 dB、每窗 EVM ≤ 10%、相位 ±20°）',
        'weak-atten': 'weak-atten（SNR 中位數 ≥ 20 dB、每窗 EVM ≤ 14%、相位 ±20°；衰減器劣化時的臨時門檻，'
                      '不併入 standard 開機統計）'}


def load_gate(profile):
    """The original boot_gate module with LIMITS and save() set for this profile."""
    if profile not in PROFILES:
        raise ValueError('gate profile must be standard or weak-atten')
    if hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() != ORIGINAL_SHA256:
        raise ValueError('runbooks/p3_p0/boot_gate.py changed; review the profile wrapper first')
    spec = importlib.util.spec_from_file_location('boot_gate_original', ORIGINAL)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    if gate.LIMITS != PROFILES['standard']:
        raise ValueError('boot_gate.py LIMITS differ from the standard profile')
    gate.LIMITS = dict(PROFILES[profile])
    original_save = gate.save

    def save(path, result):
        return original_save(path, dict(result, gate_profile=profile, gate_limits=dict(PROFILES[profile]),
                                        gate_statistics=STATISTICS[profile]))
    gate.save = save
    return gate


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) < 2 or argv[0] != '--gate-profile':
        print('usage: boot_gate_profile.py --gate-profile standard|weak-atten run|score ...', file=sys.stderr)
        return 2
    gate = load_gate(argv[1])
    sys.argv = [str(ORIGINAL), *argv[2:]]
    return gate.main()


if __name__ == '__main__':
    sys.exit(main())
