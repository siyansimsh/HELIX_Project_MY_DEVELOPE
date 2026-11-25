`timescale 1ns/1ps
// One configuration lifetime. No software reset clears a fault or snapshot.
// Raw reset pulses are retained even when UDP is stopped; source fault levels
// must already be sticky in their named domain. Snapshot is AFTER fencing.
module platform_fault_fence_shared_s02 #(
 // F2: UDP-clock cold qualification of the raw reset tap. 2^18 udp_clk cycles ~= 1.68 ms.
 parameter integer QUAL_CYCLES=262144
)(
 input wire udp_clk,rf_clk,ps_clk,udp_resetn,mac_rx_resetn,cfg_rf_resetn,
 input wire retained_ps_emergency,emergency_event,
 input wire [31:0] udp_causes,rf_causes,ps_causes,
 input wire [191:0] owner_enqueued,owner_completed,
 output wire run_udp_resetn,run_rf_resetn,fault_irq_ps,
 output reg [31:0] first_causes=0,
 output reg snapshot_valid_ps=0,output reg [447:0] snapshot_ps=0,
 output wire s02_fabric_ready_udp, raw_lifetime_valid, retained_lifetime_valid,output wire [31:0] raw_reset_faults,
 output wire raw_pre_qual_reset_seen
);
 wire armed,raw_fatal;
 assign retained_lifetime_valid = armed && !raw_fatal;
 pfs_udp_reset_lifetime_tap #(.QUAL_CYCLES(QUAL_CYCLES)) raw_lifetime(.clk(udp_clk),.udp_resetn(udp_resetn),.rx_resetn(mac_rx_resetn),.rf_resetn(cfg_rf_resetn),
  .armed(armed),.faults(raw_reset_faults),.fatal(raw_fatal),.valid(raw_lifetime_valid),.fabric_observed(),.fabric_ready(s02_fabric_ready_udp),
  .pre_qual_reset_seen(raw_pre_qual_reset_seen));
 wire [31:0] rf_causes_udp,ps_causes_udp;
 xpm_cdc_array_single #(.WIDTH(32),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0)) rf_faults_cdc(
  .src_clk(rf_clk),.src_in(rf_causes),.dest_clk(udp_clk),.dest_out(rf_causes_udp));
 xpm_cdc_array_single #(.WIDTH(32),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0)) ps_faults_cdc(
  .src_clk(ps_clk),.src_in(ps_causes),.dest_clk(udp_clk),.dest_out(ps_causes_udp));
 // Bits are independent sticky category flags, not an atomic multi-bit count.
 // The IRQ and reset assertion bypass UDP. Only the PFS1 attribution
 // and snapshot wait for UDP to resume. Bit16 is the emergency category.
 wire emergency_seen_udp;
 xpm_cdc_single #(.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0)) emergency_cdc(
  .src_clk(1'b0),.src_in(emergency_event),.dest_clk(udp_clk),.dest_out(emergency_seen_udp));
 // After emergency assertion, wait for its CDC witness before observing
 // fault categories. Outputs already fenced can create secondary faults.
 // Once tripped, the old first-cause snapshot is never replaced.
 // Each stop domain retains the emergency with its own PRE-only latch.
 wire udp_terminal_stop;
 (* DONT_TOUCH="TRUE" *) FDPE #(.INIT(1'b0)) udp_terminal_event_reg (
     .C(1'b0), .CE(1'b0), .D(1'b0), .PRE(retained_ps_emergency), .Q(udp_terminal_stop));
 wire ordinary_sample_enable;
 legacy_domain_reset_release ordinary_sample_release(.clk(udp_clk),
  .permitn(!udp_terminal_stop),.resetn(ordinary_sample_enable));
 // The independent sticky reset bits may arrive on different UDP cycles.
 wire [2:0] raw_faults_udp;
 xpm_cdc_array_single #(.WIDTH(3),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0))
  raw_attribution(.src_clk(1'b0),.src_in(raw_reset_faults[2:0]),
                  .dest_clk(udp_clk),.dest_out(raw_faults_udp));
 wire [31:0] ordinary_causes=udp_causes|rf_causes_udp|ps_causes_udp;
 reg tripped=0,attributed=0;
 reg [31:0] pending_causes=0;
 reg [2:0] ordinary_commit_pipe=0;
 reg [2:0] raw_attribution_mask=0;
 always @(posedge udp_clk) begin
  // Fence ordinary faults on the existing edge. Delay only the diagnostic
  // decision to align it with a raw fault sampled on that same UDP edge.
  ordinary_commit_pipe<={ordinary_commit_pipe[1:0],1'b0};
  if(armed && !tripped) begin
   if(emergency_seen_udp || raw_faults_udp!=0) tripped<=1;
   else if(ordinary_sample_enable && ordinary_causes!=0)begin
    tripped<=1;
    pending_causes<=ordinary_causes;
    ordinary_commit_pipe<=3'b001;
   end
  end
  if(armed && !attributed) begin
   if(emergency_seen_udp)begin
    attributed<=1;
    first_causes<=32'h00010000;
    raw_attribution_mask<=raw_faults_udp;
   end else if(ordinary_sample_enable && (raw_faults_udp!=0 || ordinary_commit_pipe[2]))begin
    attributed<=1;
    first_causes<=raw_faults_udp!=0 ? {29'd0,raw_faults_udp} : pending_causes;
    raw_attribution_mask<=raw_faults_udp;
   end
  end
 end
 // Raw reset faults stop traffic through raw_fatal once armed.
 reg reset_launch=1;
 always @(posedge udp_clk) reset_launch<=!armed || tripped;
 // Dedicated stop bypasses the UDP-clocked launch and the PFS1 bank.
 wire release_requestn=!reset_launch && !raw_fatal && !udp_terminal_stop;
 legacy_domain_reset_release udp_release(.clk(udp_clk),.permitn(release_requestn),.resetn(run_udp_resetn));
 // Synchronize only the UDP launch permission. Keep the independent
 // raw and emergency gates directly on the RF reset assertion path.
 wire rf_launch_valid;
 xpm_cdc_async_rst #(.DEST_SYNC_FF(2),.INIT_SYNC_FF(1),.RST_ACTIVE_HIGH(0))
  launch_to_rf(.dest_clk(rf_clk),.src_arst(!reset_launch),.dest_arst(rf_launch_valid));
 // Keep the startup guard under the same global reset as its XPM.
 wire [1:0] rf_clock_seen;
 FDRE #(.INIT(1'b0)) rf_clock_seen_first
     (.C(rf_clk), .R(1'b0), .CE(1'b1), .D(1'b1), .Q(rf_clock_seen[0]));
 FDRE #(.INIT(1'b0)) rf_clock_seen_second
     (.C(rf_clk), .R(1'b0), .CE(1'b1), .D(rf_clock_seen[0]), .Q(rf_clock_seen[1]));
 // The RF island retains a terminal emergency for this configuration.
 // Assertion also works with every fabric clock stopped. Only the local
 // launch and cold guard can release the final two RF stages.
 wire rf_terminal_stop;
 (* DONT_TOUCH="TRUE" *) FDPE #(.INIT(1'b0)) rf_terminal_event_reg (
     .C(1'b0), .CE(1'b0), .D(1'b0), .PRE(retained_ps_emergency), .Q(rf_terminal_stop));
 wire rf_release_requestn=rf_launch_valid && rf_clock_seen[1] && !raw_fatal && !rf_terminal_stop;
 legacy_domain_reset_release rf_release(.clk(rf_clk),.permitn(rf_release_requestn),.resetn(run_rf_resetn));
 // Capture the ordinary fault without a UDP edge. The parent combines
 // this PS-domain IRQ with the separately synchronized emergency witness.
 wire ordinary_fault_async=raw_fatal || tripped;
 reg ordinary_fault_event=0;
 always @(posedge udp_clk or posedge ordinary_fault_async)
  if(ordinary_fault_async)ordinary_fault_event<=1;
 xpm_cdc_single #(.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0)) irq_cdc(
  .src_clk(udp_clk),.src_in(ordinary_fault_event),.dest_clk(ps_clk),.dest_out(fault_irq_ps));
 reg prefix_frozen=0,captured=0,snapshot_started=0,send_snapshot=0;
 reg [447:0] snapshot_udp=0;
 wire snapshot_received,snapshot_req;wire [447:0] snapshot_words_ps;
 always @(posedge udp_clk)begin
  if(send_snapshot && snapshot_received)send_snapshot<=0;
  // Retain the original fenced counter sampling condition. Attribution and
  // its raw mask are committed separately into the same immutable bank.
  if(tripped && !run_udp_resetn && !prefix_frozen)begin
   snapshot_udp[383:0]<={owner_enqueued,owner_completed};
   prefix_frozen<=1;
  end
  if(tripped && !run_udp_resetn && attributed && !captured)begin
   snapshot_udp[447:384]<={first_causes,29'd0,raw_attribution_mask};
   captured<=1;
  end
  // A full edge separates bank freeze from SEND. The held bank never changes.
  if(captured && !snapshot_started)begin send_snapshot<=1;snapshot_started<=1;end
 end
 xpm_cdc_handshake #(.WIDTH(448),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) snapshot_cdc(
  .src_clk(udp_clk),.src_in(snapshot_udp),.src_send(send_snapshot),.src_rcv(snapshot_received),
  .dest_clk(ps_clk),.dest_out(snapshot_words_ps),.dest_req(snapshot_req),.dest_ack(1'b0));
 always @(posedge ps_clk)if(snapshot_req && !snapshot_valid_ps)begin snapshot_ps<=snapshot_words_ps;snapshot_valid_ps<=1;end
endmodule

`timescale 1ns/1ps

