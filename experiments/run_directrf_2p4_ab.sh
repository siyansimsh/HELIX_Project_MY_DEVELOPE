#!/usr/bin/env bash

set -uo pipefail

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(cd -- "$SCRIPT_DIR/.." && pwd)
RUNNER="$REPO_ROOT/build/experiment_runner"
VALIDATOR="$SCRIPT_DIR/validate_directrf_ab_manifest.pl"
STATUS_TOOL="$SCRIPT_DIR/directrf_2p4_ab_status.pl"
PROTOCOL="directrf-2p4-attenuation-programming-v1"
BOARD_IP="192.168.5.128"
BOOT_IMAGE_SHA256="0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c"
MIN_SOCKET_BUFFER=33554432
SERIES_RUNNER_SHA256="d5d5e0c52d026c58e66fe0228082275ff6e862d14613b474a9dd617d11a0f5a8"
SERIES_SSB_SHA256="2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175"
SERIES_TX_SHA256="7edb5eb36a083f0d583efb3eb8ccec0e61294c295c42e655de41db006d42b0d2"
SERIES_MAT_SHA256="7606070f51241bcaf4ce95c3dba8d9f44498a1a246c0b183ee250951671aa930"
SERIES_INTERFACE="enp2s0"
SERIES_HOST_CIDR="192.168.5.1/24"
SERIES_SOCKET_BUFFER=134217728
SERIES_CPU_GOVERNORS="powersave"
SERIES_20DB_ATTENUATOR_ID="20dB_inline_attenuator_unserialized"
SERIES_30DB_ATTENUATOR_ID="30dB_inline_attenuator_unserialized"

cell=""
replicate=""
sequence_position=""
interface="enp2s0"
boot_session_id=""
attenuator_id=""
confirmed_attenuation=""
operator_note=""
confirm_fresh_boot=0
confirm_no_test_since_boot=0
confirm_mfb_path=0
confirm_directrf_boot=0
execute=0
host_check_only=0

usage() {
    cat <<'EOF'
Usage:
  experiments/run_directrf_2p4_ab.sh --cell A|B|C --replicate N \
    --sequence-position N [--interface enp2s0]

Without --execute, the script prints the locked plan and performs no hardware
access. A live run additionally requires all of:

  --execute
  --boot-session-id ID
  --attenuator-id ID
  --confirm-attenuation-db DB
  --confirm-fresh-boot
  --confirm-no-test-since-boot
  --confirm-mfb-conducted-path
  --confirm-directrf-boot
  --operator-note TEXT

Use --host-check-only instead of --execute to run only the local 10GbE/socket
preflight. It never contacts the board and needs no physical RF attestations.

Cell mapping is fixed:
  A = 20 dB, 1 RFDC pass, 100 ms after each Nyquist/NCO stage
  B = 20 dB, 2 RFDC passes, 100 ms after each Nyquist/NCO stage
  C = 30 dB, 2 RFDC passes, 100 ms after each Nyquist/NCO stage

The host-only preflight checks 192.168.5.x/24 (not .128), MTU 9000,
10 Gb/s full-duplex carrier, route/source IP, and >=32 MiB socket buffers.
It never contacts or reprograms the RFSoC before the controlled runner starts.
EOF
}

die() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

