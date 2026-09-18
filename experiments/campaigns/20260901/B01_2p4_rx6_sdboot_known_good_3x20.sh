#!/usr/bin/env bash
set -euo pipefail

# This is a new BOOT-controlled 2.4 GHz reference series.  It intentionally
# does not reuse R01/R1: R1's physical BOOT identity was not proven at the
# time of its live run.  B1/B2/B3 instead share the SD-card hash receipt made
# immediately before the board boot that starts this series.
#
# No RF/PHY/runtime control below differs from the archived 2026-08-18 RX6
# generic-runner contract.  The only additions are fail-closed provenance and
# authorization gates.  This 2.4 GHz series is a debug-reference exception;
# future experimental carrier work remains at 4.9 GHz.

CAMPAIGN_ID="B01_2p4_rx6_sdboot_known_good_3x20"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260901/${CAMPAIGN_ID}}"

REFERENCE_MANIFEST="${REPO_ROOT}/results/phase1_2_conducted_joint_sweep_20260718/20260818_234946_phase1_2_joint-sweep_p01_QPSK-n145-r490-TX7_2x_full_rep2_rf2400_rxSPLIT6_txSPLIT7_2x/manifest.json"
BOOT_RECEIPT="${REPO_ROOT}/results/host_validation_20260901/20260901_224518_sd_boot_known_good_receipt/boot_hash_receipt.json"
BOOT_RECEIPT_SHA256="6daf793156de967124d7e1645bd79b36c4549dff0198047db89ed7415b3b167f"
KNOWN_GOOD_BOOT_SHA256="0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c"

SSB_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt"
TX_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt"
MAT_REFERENCE="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat"
WAVEFORM_CATALOG="${REPO_ROOT}/experiments/waveform_catalog.json"
POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split6.m"

FROZEN_RUNNER_SHA256="5f29509217075646a897c57f072f8c7d331b3b04d0f9dfc029e01a10a0af5e5b"
FROZEN_SSB_SHA256="2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175"
FROZEN_TX_SHA256="fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c"
FROZEN_MAT_SHA256="8a371386b7c9e1258d751aedeb7b5a25ce4e886653f219aebc9b653379737262"
FROZEN_CATALOG_SHA256="2ce3e7ca5944324d1a3d18ec68896ef24f5cbde4a6324416d8d458442c09b4c2"
FROZEN_POST_DECODER_SHA256="a2eabdf22be6e8c6c00834832fce48df0c64354627a73b6f1929d84609fabb3a"

die() {
    echo "campaign error: $*" >&2
    exit 2
}

sha256_file() {
    local path="$1"
    [[ -f "${path}" ]] || die "required file does not exist: ${path}"
    sha256sum -- "${path}" | awk '{print $1}'
}

require_hash() {
    local label="$1"
    local path="$2"
    local expected="$3"
    local actual
    actual="$(sha256_file "${path}")"
    [[ "${actual}" == "${expected}" ]] ||
        die "${label} hash drift: expected ${expected}, got ${actual} (${path})"
}

validate_repeat() {
    case "$1" in
        B1|B2|B3) ;;
        *) die "repeat must be B1, B2, or B3" ;;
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

require_boot_receipt() {
    require_hash "BOOT receipt" "${BOOT_RECEIPT}" "${BOOT_RECEIPT_SHA256}"
    grep -Fq "\"active_boot_sha256\": \"${KNOWN_GOOD_BOOT_SHA256}\"" "${BOOT_RECEIPT}" ||
        die "BOOT receipt does not attest active ${KNOWN_GOOD_BOOT_SHA256}"
    grep -Fq "\"label\": \"HELIX_DIREC\"" "${BOOT_RECEIPT}" ||
        die "BOOT receipt does not attest HELIX_DIREC"
}

