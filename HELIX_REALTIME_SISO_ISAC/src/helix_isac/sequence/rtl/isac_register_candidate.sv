`timescale 1ns/1ps
// Component candidate: event inputs are already in the RF clock domain.
module isac_register_candidate (
 input wire rf_clk,rf_resetn,axi_clk,axi_resetn,
 input wire commit_event,release_event,start_event,complete_event,
 input wire [31:0] p3_status_rf,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready
);
 wire [1023:0] state_words,bank_words;
 wire instance_valid;wire [63:0] instance_nonce;
 wire bind_valid,bind_ready,bind_busy,bound_axi,bind_fault;wire [63:0] bind_nonce,nonce_axi;
 wire latch_valid,release_valid,snapshot_ready,bank_valid,snapshot_fault;
 wire [63:0] latch_cookie,release_cookie;
 isac_sequence_core core(.*);
 isac_instance_bridge binding(.axi_clk(axi_clk),.rf_clk(rf_clk),.rf_resetn(rf_resetn),.bind_valid(bind_valid),.bind_nonce(bind_nonce),
  .core_bound(state_words[2*32+1]),.core_nonce(state_words[4*32+:64]),.bind_ready(bind_ready),.bind_busy(bind_busy),.bound_axi(bound_axi),.bind_fault(bind_fault),
  .nonce_axi(nonce_axi),.instance_valid(instance_valid),.instance_nonce(instance_nonce));
 isac_snapshot_port snapshots(.rf_clk(rf_clk),.axi_clk(axi_clk),.state_words(state_words),.latch_valid(latch_valid),.release_valid(release_valid),
  .latch_cookie(latch_cookie),.release_cookie(release_cookie),.latch_ready(snapshot_ready),.bank_valid(bank_valid),.command_fault(snapshot_fault),.bank_words(bank_words));
 isac_register_frontend registers(.*);
endmodule
