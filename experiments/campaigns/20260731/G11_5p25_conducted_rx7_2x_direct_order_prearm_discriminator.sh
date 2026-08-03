#!/usr/bin/env bash
set -euo pipefail

# G11 keeps the proven G03 RF/PHY/waveform and direct-loopback initialization
# order.  Its only intentional control change is to arm the stream-manager RX
# transfer and wait 1 ms before each measured TX.  Collection does not issue a
# second triggerRX command.  This distinguishes a late host RX-arm race from a
# PSS/acquisition failure without changing RTL, firmware, BOOT or waveform.

CAMPAIGN_ID="G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260731/${CAMPAIGN_ID}}"

SSB_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt"
TX_WAVEFORM="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt"
MAT_REFERENCE="${REPO_ROOT}/matlab/TX_data/QPSK/N_RE_145_RATE_490/slotFR2_CH1_NRE145.mat"
WAVEFORM_CATALOG="${REPO_ROOT}/experiments/waveform_catalog.json"
POST_DECODER="${REPO_ROOT}/matlab/analyze_runner_split7_2x.m"
DECODER_SELF_TEST="${REPO_ROOT}/results/host_validation_20260722/20260722_214542_807_split7_2x_analyzer_selftest/self_test_summary.json"

die() { echo "campaign error: $*" >&2; exit 2; }
sha256_file() { [[ -f "$1" ]] || die "required file does not exist: $1"; sha256sum -- "$1" | awk '{print $1}'; }
print_command() { local item; printf 'cd %q\n' "${REPO_ROOT}"; for item in "${COMMAND[@]}"; do printf '%q ' "${item}"; done; printf '\n'; }

require_host_network() {
    ip link show enp2s0 | grep -qE 'mtu 9000 .*state UP' || die "enp2s0 must be UP with MTU 9000"
    ip route get 192.168.5.128 | grep -qE '192\.168\.5\.128 dev enp2s0 src 192\.168\.5\.1' ||
        die "RFSoC route must use enp2s0 src 192.168.5.1"
    local key
    for key in net.core.rmem_default net.core.rmem_max net.core.wmem_default net.core.wmem_max; do
        [[ "$(sysctl -n "${key}")" == "134217728" ]] || die "${key} must equal 134217728"
    done
}

