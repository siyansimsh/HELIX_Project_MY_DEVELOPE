#!/usr/bin/env bash
set -euo pipefail

# This campaign is a runtime-control reproduction of the 2026-08-18 RX6
# conducted 3x20 experiment.  It intentionally does NOT use
# --direct-loopback-order: the archived manifests show that direct order was
# false in the original experiment.
#
# Safety contract:
#   * --dry-run is host-only.
#   * --execute-preflight performs configuration/readback only, never TX.
#   * --execute-live is guarded by the exact campaign/repeat authorization
#     token and is unavailable without a separate explicit authorization after
#     a passing zero-TX preflight.

CAMPAIGN_ID="R01_2p4_rx6_exact_20260818_runtime_repeat"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260901/${CAMPAIGN_ID}}"

REFERENCE_MANIFEST="${REPO_ROOT}/results/phase1_2_conducted_joint_sweep_20260718/20260818_234946_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep2_rf2400_rxSPLIT6_txSPLIT7_2x/manifest.json"
KNOWN_GOOD_BOOT_SHA256="0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c"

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

validate_repeat() {
    case "$1" in
        R1|R2|R3) ;;
        *) die "repeat must be R1, R2, or R3" ;;
    esac
}

print_command() {
    local argument
    printf 'cd %q\n' "${REPO_ROOT}"
    for argument in "${COMMAND[@]}"; do
        printf '%q ' "${argument}"
    done
    printf '\n'
}

require_zero_tx_attestations() {
    [[ "${HELIX_RF_PATH_CONFIRMED:-NO}" == "YES" ]] ||
        die "set HELIX_RF_PATH_CONFIRMED=YES after confirming XM655 P0_228 -> DC block -> fixed 20 dB / 50-ohm attenuator -> P0_226"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] ||
        die "set HELIX_SD_INITIALIZATION=successful after UART reaches application-ready"
}

require_live_authorization() {
    local repeat="$1"
    local expected_authorization="${CAMPAIGN_ID}:${repeat}"
    [[ "${HELIX_LIVE_TX_AUTHORIZATION:-}" == "${expected_authorization}" ]] ||
        die "live TX requires HELIX_LIVE_TX_AUTHORIZATION=${expected_authorization}; do not set it without a separate explicit authorization"
}

build_command() {
    local repeat="$1"
    local phase="$2"

    [[ -x "${RUNNER}" ]] ||
        die "runner is not built or executable: ${RUNNER}"
    [[ -f "${REFERENCE_MANIFEST}" ]] ||
        die "archived 2026-08-18 reference manifest is missing: ${REFERENCE_MANIFEST}"

    # All values below are pinned from the archived 8/18 generic-runner
    # manifest, including values that were defaults in the historical argv.
    # The runner auto-generates a per-run identity and the fixed 20 dB / 50-ohm
    # descriptor; neither is an experimental variable and no operator-supplied
    # boot-session ID or attenuator ID is required.
    COMMAND=(
        "${RUNNER}"
        --mode loopback
        --name "${CAMPAIGN_ID}_${repeat}_${phase}"
        --result-root "${RESULT_ROOT}"
        --ip 192.168.5.128
        --rf-profile 2p4-mfb
        --network-interface enp2s0
        --rf-path-confirmed
        --rf-environment conducted
        --attenuation-db 20
        --rx-split 6
        --tx-split 7.2x
        --expected-rx-bytes 2904
        --mod QPSK
        --n-re 145
        --code-rate 490/1024
        --bandwidth high
        --packets 20
        --warmup-packets 1
        --ssb-post-load-settle-ms 0
        --initial-rx-settle-us 0
        --rx-rearm-us 100
        --rx-visible-startup-packets 0
        --inter-packet-us 100
        --rfdc-program-passes 1
        --rfdc-settle-ms 10
        --udp-mss 8192
        --udp-ifg 819
        --radio-tx-mss 34359738367
        --radio-tx-ifg 0
        --tx-ifs 0
        --require-all-packets
        --boot-image-sha256 "${KNOWN_GOOD_BOOT_SHA256}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${POST_DECODER}")"
        --run-note "reference-reproduction; reference_manifest=20260818_234946_rep2; path=XM655 P0_228 -> DC block -> fixed 20 dB 50-ohm attenuator -> P0_226; baseline=generic-runner; direct_loopback_order=false; no metadata/prearm/rearm; identity and attenuator descriptor are runner-generated"
    )
}

build_dry_run_command() {
    build_command "$1" "host_only"
    COMMAND+=(--dry-run)
}

build_preflight_command() {
    build_command "$1" "zero_tx_preflight"
    COMMAND+=(--preflight-only)
}

build_live_review_command() {
    build_command "$1" "live_review_only"
}

MODE="${1:---dry-run}"
REPEAT="${2:-R1}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 2 ]] || die "usage: $0 --print-dry-run R1|R2|R3"
        validate_repeat "${REPEAT}"
        build_dry_run_command "${REPEAT}"
        echo "[HOST-ONLY REVIEW] exact 2026-08-18 runtime command only; no RFSoC connection and no TX"
        print_command
        ;;
    --dry-run)
        [[ "$#" -eq 2 ]] || die "usage: $0 --dry-run R1|R2|R3"
        validate_repeat "${REPEAT}"
        build_dry_run_command "${REPEAT}"
        echo "[HOST-ONLY] exact 2026-08-18 runtime contract; no RFSoC connection and no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-preflight)
        [[ "$#" -eq 2 ]] || die "usage: $0 --print-preflight R1|R2|R3"
        validate_repeat "${REPEAT}"
        build_preflight_command "${REPEAT}"
        echo "[ZERO-TX PREFLIGHT REVIEW ONLY] command only; no waveform load and no TX"
        print_command
        ;;
    --execute-preflight)
        [[ "$#" -eq 3 ]] || die "usage: $0 --execute-preflight R1|R2|R3 ${CAMPAIGN_ID}"
        validate_repeat "${REPEAT}"
        [[ "$3" == "${CAMPAIGN_ID}" ]] ||
            die "preflight guard token must exactly equal ${CAMPAIGN_ID}"
        require_zero_tx_attestations
        build_preflight_command "${REPEAT}"
        echo "[ZERO-TX HARDWARE PREFLIGHT] configuration/readback only; no waveform load and no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-live)
        [[ "$#" -eq 2 ]] || die "usage: $0 --print-live R1|R2|R3"
        validate_repeat "${REPEAT}"
        build_live_review_command "${REPEAT}"
        echo "[LIVE REVIEW ONLY] This prints the exact 20-packet command but never executes it. A later explicit live-TX authorization is required."
        print_command
        ;;
    --execute-live)
        [[ "$#" -eq 3 ]] || die "usage: $0 --execute-live R1|R2|R3 ${CAMPAIGN_ID}"
        validate_repeat "${REPEAT}"
        [[ "$3" == "${CAMPAIGN_ID}" ]] ||
            die "live guard token must exactly equal ${CAMPAIGN_ID}"
        require_zero_tx_attestations
        require_live_authorization "${REPEAT}"
        build_live_review_command "${REPEAT}"
        echo "[LIVE TX] exact 2026-08-18 runtime contract: one RX-disabled warmup plus exactly 20 measured waveforms; no automatic follow-on repeat"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    *)
        die "unknown mode ${MODE}; use --print-dry-run, --dry-run, --print-preflight, --execute-preflight, --print-live, or --execute-live"
        ;;
esac
