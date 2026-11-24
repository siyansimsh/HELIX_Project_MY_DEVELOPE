`timescale 1ns/1ps
// Decoded UDP-PS + HRE boundary to the reference common-clock ETH S2MM.
// CSR and stream share UDP clock here; PS bus CDC/address allocation external.
// An extra Host command after the last bulk packet can hold one header until
// LEAVE; its payload is backpressured and later validated as ASCII127.
module ps_bulk_rx_path #(parameter FIFO_BYTES=32768,IDLE_CYCLES=1048576)(
 input wire clk,resetn,header_valid,input wire [15:0] udp_length,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 input wire [63:0] e_data,input wire [7:0] e_keep,input wire e_valid,e_last,output wire e_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,input wire m_ready,
 output wire bulk_active,bound,fatal,output wire [63:0] lifetime,upload,
 output wire [31:0] total,remaining_in,remaining_out,local_faults,path_faults,
 output wire enter_ready,leave_ready,deferred_header,
 output wire [63:0] ps_admitted,ps_completed,ps_rejected,fifo_accepted,fifo_delivered,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready
);
 wire enter_pulse,leave_pulse;
 reg held=0;reg [15:0] held_length=0,header_bytes=0;
 reg header_reject=0;reg [31:0] rx_remaining=0,tx_remaining=0,own_faults=0,events;
 reg [63:0] last_admitted=0,last_rejected=0;
 wire [63:0] a_data,merge_data;wire [7:0] a_keep,merge_keep;
 wire a_valid,a_last,a_ready,a_fatal,a_sready,e_ready_raw,fifo_valid,collecting,merge_valid,merge_last,merge_user,merge_ready,merge_idle,fifo_idle;
 wire [15:0] a_length;wire [1:0] queued;
 wire [31:0] a_errors,a_faults,fifo_faults;
 assign path_faults=own_faults|a_faults|fifo_faults;
 wire enabled=resetn && !fatal;
 wire commit_seen=ps_admitted!=last_admitted;
 wire [31:0] effective_remaining=enter_pulse?total:(commit_seen && rx_remaining>=header_bytes?rx_remaining-header_bytes:rx_remaining);
 assign remaining_in=effective_remaining;assign remaining_out=enter_pulse?total:tx_remaining;
 assign deferred_header=held;
 wire defer_new=bulk_active && effective_remaining==0;
 wire replay=held && !bulk_active && !collecting && enabled;
 wire feed_header=enabled && (replay || (header_valid && !held && !defer_new));
 wire [15:0] feed_length=replay?held_length:udp_length;
 wire [31:0] expected_packet=effective_remaining>8192?8192:effective_remaining;
 wire reject_header=feed_length<=8 || (bulk_active?feed_length-8!=expected_packet:feed_length-8>127);
 assign s_ready=enabled && a_sready;
 // No RAW publication before complete admission. All bulk errors are fatal;
 // ordinary overlong ASCII is dropped and does not silently become bulk.
 ps_bulk_packet_store #(.MAX_BYTES(8192),.ALLOW_PARTIAL_LAST(1),.FATAL_ON_REJECT(0),.IDLE_CYCLES(IDLE_CYCLES)) admission(
  .clk(clk),.resetn(resetn),.header_valid(feed_header),.udp_length(feed_length),
  .s_data(s_data),.s_keep(s_keep),.s_valid(s_valid && enabled),.s_last(s_last),.s_user(s_user || header_reject),.s_ready(a_sready),
  .m_data(a_data),.m_keep(a_keep),.m_valid(a_valid),.m_last(a_last),.m_length(a_length),.m_ready(a_ready && enabled),
  .admitted(ps_admitted),.completed(ps_completed),.rejected(ps_rejected),.packet_errors(a_errors),.fatal_faults(a_faults),.fatal(a_fatal),.queued(queued),.collecting(collecting));
 control_legacy_arbiter merge(.clk(clk),.resetn(enabled),
  .legacy_data(a_data),.legacy_keep(a_keep),.legacy_valid(a_valid && enabled),.legacy_last(a_last),.legacy_user(1'b0),.legacy_ready(a_ready),
  .control_data(e_data),.control_keep(e_keep),.control_valid(e_valid && !bulk_active),.control_last(e_last),.control_user(1'b0),.control_ready(e_ready_raw),
  .m_data(merge_data),.m_keep(merge_keep),.m_valid(merge_valid),.m_last(merge_last),.m_user(merge_user),.m_ready(merge_ready),.selected_control(),.idle(merge_idle));
 assign e_ready=e_ready_raw && !bulk_active && enabled;
 ps_bulk_frame_fifo #(.FIFO_BYTES(FIFO_BYTES),.IDLE_CYCLES(IDLE_CYCLES)) rx_fifo(
  .clk(clk),.resetn(resetn),.s_data(merge_data),.s_keep(merge_keep),.s_valid(merge_valid && enabled),.s_last(merge_last),.s_user(merge_user),.s_ready(merge_ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(fifo_valid),.m_last(m_last),.m_ready(m_ready && enabled),.faults(fifo_faults),.accepted(fifo_accepted),.delivered(fifo_delivered),.idle(fifo_idle));
 assign m_valid=fifo_valid && enabled;
 wire path_idle=!collecting && queued==0 && !a_valid && merge_idle && fifo_idle;
 assign enter_ready=enabled && !bulk_active && !held && !header_valid && !e_valid && path_idle;
 assign leave_ready=enabled && bulk_active && !enter_pulse && effective_remaining==0 && tx_remaining==0 && path_idle;
 ps_bulk_mode_csr #(.FIFO_BYTES(FIFO_BYTES)) csr(.*);
 reg [3:0] output_bytes;integer i;
 always @* begin output_bytes=0;for(i=0;i<8;i=i+1)output_bytes=output_bytes+m_keep[i];end
 always @(posedge clk)begin
  events=0;
  last_admitted<=ps_admitted;last_rejected<=ps_rejected;
  if(enabled)begin
   if(header_valid && held)events=events|16;
   if(header_valid && defer_new && !held)begin held<=1;held_length<=udp_length;end
   if(replay)held<=0;
   if(feed_header)begin header_bytes<=feed_length-8;header_reject<=reject_header;end
   if(enter_pulse)begin rx_remaining<=total;tx_remaining<=total;end
   else begin
    if(commit_seen && bulk_active)begin
     if(rx_remaining<header_bytes || header_bytes==0)events=events|32;
     else rx_remaining<=rx_remaining-header_bytes;
    end
    if(m_valid && m_ready && bulk_active)begin
     if(output_bytes==0 || tx_remaining<output_bytes)events=events|64;
     else tx_remaining<=tx_remaining-output_bytes;
    end
   end
   if(ps_rejected!=last_rejected && bulk_active)events=events|128;
  end
  own_faults<=own_faults|events;
 end
endmodule
