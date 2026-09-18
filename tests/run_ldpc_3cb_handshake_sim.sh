#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
vivado_bin="${VIVADO_HOME:-/home/lab609/Xilinx/Vivado/2022.2}/bin"
vivado_lib="${VIVADO_HOME:-/home/lab609/Xilinx/Vivado/2022.2}/lib/lnx64.o"
work_dir="${TMPDIR:-/tmp}/helix_ldpc_3cb_handshake_sim"
rtl_dir="${repo_dir}/fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src"

mkdir -p "${work_dir}"
cd "${work_dir}"
rm -rf xsim.dir .Xil
export LD_LIBRARY_PATH="${vivado_lib}${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"

"${vivado_bin}/xvhdl" --2008 \
  "${repo_dir}/tests/fpga/ldpc_handshake_sim_models.vhd"
"${vivado_bin}/xvhdl" --2008 "${rtl_dir}/LDPCdecoder_AXI_LITE.vhd"
"${vivado_bin}/xvhdl" --2008 "${rtl_dir}/LDPCdecoder_top_v2.vhd"
"${vivado_bin}/xvhdl" --2008 "${rtl_dir}/LDPCdecoder_top_v2_wrp.vhd"
"${vivado_bin}/xvhdl" --2008 \
  "${repo_dir}/tests/fpga/ldpc_3cb_handshake_tb.vhd"
"${vivado_bin}/xelab" --debug typical --snapshot ldpc_3cb_handshake \
  work.ldpc_3cb_handshake_tb
"${vivado_bin}/xsim" ldpc_3cb_handshake -runall -log core_handshake.log
if rg -q 'ERROR: unexpected exception|^(Failure|Fatal):' core_handshake.log; then
  echo "core handshake simulation reported a VHDL failure" >&2
  exit 1
fi
if ! rg -q 'PASS: exact three-code-block input/status chain' core_handshake.log; then
  echo "core handshake simulation did not reach its PASS marker" >&2
  exit 1
fi

"${vivado_bin}/xvhdl" --2008 \
  "${repo_dir}/tests/fpga/ldpc_wrapper_counter_tb.vhd"
"${vivado_bin}/xelab" --debug typical --snapshot ldpc_wrapper_counter \
  work.ldpc_wrapper_counter_tb
"${vivado_bin}/xsim" ldpc_wrapper_counter -runall -log wrapper_counter.log
if rg -q 'ERROR: unexpected exception|^(Failure|Fatal):' wrapper_counter.log; then
  echo "wrapper/counter simulation reported a VHDL failure" >&2
  exit 1
fi
if ! rg -q 'PASS: atomic 64-to-2x32 fork preserved both branches' wrapper_counter.log; then
  echo "wrapper/counter simulation did not reach its PASS marker" >&2
  exit 1
fi
