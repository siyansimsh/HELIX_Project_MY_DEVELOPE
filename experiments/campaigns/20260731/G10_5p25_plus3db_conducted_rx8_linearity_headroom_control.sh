#!/usr/bin/env bash
set -euo pipefail

# G10 is a bounded same-session pair.  Cell A uses the immutable nominal
# waveform tree; cell B uses independently generated +3 dB SSB and TX7.2x
# artifacts.  No OTA command exists in this campaign.
CAMPAIGN_ID="G10_5p25_plus3db_conducted_rx8_linearity_headroom_control"
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd)"
RUNNER="${HELIX_RUNNER:-${REPO_ROOT}/build/experiment_runner}"
RX8_ANALYZER="${REPO_ROOT}/scripts/analyze_rx8_visibility.py"
PAIR_ANALYZER="${REPO_ROOT}/scripts/analyze_rx8_linearity_pair.py"
ARTIFACT_BUILDER="${REPO_ROOT}/scripts/build_plus3db_waveform_diagnostic.py"
RESULT_ROOT="${HELIX_RESULT_ROOT:-${REPO_ROOT}/results/operator_campaigns/20260731/${CAMPAIGN_ID}}"
NOMINAL_ROOT="${REPO_ROOT}/matlab/TX_data"
BOOSTED_ROOT="${REPO_ROOT}/matlab/TX_data_DIAGNOSTIC_PLUS3DB"
PROFILE_RELATIVE="QPSK/N_RE_145_RATE_490"
MAT_REFERENCE_NAME="slotFR2_CH1_NRE145.mat"
SSB_NAME="slotFR2_CH1_SSB_TX1.txt"
TX_NAME="slotFR2_CH1_7.2x_TX1.txt"
NOMINAL_CATALOG="${REPO_ROOT}/experiments/waveform_catalog.json"
BOOSTED_CATALOG="${REPO_ROOT}/experiments/waveform_catalogs/5p25_qpsk_n145_r490_bw_high_tx7_2x_rx8_plus3db.json"

die() { echo "campaign error: $*" >&2; exit 2; }
sha256_file() { [[ -f "$1" ]] || die "missing file: $1"; sha256sum -- "$1" | awk '{print $1}'; }
print_command() { local item; printf 'cd %q\n' "${REPO_ROOT}"; for item in "${COMMAND[@]}"; do printf '%q ' "${item}"; done; printf '\n'; }

validate_artifacts() {
    python3 "${ARTIFACT_BUILDER}" --check
}

require_host_network() {
    ip link show enp2s0 | grep -qE 'mtu 9000 .*state UP' || die "enp2s0 must be UP with MTU 9000"
    ip route get 192.168.5.128 | grep -qE '192\.168\.5\.128 dev enp2s0 src 192\.168\.5\.1' || die "RFSoC route must use enp2s0 src 192.168.5.1"
    local key
    for key in net.core.rmem_default net.core.rmem_max net.core.wmem_default net.core.wmem_max; do
        [[ "$(sysctl -n "${key}")" == "134217728" ]] || die "${key} must equal 134217728"
    done
}

require_conducted_attestations() {
    [[ "${HELIX_CONDUCTED_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_CONDUCTED_PATH_CONFIRMED=YES after checking the direct SMA path"
    [[ "${HELIX_HFB_5TO6_PATH_CONFIRMED:-NO}" == "YES" ]] || die "set HELIX_HFB_5TO6_PATH_CONFIRMED=YES after checking HFB_DAC_02 and SHFB_ADC_01"
    [[ "${HELIX_ANTENNAS_DISCONNECTED:-NO}" == "YES" ]] || die "set HELIX_ANTENNAS_DISCONNECTED=YES only after removing both antennas from the active HFB endpoints"
    [[ "${HELIX_ATTENUATOR_DB:-}" == "20" ]] || die "G10 requires HELIX_ATTENUATOR_DB=20 to protect the ADC"
    [[ -n "${HELIX_ATTENUATOR_ID:-}" ]] || die "set HELIX_ATTENUATOR_ID; use operator-confirmed-20dB-unlabeled if needed"
    [[ "${HELIX_SD_INITIALIZATION:-}" == "successful" ]] || die "set HELIX_SD_INITIALIZATION=successful after observing UART"
    [[ -n "${HELIX_BOOT_SESSION_ID:-}" ]] || die "set a non-empty HELIX_BOOT_SESSION_ID"
    [[ -n "${HELIX_RUN_NOTE:-}" ]] || die "set HELIX_RUN_NOTE with exact HFB endpoints, cable/attenuator order, and power-cycle state"
    [[ "${HELIX_NO_HARDWARE_CHANGE_BETWEEN_CELLS:-NO}" == "YES" ]] || die "set HELIX_NO_HARDWARE_CHANGE_BETWEEN_CELLS=YES only if the pair will run without touching the RF path"
    require_host_network
    validate_artifacts
}

select_artifacts() {
    local cell="$1"
    case "${cell}" in
        nominal)
            TX_DATA_ROOT="${NOMINAL_ROOT}"
            CELL_CATALOG="${NOMINAL_CATALOG}"
            CELL_LABEL="NOMINAL_0DB"
            SEQUENCE_POSITION=1
            ;;
        boosted)
            TX_DATA_ROOT="${BOOSTED_ROOT}"
            CELL_CATALOG="${BOOSTED_CATALOG}"
            CELL_LABEL="BOOSTED_PLUS3DB"
            SEQUENCE_POSITION=2
            ;;
        *) die "unknown G10 cell: ${cell}" ;;
    esac
    DATA_DIR="${TX_DATA_ROOT}/${PROFILE_RELATIVE}"
    SSB_WAVEFORM="${DATA_DIR}/${SSB_NAME}"
    TX_WAVEFORM="${DATA_DIR}/${TX_NAME}"
    MAT_REFERENCE="${DATA_DIR}/${MAT_REFERENCE_NAME}"
}

