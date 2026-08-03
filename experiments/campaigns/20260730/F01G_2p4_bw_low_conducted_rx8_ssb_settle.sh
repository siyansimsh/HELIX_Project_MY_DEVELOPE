#!/usr/bin/env bash
set -euo pipefail

# F01G is a single-packet, conducted BW-low RX8 control.  It changes only the
# host control ordering exposed by F01F: after the firmware has accepted the
# SSB upload, wait 20 ms before the first (RX-invisible) priming trigger.  The
# bare-metal loadSSB ACK precedes its receive/DMA work, whereas the original
# direct-loopback example naturally left a long RFDC-programming interval
# after its SSB upload.  This script does not change RTL, firmware, BOOT, RF
# path, waveform, or PHY parameters.

CAMPAIGN_ID="F01G_2p4_bw_low_conducted_rx8_ssb_settle"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260730/${CAMPAIGN_ID}}"

PROFILE="${REPO_ROOT}/experiments/waveform_profiles/2p4_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag.json"
SSB_WAVEFORM="${REPO_ROOT}/matlab/TX_data_BW_LOW_2P4/QPSK/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt"
TX_WAVEFORM="${REPO_ROOT}/matlab/TX_data_BW_LOW_2P4/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt"
MAT_REFERENCE="${REPO_ROOT}/matlab/TX_data_BW_LOW_2P4/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat"
WAVEFORM_CATALOG="${REPO_ROOT}/experiments/waveform_catalog.json"
POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split7_2x.m"

die() { echo "campaign error: $*" >&2; exit 2; }

sha256_file() {
    local path="$1"
    [[ -f "${path}" ]] || die "required file does not exist: ${path}"
    sha256sum -- "${path}" | awk '{print $1}'
}

print_command() {
    local argument
    printf 'cd %q\n' "${REPO_ROOT}"
    for argument in "${COMMAND[@]}"; do printf '%q ' "${argument}"; done
    printf '\n'
}

require_conducted_attestations() {
    [[ "${HELIX_CONDUCTED_PATH_CONFIRMED:-NO}" == "YES" ]] ||
        die "set HELIX_CONDUCTED_PATH_CONFIRMED=YES after connecting the direct SMA path"
    [[ "${HELIX_MFB_PATH_CONFIRMED:-NO}" == "YES" ]] ||
        die "set HELIX_MFB_PATH_CONFIRMED=YES after checking XM655 MFB TX/RX ports"
    [[ "${HELIX_ATTENUATOR_DB:-}" == "20" ]] ||
        die "F01G requires HELIX_ATTENUATOR_DB=20; protect the ADC with the confirmed 20 dB inline attenuator"
    [[ -n "${HELIX_ATTENUATOR_ID:-}" ]] || die "set HELIX_ATTENUATOR_ID"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] ||
        die "set HELIX_SD_INITIALIZATION=successful after observing UART"
    [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] || die "set HELIX_BOOT_SESSION_ID"
    [[ -n "${HELIX_RUN_NOTE:-}" ]] || die "set HELIX_RUN_NOTE"
}

build_command() {
    local name="$1" note="$2" boot_session_id="$3"
    [[ -x "${RUNNER}" ]] || die "runner is not built or executable: ${RUNNER}"
    COMMAND=(
        "${RUNNER}"
        --mode loopback
        --name "${name}"
        --rf-profile 2p4-mfb
        --rf-environment conducted
        --attenuation-db 20
        --bandwidth low
        --rx-split 8
        --tx-split 7.2x
        --mod QPSK
        --n-re 145
        --code-rate 490/1024
        --packets 1
        --warmup-packets 1
        --ssb-post-load-settle-ms 20
        --initial-rx-settle-us 0
        --expected-rx-bytes 123792
        --network-interface enp2s0
        --rfdc-program-passes 2
        --rfdc-settle-ms 100
        --waveform-profile "${PROFILE}"
        --waveform-profile-sha256 "$(sha256_file "${PROFILE}")"
        --run-note "${note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${POST_DECODER}")"
        --result-root "${RESULT_ROOT}"
        --require-all-packets
    )
    [[ -z "${boot_session_id}" ]] || COMMAND+=(--boot-session-id "${boot_session_id}")
    [[ "${HELIX_FRESH_BOOT_CONFIRMED:-NO}" != "YES" ]] || COMMAND+=(--fresh-boot-confirmed)
}

MODE="${1:---dry-run}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"
        build_command "${CAMPAIGN_ID}_host_validation" \
            "HOST-ONLY F01G command review; no RFSoC connection and no TX" ""
        COMMAND+=(--dry-run)
        echo "[HOST-ONLY REVIEW] F01G command only; no RFSoC connection and no TX"
        print_command
        ;;
    --dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"
        build_command "${CAMPAIGN_ID}_host_validation" \
            "HOST-ONLY F01G dry-run; no RFSoC connection and no TX" ""
        COMMAND+=(--dry-run)
        echo "[HOST-ONLY] F01G: no RFSoC connection; no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-diagnostic)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-diagnostic"
        build_command "${CAMPAIGN_ID}_diagnostic1" "REVIEW_REQUIRED" \
            "${HELIX_BOOT_SESSION_ID:-REVIEW_REQUIRED}"
        COMMAND+=(--rf-path-confirmed)
        echo "[LIVE F01G REVIEW ONLY] command only; nothing will execute"
        print_command
        ;;
    --execute-diagnostic)
        [[ "$#" -eq 2 ]] || die "diagnostic usage: $0 --execute-diagnostic ${CAMPAIGN_ID}"
        [[ "$2" == "${CAMPAIGN_ID}" ]] || die "diagnostic guard token must exactly equal ${CAMPAIGN_ID}"
        require_conducted_attestations
        build_command "${CAMPAIGN_ID}_diagnostic1" \
            "${HELIX_RUN_NOTE}; F01G 20 ms SSB-post-load guard before priming; direct-loopback-style no post-enable wait; attenuator_id=${HELIX_ATTENUATOR_ID}; operator SD initialization=successful" \
            "${HELIX_BOOT_SESSION_ID}"
        COMMAND+=(--rf-path-confirmed)
        echo "[LIVE TX] F01G: exactly 20 ms SSB guard + 1 priming + 1 RX8 diagnostic; no automatic follow-on"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    *) die "unknown mode ${MODE}; use --print-dry-run, --dry-run, --print-diagnostic, or --execute-diagnostic" ;;
esac
