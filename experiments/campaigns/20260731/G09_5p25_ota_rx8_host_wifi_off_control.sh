#!/usr/bin/env bash
set -euo pipefail

# G09 isolates only the host PC Wi-Fi transmitter.  The nearby router 5 GHz
# radio intentionally remains active for other lab users, so this is not a
# router-off or interference-free campaign.
CAMPAIGN_ID="G09_5p25_ota_rx8_host_wifi_off_control"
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
print_command() { local arg; printf 'cd %q\n' "${REPO_ROOT}"; for arg in "${COMMAND[@]}"; do printf '%q ' "${arg}"; done; printf '\n'; }

require_attestations() {
    [[ "${HELIX_RF_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_RF_PATH_CONFIRMED=YES after checking the OTA antenna path"
    [[ "${HELIX_HFB_5TO6_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_HFB_5TO6_PATH_CONFIRMED=YES after checking HFB_DAC_02 and SHFB_ADC_01"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] || die "set HELIX_SD_INITIALIZATION=successful after observing UART"
    [[ "${HELIX_HOST_WIFI_STATE:-}" == "OFF" ]] || die "set HELIX_HOST_WIFI_STATE=OFF only after confirming the host Wi-Fi radio is disabled"
    [[ "${HELIX_ROUTER_5GHZ_STATE:-}" == "ACTIVE" ]] || die "set HELIX_ROUTER_5GHZ_STATE=ACTIVE to record the nearby router confounder"
    [[ "${HELIX_ROUTE_CHECKED:-NO}" == "YES" ]] || die "set HELIX_ROUTE_CHECKED=YES after confirming RFSoC uses enp2s0 and Internet uses enp131s0"
    [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] || die "set a non-empty HELIX_BOOT_SESSION_ID"
    [[ -n "${HELIX_RUN_NOTE:-}" ]] || die "set HELIX_RUN_NOTE with antenna geometry, HFB endpoints, no attenuator, and power-cycle state"
}

build_command() {
    local name="$1" note="$2" boot_id="$3"
    [[ -x "${RUNNER}" ]] || die "runner is not executable: ${RUNNER}"
    [[ -f "${ANALYZER}" ]] || die "RX8 analyzer is missing: ${ANALYZER}"
    COMMAND=(
        "${RUNNER}" --mode loopback --name "${name}"
        --rf-profile 5p25-hfb-5to6 --rf-environment controlled-indoor-ota
        --bandwidth high --rx-split 8 --tx-split 7.2x
        --mod QPSK --n-re 145 --code-rate 490/1024 --packets 5 --warmup-packets 1
        --ssb-post-load-settle-ms 10 --initial-rx-settle-us 0 --inter-packet-us 100
        --rfdc-program-passes 2 --rfdc-settle-ms 100 --realtime --direct-loopback-order
        --expected-rx-bytes 123792 --network-interface enp2s0 --run-note "${note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${WAVEFORM_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${ANALYZER}")"
        --result-root "${RESULT_ROOT}" --require-all-packets
    )
    if [[ -n "${boot_id}" ]]; then COMMAND+=(--boot-session-id "${boot_id}"); fi
}

network_note() { printf 'host_wifi=%s; router_5ghz=%s; Internet=enp131s0; RFSoC=enp2s0' "${HELIX_HOST_WIFI_STATE:-UNATTESTED}" "${HELIX_ROUTER_5GHZ_STATE:-UNATTESTED}"; }
build_dry_run() { build_command "${CAMPAIGN_ID}_host_validation" "HOST-ONLY G09 validation; $(network_note); no RFSoC connection and no TX" ""; COMMAND+=(--dry-run); }
build_preflight() { build_command "${CAMPAIGN_ID}_zero_tx_preflight" "${HELIX_RUN_NOTE:-OPERATOR_NOTE_REQUIRED}; $(network_note); G09 zero-TX preflight; SD initialization=successful" "${HELIX_BOOT_SESSION_ID:-OPERATOR_BOOT_SESSION_ID_REQUIRED}"; COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed --preflight-only); }
build_pilot() { build_command "${CAMPAIGN_ID}_pilot1" "${HELIX_RUN_NOTE:-OPERATOR_NOTE_REQUIRED}; $(network_note); G09 1 priming + 5 RX8 visibility attempts; router remains active; SD initialization=successful" "${HELIX_BOOT_SESSION_ID:-OPERATOR_BOOT_SESSION_ID_REQUIRED}"; COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed); }
latest_result_dir() { local latest; latest="$(find "${RESULT_ROOT}" -mindepth 2 -maxdepth 2 -name manifest.json -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -n 1 | cut -d' ' -f2-)"; [[ -n "${latest}" ]] || die "runner did not create a result manifest under ${RESULT_ROOT}"; printf '%s\n' "${latest}"; }

