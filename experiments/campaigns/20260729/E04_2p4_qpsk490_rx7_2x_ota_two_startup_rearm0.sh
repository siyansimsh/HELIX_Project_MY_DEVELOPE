#!/usr/bin/env bash
set -euo pipefail

CAMPAIGN_ID="E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260729/${CAMPAIGN_ID}}"

SSB_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt"
TX_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt"
MAT_REFERENCE="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat"
WAVEFORM_CATALOG="${REPO_ROOT}/experiments/waveform_catalog.json"
POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split7_2x.m"
DECODER_SELF_TEST="${REPO_ROOT}/results/host_validation_20260722/20260722_214542_807_split7_2x_analyzer_selftest/self_test_summary.json"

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

build_command() {
    local run_note="$1"
    local boot_session_id="$2"

    [[ -x "${RUNNER}" ]] || die "runner is not built or executable: ${RUNNER}"

    COMMAND=(
        "${RUNNER}"
        --mode loopback
        --name "${CAMPAIGN_ID}"
        --rf-profile 2p4-mfb
        --rf-path-confirmed
        --rf-environment controlled-indoor-ota
        --bandwidth high
        --rx-split 7.2x
        --tx-split 7.2x
        --mod QPSK
        --n-re 145
        --code-rate 490/1024
        --warmup-packets 1
        --initial-rx-settle-us 10000
        --rx-visible-startup-packets 2
        --rearm-before-startup-acquisition
        --rearm-rx-per-packet
        --rearm-before-first-packet
        --rx-rearm-us 10000
        --packets 5
        --expected-rx-bytes 97440
        --require-all-packets
        --network-interface enp2s0
        --replicate-id rx7_2x_two_startup_rearm0_1
        --sequence-position 5
        --run-note "${run_note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${POST_DECODER}")"
        --decoder-self-test-sha256 "$(sha256_file "${DECODER_SELF_TEST}")"
        --result-root "${RESULT_ROOT}"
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
    --dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"
        build_command \
            "HOST-ONLY E04 two-startup/rearm0 dry-run; physical setup and boot state are not asserted; hardware connection and TX are forbidden" \
            ""
        COMMAND+=(--dry-run)
        echo "[HOST-ONLY] ${CAMPAIGN_ID}: dry-run; no RFSoC connection; no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"
        build_command \
            "HOST-ONLY E04 two-startup/rearm0 dry-run; physical setup and boot state are not asserted; hardware connection and TX are forbidden" \
            ""
        COMMAND+=(--dry-run)
        echo "[HOST-ONLY REVIEW] command only; nothing will execute"
        print_command
        ;;
    --print-live)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-live"
        build_command \
            "${HELIX_RUN_NOTE:-REVIEW_REQUIRED_actual_geometry_environment_E03R1_comparison_and_power_cycle_state}; operator SD initialization=${HELIX_SD_INITIALIZATION:-REVIEW_REQUIRED}" \
            "${HELIX_BOOT_SESSION_ID:-REVIEW_REQUIRED_boot_session_id}"
        echo "[LIVE TX REVIEW ONLY] command only; nothing will execute"
        print_command
        ;;
    --execute)
        [[ "$#" -eq 2 ]] ||
            die "live usage: $0 --execute ${CAMPAIGN_ID}"
        [[ "$2" == "${CAMPAIGN_ID}" ]] ||
            die "live guard token must exactly equal ${CAMPAIGN_ID}"
        [[ "${HELIX_RF_PATH_CONFIRMED:-NO}" == "YES" ]] ||
            die "set HELIX_RF_PATH_CONFIRMED=YES after checking the 2.4 GHz MFB OTA path"
        [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] ||
            die "set HELIX_SD_INITIALIZATION=successful after observing the UART status"
        [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] ||
            die "set a non-empty HELIX_BOOT_SESSION_ID"
        [[ -n "${HELIX_RUN_NOTE:-}" ]] ||
            die "set HELIX_RUN_NOTE with actual geometry, E03R1 comparison, environment, and power-cycle state"

        build_command \
            "${HELIX_RUN_NOTE}; operator SD initialization=successful" \
            "${HELIX_BOOT_SESSION_ID}"
        echo "[LIVE TX] ${CAMPAIGN_ID}: maximum 1 pre-RX priming + 2 RX-visible startup/discards + 5 measured waveforms"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    *)
        die "unknown mode ${MODE}; use --print-dry-run, --dry-run, --print-live, or --execute ${CAMPAIGN_ID}"
        ;;
esac
