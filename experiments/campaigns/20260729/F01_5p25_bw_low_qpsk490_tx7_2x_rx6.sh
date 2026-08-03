#!/usr/bin/env bash
set -euo pipefail

CAMPAIGN_ID="F01_5p25_bw_low_qpsk490_tx7_2x_rx6"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260729/${CAMPAIGN_ID}}"

PROFILE="${REPO_ROOT}/experiments/waveform_profiles/5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6.json"
SSB_WAVEFORM="${REPO_ROOT}/matlab/TX_data_BW_LOW_5P25/QPSK/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt"
TX_WAVEFORM="${REPO_ROOT}/matlab/TX_data_BW_LOW_5P25/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt"
MAT_REFERENCE="${REPO_ROOT}/matlab/TX_data_BW_LOW_5P25/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat"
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
        die "set HELIX_RF_PATH_CONFIRMED=YES after checking the declared OTA path"
    [[ "${HELIX_HFB_5TO6_PATH_CONFIRMED:-NO}" == "YES" ]] ||
        die "set HELIX_HFB_5TO6_PATH_CONFIRMED=YES after checking the physical XM655 HFB 5-6 GHz DAC/ADC ports"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] ||
        die "set HELIX_SD_INITIALIZATION=successful after observing the UART status"
    [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] ||
        die "set a non-empty HELIX_BOOT_SESSION_ID"
    [[ -n "${HELIX_RUN_NOTE:-}" ]] ||
        die "set HELIX_RUN_NOTE with antenna model, TX/RX polarization, spacing, orientation, exact physical port labels, environment, and power-cycle state"
}

build_base_command() {
    local name="$1"
    local run_note="$2"
    local boot_session_id="$3"

    [[ -x "${RUNNER}" ]] || die "runner is not built or executable: ${RUNNER}"

    COMMAND=(
        "${RUNNER}"
        --mode loopback
        --name "${name}"
        --rf-profile 5p25-hfb-5to6
        --rf-environment controlled-indoor-ota
        --bandwidth low
        --rx-split 6
        --tx-split 7.2x
        --mod QPSK
        --n-re 145
        --code-rate 490/1024
        --packets 5
        --expected-rx-bytes 2904
        --network-interface enp2s0
        --run-note "${run_note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --result-root "${RESULT_ROOT}"
    )

    if [[ -n "${boot_session_id}" ]]; then
        COMMAND+=(--boot-session-id "${boot_session_id}")
    fi
    if [[ "${HELIX_FRESH_BOOT_CONFIRMED:-NO}" == "YES" ]]; then
        COMMAND+=(--fresh-boot-confirmed)
    fi
}

add_profile_and_artifact_pins() {
    COMMAND+=(
        --waveform-profile "${PROFILE}"
        --waveform-profile-sha256 "$(sha256_file "${PROFILE}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${POST_DECODER}")"
    )
}

add_physical_gates() {
    COMMAND+=(
        --rf-path-confirmed
        --hfb-5to6-path-confirmed
    )
}

build_dry_run_command() {
    build_base_command \
        "${CAMPAIGN_ID}_host_validation" \
        "HOST-ONLY 5.25 GHz dry-run; physical setup and boot state are not asserted; RFSoC connection and TX are forbidden" \
        ""
    COMMAND+=(--warmup-packets 1 --initial-rx-settle-us 10000)
    add_profile_and_artifact_pins
    COMMAND+=(--require-all-packets --dry-run)
}

build_preflight_command() {
    build_base_command \
        "${CAMPAIGN_ID}_zero_tx_preflight" \
        "${HELIX_RUN_NOTE:-REVIEW_REQUIRED_antenna_geometry_exact_HFB_5to6_port_labels_environment_and_power_cycle_state}; operator SD initialization=${HELIX_SD_INITIALIZATION:-REVIEW_REQUIRED}" \
        "${HELIX_BOOT_SESSION_ID:-REVIEW_REQUIRED_boot_session_id}"
    add_physical_gates
    COMMAND+=(--preflight-only)
}

build_pilot_command() {
    build_base_command \
        "${CAMPAIGN_ID}_pilot1" \
        "${HELIX_RUN_NOTE:-REVIEW_REQUIRED_antenna_geometry_exact_HFB_5to6_port_labels_environment_and_power_cycle_state}; operator SD initialization=${HELIX_SD_INITIALIZATION:-REVIEW_REQUIRED}" \
        "${HELIX_BOOT_SESSION_ID:-REVIEW_REQUIRED_boot_session_id}"
    COMMAND+=(--warmup-packets 1 --initial-rx-settle-us 10000)
    add_physical_gates
    add_profile_and_artifact_pins
    COMMAND+=(--require-all-packets)
}

MODE="${1:---dry-run}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"
        build_dry_run_command
        echo "[HOST-ONLY REVIEW] 5.25 GHz dry-run command only; nothing will execute"
        print_command
        ;;
    --dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"
        build_dry_run_command
        echo "[HOST-ONLY] ${CAMPAIGN_ID}: no RFSoC connection; no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-preflight)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-preflight"
        build_preflight_command
        echo "[ZERO-TX PREFLIGHT REVIEW ONLY] command only; nothing will execute"
        print_command
        ;;
    --execute-preflight)
        [[ "$#" -eq 2 ]] ||
            die "preflight usage: $0 --execute-preflight ${CAMPAIGN_ID}"
        [[ "$2" == "${CAMPAIGN_ID}" ]] ||
            die "preflight guard token must exactly equal ${CAMPAIGN_ID}"
        require_physical_attestations
        build_preflight_command
        echo "[ZERO-TX HARDWARE PREFLIGHT] no SSB load; no TX waveform load; zero transmitted waveforms"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-pilot)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-pilot"
        build_pilot_command
        echo "[LIVE 5-PACKET PILOT REVIEW ONLY] command only; nothing will execute"
        print_command
        ;;
    --execute-pilot)
        [[ "$#" -eq 2 ]] ||
            die "pilot usage: $0 --execute-pilot ${CAMPAIGN_ID}"
        [[ "$2" == "${CAMPAIGN_ID}" ]] ||
            die "pilot guard token must exactly equal ${CAMPAIGN_ID}"
        require_physical_attestations
        build_pilot_command
        echo "[LIVE TX] ${CAMPAIGN_ID}: maximum 1 priming + 5 measured waveforms; no automatic follow-on"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    *)
        die "unknown mode ${MODE}; use --print-dry-run, --dry-run, --print-preflight, --execute-preflight ${CAMPAIGN_ID}, --print-pilot, or --execute-pilot ${CAMPAIGN_ID}"
        ;;
esac