while (($#)); do
    case "$1" in
        --cell) [[ $# -ge 2 ]] || die "--cell requires a value"; cell=${2^^}; shift 2 ;;
        --replicate) [[ $# -ge 2 ]] || die "--replicate requires a value"; replicate=$2; shift 2 ;;
        --sequence-position) [[ $# -ge 2 ]] || die "--sequence-position requires a value"; sequence_position=$2; shift 2 ;;
        --interface) [[ $# -ge 2 ]] || die "--interface requires a value"; interface=$2; shift 2 ;;
        --boot-session-id) [[ $# -ge 2 ]] || die "--boot-session-id requires a value"; boot_session_id=$2; shift 2 ;;
        --attenuator-id) [[ $# -ge 2 ]] || die "--attenuator-id requires a value"; attenuator_id=$2; shift 2 ;;
        --confirm-attenuation-db) [[ $# -ge 2 ]] || die "--confirm-attenuation-db requires a value"; confirmed_attenuation=$2; shift 2 ;;
        --operator-note) [[ $# -ge 2 ]] || die "--operator-note requires a value"; operator_note=$2; shift 2 ;;
        --confirm-fresh-boot) confirm_fresh_boot=1; shift ;;
        --confirm-no-test-since-boot) confirm_no_test_since_boot=1; shift ;;
        --confirm-mfb-conducted-path) confirm_mfb_path=1; shift ;;
        --confirm-directrf-boot) confirm_directrf_boot=1; shift ;;
        --execute) execute=1; shift ;;
        --host-check-only) host_check_only=1; shift ;;
        --help|-h) usage; exit 0 ;;
        *) die "unknown argument: $1" ;;
    esac
done

[[ "$cell" =~ ^[ABC]$ ]] || die "--cell must be A, B, or C"
[[ "$replicate" =~ ^[1-9][0-9]*$ ]] || die "--replicate must be a positive integer"
[[ "$sequence_position" =~ ^[1-9][0-9]*$ ]] || die "--sequence-position must be a positive integer"
((replicate <= 4)) || die "--replicate must be 1..4 for the pre-declared A/B/C design"
[[ "$interface" == "$SERIES_INTERFACE" ]] ||
    die "this series is pinned to --interface $SERIES_INTERFACE"

case "$replicate:$cell" in
    1:A) expected_position=1 ;;
    1:B) expected_position=2 ;;
    1:C) expected_position=3 ;;
    2:B) expected_position=4 ;;
    2:C) expected_position=5 ;;
    2:A) expected_position=6 ;;
    3:C) expected_position=7 ;;
    3:A) expected_position=8 ;;
    3:B) expected_position=9 ;;
    4:A) expected_position=10 ;;
    4:B) expected_position=11 ;;
    4:C) expected_position=12 ;;
    *) die "cell/replicate is outside the pre-declared A/B/C design" ;;
esac
((sequence_position == expected_position)) ||
    die "cell $cell replicate $replicate requires --sequence-position $expected_position"

case "$cell" in
    A) attenuation=20; passes=1 ;;
    B) attenuation=20; passes=2 ;;
    C) attenuation=30; passes=2 ;;
esac

replicate_id="replicate_${replicate}"
experiment_name="directrf_2p4_ab_${cell}_rep${replicate}_pos${sequence_position}"

printf 'Controlled Direct-RF plan\n'
printf '  protocol: %s\n' "$PROTOCOL"
printf '  cell/replicate/order: %s / %s / %s\n' "$cell" "$replicate_id" "$sequence_position"
printf '  physical attenuation assertion: %s dB\n' "$attenuation"
printf '  RFDC sequence: %s pass(es), 100 ms after each Nyquist/NCO stage\n' "$passes"
printf '  total programmed stage waits: %s ms\n' "$((passes * 2 * 100))"
printf '  fixed PHY: 2.4 GHz MFB, RX6/TX7.3, QPSK, n_re=73, rate=490/1024, 5 packets\n'

if ((execute == 1 && host_check_only == 1)); then
    die "--execute and --host-check-only are mutually exclusive"
fi

if ((execute == 0 && host_check_only == 0)); then
    printf '\nPlan only: no files, network state, or RFSoC hardware were touched.\n'
    printf 'Re-run with --execute and every physical confirmation shown by --help.\n'
    exit 0
fi

if ((execute == 1)); then
    [[ -x "$RUNNER" ]] || die "runner is missing; build once before the series: cmake --build build --target experiment_runner"
    [[ -x "$VALIDATOR" || -f "$VALIDATOR" ]] || die "validator is missing: $VALIDATOR"
    [[ -n "$boot_session_id" ]] || die "--boot-session-id is required for a live cell"
    [[ -n "$attenuator_id" ]] || die "--attenuator-id is required for a live cell"
    if [[ "$cell" == "A" || "$cell" == "B" ]]; then
        [[ "$attenuator_id" == "$SERIES_20DB_ATTENUATOR_ID" ]] ||
            die "cells A/B must reuse attenuator-id $SERIES_20DB_ATTENUATOR_ID from the first A trial"
    else
        [[ "$attenuator_id" == "$SERIES_30DB_ATTENUATOR_ID" ]] ||
            die "cell C must reuse attenuator-id $SERIES_30DB_ATTENUATOR_ID from the first C trial"
    fi
    [[ -n "$operator_note" ]] || die "--operator-note is required for a live cell"
    ((confirm_fresh_boot == 1)) || die "--confirm-fresh-boot is required"
    ((confirm_no_test_since_boot == 1)) || die "--confirm-no-test-since-boot is required"
    ((confirm_mfb_path == 1)) || die "--confirm-mfb-conducted-path is required"
    ((confirm_directrf_boot == 1)) || die "--confirm-directrf-boot is required"
    [[ -n "$confirmed_attenuation" ]] || die "--confirm-attenuation-db is required"
    [[ "$confirmed_attenuation" =~ ^[0-9]+([.][0-9]+)?$ ]] ||
        die "--confirm-attenuation-db must be a non-negative decimal number"
    awk -v actual="$confirmed_attenuation" -v expected="$attenuation" \
        'BEGIN { exit !(actual == expected) }' ||
        die "cell $cell requires physical $attenuation dB, but confirmation was $confirmed_attenuation dB"
    [[ -f "$STATUS_TOOL" ]] || die "series status tool is missing: $STATUS_TOOL"
    perl "$STATUS_TOOL" \
        --results-root "$REPO_ROOT/results" \
        --assert-cell "$cell" \
        --assert-replicate "$replicate_id" \
        --assert-position "$sequence_position" \
        --assert-boot-session-id "$boot_session_id" ||
        die "requested live cell is not the next valid series position"