// Each raw reset can close the warm lifetime while UDP is stopped. Cold
// arming samples only the locally synchronized releases.
module pfs_udp_reset_lifetime_tap #(
    parameter integer QUAL_CYCLES=262144
)(
    input wire clk, udp_resetn, rx_resetn, rf_resetn,
    output reg armed=0,
    output wire [31:0] faults,
    output wire fatal, valid, fabric_observed, fabric_ready,
    // F2: sticky, a cold release dropped again before qualification completed.
    output wire pre_qual_reset_seen
);
    wire udp_cold_up, rx_cold_up, rf_cold_up;
    // XPM initializes deasserted. Require two local edges before arming.
    // Keep the startup guard under the same global reset as its XPM.
    wire [1:0] cold_clock_seen;
    FDRE #(.INIT(1'b0)) cold_clock_seen_first
        (.C(clk), .R(1'b0), .CE(1'b1), .D(1'b1), .Q(cold_clock_seen[0]));
    FDRE #(.INIT(1'b0)) cold_clock_seen_second
        (.C(clk), .R(1'b0), .CE(1'b1), .D(cold_clock_seen[0]), .Q(cold_clock_seen[1]));

    xpm_cdc_async_rst #(.DEST_SYNC_FF(2),.INIT_SYNC_FF(1),.RST_ACTIVE_HIGH(0))
      udp_cold_release(.dest_clk(clk),.src_arst(udp_resetn),.dest_arst(udp_cold_up));
    xpm_cdc_async_rst #(.DEST_SYNC_FF(2),.INIT_SYNC_FF(1),.RST_ACTIVE_HIGH(0))
      rx_cold_release(.dest_clk(clk),.src_arst(rx_resetn),.dest_arst(rx_cold_up));
    xpm_cdc_async_rst #(.DEST_SYNC_FF(2),.INIT_SYNC_FF(1),.RST_ACTIVE_HIGH(0))
      rf_cold_release(.dest_clk(clk),.src_arst(rf_resetn),.dest_arst(rf_cold_up));

    // After arming, raw assertion can set a fault without a clock.
    // Deassertion never clears a retained event.
    wire udp_warm_reset=armed && !udp_resetn;
    wire udp_event;
    (* DONT_TOUCH="TRUE" *) FDPE #(.INIT(1'b0)) udp_event_reg (
        .Q(udp_event), .C(1'b0), .CE(1'b0), .D(1'b0), .PRE(udp_warm_reset));
    wire rx_warm_reset=armed && !rx_resetn;
    wire rx_event;
    (* DONT_TOUCH="TRUE" *) FDPE #(.INIT(1'b0)) rx_event_reg (
        .Q(rx_event), .C(1'b0), .CE(1'b0), .D(1'b0), .PRE(rx_warm_reset));
    wire rf_warm_reset=armed && !rf_resetn;
    wire rf_event;
    (* DONT_TOUCH="TRUE" *) FDPE #(.INIT(1'b0)) rf_event_reg (
        .Q(rf_event), .C(1'b0), .CE(1'b0), .D(1'b0), .PRE(rf_warm_reset));

    // F2: all cold releases must hold for QUAL_CYCLES consecutive edges before arming, so the
    // standard FSBL PL reset pulse (and the PHY/RF resets that follow it) is a cold start.
    // Arming still gates reset_launch exactly as before; only its first time moves later.
    localparam integer QW=$clog2(QUAL_CYCLES+1);
    reg [QW-1:0] qual_count=0;
    reg qual_seen_up=0, pre_qual_seen=0;
    assign pre_qual_reset_seen=pre_qual_seen;
    wire cold_all_up=cold_clock_seen[1] && udp_cold_up && rx_cold_up && rf_cold_up;
    always @(posedge clk)
        if (!armed) begin
            if (!cold_all_up) begin
                qual_count<=0;
                if (qual_seen_up) pre_qual_seen<=1'b1;
            end else begin
                qual_seen_up<=1'b1;
                if (qual_count==QUAL_CYCLES-1) armed<=1;
                else qual_count<=qual_count+1'b1;
            end
        end
    assign fabric_observed=rf_cold_up;
    assign fabric_ready=rf_cold_up && cold_clock_seen[1];
    assign faults={29'd0,rf_event,rx_event,udp_event};
    assign fatal=|faults;
    assign valid=armed && !fatal && udp_resetn && rx_resetn && rf_resetn;
endmodule
