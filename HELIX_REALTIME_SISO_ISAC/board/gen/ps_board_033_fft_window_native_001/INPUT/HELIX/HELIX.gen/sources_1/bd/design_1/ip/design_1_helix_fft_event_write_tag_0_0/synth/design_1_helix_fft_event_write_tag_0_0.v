// (c) Copyright 1995-2026 Xilinx, Inc. All rights reserved.
// 
// This file contains confidential and proprietary information
// of Xilinx, Inc. and is protected under U.S. and
// international copyright and other intellectual property
// laws.
// 
// DISCLAIMER
// This disclaimer is not a license and does not grant any
// rights to the materials distributed herewith. Except as
// otherwise provided in a valid license issued to you by
// Xilinx, and to the maximum extent permitted by applicable
// law: (1) THESE MATERIALS ARE MADE AVAILABLE "AS IS" AND
// WITH ALL FAULTS, AND XILINX HEREBY DISCLAIMS ALL WARRANTIES
// AND CONDITIONS, EXPRESS, IMPLIED, OR STATUTORY, INCLUDING
// BUT NOT LIMITED TO WARRANTIES OF MERCHANTABILITY, NON-
// INFRINGEMENT, OR FITNESS FOR ANY PARTICULAR PURPOSE; and
// (2) Xilinx shall not be liable (whether in contract or tort,
// including negligence, or under any other theory of
// liability) for any loss or damage of any kind or nature
// related to, arising under or in connection with these
// materials, including for any direct, or any indirect,
// special, incidental, or consequential loss or damage
// (including loss of data, profits, goodwill, or any type of
// loss or damage suffered as a result of any action brought
// by a third party) even if such damage or loss was
// reasonably foreseeable or Xilinx had been advised of the
// possibility of the same.
// 
// CRITICAL APPLICATIONS
// Xilinx products are not designed or intended to be fail-
// safe, or for use in any application requiring fail-safe
// performance, such as life-support or safety devices or
// systems, Class III medical devices, nuclear facilities,
// applications related to the deployment of airbags, or any
// other applications that could lead to death, personal
// injury, or severe property or environmental damage
// (individually and collectively, "Critical
// Applications"). Customer assumes the sole risk and
// liability of any use of Xilinx products in Critical
// Applications, subject only to applicable laws and
// regulations governing limitations on product liability.
// 
// THIS COPYRIGHT NOTICE AND DISCLAIMER MUST BE RETAINED AS
// PART OF THIS FILE AT ALL TIMES.
// 
// DO NOT MODIFY THIS FILE.


// IP VLNV: xilinx.com:module_ref:helix_fft_event_mount_write_tag:1.0
// IP Revision: 1

(* X_CORE_INFO = "helix_fft_event_mount_write_tag,Vivado 2022.2" *)
(* CHECK_LICENSE_TYPE = "design_1_helix_fft_event_write_tag_0_0,helix_fft_event_mount_write_tag,{}" *)
(* CORE_GENERATION_INFO = "design_1_helix_fft_event_write_tag_0_0,helix_fft_event_mount_write_tag,{x_ipProduct=Vivado 2022.2,x_ipVendor=xilinx.com,x_ipLibrary=module_ref,x_ipName=helix_fft_event_mount_write_tag,x_ipVersion=1.0,x_ipCoreRevision=1,x_ipLanguage=VERILOG,x_ipSimLanguage=MIXED,TICK_RATE_NUM=0x0EA60000,TICK_RATE_DEN=0x00000001}" *)
(* IP_DEFINITION_SOURCE = "module_ref" *)
(* DowngradeIPIdentifiedWarnings = "yes" *)
module design_1_helix_fft_event_write_tag_0_0 (
  rf_clk,
  rf_resetn,
  config_ready,
  config_faults,
  global_start,
  core_resetn,
  window_source,
  input_active,
  input_fault,
  drain_ssb_router_resetn,
  drain_fft_data_resetn,
  drain_bridge_idle,
  drain_router_admitted,
  drain_pair_retired,
  drain_trigger_accepted,
  observed_bram_access,
  fft_input_write_tag,
  input_write_tag_fault,
  adc_clock_qualified,
  ssb_write_tag,
  drain_occupancy_known,
  drain_pipeline_empty,
  fft_marker,
  fft_fifo_error,
  fft_sc,
  fft_symbol,
  axis_data,
  axis_valid,
  axis_keep,
  axis_last,
  axis_ready,
  event_data,
  event_keep,
  event_fire,
  event_sof,
  event_last,
  event_context,
  source_faults,
  source_admission_fault,
  source_token_ordinal,
  window_pulse,
  paired_source_sof
);

