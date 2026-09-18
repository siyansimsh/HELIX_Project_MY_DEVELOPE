#!/usr/bin/env bash
set -euo pipefail

# Host-only preparation for one future 2.4-GHz conducted source-faithful
# discriminator.  This wrapper deliberately has no live-execution mode.
# A later live command must be constructed only after separate user approval.

CAMPAIGN_ID="S01_2p4_rx6_source_faithful_startup_control"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/host_validation_20260902/${CAMPAIGN_ID}}"

SSB_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt"
TX_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt"
MAT_REFERENCE="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat"
WAVEFORM_CATALOG="${REPO_ROOT}/experiments/waveform_catalog.json"
POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split6.m"

FROZEN_RUNNER_SHA256="c698cdfaef567099be2970381936ece508b3984c6fe951bf22c0d619d483812a"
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

require_frozen_host_artifacts() {
    [[ -x "${RUNNER}" ]] || die "runner is not built or executable: ${RUNNER}"
    require_hash "runner" "${RUNNER}" "${FROZEN_RUNNER_SHA256}"
    require_hash "SSB waveform" "${SSB_WAVEFORM}" "${FROZEN_SSB_SHA256}"
    require_hash "TX waveform" "${TX_WAVEFORM}" "${FROZEN_TX_SHA256}"
    require_hash "MAT reference" "${MAT_REFERENCE}" "${FROZEN_MAT_SHA256}"
    require_hash "waveform catalog" "${WAVEFORM_CATALOG}" "${FROZEN_CATALOG_SHA256}"
    require_hash "post-decoder" "${POST_DECODER}" "${FROZEN_POST_DECODER_SHA256}"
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
    local phase="$1"
    require_frozen_host_artifacts
    COMMAND=(
        "${RUNNER}"
        --mode loopback
        --name "${CAMPAIGN_ID}_${phase}"
        --result-root "${RESULT_ROOT}"
        --ip 192.168.5.128
        --network-interface enp2s0
        --rf-profile 2p4-mfb
        --rf-environment conducted
        --rf-path-confirmed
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
        --ssb-post-load-settle-ms 10
        --initial-rx-settle-us 0
        --inter-packet-us 100
        --rfdc-program-passes 1
        --rfdc-settle-ms 0
        --allow-unverified-rfdc
        --realtime
        --source-faithful-2p4-order
        --udp-mss 8192
        --udp-ifg 819
        --radio-tx-mss 34359738367
        --radio-tx-ifg 0
        --tx-ifs 0
        --require-all-packets
        --runner-sha256 "${FROZEN_RUNNER_SHA256}"
        --ssb-sha256 "${FROZEN_SSB_SHA256}"
        --tx-sha256 "${FROZEN_TX_SHA256}"
        --mat-reference-sha256 "${FROZEN_MAT_SHA256}"
        --waveform-catalog-sha256 "${FROZEN_CATALOG_SHA256}"
        --post-decoder-sha256 "${FROZEN_POST_DECODER_SHA256}"
        --run-note "2.4GHz debug discriminator; source-faithful examples/loopback_test.cpp control order; SSB -> one set_freq_band -> 10ms guard -> RX-disabled warm-up -> continuous RX; no metadata, pre-arm, RX rearm, per-packet reconfiguration, or RTL/BOOT modification"
    )
}

MODE="${1:---dry-run}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"
        build_command "host_only"
        COMMAND+=(--dry-run)
        echo "[HOST-ONLY REVIEW] source-faithful 2.4 GHz command only; no RFSoC connection and no TX"
        print_command
        ;;
    --dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"
        build_command "host_only"
        COMMAND+=(--dry-run)
        echo "[HOST-ONLY] source-faithful 2.4 GHz validation; no RFSoC connection and no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-live)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-live"
        build_command "single20_pending_explicit_authorization"
        echo "[LIVE REVIEW ONLY] This command is not executed by this wrapper. A fresh BOOT identity, application-ready confirmation, path confirmation, and an explicit user authorization are required before any separate live action."
        print_command
        ;;
    *)
        die "unknown mode ${MODE}; use --print-dry-run, --dry-run, or --print-live (this wrapper intentionally has no execute-live mode)"
        ;;
esac
