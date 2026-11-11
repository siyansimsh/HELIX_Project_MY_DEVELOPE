#!/usr/bin/env bash
# Per-run MP4 wrapper: stable board lock + passive all-UDP PCAP + frozen acquisition.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
base="$(cd -- "$(dirname -- "$0")" && pwd)"
task="$(cd -- "$base/.." && pwd)"
plan=$1; session=$2; run_root=$3; runner_sha=$4; run_id=$5
runner="$task/build/mp4_runner"
observer="/home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/helix_rfdc_runtime_snapshot_3run_pilot_successor_001"
obs="$run_root/observability"
die() { printf 'MP4_HOST_PRECHECK_STOP: %s\n' "$*" >&2; exit 1; }
[[ "$run_id" =~ ^[A-Za-z0-9_-]{1,64}$ ]] || die 'invalid run ID'
[[ "$(basename -- "$run_root")" == "$run_id" ]] || die 'run ID/output path mismatch'
command -v flock >/dev/null || die 'flock unavailable; board exclusivity cannot be enforced'
[[ ${HELIX_MP4_LOCK_FD:-} =~ ^[0-9]+$ ]] || die 'batch lock descriptor missing'
[[ "$(readlink /proc/$$/fd/$HELIX_MP4_LOCK_FD)" == "/home/lab609/HELIX_Project_My_Develope/research/exact4900_candidate_fix/build_abr_cc_successor/campaigns/HELIX_A01_RX73_REUSABLE_ENTRY_AND_SINGLE_RECHECK_001/A01_BOARD_EXCLUSIVE.lock" ]] || die 'wrong board lock'
flock -n "$HELIX_MP4_LOCK_FD" || die 'board lock unavailable'
[[ $(ps -p 1 -o comm=) == systemd ]] || die 'native Host required'
[[ $(cat /sys/class/net/enp2s0/carrier) == 1 ]] || die 'NIC link down'
ip route get 192.168.5.128 | grep -E 'dev enp2s0.*src 192.168.5.1' >/dev/null || die 'control route mismatch'
if ss -lunH | awk '{print $4}' | grep -E ':(10000|10001|10002)$' >/dev/null; then die 'HELIX sockets busy'; fi
! pgrep -u "$(id -u)" -x tcpdump >/dev/null || die 'another tcpdump active'
command -v tcpdump >/dev/null && command -v python3 >/dev/null || die 'observer tools unavailable'
sudo -n true 2>/dev/null || die 'sudo must be cached in this execution terminal'
pcap=$(python3 "$base/run_chunk.py" capture-path --plan "$plan" --output "$run_root")
sudo -n tcpdump -Z lab609 --immediate-mode -i enp2s0 -nn -s 0 -U -B 4096 \
  -w "$pcap" 'udp' >"$obs/tcpdump.stdout" 2>"$obs/tcpdump.stderr" &
tcpdump_job=$!
capture_pid=
cleanup_capture() {
    if [[ -n ${capture_pid:-} ]] && kill -0 "$capture_pid" 2>/dev/null; then
        kill -INT "$capture_pid" 2>/dev/null || true
        for _ in {1..50}; do kill -0 "$capture_pid" 2>/dev/null || break; sleep 0.1; done
    fi
    if [[ -n ${tcpdump_job:-} ]]; then wait "$tcpdump_job" 2>/dev/null || true; fi
    capture_pid=;tcpdump_job=
}
trap cleanup_capture EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for _ in {1..50}; do
    while read -r pid; do
        [[ -n "$pid" ]] || continue
        cmd=$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null || true)
        if [[ "$cmd" == *"-i enp2s0"* && "$cmd" == *"-w $pcap"* && "$cmd" == *"udp"* ]]; then
            [[ -z ${capture_pid:-} || $capture_pid == "$pid" ]] || die 'multiple matching tcpdump processes'
            capture_pid=$pid
        fi
    done < <(pgrep -u "$(id -u)" -x tcpdump || true)
    [[ -n ${capture_pid:-} && -e "$pcap" ]] && break
    sleep 0.1
done
[[ -n ${capture_pid:-} && -e "$pcap" ]] || die 'all-UDP PCAP observer not armed; run consumed'
python3 "$base/run_chunk.py" record-capture --plan "$plan" --output "$run_root" --capture-pid "$capture_pid"
set +e
env -u LD_LIBRARY_PATH stdbuf -oL -eL "$runner" --execute-reviewed "$plan" "$run_root" "$run_root/RUN_BINDING.json" "$session" "$runner_sha" "$run_id" 2>&1 |
    python3 -u -c 'import os,sys,time,json,runpy; p={"kind":"PASSIVE_HOST_TIMELINE","actual_pid":os.getpid(),"started_unix_ns":time.time_ns(),"source_path":sys.argv[1],"log_path":sys.argv[3]}; f=open(sys.argv[2],"x");json.dump(p,f,indent=2);f.write("\n");f.close();sys.argv=[sys.argv[1]];runpy.run_path(sys.argv[0],run_name="__main__")' "$observer/timestamp_stream.py" "$obs/TIMELINE_OBSERVER.json" "$obs/runner_timeline.log" | tee "$obs/runner_timeline.log"
pipe_status=("${PIPESTATUS[@]}")
set -e
runner_rc=${pipe_status[0]};timestamp_rc=${pipe_status[1]};tee_rc=${pipe_status[2]}
printf '%s\n' "$runner_rc" > "$obs/runner_exit_code.txt"
printf 'timestamp=%s tee=%s\n' "$timestamp_rc" "$tee_rc" > "$obs/observer_exit_codes.txt"
cleanup_capture
trap - EXIT INT TERM
set +e
python3 "$base/run_chunk.py" summarize-capture --plan "$plan" --output "$run_root"
summary_rc=$?
set -e
printf 'MP4_ACQUISITION_EXIT=%s; capture_summary=%s; visibility/classification follows; no additional RF\n' "$runner_rc" "$summary_rc"
exit "$summary_rc"