MODE="${1:---dry-run}"
case "${MODE}" in
    --print-dry-run) [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"; build_dry_run; echo "[HOST-ONLY REVIEW] G09 command only; nothing will execute"; print_command ;;
    --dry-run) [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"; build_dry_run; echo "[HOST-ONLY] G09: no RFSoC connection; no TX"; print_command; cd -- "${REPO_ROOT}"; exec "${COMMAND[@]}" ;;
    --print-preflight) [[ "$#" -eq 1 ]] || die "usage: $0 --print-preflight"; build_preflight; echo "[ZERO-TX G09 PREFLIGHT REVIEW ONLY] command only; nothing will execute"; print_command ;;
    --execute-preflight) [[ "$#" -eq 2 && "$2" == "${CAMPAIGN_ID}" ]] || die "usage: $0 --execute-preflight ${CAMPAIGN_ID}"; require_attestations; build_preflight; echo "[ZERO-TX HARDWARE PREFLIGHT] G09: configure/readback only; no waveform load and no TX"; print_command; cd -- "${REPO_ROOT}"; exec "${COMMAND[@]}" ;;
    --print-pilot) [[ "$#" -eq 1 ]] || die "usage: $0 --print-pilot"; build_pilot; echo "[LIVE G09 HOST-WIFI-OFF CONTROL REVIEW ONLY] command only; nothing will execute"; print_command ;;
    --execute-pilot)
        [[ "$#" -eq 2 && "$2" == "${CAMPAIGN_ID}" ]] || die "usage: $0 --execute-pilot ${CAMPAIGN_ID}"; require_attestations; build_pilot
        echo "[LIVE TX] G09: exactly 1 priming + 5 RX8 OTA attempts; host Wi-Fi OFF, router 5 GHz ACTIVE; no automatic follow-on"; print_command
        cd -- "${REPO_ROOT}"; set +e; "${COMMAND[@]}"; runner_status=$?; set -e; result_dir="$(latest_result_dir)"
        transmitted_waveforms="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["capture"].get("transmitted_waveforms", 0))' "${result_dir}/manifest.json")"
        if [[ "${runner_status}" -ne 0 && "${transmitted_waveforms}" -eq 0 ]]; then
            echo "[STOP] Runner failed before any waveform transmission; RX8 visibility analysis is not applicable."
            exit "${runner_status}"
        fi
        echo "[HOST-ONLY ANALYSIS] ${ANALYZER} ${result_dir}"; python3 "${ANALYZER}" "${result_dir}"; analyzer_status=$?
        [[ "${analyzer_status}" -eq 0 ]] || exit "${analyzer_status}"; exit "${runner_status}" ;;
    --analyze) [[ "$#" -eq 2 ]] || die "usage: $0 --analyze RESULT_DIR"; cd -- "${REPO_ROOT}"; exec python3 "${ANALYZER}" "$2" ;;
    *) die "use --print-dry-run, --dry-run, --print-preflight, --execute-preflight ${CAMPAIGN_ID}, --print-pilot, --execute-pilot ${CAMPAIGN_ID}, or --analyze RESULT_DIR" ;;
esac
