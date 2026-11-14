`timescale 1ns/1ps
// One configuration lifetime. No software reset clears a fault or snapshot.
// Raw reset pulses are retained even when UDP is stopped; source fault levels
// must already be sticky in their named domain. Snapshot is AFTER fencing.
module platform_fault_fence(
 input wire udp_clk,rf_clk,ps_clk,udp_resetn,mac_rx_resetn,cfg_rf_resetn,
 input wire [31:0] udp_causes,rf_causes,ps_causes,
 input wire [191:0] owner_enqueued,owner_completed,
 output wire run_udp_resetn,run_rf_resetn,fault_irq_ps,
 output reg [31:0] first_causes=0,
 output reg snapshot_valid_ps=0,output reg [447:0] snapshot_ps=0,
 output wire raw_lifetime_valid,output wire [31:0] raw_reset_faults
);
 wire armed,raw_fatal;
 legacy_reset_lifetime raw_lifetime(.clk(udp_clk),.udp_resetn(udp_resetn),.rx_resetn(mac_rx_resetn),.rf_resetn(cfg_rf_resetn),
  .armed(armed),.faults(raw_reset_faults),.fatal(raw_fatal),.valid(raw_lifetime_valid));
 wire [31:0] rf_causes_udp,ps_causes_udp;
 xpm_cdc_array_single #(.WIDTH(32),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0)) rf_faults_cdc(
  .src_clk(rf_clk),.src_in(rf_causes),.dest_clk(udp_clk),.dest_out(rf_causes_udp));
 xpm_cdc_array_single #(.WIDTH(32),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0)) ps_faults_cdc(
  .src_clk(ps_clk),.src_in(ps_causes),.dest_clk(udp_clk),.dest_out(ps_causes_udp));
 // Bits are independent sticky category flags, not an atomic multi-bit count.
 wire [31:0] observed=udp_causes|rf_causes_udp|ps_causes_udp|{29'd0,raw_reset_faults[2:0]};
 reg tripped=0;
 always @(posedge udp_clk)if(armed && !tripped && observed!=0)begin tripped<=1;first_causes<=observed;end
 wire all_raw_resetn=udp_resetn && mac_rx_resetn && cfg_rf_resetn;
 reg reset_launch=1;
 always @(posedge udp_clk or negedge all_raw_resetn)
  if(!all_raw_resetn)reset_launch<=1;
  else reset_launch<=!raw_lifetime_valid || tripped;
 wire release_requestn=!reset_launch;
 legacy_domain_reset_release udp_release(.clk(udp_clk),.permitn(release_requestn),.resetn(run_udp_resetn));
 legacy_domain_reset_release rf_release(.clk(rf_clk),.permitn(release_requestn),.resetn(run_rf_resetn));
 // A reset pulse can assert IRQ before UDP resumes or a snapshot exists.
 // Never treat IRQ itself as a completion or as snapshot-valid.
 xpm_cdc_single #(.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0)) irq_cdc(
  .src_clk(udp_clk),.src_in(raw_fatal || tripped),.dest_clk(ps_clk),.dest_out(fault_irq_ps));
 reg captured=0,snapshot_started=0,send_snapshot=0;reg [447:0] snapshot_udp=0;
 wire snapshot_received,snapshot_req;wire [447:0] snapshot_words_ps;
 always @(posedge udp_clk)begin
  if(send_snapshot && snapshot_received)send_snapshot<=0;
  if(tripped && !run_udp_resetn && !captured)begin
   snapshot_udp<={first_causes,raw_reset_faults,owner_enqueued,owner_completed};captured<=1;
  end
  // A full edge separates bank freeze from SEND. The held bank never changes.
  if(captured && !snapshot_started)begin send_snapshot<=1;snapshot_started<=1;end
 end
 xpm_cdc_handshake #(.WIDTH(448),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) snapshot_cdc(
  .src_clk(udp_clk),.src_in(snapshot_udp),.src_send(send_snapshot),.src_rcv(snapshot_received),
  .dest_clk(ps_clk),.dest_out(snapshot_words_ps),.dest_req(snapshot_req),.dest_ack(1'b0));
 always @(posedge ps_clk)if(snapshot_req && !snapshot_valid_ps)begin snapshot_ps<=snapshot_words_ps;snapshot_valid_ps<=1;end
endmodule
