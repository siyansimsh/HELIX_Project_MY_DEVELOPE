#!/usr/bin/env bash
set -euo pipefail

# G07 is the conducted control for G06.  It preserves the exact 5.25 GHz
# high-mode TX7.2x/RX8 direct-order profile while changing only the confirmed
# physical path to HFB_DAC_02 -> 20 dB attenuator -> SHFB_ADC_01.
CAMPAIGN_ID="G07_5p25_conducted_rx8_raw_energy_control"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
ANALYZER="${REPO_ROOT}/scripts/analyze_rx8_visibility.py"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260731/${CAMPAIGN_ID}}"
DATA_DIR="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490"
SSB_WAVEFORM="${DATA_DIR}/slotFR2_CH1_SSB_TX1.txt"
TX_WAVEFORM="${DATA_DIR}/slotFR2_CH1_7.2x_TX1.txt"
MAT_REFERENCE="${DATA_DIR}/slotFR2_CH1_NRE145.mat"
WAVEFORM_CATALOG="${REPO_ROOT}/experiments/waveform_catalog.json"

die() { echo "campaign error: $*" >&2; exit 2; }
sha256_file() { [[ -f "$1" ]] || die "missing file: $1"; sha256sum -- "$1" | awk '{print $1}'; }

print_command() {
    local argument
    printf 'cd %q\n' "${REPO_ROOT}"
    for argument in "${COMMAND[@]}"; do printf '%q ' "${argument}"; done
    printf '\n'
}

require_conducted_attestations() {
    [[ "${HELIX_CONDUCTED_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_CONDUCTED_PATH_CONFIRMED=YES after checking the direct SMA path"
    [[ "${HELIX_HFB_5TO6_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_HFB_5TO6_PATH_CONFIRMED=YES after checking HFB_DAC_02 and SHFB_ADC_01"
    [[ "${HELIX_ATTENUATOR_DB:-}" == "20" ]] || die "G07 requires HELIX_ATTENUATOR_DB=20 to protect the ADC"
    [[ -n "${HELIX_ATTENUATOR_ID:-}" ]] || die "set HELIX_ATTENUATOR_ID; use operator-confirmed-20dB-unlabeled if no physical identifier exists"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] || die "set HELIX_SD_INITIALIZATION=successful after observing UART"
    [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] || die "set a non-empty HELIX_BOOT_SESSION_ID"
    [[ -n "${HELIX_RUN_NOTE:-}" ]] || die "set HELIX_RUN_NOTE with HFB_DAC_02 -> SMA -> 20 dB -> SMA -> SHFB_ADC_01 and power-cycle state"
}

build_command() {
    local name="$1" note="$2" boot_id="$3"
    [[ -x "${RUNNER}" ]] || die "runner is not executable: ${RUNNER}"
    [[ -f "${ANALYZER}" ]] || die "RX8 analyzer is missing: ${ANALYZER}"
    COMMAND=(
        "${RUNNER}" --mode loopback --name "${name}"
        --rf-profile 5p25-hfb-5to6 --rf-environment conducted --attenuation-db 20
        --bandwidth high --rx-split 8 --tx-split 7.2x
        --mod QPSK --n-re 145 --code-rate 490/1024
        --packets 5 --warmup-packets 1
        --ssb-post-load-settle-ms 10 --initial-rx-settle-us 0 --inter-packet-us 100
        --rfdc-program-passes 2 --rfdc-settle-ms 100 --realtime --direct-loopback-order
        --expected-rx-bytes 123792 --network-interface enp2s0
        --run-note "${note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${ANALYZER}")"
        --result-root "${RESULT_ROOT}" --require-all-packets
    )
    if [[ -n "${boot_id}" ]]; then COMMAND+=(--boot-session-id "${boot_id}"); fi
    if [[ "${HELIX_FRESH_BOOT_CONFIRMED:-NO}" == "YES" ]]; then COMMAND+=(--fresh-boot-confirmed); fi
}

build_dry_run() {
    build_command "${CAMPAIGN_ID}_host_validation" "HOST-ONLY G07 RX8 conducted control validation; no RFSoC connection and no TX" ""
    COMMAND+=(--dry-run)
}
build_preflight() {
    build_command "${CAMPAIGN_ID}_zero_tx_preflight" "${HELIX_RUN_NOTE:-OPERATOR_NOTE_REQUIRED}; attenuator_id=${HELIX_ATTENUATOR_ID:-OPERATOR_ATTENUATOR_ID_REQUIRED}; G07 zero-TX preflight; SD initialization=successful" "${HELIX_BOOT_SESSION_ID:-OPERATOR_BOOT_SESSION_ID_REQUIRED}"
    COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed --preflight-only)
}
build_pilot() {
    build_command "${CAMPAIGN_ID}_pilot1" "${HELIX_RUN_NOTE:-OPERATOR_NOTE_REQUIRED}; attenuator_id=${HELIX_ATTENUATOR_ID:-OPERATOR_ATTENUATOR_ID_REQUIRED}; G07 direct-order 1 priming + 5 RX8 conducted visibility packets; raw energy host-derived; SD initialization=successful" "${HELIX_BOOT_SESSION_ID:-OPERATOR_BOOT_SESSION_ID_REQUIRED}"
    COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed)
}

