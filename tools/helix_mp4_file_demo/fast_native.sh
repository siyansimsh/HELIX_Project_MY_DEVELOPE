#!/usr/bin/env bash
set -euo pipefail
prep=${1:?Usage: fast_native.sh OPERATOR_RUN_ROOT}
tool=/home/lab609/HELIX_Project_My_Develope/tools/helix_mp4_file_demo
repo=/home/lab609/HELIX_Project_My_Develope
[[ $(id -u) == 1000 && -t 0 ]]
[[ ! -e "$prep/TERMINAL_STARTED.txt" && ! -e "$prep/AUTHORIZATION_APPROVED.json.consumed" ]]
(set -o noclobber; date --utc --iso-8601=seconds > "$prep/TERMINAL_STARTED.txt")
screen_pid=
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
    printf '%s\n' "$rc" > "$prep/TERMINAL_EXIT_CODE.txt"
    printf '\nBatch ended. No automatic retry. Exit=%s\nResults: %s\n' "$rc" "$prep"
}
trap finish EXIT
cd "$repo"
export PYTHONPATH="$repo/scripts"
export PYTHONDONTWRITEBYTECODE=1
unset LD_LIBRARY_PATH
printf 'One operator-requested BW_LOW/QPSK complete-file OTA batch, e81. No ILA. No retry.\n'
printf 'Please enter the sudo password only here if requested. It is not logged.\n'
sudo -v
(while sleep 45; do sudo -n -v || exit; done) &
keepalive=$!
date --utc --iso-8601=seconds > "$prep/SUDO_READY.txt"
/usr/bin/python3 -B - <<'PYUSB'
from pathlib import Path
node=Path('/sys/class/tty/ttyUSB1/device').resolve()
serials=[(p/'serial').read_text().strip() for p in node.parents if (p/'serial').is_file()]
assert '582512176741' in serials, 'Expected ZCU208 UART is not /dev/ttyUSB1'
PYUSB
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
/usr/bin/python3 -B "$tool/fast_coordinator.py" preflight --run "$prep" > "$prep/PREFLIGHT.stdout" 2> "$prep/PREFLIGHT.stderr"
printf 'Host checks passed. Starting complete-file reception without ILA.\n'
batch_root=$(/usr/bin/python3 -B -c 'import json,sys; print(json.load(open(sys.argv[1]))["output_root"])' "$prep/OPERATOR_RUN.json")
/usr/bin/python3 -B "$tool/viewer.py" --batch "$batch_root" --receipt-dir "$prep/playback" --autoplay > "$prep/VIEWER.stdout" 2> "$prep/VIEWER.stderr" &
/usr/bin/python3 -B "$tool/fast_coordinator.py" execute --run "$prep" > >(tee "$prep/LIVE.stdout") 2> >(tee "$prep/LIVE.stderr" >&2)
