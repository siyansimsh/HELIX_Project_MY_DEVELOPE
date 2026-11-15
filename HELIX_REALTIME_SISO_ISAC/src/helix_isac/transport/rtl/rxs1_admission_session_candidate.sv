`timescale 1ns/1ps
// Component integration only. Input events must already have the pinned RX72
// boundary qualification. Egress observations belong to one selected RXM1
// path, not all traffic or an acknowledgement that the Host received data.
module rxs1_admission_session_candidate (
 input wire rf_clk,rf_resetn,axis_resetn,udp_clk,udp_resetn,ctrl_clk,
 input wire bind_valid,input wire [63:0] bind_nonce,
 input wire event_fire,input wire [63:0] event_data,input wire [7:0] event_keep,
 input wire event_sof,event_last,input wire [31:0] source_faults,
 input wire source_admission_fault,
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
 wire [63:0] producer_data,producer_nonce,producer_epoch,producer_issued;
 wire [7:0] producer_keep;
 wire [31:0] producer_faults,cdc_source_faults,cdc_dest_faults,udp_control_faults;
 wire [63:0] source_committed,dest_delivered;
 wire prepared,rf_request,rf_response_send,rf_response_received,rf_peer_fault;
 wire [199:0] rf_request_words;wire [1023:0] rf_response_words;
 wire [63:0] observed_starts,observed_sent;
 rxs1_admission_capture_fence fence(
  .source_admission_fault(source_admission_fault),
  .rf_clk(rf_clk),.rf_resetn(rf_resetn),.axis_resetn(axis_resetn),
  .event_fire(event_fire),.event_sof(event_sof),.event_last(event_last),.selected_fire(selected_fire),
  .producer_bound(producer_bound),.producer_nonce(producer_nonce),.producer_epoch(producer_epoch),.producer_issued(producer_issued),
  .producer_valid(producer_valid),.producer_sent(producer_sent),.producer_faults(producer_faults),.source_faults(source_faults),
  .cdc_source_faults(cdc_source_faults),.source_committed(source_committed),.peer_fault(rf_peer_fault),
  .request_valid(rf_request),.request_words(rf_request_words),.response_send(rf_response_send),.response_received(rf_response_received),
  .response_words(rf_response_words),.faults(session_faults),.running(capture_running),.prepared(prepared),.in_grid(capture_in_grid),
  .observed_starts(observed_starts),.observed_sent(observed_sent));
 rxm1_admission_producer producer(
  .write_admission_fault(source_admission_fault || cdc_source_faults!=0 || session_faults!=0),
  .clk(rf_clk),.rf_resetn(rf_resetn),.axis_resetn(axis_resetn),.bind_valid(bind_valid),.bind_nonce(bind_nonce),
  .input_fire(selected_fire),.input_data(event_data),.input_keep(event_keep),.input_sof(event_sof),.input_last(event_last),.input_lost(1'b0),
  .source_faults(source_faults|cdc_source_faults|(session_faults!=0 ? 32'h80000000:32'd0)),
  .meta_flags(meta_flags),.meta_tick(meta_tick),.meta_sync_epoch(meta_sync_epoch),.meta_cfo_epoch(meta_cfo_epoch),.meta_cpe_epoch(meta_cpe_epoch),
  .meta_nco_epoch(meta_nco_epoch),.meta_clock_epoch(meta_clock_epoch),.meta_tick_num(meta_tick_num),.meta_tick_den(meta_tick_den),.meta_tick_domain(meta_tick_domain),
  .capture_ready(),.m_data(producer_data),.m_valid(producer_valid),.m_last(producer_last),.m_keep(producer_keep),.m_ready(producer_ready),
  .bound(producer_bound),.bound_nonce(producer_nonce),.epoch(producer_epoch),.issued_sequence(producer_issued),.faults(producer_faults),
  .last_source_faults(),.last_fault_epoch(),.last_aborted_epoch(),.last_aborted_sequence(),.last_rejected_epoch(),.last_rejected_sequence(),
  .sent_valid(producer_sent),.sent_epoch(),.sent_sequence());
 rxm1_datagram_cdc transport(
  .s_clk(rf_clk),.s_reset(!axis_resetn),.m_clk(udp_clk),.m_reset(!udp_resetn),
  .s_data(producer_data),.s_keep(producer_keep),.s_valid(producer_valid),.s_last(producer_last),.s_user(1'b0),.s_ready(producer_ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .s_faults(cdc_source_faults),.m_faults(cdc_dest_faults),.s_committed(source_committed),.m_delivered(dest_delivered));
 rxs1_status_port control(
  .ctrl_clk(ctrl_clk),.rf_clk(rf_clk),.udp_clk(udp_clk),.udp_resetn(udp_resetn),
  .command_valid(command_valid),.cancel_valid(cancel_valid),.command_op(command_op),.command_cookie(command_cookie),.command_nonce(command_nonce),.ticket_cookie(ticket_cookie),
  .command_ready(command_ready),.release_valid(release_valid),.release_cookie(release_cookie),.bank_valid(bank_valid),.command_fault(command_fault),.bank_words(bank_words),
  .rf_request(rf_request),.rf_request_words(rf_request_words),.rf_response_send(rf_response_send),.rf_response_words(rf_response_words),
  .rf_response_received(rf_response_received),.rf_peer_fault(rf_peer_fault),.udp_cdc_faults(cdc_dest_faults|udp_path_faults),.udp_delivered(dest_delivered),
  .egress_completed(egress_completed),.udp_valid(m_valid),.egress_idle(egress_idle),.udp_faults(udp_control_faults));
endmodule