require_live_attestations() {
    [[ "${HELIX_CONDUCTED_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_CONDUCTED_PATH_CONFIRMED=YES after checking the direct SMA path"
    [[ "${HELIX_HFB_5TO6_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_HFB_5TO6_PATH_CONFIRMED=YES after checking HFB_DAC_02 and SHFB_ADC_01"
    [[ "${HELIX_ANTENNAS_DISCONNECTED:-NO}" == "YES" ]] || die "set HELIX_ANTENNAS_DISCONNECTED=YES after removing antennas from both active HFB endpoints"
    [[ "${HELIX_ATTENUATOR_DB:-}" == "20" ]] || die "G11 requires HELIX_ATTENUATOR_DB=20 to protect the ADC"
    [[ -n "${HELIX_ATTENUATOR_ID:-}" ]] || die "set HELIX_ATTENUATOR_ID"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] || die "set HELIX_SD_INITIALIZATION=successful after observing UART"
    [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] || die "set HELIX_BOOT_SESSION_ID"
    [[ -n "${HELIX_RUN_NOTE:-}" ]] || die "set HELIX_RUN_NOTE with exact endpoints, cable/attenuator order, and power-cycle state"
    require_host_network
}

build_command() {
    local name="$1" note="$2" boot_id="$3"
    [[ -x "${RUNNER}" ]] || die "runner is not executable: ${RUNNER}"
    COMMAND=(
        "${RUNNER}"
        --mode loopback
        --name "${name}"
        --rf-profile 5p25-hfb-5to6
        --rf-environment conducted
        --attenuation-db 20
        --bandwidth high
        --rx-split 7.2x
        --tx-split 7.2x
        --mod QPSK
        --n-re 145
        --code-rate 490/1024
        --packets 5
        --warmup-packets 1
        --ssb-post-load-settle-ms 10
        --initial-rx-settle-us 0
        --inter-packet-us 100
        --rfdc-program-passes 2
        --rfdc-settle-ms 100
        --realtime
        --direct-loopback-order
        --arm-rx-before-tx
        --rx-prearm-settle-us 1000
        --expected-rx-bytes 97440
        --network-interface enp2s0
        --attenuator-id "${HELIX_ATTENUATOR_ID:-HOST_ONLY_20DB}"
        --run-note "${note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${POST_DECODER}")"
        --decoder-self-test-sha256 "$(sha256_file "${DECODER_SELF_TEST}")"
        --result-root "${RESULT_ROOT}"
        --require-all-packets
    )
    [[ -z "${boot_id}" ]] || COMMAND+=(--boot-session-id "${boot_id}")
    [[ "${HELIX_FRESH_BOOT_CONFIRMED:-NO}" != "YES" ]] || COMMAND+=(--fresh-boot-confirmed)
}

build_dry_run() {
    build_command "${CAMPAIGN_ID}_host_validation" \
        "HOST-ONLY G11 direct-order plus RX-prearm validation; no RFSoC connection and no TX" ""
    COMMAND+=(--dry-run)
}

build_preflight() {
    build_command "${CAMPAIGN_ID}_zero_tx_preflight" \
        "${HELIX_RUN_NOTE:-OPERATOR_NOTE_REQUIRED}; G11 zero-TX preflight; no waveform load and no TX" \
        "${HELIX_BOOT_SESSION_ID:-OPERATOR_BOOT_SESSION_ID_REQUIRED}"
    COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed --preflight-only)
}

build_live() {
    build_command "${CAMPAIGN_ID}_diagnostic1" \
        "${HELIX_RUN_NOTE:-OPERATOR_NOTE_REQUIRED}; G11 exact G03 direct-order profile with measured RX trigger acknowledged 1 ms before TX; 1 priming plus 5 measured grids; SD initialization=successful" \
        "${HELIX_BOOT_SESSION_ID:-OPERATOR_BOOT_SESSION_ID_REQUIRED}"
    COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed)
}

MODE="${1:---dry-run}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"
        build_dry_run
        echo "[HOST-ONLY REVIEW] G11 command only; nothing will execute"
        print_command
        ;;
    --dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"
        build_dry_run
        echo "[HOST-ONLY] G11: no RFSoC connection; no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-preflight)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-preflight"
        build_preflight
        echo "[ZERO-TX G11 PREFLIGHT REVIEW ONLY] command only; nothing will execute"
        print_command
        ;;
    --execute-preflight)
        [[ "$#" -eq 2 ]] || die "preflight usage: $0 --execute-preflight ${CAMPAIGN_ID}"
        [[ "$2" == "${CAMPAIGN_ID}" ]] || die "preflight guard token must exactly equal ${CAMPAIGN_ID}"
        require_live_attestations
        build_preflight
        echo "[ZERO-TX HARDWARE PREFLIGHT] G11: configure/read back only; no waveform load and no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-diagnostic)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-diagnostic"
        build_live
        echo "[LIVE G11 REVIEW ONLY] command only; nothing will execute"
        print_command
        ;;
    --execute-diagnostic)
        [[ "$#" -eq 2 ]] || die "diagnostic usage: $0 --execute-diagnostic ${CAMPAIGN_ID}"
        [[ "$2" == "${CAMPAIGN_ID}" ]] || die "diagnostic guard token must exactly equal ${CAMPAIGN_ID}"
        require_live_attestations
        build_live
        echo "[LIVE TX] G11: exactly 1 priming plus 5 measured RX7.2x grids; RX stream pre-armed 1 ms before every measured TX; no follow-on"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    *)
        die "unknown mode ${MODE}; use --print-dry-run, --dry-run, --print-preflight, --execute-preflight ${CAMPAIGN_ID}, --print-diagnostic, or --execute-diagnostic ${CAMPAIGN_ID}"
        ;;
esac
