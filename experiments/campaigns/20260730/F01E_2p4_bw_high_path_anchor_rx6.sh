#!/usr/bin/env bash
set -euo pipefail

CAMPAIGN_ID="F01E_2p4_bw_high_path_anchor_rx6"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260730/${CAMPAIGN_ID}}"

SSB_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt"
TX_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt"
MAT_REFERENCE="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat"
WAVEFORM_CATALOG="${REPO_ROOT}/experiments/waveform_catalog.json"
POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split6.m"

die() {
    echo "campaign error: $*" >&2
    exit 2
}

sha256_file() {
    local path="$1"
    [[ -f "${path}" ]] || die "required file does not exist: ${path}"
    sha256sum -- "${path}" | awk '{print $1}'
}

print_command() {
    local argument
    printf 'cd %q\n' "${REPO_ROOT}"
    for argument in "${COMMAND[@]}"; do
        printf '%q ' "${argument}"
    done
    printf '\n'
}

require_physical_attestations() {
    [[ "${HELIX_RF_PATH_CONFIRMED:-NO}" == "YES" ]] ||
        die "set HELIX_RF_PATH_CONFIRMED=YES after checking the OTA path"
    [[ "${HELIX_MFB_PATH_CONFIRMED:-NO}" == "YES" ]] ||
        die "set HELIX_MFB_PATH_CONFIRMED=YES after checking the XM655 MFB 1.6-3.1 GHz TX/RX ports"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] ||
        die "set HELIX_SD_INITIALIZATION=successful after observing UART"
    [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] ||
        die "set a non-empty HELIX_BOOT_SESSION_ID"
    [[ -n "${HELIX_RUN_NOTE:-}" ]] ||
        die "set HELIX_RUN_NOTE with port labels, antenna geometry, polarization, environment, and power-cycle state"
}

build_command() {
    local name="$1"
    local run_note="$2"
    local boot_session_id="$3"

    [[ -x "${RUNNER}" ]] || die "runner is not built or executable: ${RUNNER}"

    COMMAND=(
        "${RUNNER}"
        --mode loopback
        --name "${name}"
        --rf-profile 2p4-mfb
        --rf-environment controlled-indoor-ota
        --bandwidth high
        --rx-split 6
        --tx-split 7.2x
        --mod QPSK
        --n-re 145
        --code-rate 490/1024
        --packets 5
        --warmup-packets 1
        --initial-rx-settle-us 10000
        --expected-rx-bytes 2904
        --network-interface enp2s0
        --rfdc-program-passes 2
        --rfdc-settle-ms 100
        --run-note "${run_note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${POST_DECODER}")"
        --result-root "${RESULT_ROOT}"
        --require-all-packets
    )

    if [[ -n "${boot_session_id}" ]]; then
        COMMAND+=(--boot-session-id "${boot_session_id}")
    fi
    if [[ "${HELIX_FRESH_BOOT_CONFIRMED:-NO}" == "YES" ]]; then
        COMMAND+=(--fresh-boot-confirmed)
    fi
}

MODE="${1:---dry-run}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"
        build_command \
            "${CAMPAIGN_ID}_host_validation" \
            "HOST-ONLY F01E dry-run; no RFSoC connection and no TX" \
            ""
        COMMAND+=(--dry-run)
        echo "[HOST-ONLY REVIEW] F01E command only; nothing will execute"
        print_command
        ;;
    --dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"
        build_command \
            "${CAMPAIGN_ID}_host_validation" \
            "HOST-ONLY F01E dry-run; no RFSoC connection and no TX" \
            ""
        COMMAND+=(--dry-run)
        echo "[HOST-ONLY] F01E: no RFSoC connection; no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-pilot)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-pilot"
        build_command \
            "${CAMPAIGN_ID}_pilot1" \
            "${HELIX_RUN_NOTE:-REVIEW_REQUIRED}; operator SD initialization=${HELIX_SD_INITIALIZATION:-REVIEW_REQUIRED}" \
            "${HELIX_BOOT_SESSION_ID:-REVIEW_REQUIRED}"
        COMMAND+=(--rf-path-confirmed)
        echo "[LIVE F01E 5-PACKET PILOT REVIEW ONLY] command only; nothing will execute"
        print_command
        ;;
    --execute-pilot)
        [[ "$#" -eq 2 ]] ||
            die "pilot usage: $0 --execute-pilot ${CAMPAIGN_ID}"
        [[ "$2" == "${CAMPAIGN_ID}" ]] ||
            die "pilot guard token must exactly equal ${CAMPAIGN_ID}"
        require_physical_attestations
        build_command \
            "${CAMPAIGN_ID}_pilot1" \
            "${HELIX_RUN_NOTE}; operator SD initialization=successful" \
            "${HELIX_BOOT_SESSION_ID}"
        COMMAND+=(--rf-path-confirmed)
        echo "[LIVE TX] F01E: exactly 1 priming + at most 5 measured waveforms; no automatic follow-on"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    *)
        die "unknown mode ${MODE}; use --print-dry-run, --dry-run, --print-pilot, or --execute-pilot"
        ;;
esac
