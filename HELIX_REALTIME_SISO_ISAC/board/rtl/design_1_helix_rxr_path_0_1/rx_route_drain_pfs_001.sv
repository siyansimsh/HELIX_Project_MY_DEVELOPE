`default_nettype none

// After the RF side closes capture, transfer its captured-grid watermark.
// UDP reconciles every captured grid against the same publication decisions
// used by the banks. Only approved grids contribute to the MAC drain target.
module rx_route_drain_pfs_001 #(
    parameter integer DRAIN_LIMIT_UDP_CYCLES=32768
) (
    input wire rf_clk, udp_clk,
    input wire rf_route_fault, recorded_last_rf,
    input wire publication_decision_udp, publication_allow_udp,
    input wire run_udp_resetn, rx_egress_idle_udp,
    input wire [63:0] rx_enqueued_udp, rx_completed_udp,
    output wire draining_udp,
    output reg [63:0] drain_target_udp=0,
    output reg [31:0] drain_age_udp=0,
    output reg [31:0] udp_route_causes=0
);
    localparam [31:0] F_RF_ADMISSION=32'h00000400;
    localparam [31:0] F_DRAIN_DEADLINE=32'h00020000;
    reg [63:0] captured_packets_rf=0;
    reg fault_recorded_rf=0, snapshot_pending_rf=0, send_started_rf=0, send_rf=0;
    wire [63:0] received_target;
    wire acknowledged_rf, request_udp;

    always @(posedge rf_clk) begin
        // Freeze the live watermark once the first fault edge has retired.
        // The pending edge includes the LAST accepted on the fault edge.
        if(recorded_last_rf && (!fault_recorded_rf || snapshot_pending_rf))
            captured_packets_rf<=captured_packets_rf+64'd12;
        if(!fault_recorded_rf && rf_route_fault) begin
            fault_recorded_rf<=1;
            snapshot_pending_rf<=1;
        end
        // The recorded LAST represents exactly the previous RF edge.
        // Snapshot one edge after first fault to include a same-edge write.
        if(snapshot_pending_rf)
            snapshot_pending_rf<=0;
        if(fault_recorded_rf && !snapshot_pending_rf && !send_started_rf) begin
            send_rf<=1;
            send_started_rf<=1;
        end else if(send_rf && acknowledged_rf) begin
            send_rf<=0;
        end
    end
    xpm_cdc_handshake #(
        .WIDTH(64),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),
        .INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)
    ) target_cdc (
        .src_clk(rf_clk),.src_in(captured_packets_rf),.src_send(send_rf),.src_rcv(acknowledged_rf),
        .dest_clk(udp_clk),.dest_out(received_target),.dest_req(request_udp),.dest_ack(1'b0));

    // The producer's MAX_GRIDS guard bounds both decision counters.
    reg [63:0] decided_udp=0, allowed_udp=0;
    wire allowed_event=publication_decision_udp && publication_allow_udp;
    reg [63:0] captured_target_udp=0;
    reg have_target_udp=0, target_sealed_udp=0;
    wire fully_drained=target_sealed_udp && rx_egress_idle_udp &&
                       rx_enqueued_udp==drain_target_udp && rx_completed_udp==drain_target_udp;

    assign draining_udp=have_target_udp && run_udp_resetn && udp_route_causes==0;
    always @(posedge udp_clk) begin
        if(publication_decision_udp)
            decided_udp<=decided_udp+64'd12;
        if(allowed_event)
            allowed_udp<=allowed_udp+64'd12;
        if(request_udp && !have_target_udp) begin
            captured_target_udp<=received_target;
            have_target_udp<=1;
        end
        if(draining_udp) begin
            // Wait for the final registered decision, including any denial.
            if(!target_sealed_udp && decided_udp==captured_target_udp) begin
                drain_target_udp<=allowed_udp;
                target_sealed_udp<=1;
            end
            if(fully_drained)
                udp_route_causes<=F_RF_ADMISSION;
            else if(drain_age_udp==DRAIN_LIMIT_UDP_CYCLES-1)
                udp_route_causes<=F_RF_ADMISSION | F_DRAIN_DEADLINE;
            else
                drain_age_udp<=drain_age_udp+1'b1;
        end
    end
endmodule
`default_nettype wire
