`timescale 1ns/1ps
// Destination-clock reset release and handoff fences around unchanged core.
// Fault aborts all network/DSP/SM-AXI handoffs and holds the core in reset.
// Partial frames/AXI transactions are invalidated, not gracefully drained.
// Serializer/config counters may reset; the MAC owner completion prefix and
// C transaction ledger must be retained separately. No physical RF_STOP claim.
module legacy_lifetime_cdc_assembly(
 input wire clk,
 input wire rx_clk,
 input wire rf_clk,
 input wire resetn,
 input wire rx_resetn,
 input wire rf_resetn,
 input wire session_cancel,
 input wire side_info_completed,
 input wire [63:0] x_rxd,
 input wire [63:0] hrt_dma_data,
 input wire [63:0] return_input_data,
 input wire [7:0] x_rxc,
 input wire hrt_dma_valid,
 input wire hrt_dma_last,
 input wire ps_reply_valid,
 input wire return_input_valid,
 input wire return_input_last,
 input wire e_ready,
 input wire ps_ready,
 input wire rf_ready,
 input wire [31:0] ps_reply_data,
 input wire [31:0] wdata,
 input wire [4:0] awaddr,
 input wire [4:0] araddr,
 input wire [3:0] wstrb,
 input wire awvalid,
 input wire wvalid,
 input wire bready,
 input wire arvalid,
 input wire rready,
 output wire hrt_dma_ready,
 output wire ps_reply_ready,
 output wire return_input_ready,
 output wire awready,
 output wire wready,
 output wire bvalid,
 output wire arready,
 output wire rvalid,
 output wire tx_init,
 output wire rx_init,
 output wire [31:0] rdata,
 output wire [1:0] bresp,
 output wire [1:0] rresp,
 output wire [63:0] x_txd,
 output wire [63:0] e_data,
 output wire [63:0] ps_data,
 output wire [63:0] rf_data,
 output wire [7:0] x_txc,
 output wire [7:0] e_keep,
 output wire [7:0] ps_keep,
 output wire e_valid,
 output wire e_last,
 output wire endpoint_fault,
 output wire ps_valid,
 output wire ps_last,
 output wire ps_user,
 output wire rf_valid,
 output wire rf_last,
 output wire rx_bad,
 output wire rx_bad_fcs,
 output wire rx_over,
 output wire rx_fifo_bad,
 output wire rx_good,
 output wire mac_bad,
 output wire mac_over,
 output wire mac_under,
 output wire [63:0] validated,
 output wire [63:0] rejected,
 output wire [63:0] envelopes,
 output wire [63:0] route_enqueued,
 output wire [63:0] route_completed,
 output wire [63:0] route_dropped,
 output wire [63:0] route_legacy,
 output wire [31:0] rejection,
 output wire route_fault,
 output wire ingress_fault,
 output wire counter_fault,
 output wire [1:0] queued,
 output wire [6:0] errors,
 output wire observed_header,
 output wire [15:0] observed_port,
 output wire [15:0] observed_length,
 output wire [63:0] hrt_accepted,
 output wire [63:0] hrt_submitted,
 output wire [63:0] hrt_serialized,
 output wire [63:0] hrt_enqueued,
 output wire [63:0] hrt_completed,
 output wire [63:0] other_enqueued,
 output wire [63:0] other_completed,
 output wire [63:0] ps_accepted,
 output wire [63:0] ps_serialized,
 output wire [63:0] rf_accepted,
 output wire [63:0] rf_serialized,
 output wire [31:0] hrt_faults,
 output wire [31:0] ps_faults,
 output wire [31:0] rf_faults,
 output wire [31:0] owner_faults,
 output wire hrt_idle,
 output wire other_idle,
 output wire ps_idle,
 output wire rf_idle,
 output wire selected_other,
 output wire lifetime_armed,
 output wire [31:0] lifetime_faults,
 output wire lifetime_fatal,
 output wire lifetime_valid,
 output wire lifetime_core_resetn
);
 wire udp_local_resetn,rx_local_resetn,rf_local_resetn;
 // Raw reset assertions retain invalidation even with clk stopped. Launch a
 // registered, active-high reset to the destination synchronizers: no logic
 // cone between the launch Q and their CLR pins after polarity cancellation.
 wire all_raw_resetn=resetn && rx_resetn && rf_resetn;
 reg reset_launch=1'b1;
 always @(posedge clk or negedge all_raw_resetn)
  if(!all_raw_resetn)reset_launch<=1'b1;
  else reset_launch<=!lifetime_valid;
 wire release_requestn=!reset_launch;
 legacy_domain_reset_release udp_release(.clk(clk),.permitn(release_requestn),.resetn(udp_local_resetn));
 legacy_domain_reset_release rx_release(.clk(rx_clk),.permitn(release_requestn),.resetn(rx_local_resetn));
 legacy_domain_reset_release rf_release(.clk(rf_clk),.permitn(release_requestn),.resetn(rf_local_resetn));
 wire core_arready;
 assign arready=core_arready && udp_local_resetn;
 wire core_awready;
 assign awready=core_awready && udp_local_resetn;
 wire core_bvalid;
 assign bvalid=core_bvalid && udp_local_resetn;
 wire core_e_valid;
 assign e_valid=core_e_valid && udp_local_resetn;
 wire core_hrt_dma_ready;
 assign hrt_dma_ready=core_hrt_dma_ready && udp_local_resetn;
 wire core_ps_reply_ready;
 assign ps_reply_ready=core_ps_reply_ready && udp_local_resetn;
 wire core_ps_valid;
 assign ps_valid=core_ps_valid && udp_local_resetn;
 wire core_return_input_ready;
 assign return_input_ready=core_return_input_ready && rf_local_resetn;
 wire core_rf_valid;
 assign rf_valid=core_rf_valid && rf_local_resetn;
 wire core_rvalid;
 assign rvalid=core_rvalid && udp_local_resetn;
 wire core_rx_init;
 assign rx_init=core_rx_init && udp_local_resetn;
 wire core_tx_init;
 assign tx_init=core_tx_init && udp_local_resetn;
 wire core_wready;
 assign wready=core_wready && udp_local_resetn;
 assign lifetime_core_resetn=udp_local_resetn;
 legacy_reset_lifetime lifetime(.clk(clk),.udp_resetn(resetn),.rx_resetn(rx_resetn),.rf_resetn(rf_resetn),
  .armed(lifetime_armed),.faults(lifetime_faults),.fatal(lifetime_fatal),.valid(lifetime_valid));
 legacy_return_assembly_candidate core(
  .clk(clk),
  .rx_clk(rx_clk),
  .rf_clk(rf_clk),
  .resetn(lifetime_core_resetn),
  .rx_resetn(rx_local_resetn),
  .rf_resetn(rf_local_resetn),
  .session_cancel(session_cancel),
  .side_info_completed(side_info_completed),
  .x_rxd(x_rxd),
  .hrt_dma_data(hrt_dma_data),
  .return_input_data(return_input_data),
  .x_rxc(x_rxc),
  .hrt_dma_valid(hrt_dma_valid && udp_local_resetn),
  .hrt_dma_last(hrt_dma_last),
  .ps_reply_valid(ps_reply_valid && udp_local_resetn),
  .return_input_valid(return_input_valid && rf_local_resetn),
  .return_input_last(return_input_last),
  .e_ready(e_ready && udp_local_resetn),
  .ps_ready(ps_ready && udp_local_resetn),
  .rf_ready(rf_ready && rf_local_resetn),
  .ps_reply_data(ps_reply_data),
  .wdata(wdata),
  .awaddr(awaddr),
  .araddr(araddr),
  .wstrb(wstrb),
  .awvalid(awvalid && udp_local_resetn),
  .wvalid(wvalid && udp_local_resetn),
  .bready(bready && udp_local_resetn),
  .arvalid(arvalid && udp_local_resetn),
  .rready(rready && udp_local_resetn),
  .hrt_dma_ready(core_hrt_dma_ready),
  .ps_reply_ready(core_ps_reply_ready),
  .return_input_ready(core_return_input_ready),
  .awready(core_awready),
  .wready(core_wready),
  .bvalid(core_bvalid),
  .arready(core_arready),
  .rvalid(core_rvalid),
  .tx_init(core_tx_init),
  .rx_init(core_rx_init),
  .rdata(rdata),
  .bresp(bresp),
  .rresp(rresp),
  .x_txd(x_txd),
  .e_data(e_data),
  .ps_data(ps_data),
  .rf_data(rf_data),
  .x_txc(x_txc),
  .e_keep(e_keep),
  .ps_keep(ps_keep),
  .e_valid(core_e_valid),
  .e_last(e_last),
  .endpoint_fault(endpoint_fault),
  .ps_valid(core_ps_valid),
  .ps_last(ps_last),
  .ps_user(ps_user),
  .rf_valid(core_rf_valid),
  .rf_last(rf_last),
  .rx_bad(rx_bad),
  .rx_bad_fcs(rx_bad_fcs),
  .rx_over(rx_over),
  .rx_fifo_bad(rx_fifo_bad),
  .rx_good(rx_good),
  .mac_bad(mac_bad),
  .mac_over(mac_over),
  .mac_under(mac_under),
  .validated(validated),
  .rejected(rejected),
  .envelopes(envelopes),
  .route_enqueued(route_enqueued),
  .route_completed(route_completed),
  .route_dropped(route_dropped),
  .route_legacy(route_legacy),
  .rejection(rejection),
  .route_fault(route_fault),
  .ingress_fault(ingress_fault),
  .counter_fault(counter_fault),
  .queued(queued),
  .errors(errors),
  .observed_header(observed_header),
  .observed_port(observed_port),
  .observed_length(observed_length),
  .hrt_accepted(hrt_accepted),
  .hrt_submitted(hrt_submitted),
  .hrt_serialized(hrt_serialized),
  .hrt_enqueued(hrt_enqueued),
  .hrt_completed(hrt_completed),
  .other_enqueued(other_enqueued),
  .other_completed(other_completed),
  .ps_accepted(ps_accepted),
  .ps_serialized(ps_serialized),
  .rf_accepted(rf_accepted),
  .rf_serialized(rf_serialized),
  .hrt_faults(hrt_faults),
  .ps_faults(ps_faults),
  .rf_faults(rf_faults),
  .owner_faults(owner_faults),
  .hrt_idle(hrt_idle),
  .other_idle(other_idle),
  .ps_idle(ps_idle),
  .rf_idle(rf_idle),
  .selected_other(selected_other));
endmodule