latest_result_dir() {
    local latest
    latest="$(find "${RESULT_ROOT}" -mindepth 2 -maxdepth 2 -name manifest.json -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -n 1 | cut -d' ' -f2-)"
    [[ -n "${latest}" ]] || die "runner did not create a result manifest under ${RESULT_ROOT}"
    printf '%s\n' "${latest}"
}

MODE="${1:---dry-run}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"; build_dry_run
        echo "[HOST-ONLY REVIEW] G07 command only; nothing will execute"; print_command ;;
    --dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"; build_dry_run
        echo "[HOST-ONLY] G07: no RFSoC connection; no TX"; print_command; cd -- "${REPO_ROOT}"; exec "${COMMAND[@]}" ;;
    --print-preflight)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-preflight"; build_preflight
        echo "[ZERO-TX G07 PREFLIGHT REVIEW ONLY] command only; nothing will execute"; print_command ;;
    --execute-preflight)
        [[ "$#" -eq 2 && "$2" == "${CAMPAIGN_ID}" ]] || die "usage: $0 --execute-preflight ${CAMPAIGN_ID}"
        require_conducted_attestations; build_preflight
        echo "[ZERO-TX HARDWARE PREFLIGHT] G07: configure/readback only; no waveform load and no TX"; print_command; cd -- "${REPO_ROOT}"; exec "${COMMAND[@]}" ;;
    --print-pilot)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-pilot"; build_pilot
        echo "[LIVE G07 RX8 CONDUCTED CONTROL REVIEW ONLY] command only; nothing will execute"; print_command ;;
    --execute-pilot)
        [[ "$#" -eq 2 && "$2" == "${CAMPAIGN_ID}" ]] || die "usage: $0 --execute-pilot ${CAMPAIGN_ID}"
        require_conducted_attestations; build_pilot
        echo "[LIVE TX] G07: exactly 1 priming + 5 RX8 conducted slot attempts; host raw-energy analysis follows once; no automatic follow-on"; print_command
        cd -- "${REPO_ROOT}"; set +e; "${COMMAND[@]}"; runner_status=$?; set -e
        result_dir="$(latest_result_dir)"; echo "[HOST-ONLY ANALYSIS] ${ANALYZER} ${result_dir}"
        python3 "${ANALYZER}" "${result_dir}"; analyzer_status=$?
        [[ "${analyzer_status}" -eq 0 ]] || exit "${analyzer_status}"; exit "${runner_status}" ;;
    --analyze)
        [[ "$#" -eq 2 ]] || die "usage: $0 --analyze RESULT_DIR"; cd -- "${REPO_ROOT}"; exec python3 "${ANALYZER}" "$2" ;;
    *) die "use --print-dry-run, --dry-run, --print-preflight, --execute-preflight ${CAMPAIGN_ID}, --print-pilot, --execute-pilot ${CAMPAIGN_ID}, or --analyze RESULT_DIR" ;;
esac