build_command() {
    local cell="$1" name="$2" note="$3" boot_id="$4"
    select_artifacts "${cell}"
    [[ -x "${RUNNER}" ]] || die "runner is not executable: ${RUNNER}"
    [[ -f "${RX8_ANALYZER}" && -f "${PAIR_ANALYZER}" ]] || die "G10 analyzer is missing"
    COMMAND=(
        "${RUNNER}" --mode loopback --name "${name}"
        --rf-profile 5p25-hfb-5to6 --rf-environment conducted --attenuation-db 20
        --bandwidth high --rx-split 8 --tx-split 7.2x
        --mod QPSK --n-re 145 --code-rate 490/1024
        --packets 5 --warmup-packets 1
        --ssb-post-load-settle-ms 10 --initial-rx-settle-us 0 --inter-packet-us 100
        --rfdc-program-passes 2 --rfdc-settle-ms 100 --realtime --direct-loopback-order
        --expected-rx-bytes 123792 --network-interface enp2s0
        --tx-data-root "${TX_DATA_ROOT}" --ab-cell "${CELL_LABEL}"
        --sequence-position "${SEQUENCE_POSITION}" --attenuator-id "${HELIX_ATTENUATOR_ID:-HOST_ONLY_20DB}"
        --run-note "${note}"
        --runner-sha256 "$(sha256_file "${RUNNER}")"
        --ssb-sha256 "$(sha256_file "${SSB_WAVEFORM}")"
        --tx-sha256 "$(sha256_file "${TX_WAVEFORM}")"
        --mat-reference-sha256 "$(sha256_file "${MAT_REFERENCE}")"
        --waveform-catalog-sha256 "$(sha256_file "${CELL_CATALOG}")"
        --post-decoder-sha256 "$(sha256_file "${RX8_ANALYZER}")"
        --result-root "${RESULT_ROOT}" --require-all-packets
    )
    [[ -z "${boot_id}" ]] || COMMAND+=(--boot-session-id "${boot_id}")
    [[ "${HELIX_FRESH_BOOT_CONFIRMED:-NO}" != "YES" ]] || COMMAND+=(--fresh-boot-confirmed)
}

build_dry_run() {
    local cell="$1"
    build_command "${cell}" "${CAMPAIGN_ID}_${cell}_host_validation" \
        "HOST-ONLY G10 ${cell} artifact selection and command validation; no RFSoC connection and no TX" ""
    COMMAND+=(--dry-run)
}

build_preflight() {
    build_command nominal "${CAMPAIGN_ID}_zero_tx_preflight" \
        "${HELIX_RUN_NOTE:-OPERATOR_NOTE_REQUIRED}; G10 zero-TX preflight; no waveform load; SD initialization=successful" \
        "${HELIX_BOOT_SESSION_ID:-OPERATOR_BOOT_SESSION_ID_REQUIRED}"
    COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed --preflight-only)
}

build_live_cell() {
    local cell="$1"
    select_artifacts "${cell}"
    build_command "${cell}" "${CAMPAIGN_ID}_${CELL_LABEL}" \
        "${HELIX_RUN_NOTE:-OPERATOR_NOTE_REQUIRED}; G10 ${CELL_LABEL}; exact 1 priming + 5 measured RX8 slots; both SSB and TX grid use declared amplitude; PL AGC remains enabled; SD initialization=successful" \
        "${HELIX_BOOT_SESSION_ID:-OPERATOR_BOOT_SESSION_ID_REQUIRED}"
    COMMAND+=(--rf-path-confirmed --hfb-5to6-path-confirmed)
}

