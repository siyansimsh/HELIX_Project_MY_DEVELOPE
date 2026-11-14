`timescale 1ns/1ps
// One immutable peer; HRT has its OWN MAC-owner lane. The other lane carries
// original ARP plus PS four-byte replies and whole SM-return UDP packets.
// One original MAC is external. Digital TERM is not PHY/remote/RF completion.
// control_reply_eth_egress and legacy_ps_eth_egress are generated, pinned
// derivations of the unchanged shared rxm1_eth_egress protocol composition.
module legacy_return_mac_observed #(
 parameter [47:0] LOCAL_MAC=48'h020000000001,PEER_MAC=48'h020000000002,
 parameter [31:0] LOCAL_IP=32'hc6336402,PEER_IP=32'hc0000201,
 parameter [15:0] CONTROL_PORT=10000,PEER_CONTROL_PORT=42000,RF_PORT=10001,
 parameter integer OWNER_BITS=6
)(
 input wire clk,resetn,
 input wire [63:0] hrt_data,input wire [7:0] hrt_keep,input wire hrt_valid,hrt_last,output wire hrt_ready,
 input wire [63:0] arp_data,input wire [7:0] arp_keep,input wire arp_valid,arp_last,arp_user,output wire arp_ready,
 input wire [31:0] ps_reply,input wire ps_valid,output wire ps_ready,
 input wire [63:0] rf_data,input wire rf_valid,rf_last,output wire rf_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] xgmii_data,input wire [7:0] xgmii_ctrl,
 input wire mac_bad_frame,mac_overflow,mac_underflow,
 output wire [63:0] hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,
 output wire [63:0] other_enqueued,other_completed,ps_accepted,ps_serialized,rf_accepted,rf_serialized,
 output wire [31:0] hrt_faults,ps_faults,rf_faults,mac_faults,
 output wire hrt_idle,other_idle,ps_idle,rf_idle,output wire selected_other
 ,input wire [11:0] event_awaddr,input wire event_awvalid,output wire event_awready,
 input wire [31:0] event_wdata,input wire [3:0] event_wstrb,input wire event_wvalid,output wire event_wready,
 output wire [1:0] event_bresp,output wire event_bvalid,input wire event_bready,
 input wire [11:0] event_araddr,input wire event_arvalid,output wire event_arready,
 output wire [31:0] event_rdata,output wire [1:0] event_rresp,output wire event_rvalid,input wire event_rready,
 output wire event_irq,output wire [31:0] event_fatal
);
 wire core_hrt_ready,permit;
 assign hrt_ready=core_hrt_ready && permit;
 legacy_return_mac_candidate #(.LOCAL_MAC(LOCAL_MAC),.PEER_MAC(PEER_MAC),.LOCAL_IP(LOCAL_IP),.PEER_IP(PEER_IP),
  .CONTROL_PORT(CONTROL_PORT),.PEER_CONTROL_PORT(PEER_CONTROL_PORT),.RF_PORT(RF_PORT),.OWNER_BITS(OWNER_BITS)) core(
  .hrt_valid(hrt_valid && permit),.hrt_ready(core_hrt_ready),.*);
 hrt_wire_event_csr #(.PEER_IP(PEER_IP),.PEER_PORT(PEER_CONTROL_PORT),.LOCAL_PORT(CONTROL_PORT)) event_source(
  .clk(clk),.resetn(resetn),.hrt_data(hrt_data),.hrt_keep(hrt_keep),.hrt_valid(hrt_valid && permit),.hrt_offer(hrt_valid),.hrt_ready(core_hrt_ready),.hrt_last(hrt_last),.hrt_user(1'b0),
  .accepted(hrt_accepted),.submitted(hrt_submitted),.serialized(hrt_serialized),.enqueued(hrt_enqueued),.completed(hrt_completed),.hrt_idle(hrt_idle),
  .source_faults(hrt_faults|ps_faults|rf_faults|mac_faults|{29'd0,mac_bad_frame,mac_overflow,mac_underflow}),.permit(permit),.irq(event_irq),.fatal(event_fatal),
  .s_awaddr(event_awaddr),.s_awvalid(event_awvalid),.s_awready(event_awready),.s_wdata(event_wdata),.s_wstrb(event_wstrb),.s_wvalid(event_wvalid),.s_wready(event_wready),
  .s_bresp(event_bresp),.s_bvalid(event_bvalid),.s_bready(event_bready),.s_araddr(event_araddr),.s_arvalid(event_arvalid),.s_arready(event_arready),
  .s_rdata(event_rdata),.s_rresp(event_rresp),.s_rvalid(event_rvalid),.s_rready(event_rready));
endmodule
