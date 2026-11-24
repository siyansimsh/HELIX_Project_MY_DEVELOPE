`timescale 1ns/1ps
// Component integration only. Input events must already have the pinned RX72
// boundary qualification. Egress observations belong to one selected RXM1
// path, not all traffic or an acknowledgement that the Host received data.
module rxs1_pfs_session_001 (
 input wire rf_clk,rf_resetn,axis_resetn,udp_clk,udp_resetn,ctrl_clk,
 input wire bind_valid,input wire [63:0] bind_nonce,
 input wire event_fire,input wire [63:0] event_data,input wire [7:0] event_keep,
 input wire event_sof,event_last,input wire [31:0] source_faults,
 input wire source_admission_fault,
 output wire rx_commit_last_rf,recorded_last_rf,publication_decision_udp,publication_allow_udp,
 input wire [31:0] meta_flags,
 input wire [63:0] meta_tick,meta_sync_epoch,meta_cfo_epoch,meta_cpe_epoch,meta_nco_epoch,meta_clock_epoch,
 input wire [31:0] meta_tick_num,meta_tick_den,meta_tick_domain,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 input wire [63:0] egress_completed,input wire egress_idle,
 input wire [31:0] udp_path_faults,
 input wire command_valid,cancel_valid,input wire [7:0] command_op,
 input wire [63:0] command_cookie,command_nonce,ticket_cookie,
 output wire command_ready,input wire release_valid,input wire [63:0] release_cookie,
 output wire bank_valid,command_fault,output wire [1023:0] bank_words,
 output wire capture_running,capture_in_grid,output wire [31:0] session_faults
);
 wire selected_fire,producer_bound,producer_valid,producer_last,producer_ready,producer_sent;
 wire [63:0] producer_data,producer_nonce,producer_epoch,producer_issued,producer_next;
 wire producer_full;
 wire [7:0] producer_keep;
 wire [31:0] producer_faults,cdc_source_faults,cdc_dest_faults,udp_control_faults;
 wire [63:0] source_committed,dest_delivered;
 wire prepared,rf_request,rf_response_send,rf_response_received,rf_peer_fault;
 wire rf_delivery,rf_transport_stop,rf_grant_delivery;
 wire [199:0] rf_request_words;wire [1023:0] rf_response_words;
 wire [199:0] transport_payload,grant_payload;
 wire [63:0] observed_starts,observed_sent;
 wire accepted_sof_rf,recorded_sof_rf;
 wire publication_valid,publication_bank,resolution_valid,resolution_allow,resolution_bank;
 wire transport_lifetime_open,transport_reset_latched;
 // The FIFO retains a destructive short AXIS reset even while RF is stopped.
 // Fan that specific event into the existing local storage reset contract.
 wire storage_run=axis_resetn && !transport_reset_latched;
 wire [191:0] publication_identity,resolution_identity;
 // The mounted RXR binds ctrl_clk and udp_clk to the same physical clock.
 rxr_grid_publication publication (
  .rf_clk(rf_clk),.ctrl_clk(ctrl_clk),.offer_valid(publication_valid),.offer_bank(publication_bank),
  .offer_identity(publication_identity),.offer_take(),.resolve_valid(resolution_valid),
  .resolve_allow(resolution_allow),.resolve_bank(resolution_bank),.resolve_identity(resolution_identity),
  .decision_event(publication_decision_udp),.decision_allow(publication_allow_udp),
  .ctrl_blocked(cancel_valid || command_fault || !udp_resetn ||
                (udp_path_faults | cdc_dest_faults | udp_control_faults)!=0));
 rxs1_admission_capture_fence fence(
  .source_admission_fault(source_admission_fault),
  .rf_clk(rf_clk),.rf_resetn(rf_resetn),.axis_resetn(storage_run),
  .event_fire(event_fire),.event_sof(event_sof),.selected_fire(selected_fire),
  .accepted_sof_rf(accepted_sof_rf),.accepted_last_rf(rx_commit_last_rf),.recorded_sof_rf(recorded_sof_rf),
  .producer_bound(producer_bound),.producer_nonce(producer_nonce),.producer_epoch(producer_epoch),.producer_issued(producer_issued),.producer_next(producer_next),.producer_full(producer_full),
  .producer_valid(producer_valid),.producer_sent(producer_sent),.producer_faults(producer_faults),.source_faults(source_faults),
  .cdc_source_faults(cdc_source_faults),.source_committed(source_committed),.peer_fault(rf_peer_fault),
  .request_valid(rf_request),.request_words(rf_request_words),
  .transport_payload(transport_payload),.grant_payload(grant_payload),
  .rf_delivery(rf_delivery),.rf_transport_stop(rf_transport_stop),.rf_grant_delivery(rf_grant_delivery),.response_send(rf_response_send),.response_received(rf_response_received),
  .response_words(rf_response_words),.faults(session_faults),.running(capture_running),.prepared(prepared),.in_grid(capture_in_grid),
  .observed_starts(observed_starts),.observed_sent(observed_sent));
 rxm1_pfs_producer_001 producer(.rx_commit_last_rf(rx_commit_last_rf),
  .accepted_sof_rf(accepted_sof_rf),.recorded_sof_rf(recorded_sof_rf),.recorded_last_rf(recorded_last_rf),
  .transport_lifetime_open(transport_lifetime_open),
  .publication_valid(publication_valid),.publication_bank(publication_bank),
  .publication_identity(publication_identity),.resolution_valid(resolution_valid),
  .resolution_allow(resolution_allow),.resolution_bank(resolution_bank),.resolution_identity(resolution_identity),
  .write_admission_fault(source_admission_fault || cdc_source_faults!=0 || session_faults!=0),
  .clk(rf_clk),.rf_resetn(rf_resetn),.axis_resetn(storage_run),.bind_valid(bind_valid),.bind_nonce(bind_nonce),
  .input_fire(selected_fire),.input_offer(event_fire),.input_data(event_data),.input_keep(event_keep),.input_sof(event_sof),.input_last(event_last),.input_lost(1'b0),
  .source_faults(source_faults|cdc_source_faults|(session_faults!=0 ? 32'h80000000:32'd0)),
  .meta_flags(meta_flags),.meta_tick(meta_tick),.meta_sync_epoch(meta_sync_epoch),.meta_cfo_epoch(meta_cfo_epoch),.meta_cpe_epoch(meta_cpe_epoch),
  .meta_nco_epoch(meta_nco_epoch),.meta_clock_epoch(meta_clock_epoch),.meta_tick_num(meta_tick_num),.meta_tick_den(meta_tick_den),.meta_tick_domain(meta_tick_domain),
  .capture_ready(),.m_data(producer_data),.m_valid(producer_valid),.m_last(producer_last),.m_keep(producer_keep),.m_ready(producer_ready),
  .bound(producer_bound),.bound_nonce(producer_nonce),.epoch(producer_epoch),.issued_sequence(producer_issued),.next_idle_sequence(producer_next),.sequence_full(producer_full),.faults(producer_faults),
  .last_source_faults(),.last_fault_epoch(),.last_aborted_epoch(),.last_aborted_sequence(),.last_rejected_epoch(),.last_rejected_sequence(),
  .sent_valid(producer_sent),.sent_epoch(),.sent_sequence());
 rxm1_datagram_cdc transport(
  .s_clk(rf_clk),.s_reset(!axis_resetn),.m_clk(udp_clk),.m_reset(!udp_resetn),
  .s_data(producer_data),.s_keep(producer_keep),.s_valid(producer_valid),.s_last(producer_last),.s_user(1'b0),.s_ready(producer_ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .source_lifetime_open(transport_lifetime_open),.source_reset_latched(transport_reset_latched),.s_faults(cdc_source_faults),.m_faults(cdc_dest_faults),.s_committed(source_committed),.m_delivered(dest_delivered));
 rxs1_status_port control(
  .ctrl_clk(ctrl_clk),.rf_clk(rf_clk),.udp_clk(udp_clk),.udp_resetn(udp_resetn),
  .command_valid(command_valid),.cancel_valid(cancel_valid),.command_op(command_op),.command_cookie(command_cookie),.command_nonce(command_nonce),.ticket_cookie(ticket_cookie),
  .command_ready(command_ready),.release_valid(release_valid),.release_cookie(release_cookie),.bank_valid(bank_valid),.command_fault(command_fault),.bank_words(bank_words),
  .rf_request(rf_request),.rf_request_words(rf_request_words),
  .transport_payload(transport_payload),.grant_payload(grant_payload),
  .rf_delivery(rf_delivery),.rf_transport_stop(rf_transport_stop),.rf_grant_delivery(rf_grant_delivery),.rf_response_send(rf_response_send),.rf_response_words(rf_response_words),
  .rf_response_received(rf_response_received),.rf_peer_fault(rf_peer_fault),.udp_cdc_faults(cdc_dest_faults|udp_path_faults),.udp_delivered(dest_delivered),
  .egress_completed(egress_completed),.udp_valid(m_valid),.egress_idle(egress_idle),.udp_faults(udp_control_faults));
endmodule

`timescale 1ns/1ps
// The RF producer offers one immutable bank identity at a time. CTRL decides
// before any beat enters the serializer. A negative decision also closes the
// transfer. Neither a stopped clock nor an independent AXIS reset reuses it.
module rxr_grid_publication (
    input wire rf_clk, ctrl_clk,
    input wire offer_valid, offer_bank,
    input wire [191:0] offer_identity,
    output wire offer_take,
    output wire resolve_valid, resolve_allow, resolve_bank,
    output wire [191:0] resolve_identity,
    output wire decision_event, decision_allow,
    input wire ctrl_blocked
);
    reg request_send = 1'b0;
    reg in_flight = 1'b0;
    reg held_bank = 1'b0;
    reg [191:0] held_identity = 192'd0;
    wire request_received, ctrl_request;
    wire [191:0] ctrl_identity;
    reg ctrl_ack = 1'b0;
    reg reply_send = 1'b0, reply_allow = 1'b0;
    wire reply_received, rf_reply, rf_allow;
    wire ctrl_decide = ctrl_request && !ctrl_ack && !reply_send && !reply_received;

    assign decision_event = ctrl_decide;
    assign decision_allow = !ctrl_blocked && ctrl_identity[63:0] != 0 &&
                            ctrl_identity[127:64] != 0 && ctrl_identity[191:128] != 0;

    assign offer_take = offer_valid && !in_flight && !request_send && !request_received;
    assign resolve_valid = rf_reply && in_flight;
    assign resolve_allow = rf_allow;
    assign resolve_bank = held_bank;
    assign resolve_identity = held_identity;

    always @(posedge rf_clk) begin
        if (offer_take) begin
            held_bank <= offer_bank;
            held_identity <= offer_identity;
            request_send <= 1'b1;
            in_flight <= 1'b1;
        end
        if (request_send && request_received)
            request_send <= 1'b0;
        if (resolve_valid)
            in_flight <= 1'b0;
    end

    // ctrl_blocked includes cancel on this very edge, as well as retained
    // faults. A decision made before cancel is immutable while returning.
    always @(posedge ctrl_clk) begin
        if (!ctrl_request)
            ctrl_ack <= 1'b0;
        if (ctrl_decide) begin
            reply_allow <= decision_allow;
            ctrl_ack <= 1'b1;
            reply_send <= 1'b1;
        end
        if (reply_send && reply_received)
            reply_send <= 1'b0;
    end

    xpm_cdc_handshake #(.DEST_EXT_HSK(1), .DEST_SYNC_FF(3), .SRC_SYNC_FF(3),
                        .INIT_SYNC_FF(1), .SIM_ASSERT_CHK(1), .WIDTH(192)) offer (
        .src_clk(rf_clk), .src_in(held_identity), .src_send(request_send), .src_rcv(request_received),
        .dest_clk(ctrl_clk), .dest_out(ctrl_identity), .dest_req(ctrl_request), .dest_ack(ctrl_ack));
    xpm_cdc_handshake #(.DEST_EXT_HSK(0), .DEST_SYNC_FF(3), .SRC_SYNC_FF(3),
                        .INIT_SYNC_FF(1), .SIM_ASSERT_CHK(1), .WIDTH(1)) decision (
        .src_clk(ctrl_clk), .src_in(reply_allow), .src_send(reply_send), .src_rcv(reply_received),
        .dest_clk(rf_clk), .dest_out(rf_allow), .dest_req(rf_reply), .dest_ack(1'b0));

    // An orphan return cannot authorize a grid.
    // synthesis translate_off
    always @(posedge rf_clk)
        if (rf_reply && !in_flight) $fatal(1, "Unexpected RXR grid publication reply");
    // synthesis translate_on
endmodule
