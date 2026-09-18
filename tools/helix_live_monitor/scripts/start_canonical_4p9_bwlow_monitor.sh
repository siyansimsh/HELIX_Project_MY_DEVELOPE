#!/usr/bin/env bash
set -euo pipefail

tool_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <canonical-result-root> [monitor options]" >&2
    echo "Follows only the highest numeric direct run_N directory; starts no RX or TX." >&2
    exit 2
fi

result_root="$1"
shift
python_bin="${HELIX_MONITOR_PYTHON:-${tool_root}/.venv/bin/python}"
if [[ ! -x "${python_bin}" ]]; then
    echo "Monitor Python is not executable: ${python_bin}" >&2
    echo "Set HELIX_MONITOR_PYTHON or create tools/helix_live_monitor/.venv." >&2
    exit 2
fi

exec "${python_bin}" "${tool_root}/python/live_monitor.py" \
    --follow-latest "${result_root}" \
    --contract "${tool_root}/config/exact4900.example.json" \
    --fps 20 --history 64 "$@"