fi

command -v ip >/dev/null || die "ip command is required"
command -v flock >/dev/null || die "flock command is required"
command -v perl >/dev/null || die "Perl is required for strict JSON validation"
command -v sha256sum >/dev/null || die "sha256sum is required for provenance"

[[ -d "/sys/class/net/$interface" ]] || die "network interface does not exist: $interface"
mtu=$(<"/sys/class/net/$interface/mtu")
carrier=$(<"/sys/class/net/$interface/carrier")
speed=$(<"/sys/class/net/$interface/speed")
duplex=$(<"/sys/class/net/$interface/duplex")
[[ "$mtu" == "9000" ]] || die "$interface MTU is $mtu, expected 9000"
[[ "$carrier" == "1" ]] || die "$interface has no carrier"
[[ "$speed" == "10000" ]] || die "$interface speed is $speed Mb/s, expected 10000"
[[ "${duplex,,}" == "full" ]] || die "$interface duplex is $duplex, expected full"

host_cidr=""
while read -r candidate; do
    if [[ "$candidate" =~ ^192\.168\.5\.([0-9]{1,3})/24$ ]] &&
       [[ "${BASH_REMATCH[1]}" != "128" ]] &&
       ((BASH_REMATCH[1] >= 1 && BASH_REMATCH[1] <= 254)); then
        host_cidr=$candidate
        break
    fi
done < <(ip -o -4 addr show dev "$interface" scope global | awk '{print $4}')
[[ -n "$host_cidr" ]] || die "$interface needs 192.168.5.x/24 and must not use board address .128"
[[ "$host_cidr" == "$SERIES_HOST_CIDR" ]] ||
    die "host IPv4 changed from the first A trial: expected $SERIES_HOST_CIDR, got $host_cidr"