require_frozen_host_artifacts() {
    require_hash "runner" "${RUNNER}" "${FROZEN_RUNNER_SHA256}"
    require_hash "SSB waveform" "${SSB_WAVEFORM}" "${FROZEN_SSB_SHA256}"
    require_hash "TX waveform" "${TX_WAVEFORM}" "${FROZEN_TX_SHA256}"
    require_hash "MAT reference" "${MAT_REFERENCE}" "${FROZEN_MAT_SHA256}"
    require_hash "waveform catalog" "${WAVEFORM_CATALOG}" "${FROZEN_CATALOG_SHA256}"
    require_hash "post-decoder" "${POST_DECODER}" "${FROZEN_POST_DECODER_SHA256}"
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

    [[ -x "${RUNNER}" ]] || die "runner is not built or executable: ${RUNNER}"
    [[ -f "${REFERENCE_MANIFEST}" ]] ||
        die "archived 2026-08-18 reference manifest is missing: ${REFERENCE_MANIFEST}"
    require_boot_receipt
    require_frozen_host_artifacts

    # All runtime arguments are frozen to the R01 / historical generic-runner
    # resolved values.  Neither a boot-session identifier nor attenuator serial
    # is an experimental variable; the runner derives their canonical records.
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
        --runner-sha256 "${FROZEN_RUNNER_SHA256}"
        --ssb-sha256 "${FROZEN_SSB_SHA256}"
        --tx-sha256 "${FROZEN_TX_SHA256}"
        --mat-reference-sha256 "${FROZEN_MAT_SHA256}"
        --waveform-catalog-sha256 "${FROZEN_CATALOG_SHA256}"
        --post-decoder-sha256 "${FROZEN_POST_DECODER_SHA256}"
        --run-note "2.4GHz debug-reference exception; boot_control=SD receipt 20260901_224518 sha256=${BOOT_RECEIPT_SHA256}; active_boot_sha256=${KNOWN_GOOD_BOOT_SHA256}; same-SD insertion plus application-ready operator-observed; no fresh boot required per repeat; path=XM655 P0_228 -> DC block -> fixed 20 dB 50-ohm attenuator -> P0_226; baseline=generic-runner; direct_loopback_order=false; no metadata/prearm/rearm"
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

build_live_command() {
    build_command "$1" "live"
}

MODE="${1:---dry-run}"
REPEAT="${2:-B1}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 2 ]] || die "usage: $0 --print-dry-run B1|B2|B3"
        validate_repeat "${REPEAT}"
        build_dry_run_command "${REPEAT}"
        echo "[HOST-ONLY REVIEW] BOOT-controlled 2.4 GHz command only; no RFSoC connection and no TX"
        print_command
        ;;
    --dry-run)
        [[ "$#" -eq 2 ]] || die "usage: $0 --dry-run B1|B2|B3"
        validate_repeat "${REPEAT}"
        build_dry_run_command "${REPEAT}"
        echo "[HOST-ONLY] BOOT-controlled 2.4 GHz contract; no RFSoC connection and no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-preflight)
        [[ "$#" -eq 2 ]] || die "usage: $0 --print-preflight B1|B2|B3"
        validate_repeat "${REPEAT}"
        build_preflight_command "${REPEAT}"
        echo "[ZERO-TX PREFLIGHT REVIEW ONLY] command only; no waveform load and no TX"
        print_command
        ;;
    --execute-preflight)
        [[ "$#" -eq 3 ]] || die "usage: $0 --execute-preflight B1|B2|B3 ${CAMPAIGN_ID}"
        validate_repeat "${REPEAT}"
        [[ "$3" == "${CAMPAIGN_ID}" ]] ||
            die "preflight guard token must exactly equal ${CAMPAIGN_ID}"
        require_zero_tx_attestations
        build_preflight_command "${REPEAT}"
        echo "[ZERO-TX HARDWARE PREFLIGHT] RFDC/PL configuration and readback only; no waveform load and no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-live)
        [[ "$#" -eq 2 ]] || die "usage: $0 --print-live B1|B2|B3"
        validate_repeat "${REPEAT}"
        build_live_command "${REPEAT}"
        echo "[LIVE REVIEW ONLY] This prints the prospective 20-packet command but never executes it. A later explicit live-TX authorization is required."
        print_command
        ;;
    --execute-live)
        [[ "$#" -eq 3 ]] || die "usage: $0 --execute-live B1|B2|B3 ${CAMPAIGN_ID}"
        validate_repeat "${REPEAT}"
        [[ "$3" == "${CAMPAIGN_ID}" ]] ||
            die "live guard token must exactly equal ${CAMPAIGN_ID}"
        require_zero_tx_attestations
        require_live_authorization "${REPEAT}"
        build_live_command "${REPEAT}"
        echo "[LIVE TX] one RX-disabled warmup plus exactly 20 measured waveforms; no automatic follow-on repeat"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    *)
        die "unknown mode ${MODE}; use --print-dry-run, --dry-run, --print-preflight, --execute-preflight, --print-live, or --execute-live"
        ;;
esac
