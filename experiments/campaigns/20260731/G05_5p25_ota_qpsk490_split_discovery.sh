#!/usr/bin/env bash
set -euo pipefail

CAMPAIGN_ID="G05_5p25_ota_qpsk490_split_discovery"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260731/${CAMPAIGN_ID}}"
DATA_DIR="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490"
SSB_WAVEFORM="${DATA_DIR}/slotFR2_CH1_SSB_TX1.txt"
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

select_cell() {
    CELL="${1:-}"
    case "${CELL}" in
        S1_TX7_2X_RX6)
            TX_SPLIT="7.2x"; RX_SPLIT="6"; EXPECTED_BYTES=2904
            TX_WAVEFORM="${DATA_DIR}/slotFR2_CH1_7.2x_TX1.txt"
            POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split6.m"
            ;;
        S2_TX7_3_RX7_2X)
            TX_SPLIT="7.3"; RX_SPLIT="7.2x"; EXPECTED_BYTES=97440
            TX_WAVEFORM="${DATA_DIR}/slotFR2_CH1_7.3_TX1.txt"
            POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split7_2x.m"
            ;;
        S3_TX7_2_RX7_2X)
            TX_SPLIT="7.2"; RX_SPLIT="7.2x"; EXPECTED_BYTES=97440
            TX_WAVEFORM="${DATA_DIR}/slotFR2_CH1_7.2_TX1.txt"
            POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split7_2x.m"
            ;;
        S4_TX8_RX7_2X)
            TX_SPLIT="8"; RX_SPLIT="7.2x"; EXPECTED_BYTES=97440
            TX_WAVEFORM="${DATA_DIR}/slotFR2_CH1_8_TX1.txt"
            POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split7_2x.m"
            ;;
        *) die "cell must be S1_TX7_2X_RX6, S2_TX7_3_RX7_2X, S3_TX7_2_RX7_2X, or S4_TX8_RX7_2X" ;;
    esac
}

require_ota_attestations() {
    [[ "${HELIX_RF_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_RF_PATH_CONFIRMED=YES after checking the OTA antenna path"
    [[ "${HELIX_HFB_5TO6_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_HFB_5TO6_PATH_CONFIRMED=YES after checking HFB_DAC_02 and SHFB_ADC_01"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] || die "set HELIX_SD_INITIALIZATION=successful after observing UART"
    [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] || die "set a non-empty HELIX_BOOT_SESSION_ID"
    [[ -n "${HELIX_RUN_NOTE:-}" ]] || die "set HELIX_RUN_NOTE with OTA geometry and power-cycle state"
}

build_command() {
    local name="$1"; local note="$2"; local boot_id="$3"
    [[ -x "${RUNNER}" ]] || die "runner is not executable: ${RUNNER}"
    COMMAND=(
        "${RUNNER}" --mode loopback --name "${name}"
        --rf-profile 5p25-hfb-5to6 --rf-environment controlled-indoor-ota
        --bandwidth high --rx-split "${RX_SPLIT}" --tx-split "${TX_SPLIT}"
        --mod QPSK --n-re 145 --code-rate 490/1024
        --packets 5 --warmup-packets 1
        --ssb-post-load-settle-ms 10 --initial-rx-settle-us 0 --inter-packet-us 100
        --rfdc-program-passes 2 --rfdc-settle-ms 100 --realtime --direct-loopback-order
        --expected-rx-bytes "${EXPECTED_BYTES}" --network-interface enp2s0
        --run-note "${note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${POST_DECODER}")"
        --result-root "${RESULT_ROOT}" --require-all-packets
    )
    if [[ -n "${boot_id}" ]]; then
        COMMAND+=(--boot-session-id "${boot_id}")
    fi
    if [[ "${HELIX_FRESH_BOOT_CONFIRMED:-NO}" == "YES" ]]; then
        COMMAND+=(--fresh-boot-confirmed)
    fi
}

build_dry_run() {
    build_command "${CAMPAIGN_ID}_${CELL}_host_validation" "HOST-ONLY G05 ${CELL}; no RFSoC connection and no TX" ""
    COMMAND+=(--dry-run)
}
build_preflight() {
    build_command "${CAMPAIGN_ID}_${CELL}_zero_tx_preflight" "${HELIX_RUN_NOTE}; G05 ${CELL} zero-TX preflight; SD initialization=successful" "${HELIX_BOOT_SESSION_ID}"
    COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed --preflight-only)
}
build_pilot() {
    build_command "${CAMPAIGN_ID}_${CELL}_pilot1" "${HELIX_RUN_NOTE}; G05 ${CELL} OTA direct-order split-discovery pilot after PASS preflight; SD initialization=successful" "${HELIX_BOOT_SESSION_ID}"
    COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed)
}

MODE="${1:---dry-run}"; CELL="${2:-}"
case "${MODE}" in
    --print-cell)
        [[ "$#" -eq 2 ]] || die "usage: $0 --print-cell CELL"; select_cell "${CELL}"; build_pilot
        echo "[LIVE G05 ${CELL} REVIEW ONLY] command only; nothing will execute"; print_command ;;
    --dry-run)
        [[ "$#" -eq 2 ]] || die "usage: $0 --dry-run CELL"; select_cell "${CELL}"; build_dry_run
        echo "[HOST-ONLY] G05 ${CELL}: no RFSoC connection; no TX"; print_command; cd -- "${REPO_ROOT}"; exec "${COMMAND[@]}" ;;
    --execute-preflight)
        [[ "$#" -eq 3 && "$3" == "${CAMPAIGN_ID}" ]] || die "usage: $0 --execute-preflight CELL ${CAMPAIGN_ID}"
        select_cell "${CELL}"; require_ota_attestations; build_preflight
        echo "[ZERO-TX HARDWARE PREFLIGHT] G05 ${CELL}: configure/read back only; no waveform load and no TX"; print_command; cd -- "${REPO_ROOT}"; exec "${COMMAND[@]}" ;;
    --execute-cell)
        [[ "$#" -eq 3 && "$3" == "${CAMPAIGN_ID}" ]] || die "usage: $0 --execute-cell CELL ${CAMPAIGN_ID}"
        select_cell "${CELL}"; require_ota_attestations; build_pilot
        echo "[LIVE TX] G05 ${CELL}: exactly 1 priming + at most 5 OTA packets; no automatic next cell"; print_command; cd -- "${REPO_ROOT}"; exec "${COMMAND[@]}" ;;
    *) die "use --print-cell CELL, --dry-run CELL, --execute-preflight CELL ${CAMPAIGN_ID}, or --execute-cell CELL ${CAMPAIGN_ID}" ;;
esac