(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_CLK, ASSOCIATED_RESET rf_resetn, FREQ_HZ 245760000, FREQ_TOLERANCE_HZ 0, PHASE 22.5, CLK_DOMAIN design_1_clk_wiz_0_0_clk_out1, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
input wire rf_clk;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME rf_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 rf_resetn RST" *)
input wire rf_resetn;
input wire config_ready;
input wire [31 : 0] config_faults;
input wire global_start;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME core_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 core_resetn RST" *)
input wire core_resetn;
input wire window_source;
input wire input_active;
input wire input_fault;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME drain_ssb_router_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 drain_ssb_router_resetn RST" *)
input wire drain_ssb_router_resetn;
(* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME drain_fft_data_resetn, POLARITY ACTIVE_LOW, INSERT_VIP 0" *)
(* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 drain_fft_data_resetn RST" *)
input wire drain_fft_data_resetn;
input wire drain_bridge_idle;
input wire [1 : 0] drain_router_admitted;
input wire drain_pair_retired;
input wire drain_trigger_accepted;
input wire [29 : 0] observed_bram_access;
input wire [128 : 0] fft_input_write_tag;
input wire input_write_tag_fault;
input wire adc_clock_qualified;
output wire [128 : 0] ssb_write_tag;
output wire drain_occupancy_known;
output wire drain_pipeline_empty;
input wire fft_marker;
input wire fft_fifo_error;
input wire [11 : 0] fft_sc;
input wire [4 : 0] fft_symbol;
input wire [63 : 0] axis_data;
input wire [1 : 0] axis_valid;
input wire [7 : 0] axis_keep;
input wire [1 : 0] axis_last;
input wire [1 : 0] axis_ready;
output wire [63 : 0] event_data;
output wire [7 : 0] event_keep;
output wire event_fire;
output wire event_sof;
output wire event_last;
output wire [511 : 0] event_context;
output wire [31 : 0] source_faults;
output wire source_admission_fault;
output wire [63 : 0] source_token_ordinal;
output wire window_pulse;
output wire paired_source_sof;

  helix_fft_event_mount_write_tag #(
    .TICK_RATE_NUM(32'H0EA60000),
    .TICK_RATE_DEN(32'H00000001)
  ) inst (
    .rf_clk(rf_clk),
    .rf_resetn(rf_resetn),
    .config_ready(config_ready),
    .config_faults(config_faults),
    .global_start(global_start),
    .core_resetn(core_resetn),
    .window_source(window_source),
    .input_active(input_active),
    .input_fault(input_fault),
    .drain_ssb_router_resetn(drain_ssb_router_resetn),
    .drain_fft_data_resetn(drain_fft_data_resetn),
    .drain_bridge_idle(drain_bridge_idle),
    .drain_router_admitted(drain_router_admitted),
    .drain_pair_retired(drain_pair_retired),
    .drain_trigger_accepted(drain_trigger_accepted),
    .observed_bram_access(observed_bram_access),
    .fft_input_write_tag(fft_input_write_tag),
    .input_write_tag_fault(input_write_tag_fault),
    .adc_clock_qualified(adc_clock_qualified),
    .ssb_write_tag(ssb_write_tag),
    .drain_occupancy_known(drain_occupancy_known),
    .drain_pipeline_empty(drain_pipeline_empty),
    .fft_marker(fft_marker),
    .fft_fifo_error(fft_fifo_error),
    .fft_sc(fft_sc),
    .fft_symbol(fft_symbol),
    .axis_data(axis_data),
    .axis_valid(axis_valid),
    .axis_keep(axis_keep),
    .axis_last(axis_last),
    .axis_ready(axis_ready),
    .event_data(event_data),
    .event_keep(event_keep),
    .event_fire(event_fire),
    .event_sof(event_sof),
    .event_last(event_last),
    .event_context(event_context),
    .source_faults(source_faults),
    .source_admission_fault(source_admission_fault),
    .source_token_ordinal(source_token_ordinal),
    .window_pulse(window_pulse),
    .paired_source_sof(paired_source_sof)
  );
endmodule
