#!/usr/bin/env bash
set -euo pipefail
prep=${1:?Usage: run_native.sh OPERATOR_RUN_ROOT}
tool=/home/lab609/HELIX_Project_My_Develope/tools/helix_mp4_file_demo
repo=/home/lab609/HELIX_Project_My_Develope
recovery="$repo/results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/HELIXQPSK_ILA_CONTENT_THREE_001/preflight_recovery_001"
[[ $(id -u) == 1000 && -t 0 ]]
[[ ! -e "$prep/TERMINAL_STARTED.txt" && ! -e "$prep/AUTHORIZATION_APPROVED.json.consumed" ]]
(set -o noclobber; date --utc --iso-8601=seconds > "$prep/TERMINAL_STARTED.txt")
own_server=
screen_pid=
acl_changed=0
logging_started=0
keepalive=
own_screen=0
finish() {
    rc=$?
    if [[ -n "$keepalive" ]]; then kill "$keepalive" 2>/dev/null || true; wait "$keepalive" 2>/dev/null || true; fi
    trap - EXIT
    if [[ "$logging_started" == 1 ]]; then
        sudo -n screen -S "$screen_pid" -p 0 -X log off || true
        sudo -n screen -S "$screen_pid" -p 0 -X hardcopy -h "$prep/UART_AFTER_BATCH.log" || true
    fi
    if [[ "$own_screen" == 1 ]]; then sudo -n screen -S "$screen_pid" -X quit || true; fi
    if [[ -n "$own_server" ]]; then
        kill -TERM "$own_server" 2>/dev/null || true
        wait "$own_server" 2>/dev/null || true
    fi
    if [[ "$acl_changed" == 1 ]]; then sudo -n setfacl --restore="$prep/USB_ACL_BEFORE.txt" || true; fi
    printf '%s\n' "$rc" > "$prep/TERMINAL_EXIT_CODE.txt"
    printf '\nBatch ended. No automatic retry. Exit=%s\nResults: %s\n' "$rc" "$prep"
}
trap finish EXIT
cd "$repo"
export PYTHONPATH="$repo/scripts"
export PYTHONDONTWRITEBYTECODE=1
unset LD_LIBRARY_PATH
printf 'One operator-requested BW_LOW/QPSK complete-file OTA batch, e81. No retry.\n'
printf 'Please enter the sudo password only here if requested. It is not logged.\n'
sudo -v
(while sleep 45; do sudo -n -v || exit; done) &
keepalive=$!
date --utc --iso-8601=seconds > "$prep/SUDO_READY.txt"
usb_node=$(/usr/bin/python3 -B - <<'PY'
from pathlib import Path
matches=[]
for p in Path('/sys/bus/usb/devices').glob('*/serial'):
    if p.read_text().strip()=='582512176741':
        d=p.parent
        matches.append('/dev/bus/usb/%03d/%03d' % (int((d/'busnum').read_text()),int((d/'devnum').read_text())))
assert len(matches)==1, 'ZCU208 USB serial not unique or absent'
print(matches[0])
PY
)
getfacl -p "$usb_node" > "$prep/USB_ACL_BEFORE.txt"
if [[ ! -r "$usb_node" || ! -w "$usb_node" ]]; then
    sudo -n setfacl -m u:lab609:rw "$usb_node"
    acl_changed=1
fi
getfacl -p "$usb_node" > "$prep/USB_ACL_DURING.txt"
mapfile -t screens < <(pgrep -u root -f '^SCREEN /dev/ttyUSB1 115200$')
if [[ ${#screens[@]} == 0 ]]; then
    sudo -n screen -dmS "HELIX_UART_$$" /dev/ttyUSB1 115200
    own_screen=1
    sleep 1
    mapfile -t screens < <(pgrep -u root -f '^SCREEN .* /dev/ttyUSB1 115200$')
fi
[[ ${#screens[@]} == 1 ]]
screen_pid=${screens[0]}
printf '%s\n' "$screen_pid" > "$prep/UART_SCREEN_PID.txt"
sudo -n screen -S "$screen_pid" -p 0 -X hardcopy -h "$prep/UART_INITIAL_SCREEN.log"
sudo -n screen -S "$screen_pid" -p 0 -X hardcopy -h "$prep/UART_CURRENT_SESSION.log"
sudo -n screen -S "$screen_pid" -p 0 -X logfile "$prep/UART_CURRENT_SESSION.log"
sudo -n screen -S "$screen_pid" -p 0 -X logfile flush 1
sudo -n screen -S "$screen_pid" -p 0 -X log on
logging_started=1
[[ -r "$prep/UART_CURRENT_SESSION.log" ]]
/usr/bin/python3 -B "$tool/coordinator.py" preflight --run "$prep" > "$prep/PREFLIGHT.stdout" 2> "$prep/PREFLIGHT.stderr"
if ss -ltnH 'sport = :3121' | rg -q .; then
    printf 'STOP: an existing hardware server needs ownership inspection.\n' >&2
    exit 1
fi
/home/lab609/Xilinx/Vivado/2022.2/bin/hw_server -stcp::3121 > "$prep/HW_SERVER.stdout" 2> "$prep/HW_SERVER.stderr" &
own_server=$!
printf '%s\n' "$own_server" > "$prep/HW_SERVER_PID.txt"
/home/lab609/Xilinx/Vivado/2022.2/bin/vivado -mode batch -nolog -nojournal -notrace \
    -source "$recovery/READ_ONLY_DIAG_FIXED_001.tcl" > "$prep/JTAG_PREFLIGHT.stdout" 2> "$prep/JTAG_PREFLIGHT.stderr"
rg -q 'RECOVERY_CONNECTION_AND_BOTH_ILA=PASS_NO_ARM_NO_COLLECT_NO_RF' "$prep/JTAG_PREFLIGHT.stdout"
printf 'Host and original ILA checks passed. Starting one complete-file attempt.\n'
batch_root=$(/usr/bin/python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["output_root"])' "$prep/OPERATOR_RUN.json")
/usr/bin/python3 -B "$tool/viewer.py" --batch "$batch_root" --receipt-dir "$prep/playback" --autoplay > "$prep/VIEWER.stdout" 2> "$prep/VIEWER.stderr" &
/usr/bin/python3 -B "$tool/coordinator.py" execute --run "$prep" > >(tee "$prep/LIVE.stdout") 2> >(tee "$prep/LIVE.stderr" >&2)
