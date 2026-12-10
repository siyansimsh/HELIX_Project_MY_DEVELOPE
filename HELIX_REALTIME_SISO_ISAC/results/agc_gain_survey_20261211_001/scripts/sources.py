"""Record the identity of every source read by the AGC gain survey (read-only)."""
import hashlib
import json
import subprocess
from pathlib import Path

SUB = Path(__file__).resolve().parents[3]
REPO = SUB.parent
GEN = ('results/p3p_build_001/HELIX_exact4900_bwlow_rx6_atomic_candidate_016/'
       'HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1')
PROJ = ('research/HELIX_RX72_IDLE_VALID_BOOT_CANDIDATE_BUILD_001/candidate/project/'
        'HELIX_exact4900_bwlow_rx6_atomic_candidate_016')
APP = ('research/HELIX_P3_INTEGRATED_BUILD_20261110_001/artifacts/boot_inputs/'
       'HELIX_freertos_directrf.75bc63fc1965874aa740148d979590cd50e8f08ba7aa13c81b4c556ab75e721b.elf')
FILES = {
    'agc_top_p3pdua': SUB / 'src/rtl/p3pdua/automatic_gain_control_v1_0.v',
    'agc_top_p3pd_parent': SUB / GEN / 'ipshared/7a09/src/automatic_gain_control_v1_0.v',
    'agc_estimator': SUB / GEN / 'ipshared/7a09/src/agc.v',
    'agc_axi': SUB / GEN / 'ipshared/7a09/src/agc_S00_AXI.v',
    'agc_divider_xci': REPO / PROJ / ('HELIX_exact4900_bwlow_rx6_atomic_candidate_016.gen/sources_1/bd/design_1/ip/'
                                      'design_1_automatic_gain_contr_0_0/src/div_gen_0/div_gen_0.xci'),
    'rfdc_xci': REPO / PROJ / ('HELIX_exact4900_bwlow_rx6_atomic_candidate_016.srcs/sources_1/bd/design_1/ip/'
                               'design_1_usp_rf_data_converter_0_0/design_1_usp_rf_data_converter_0_0.xci'),
    'p3_app_elf': REPO / APP,
    'app_source_reference': REPO / 'arm_baremetal_app/rfdc_driver.c',
    'host_radio_control': REPO / 'lib/radio_control.cpp',
    'ab_host_dsa_writer': SUB / 'results/p3_session_ab_002/host/p3p_radio_control.h',
    'dsa_provenance': SUB / 'results/p3pd_snr_pss_model_001/DSA_PROVENANCE.json',
    'levels': SUB / 'results/ota_next_20261210_001/LEVELS_AND_GAPS.json',
    'p3pdua_route': SUB / 'results/p3pduA_agc_fix_001/ROUTE.json',
    'p3pdua_agc_util': SUB / 'results/p3pduA_agc_fix_001/agc_util.rpt',
    'p3pdua_util': SUB / 'results/p3pduA_agc_fix_001/util.rpt',
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out = {k: dict(path=str(p.relative_to(REPO)), bytes=p.stat().st_size, sha256=sha(p)) for k, p in FILES.items()}
    od = '/home/lab609/Xilinx/2025.2/gnu/aarch64/lin/aarch64-linux/x86_64-petalinux-linux/usr/bin/aarch64-amd-linux/aarch64-amd-linux-objdump'
    dis = subprocess.run([od, '-d', str(FILES['p3_app_elf'])], capture_output=True, text=True, check=True).stdout
    calls = {}
    for fn in ('XRFdc_SetDSA', 'XRFdc_SetQMCSettings', 'XRFdc_SetDACVOP', 'XRFdc_SetDecimationFactor',
               'XRFdc_SetDither', 'XRFdc_SetCalibrationMode'):
        calls[fn] = sum(1 for l in dis.splitlines() if l.rstrip().endswith(f'<{fn}>') and '\tbl\t' in l)
    out['_app_call_sites'] = dict(tool=od, bl_count=calls)
    path = Path(__file__).resolve().parents[1] / 'SOURCES.json'
    path.write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(out['_app_call_sites'], indent=1))


if __name__ == '__main__':
    main()
