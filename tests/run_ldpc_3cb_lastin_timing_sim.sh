#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# The original 2022.2 installation fails during XSim's Tcl run phase on this
# host.  Default to the verified parallel 2022.2 installation; callers can
# still override this explicitly with VIVADO_HOME.
vivado_home="${VIVADO_HOME:-/home/lab609/Xilinx_2022.2_clean/Vivado/2022.2}"
vivado_bin="${vivado_home}/bin"
vivado_lib="${vivado_home}/lib/lnx64.o"
work_dir="$(mktemp -d "${TMPDIR:-/tmp}/helix_ldpc_lastin_timing_sim.XXXXXX")"
rtl_dir="${repo_dir}/fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src"

mkdir -p "${work_dir}"
cd "${work_dir}"
export LD_LIBRARY_PATH="${vivado_lib}${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"

"${vivado_bin}/xvhdl" --2008 \
  "${repo_dir}/tests/fpga/ldpc_lastin_timing_sim_models.vhd"
"${vivado_bin}/xvhdl" --2008 "${rtl_dir}/LDPCdecoder_AXI_LITE.vhd"
"${vivado_bin}/xvhdl" --2008 "${rtl_dir}/LDPCdecoder_top_v2.vhd"
"${vivado_bin}/xvhdl" --2008 \
  "${repo_dir}/tests/fpga/ldpc_3cb_lastin_timing_tb.vhd"

run_case() {
  local label="$1"
  local normal_cycles="$2"
  local snapshot="ldpc_lastin_${label}"
  local log="${label}.log"
  local receipt="${label}.result"
  "${vivado_bin}/xelab" --mt off --debug typical \
    --generic_top "NORMAL_INPUT_CYCLES=${normal_cycles}" \
    --snapshot "${snapshot}" work.ldpc_3cb_lastin_timing_tb
  # A late lastIn is intentionally allowed to expose a partial three-CB run.
  # Keep sweeping after that known timeout; any other simulator/assertion error
  # remains fatal.
  set +e
  "${vivado_bin}/xsim" "${snapshot}" -runall -log "${log}"
  local xsim_status=$?
  set -e

  if [ -f lastin_audit_result.txt ]; then
    mv lastin_audit_result.txt "${receipt}"
  else
    echo "${label}: no VHDL result receipt; simulation did not execute" >&2
    exit 1
  fi

  if rg -q '^INCOMPLETE: LASTIN_AUDIT timed out before three status events' "${receipt}"; then
    echo "=== ${label}, NORMAL_INPUT_CYCLES=${normal_cycles}, INCOMPLETE ==="
    rg 'LASTIN_RATE CB=|INCOMPLETE:' "${receipt}"
    return 0
  fi
  if [ "${xsim_status}" -ne 0 ] || ! rg -q '^PASS: LASTIN_AUDIT completed three code blocks' "${receipt}"; then
    echo "${label}: simulator or assertion failure" >&2
    exit 1
  fi
  echo "=== ${label}, NORMAL_INPUT_CYCLES=${normal_cycles} ==="
  rg 'LASTIN_RATE CB=|PASS:' "${receipt}"
}

# Baseline: no lastIn, then end-of-demapper pulses in the real FIFO-paced run
# window.  The real FIFO model completes its three CBs around 4.7k/8.3k/12k
# clk cycles; these probes span the CB1/CB2 and CB2/CB3 handoff region.  No RF
# or hardware is involved.
if [ "$#" -eq 0 ]; then
  # Preserve the original four-point smoke sweep for quick regression use.
  run_case baseline_no_last 0
  run_case lastin_7000 7000
  run_case lastin_9000 9000
  run_case lastin_11000 11000
else
  # Fine sweeps compile the checked-in RTL once, then elaborate exactly the
  # requested lastIn cycle values.  This accepts natural-number cycle counts
  # only; it is intentionally not a board, BOOT, or RF operation.
  for normal_cycles in "$@"; do
    if ! [[ "${normal_cycles}" =~ ^[0-9]+$ ]]; then
      echo "invalid NORMAL_INPUT_CYCLES value: ${normal_cycles}" >&2
      exit 2
    fi
    run_case "lastin_${normal_cycles}" "${normal_cycles}"
  done
fi

echo "LASTIN_AUDIT work directory: ${work_dir}"