host_ip=${host_cidr%/*}

route=$(ip -4 route get "$BOARD_IP" 2>&1) || die "no route to $BOARD_IP: $route"
[[ " $route " == *" dev $interface "* ]] || die "route to $BOARD_IP is not through $interface: $route"
[[ " $route " == *" src $host_ip "* ]] || die "route source is not $host_ip: $route"

for key in rmem_default rmem_max wmem_default wmem_max; do
    path="/proc/sys/net/core/$key"
    [[ -r "$path" ]] || die "cannot read net.core.$key"
    value=$(<"$path")
    [[ "$value" =~ ^[0-9]+$ ]] || die "net.core.$key is not numeric: $value"
    ((value >= MIN_SOCKET_BUFFER)) || die "net.core.$key=$value is below $MIN_SOCKET_BUFFER"
    ((value == SERIES_SOCKET_BUFFER)) ||
        die "net.core.$key changed from the first A trial: expected $SERIES_SOCKET_BUFFER, got $value"
    printf -v "$key" '%s' "$value"
done

governors=$(for path in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
    [[ -r "$path" ]] && sed -n '1p' "$path"
done | sort -u | paste -sd, -)
if [[ -n "$governors" && "$governors" != "performance" ]]; then
    printf 'WARNING: CPU governor is %s, not performance; recorded as a possible host confound.\n' "$governors" >&2
fi
[[ "${governors:-unavailable}" == "$SERIES_CPU_GOVERNORS" ]] ||
    die "CPU governors changed from the first A trial: expected $SERIES_CPU_GOVERNORS, got ${governors:-unavailable}"

if ((host_check_only == 1)); then
    printf 'Host-only preflight PASS: %s, %s, MTU %s, %s Mb/s %s duplex, carrier up.\n' \
        "$interface" "$host_cidr" "$mtu" "$speed" "$duplex"
    printf 'Socket buffers: rmem %s/%s, wmem %s/%s bytes (default/max).\n' \
        "$rmem_default" "$rmem_max" "$wmem_default" "$wmem_max"
    printf 'No RFSoC control or data packet was sent.\n'
    exit 0
fi

runtime_dir=""
if [[ -n "${XDG_RUNTIME_DIR:-}" && -d "$XDG_RUNTIME_DIR" &&
      ! -L "$XDG_RUNTIME_DIR" ]]; then
    runtime_owner=$(stat -c '%u' -- "$XDG_RUNTIME_DIR") || die "cannot inspect XDG_RUNTIME_DIR owner"
    runtime_mode=$(stat -c '%a' -- "$XDG_RUNTIME_DIR") || die "cannot inspect XDG_RUNTIME_DIR mode"
    if [[ "$runtime_owner" == "$UID" && "$runtime_mode" =~ ^[0-7]*00$ ]]; then
        runtime_dir=$XDG_RUNTIME_DIR
    fi
fi
if [[ -z "$runtime_dir" ]]; then
    runtime_dir="/tmp/helix-directrf-ab-$UID"
    if [[ -L "$runtime_dir" || ( -e "$runtime_dir" && ! -d "$runtime_dir" ) ]]; then
        die "unsafe lock directory already exists: $runtime_dir"
    fi
    if [[ ! -d "$runtime_dir" ]]; then
        (umask 077; mkdir -- "$runtime_dir") || die "cannot create private lock directory: $runtime_dir"
    fi
    runtime_owner=$(stat -c '%u' -- "$runtime_dir") || die "cannot inspect lock directory owner"
    runtime_mode=$(stat -c '%a' -- "$runtime_dir") || die "cannot inspect lock directory mode"
    [[ "$runtime_owner" == "$UID" && "$runtime_mode" == "700" ]] ||
        die "lock directory must be owned by uid $UID with mode 700: $runtime_dir"
fi
lock_file="$runtime_dir/helix_directrf_ab.lock"
if [[ -L "$lock_file" || ( -e "$lock_file" && ! -f "$lock_file" ) ]]; then
    die "unsafe lock path already exists: $lock_file"
fi
exec 9>"$lock_file" || die "cannot open lock file: $lock_file"
flock -n 9 || die "another HELIX A/B/C runner holds $lock_file"

ssb_file="$REPO_ROOT/matlab/TX_data/QPSK/N_RE_73_RATE_490/slotFR2_CH1_SSB_TX1.txt"
tx_file="$REPO_ROOT/matlab/TX_data/QPSK/N_RE_73_RATE_490/slotFR2_CH1_7.3_TX1.txt"
mat_file="$REPO_ROOT/matlab/TX_data/QPSK/N_RE_73_RATE_490/slotFR2_CH1.mat"
for file in "$ssb_file" "$tx_file" "$mat_file"; do
    [[ -s "$file" ]] || die "required waveform/reference file is missing or empty: $file"
done
runner_sha=$(sha256sum "$RUNNER" | awk '{print $1}')
ssb_sha=$(sha256sum "$ssb_file" | awk '{print $1}')
tx_sha=$(sha256sum "$tx_file" | awk '{print $1}')
mat_sha=$(sha256sum "$mat_file" | awk '{print $1}')
[[ "$runner_sha" == "$SERIES_RUNNER_SHA256" ]] ||
    die "runner SHA-256 differs from the first A trial; do not rebuild during this series"
[[ "$ssb_sha" == "$SERIES_SSB_SHA256" ]] ||
    die "SSB waveform SHA-256 differs from the first A trial"
[[ "$tx_sha" == "$SERIES_TX_SHA256" ]] ||
    die "TX waveform SHA-256 differs from the first A trial"
[[ "$mat_sha" == "$SERIES_MAT_SHA256" ]] ||
    die "MAT reference SHA-256 differs from the first A trial"

provenance_note="operator_note=$operator_note; fresh_boot=yes; no_test_since_boot=yes; physical_attenuation_db=$attenuation; attenuator_id=$attenuator_id; runner_sha256=$runner_sha; ssb_sha256=$ssb_sha; tx_sha256=$tx_sha; mat_sha256=$mat_sha; cpu_governors=${governors:-unavailable}"

host_snapshot=$(mktemp /tmp/helix_ab_host_snapshot.XXXXXX.json)
transcript=$(mktemp /tmp/helix_ab_runner.XXXXXX.log)
cleanup() {
    rm -f -- "$host_snapshot" "$transcript"
}
trap cleanup EXIT

perl -MJSON::PP -e '
    my @v = @ARGV;
    my $d = {
        validation_passed => JSON::PP::true,
        validation_scope => "host-only; no RFSoC packet or control request",
        interface => $v[0], ipv4_cidr => $v[1], mtu => 0+$v[2],
        carrier => 0+$v[3], speed_mbps => 0+$v[4], duplex => $v[5],
        route_to_board => $v[6], board_ip => $v[7], cpu_governors => $v[8],
        socket_buffers => {rmem_default=>0+$v[9], rmem_max=>0+$v[10],
                           wmem_default=>0+$v[11], wmem_max=>0+$v[12]}
    };
    print JSON::PP->new->canonical->pretty->encode($d);
' "$interface" "$host_cidr" "$mtu" "$carrier" "$speed" "$duplex" \
  "$route" "$BOARD_IP" "${governors:-unavailable}" "$rmem_default" "$rmem_max" \
  "$wmem_default" "$wmem_max" >"$host_snapshot"

cmd=(
    "$RUNNER"
    --mode loopback
    --name "$experiment_name"
    --ip "$BOARD_IP"
    --experiment-protocol "$PROTOCOL"
    --ab-cell "$cell"
    --replicate-id "$replicate_id"
    --sequence-position "$sequence_position"
    --fresh-boot-confirmed
    --boot-session-id "$boot_session_id"
    --attenuator-id "$attenuator_id"
    --boot-image-sha256 "$BOOT_IMAGE_SHA256"
    --runner-sha256 "$runner_sha"
    --ssb-sha256 "$ssb_sha"
    --tx-sha256 "$tx_sha"
    --mat-reference-sha256 "$mat_sha"
    --run-note "$provenance_note"
    --rf-profile 2p4-mfb
    --rf-path-confirmed
    --rf-environment conducted
    --attenuation-db "$attenuation"
    --rfdc-program-passes "$passes"
    --rfdc-settle-ms 100
    --rx-split 6
    --tx-split 7.3
    --mod QPSK
    --n-re 73
    --rate 490/1024
    --bandwidth high
    --tx-ifs 0
    --packets 5
    --warmup-packets 0
    --inter-packet-us 100
    --udp-mss 8192
    --udp-ifg 819
    --radio-tx-mss 34359738367
    --radio-tx-ifg 0
    --result-root results
    --tx-data-root matlab/TX_data
    --require-all-packets
)

cd -- "$REPO_ROOT"
printf '\nExecuting locked command:\n  '
printf '%q ' "${cmd[@]}"
printf '\n'

"${cmd[@]}" 2>&1 | tee "$transcript"
runner_rc=${PIPESTATUS[0]}

result_dir=$(sed -n 's/^Result directory: //p' "$transcript" | sed -n '1p')
if [[ -z "$result_dir" ]]; then
    die "runner exit $runner_rc did not report a result directory; no valid cell was recorded"
fi
if [[ "$result_dir" != /* ]]; then
    result_dir="$REPO_ROOT/$result_dir"
fi
manifest="$result_dir/manifest.json"
[[ -f "$manifest" ]] || die "runner exit $runner_rc did not leave a manifest at $manifest"

if ! perl "$VALIDATOR" \
    --manifest "$manifest" \
    --cell "$cell" \
    --replicate-id "$replicate_id" \
    --sequence-position "$sequence_position" \
    --boot-session-id "$boot_session_id" \
    --attenuator-id "$attenuator_id" \
    --interface "$interface" \
    --runner-exit-code "$runner_rc" \
    --runner-path "$RUNNER" \
    --host-snapshot "$host_snapshot"; then
    die "cell manifest failed strict post-run validation: $manifest"
fi

printf 'Result manifest: %s\n' "$manifest"
printf 'Transport outcome is structurally valid; CRC/BER analysis is still required.\n'
printf "MATLAB: addpath('matlab'); analyze_runner_split6('%s');\n" "$result_dir"

if ((runner_rc == 2)); then
    printf 'Runner exit 2 is retained as a valid incomplete RF outcome.\n'
    exit 2
fi
if ((runner_rc != 0)); then
    die "runner exit $runner_rc is an invalid controlled cell"
fi
exit 0
