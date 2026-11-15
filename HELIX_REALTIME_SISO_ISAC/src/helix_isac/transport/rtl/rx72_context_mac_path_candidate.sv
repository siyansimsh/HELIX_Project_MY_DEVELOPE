`timescale 1ns/1ps
// Full reference FFT -> paired passive tap -> RXR1/RXS1 -> frame CDC -> shared
// UDP/IP/Ethernet engines. No controlled-buffer/legacy fragmenter insertion.
// All clocks/profile/binding are model inputs; this is not a deployed design.
module rx72_context_mac_path_candidate #(
 parameter [47:0] DEST_MAC=48'h020000000002,SOURCE_MAC=48'h020000000001,
 parameter [31:0] SOURCE_IP=32'hc0000201,DEST_IP=32'hc6336402,
 parameter [15:0] UDP_PORT=16'd10001,parameter OWNER_BITS=6,
 parameter [31:0] FRAME_DEADLINE_CYCLES=32'd1048576,WIRE_DEADLINE_CYCLES=32'd1048576
)(
 input wire rf_clk,rf_resetn,axis_resetn,udp_clk,udp_resetn,ctrl_clk,axi_resetn,
 input wire global_start,profile_ok,bind_valid,input wire [63:0] bind_nonce,
 input wire [31:0] configuration_faults,
 // RF-local caller context at observed_window_source. No time is generated.
 // [31:0] flags; then tick/sync/CFO/CPE/NCO/clock epochs, each64 bits;
 // then tick numerator, denominator and domain, each32 bits.
 input wire [511:0] source_context,
 input wire [31:0] din_re,din_im,input wire din_valid,din_qvalid,din_last,
 output wire in_re_ready,in_im_ready,
 // Reference configuration AXI runs on rf_clk in this candidate. The RXR1
 // control AXI below runs on ctrl_clk. No physical base map is assigned.
 input wire fft_axi_resetn,input wire [3:0] f_awaddr,f_araddr,
 input wire f_awvalid,output wire f_awready,input wire [31:0] f_wdata,input wire [3:0] f_wstrb,
 input wire f_wvalid,output wire f_wready,output wire [1:0] f_bresp,output wire f_bvalid,input wire f_bready,
 input wire f_arvalid,output wire f_arready,output wire [31:0] f_rdata,output wire [1:0] f_rresp,output wire f_rvalid,input wire f_rready,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] legacy_data,input wire [7:0] legacy_keep,
 input wire legacy_valid,legacy_last,legacy_user,output wire legacy_ready,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,
 input wire mac_bad_frame,mac_overflow,mac_underflow,
 output wire [63:0] serialized_packets,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed,
 output wire mac_rx_idle,output wire [31:0] mac_faults,
 output wire capture_running,capture_in_grid,tap_active,
 output wire [63:0] tap_starts,tap_complete,
 output wire [31:0] tap_faults,session_faults,egress_faults,
 output wire [31:0] context_faults,
 output wire context_pending,context_enqueue,context_retire,core_input_fault,window_source,core_input_active,
 output wire [63:0] context_windows,context_source_starts,context_token_ordinal
);
 wire clk=rf_clk;
 wire [11:0] awaddr={8'd0,f_awaddr},araddr={8'd0,f_araddr};
 wire awvalid=f_awvalid,wvalid=f_wvalid,bready=f_bready,arvalid=f_arvalid,rready=f_rready;
 wire awready,wready,bvalid,arready,rvalid;wire [31:0] wdata=f_wdata;wire [31:0] rdata;wire [3:0] wstrb=f_wstrb;wire [1:0] bresp,rresp;
 // Explicit aliases keep the pinned VHDL instance's port wiring reviewable.
 wire reference_axi_resetn=fft_axi_resetn;
 assign f_awready=awready;assign f_wready=wready;assign f_bvalid=bvalid;assign f_bresp=bresp;
 assign f_arready=arready;assign f_rvalid=rvalid;assign f_rresp=rresp;assign f_rdata=rdata;
 wire [11:0] count_sc;wire [4:0] count_symbol;
 wire fifo_error,marker,rv,iv,rl,il;wire [31:0] re_data,im_data;wire [3:0] rk,ik;
 rx72_guarded_core_wrp reference (
  .observed_trigger_accept(),.observed_first_input(),.observed_window_source(window_source),
  .observed_input_active(core_input_active),.observed_input_fault(core_input_fault),.observed_core_resetn(),
  .observed_fft_input_present(),.observed_fft_input_reset(),.observed_fft_fifo_select(),.observed_fft_direct_valid(),
  .observed_fft_input_re(),.observed_fft_input_im(),
  .GlobalStart(global_start),.countSCOut(count_sc),.countOFDMOut(count_symbol),.fifoErrorOut(fifo_error),.triggerOut(marker),
  .s00_axi_aclk(clk),.s00_axi_aresetn(reference_axi_resetn),.s00_axi_awaddr(awaddr[3:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(awvalid),.s00_axi_awready(awready),
  .s00_axi_wdata(wdata),.s00_axi_wstrb(wstrb),.s00_axi_wvalid(wvalid),.s00_axi_wready(wready),.s00_axi_bresp(bresp),.s00_axi_bvalid(bvalid),.s00_axi_bready(bready),
  .s00_axi_araddr(araddr[3:0]),.s00_axi_arprot(3'd0),.s00_axi_arvalid(arvalid),.s00_axi_arready(arready),.s00_axi_rdata(rdata),.s00_axi_rresp(rresp),.s00_axi_rvalid(rvalid),.s00_axi_rready(rready),
  .s00_axis_aclk(clk),.s00_axis_aresetn(rf_resetn),.s00_axis_tready(in_re_ready),.s00_axis_tdata(din_re),.s00_axis_tkeep(4'hf),.s00_axis_tlast(din_last),.s00_axis_tvalid(din_valid),
  .s01_axis_aclk(clk),.s01_axis_aresetn(rf_resetn),.s01_axis_tready(in_im_ready),.s01_axis_tdata(din_im),.s01_axis_tkeep(4'hf),.s01_axis_tlast(din_last),.s01_axis_tvalid(din_qvalid),
  .m00_axis_aclk(clk),.m00_axis_aresetn(rf_resetn),.m00_axis_tvalid(rv),.m00_axis_tdata(re_data),.m00_axis_tkeep(rk),.m00_axis_tlast(rl),.m00_axis_tready(1'b1),
  .m01_axis_aclk(clk),.m01_axis_aresetn(rf_resetn),.m01_axis_tvalid(iv),.m01_axis_tdata(im_data),.m01_axis_tkeep(ik),.m01_axis_tlast(il),.m01_axis_tready(1'b1));
 wire event_fire,event_sof,event_last;wire [63:0] event_data;wire [7:0] event_keep;wire [31:0] tap_source_faults;
 rx72_grid_tap tap(.clk(rf_clk),.resetn(rf_resetn),.enable(1'b1),.profile_ok(profile_ok),
  .re_data(re_data),.im_data(im_data),.re_valid(rv),.im_valid(iv),.re_ready(1'b1),.im_ready(1'b1),
  .re_last(rl),.im_last(il),.re_keep(rk),.im_keep(ik),.count_sc(count_sc),.count_symbol(count_symbol),.marker(marker),.fifo_error(fifo_error),
  .event_fire(event_fire),.event_data(event_data),.event_keep(event_keep),.event_sof(event_sof),.event_last(event_last),
  .source_faults(tap_source_faults),.faults(tap_faults),.observed_starts(tap_starts),.observed_complete(tap_complete),.active(tap_active));
 // The network exports only its RF-synchronized sticky fatal level. The
 // guard never feeds its own fault back into upstream_faults.
 wire network_fatal_rf;
 wire [31:0] base_source_faults=tap_source_faults |
  (core_input_fault ? 32'h08000000:32'd0) |
  (configuration_faults!=0 ? 32'h20000000:32'd0) |
  (network_fatal_rf ? 32'h40000000:32'd0);
 wire [31:0] source_faults=base_source_faults | (context_faults!=0 ? 32'h10000000:32'd0);
 wire [511:0] frozen_context;
 wire [31:0] context_latched_faults,context_upstream_faults,context_pending_cycles;
 wire context_event_admission_fault;
 rx_window_context_admission association(
  .event_sof(event_sof),.event_admission_fault(context_event_admission_fault),
  .clk(rf_clk),.resetn(axis_resetn),.rf_resetn(rf_resetn),.global_start(global_start),
  .source_window(window_source),.source_active(core_input_active),.output_active(tap_active),
  .all_source_sof(event_fire && event_sof),.input_context(source_context),.upstream_faults(base_source_faults),
  .enqueue_accepted(context_enqueue),.retire_accepted(context_retire),.held_context(frozen_context),
  .source_token_ordinal(context_token_ordinal),.source_faults(context_faults),
  .faults(context_latched_faults),.upstream_faults_latched(context_upstream_faults),
  .observed_windows(context_windows),.observed_source_starts(context_source_starts),
  .pending(context_pending),.pending_cycles(context_pending_cycles));
 // event_fire implies tap_source_faults==0 by the tap equation, and
 // core_input_fault==0 because guarded-core output valid is reset-masked.
 // Configuration/network faults remain independent same-edge admission fences.
 wire source_admission_fault=context_event_admission_fault || configuration_faults!=0 || network_fatal_rf;
 rxr1_admission_context_mac_path_candidate #(.DEST_MAC(DEST_MAC),.SOURCE_MAC(SOURCE_MAC),.SOURCE_IP(SOURCE_IP),.DEST_IP(DEST_IP),.UDP_PORT(UDP_PORT),
  .OWNER_BITS(OWNER_BITS),.FRAME_DEADLINE_CYCLES(FRAME_DEADLINE_CYCLES),.WIRE_DEADLINE_CYCLES(WIRE_DEADLINE_CYCLES)) network(
  .serializer_faults(egress_faults),.*);
endmodule
