#!/usr/bin/env bash
set -euo pipefail
monitor_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
monitor_python="${HELIX_MONITOR_PYTHON:-python3}"
if [[ $# -gt 0 && "$1" != --* ]]; then
    monitor_source="$1"
    shift
    exec "$monitor_python" "$monitor_dir/python/live_monitor.py" --watch "$monitor_source" "$@"
fi
exec "$monitor_python" "$monitor_dir/python/live_monitor.py" "$@"