latest_result_dir() {
    local latest
    latest="$(find "${RESULT_ROOT}" -mindepth 2 -maxdepth 2 -name manifest.json -printf '%T@ %h\n' 2>/dev/null | sort -nr | head -n 1 | cut -d' ' -f2-)"
    [[ -n "${latest}" ]] || die "runner did not create a result manifest under ${RESULT_ROOT}"
    printf '%s\n' "${latest}"
}

run_dry_pair() {
    local cell
    validate_artifacts
    for cell in nominal boosted; do
        build_dry_run "${cell}"
        echo "[HOST-ONLY] G10 ${cell}: no RFSoC connection; no TX"
        print_command
        (cd -- "${REPO_ROOT}"; "${COMMAND[@]}")
    done
}

run_live_cell() {
    local cell="$1" runner_status analyzer_status result_dir transmitted
    build_live_cell "${cell}"
    echo "[LIVE TX] G10 ${CELL_LABEL}: exactly 1 priming + 5 measured conducted RX8 attempts"
    print_command
    set +e
    (cd -- "${REPO_ROOT}"; "${COMMAND[@]}")
    runner_status=$?
    set -e
    result_dir="$(latest_result_dir)"
    transmitted="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["capture"].get("transmitted_waveforms",0))' "${result_dir}/manifest.json")"
    if [[ "${runner_status}" -ne 0 && "${transmitted}" -eq 0 ]]; then
        echo "[STOP] ${CELL_LABEL} failed before RF transmission; no analyzer or next cell."
        return "${runner_status}"
    fi
    python3 "${RX8_ANALYZER}" "${result_dir}"
    analyzer_status=$?
    [[ "${analyzer_status}" -eq 0 ]] || return "${analyzer_status}"
    LAST_RESULT_DIR="${result_dir}"
    return "${runner_status}"
}

MODE="${1:---dry-run}"
case "${MODE}" in
    --print-dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-dry-run"
        validate_artifacts
        for cell in nominal boosted; do build_dry_run "${cell}"; echo "[HOST-ONLY REVIEW] G10 ${cell}; nothing will execute"; print_command; done
        ;;
    --dry-run)
        [[ "$#" -eq 1 ]] || die "usage: $0 --dry-run"
        run_dry_pair
        ;;
    --print-preflight)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-preflight"
        build_preflight
        echo "[ZERO-TX G10 PREFLIGHT REVIEW ONLY] command only; nothing will execute"
        print_command
        ;;
    --execute-preflight)
        [[ "$#" -eq 2 && "$2" == "${CAMPAIGN_ID}" ]] || die "usage: $0 --execute-preflight ${CAMPAIGN_ID}"
        require_conducted_attestations
        build_preflight
        echo "[ZERO-TX HARDWARE PREFLIGHT] G10: RFDC/PL configure and readback only; no waveform load and no TX"
        print_command
        cd -- "${REPO_ROOT}"
        exec "${COMMAND[@]}"
        ;;
    --print-pair)
        [[ "$#" -eq 1 ]] || die "usage: $0 --print-pair"
        validate_artifacts
        for cell in nominal boosted; do build_live_cell "${cell}"; echo "[LIVE G10 PAIR REVIEW ONLY] ${CELL_LABEL}; command only"; print_command; done
        ;;
    --execute-pair)
        [[ "$#" -eq 2 && "$2" == "${CAMPAIGN_ID}" ]] || die "usage: $0 --execute-pair ${CAMPAIGN_ID}"
        require_conducted_attestations
        echo "[LIVE TX BOUNDED PAIR] nominal 0 dB followed by +3 dB only if nominal is 5/5; no OTA follow-on"
        if run_live_cell nominal; then nominal_status=0; else nominal_status=$?; fi
        nominal_result="${LAST_RESULT_DIR:-}"
        if [[ "${nominal_status}" -ne 0 ]]; then
            echo "[STOP] Nominal cell was not strict 5/5; +3 dB cell is not transmitted."
            exit "${nominal_status}"
        fi
        if run_live_cell boosted; then boosted_status=0; else boosted_status=$?; fi
        boosted_result="${LAST_RESULT_DIR:-}"
        [[ -n "${nominal_result}" && -n "${boosted_result}" ]] || die "missing paired result directory"
        python3 "${PAIR_ANALYZER}" "${nominal_result}" "${boosted_result}"
        echo "[STOP] G10 paired conducted control complete; OTA remains independently gated."
        exit "${boosted_status}"
        ;;
    --analyze-pair)
        [[ "$#" -eq 3 ]] || die "usage: $0 --analyze-pair NOMINAL_RESULT BOOSTED_RESULT"
        cd -- "${REPO_ROOT}"
        exec python3 "${PAIR_ANALYZER}" "$2" "$3"
        ;;
    *)
        die "use --print-dry-run, --dry-run, --print-preflight, --execute-preflight ${CAMPAIGN_ID}, --print-pair, --execute-pair ${CAMPAIGN_ID}, or --analyze-pair NOMINAL BOOSTED"
        ;;
esac
