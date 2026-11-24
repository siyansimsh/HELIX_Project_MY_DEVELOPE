`timescale 1ns/1ps
// Selected RXM1 Ethernet path. Shared protocol engines are instantiated, not
// copied. Output is Ethernet AXI without FCS/ARP/PHY; parameters are immutable.
module sealed_eth_egress #(parameter ALLOW_PARTIAL_LAST=0) (
 input wire [47:0] dest_mac,source_mac,
 input wire [31:0] source_ip,dest_ip,
 input wire [15:0] source_port,dest_port,
 input wire udp_clk,udp_resetn,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 output reg [63:0] accepted_packets,completed_packets,output wire idle,
 output reg [31:0] faults,output reg fatal_level
);
 wire  cs_s_udp_hdr_ready;
 wire  cs_m_udp_hdr_valid;
 wire [47:0] cs_m_eth_dest_mac;
 wire [47:0] cs_m_eth_src_mac;
 wire [15:0] cs_m_eth_type;
 wire [3:0] cs_m_ip_version;
 wire [3:0] cs_m_ip_ihl;
 wire [5:0] cs_m_ip_dscp;
 wire [1:0] cs_m_ip_ecn;
 wire [15:0] cs_m_ip_length;
 wire [15:0] cs_m_ip_identification;
 wire [2:0] cs_m_ip_flags;
 wire [12:0] cs_m_ip_fragment_offset;
 wire [7:0] cs_m_ip_ttl;
 wire [7:0] cs_m_ip_protocol;
 wire [15:0] cs_m_ip_header_checksum;
 wire [31:0] cs_m_ip_source_ip;
 wire [31:0] cs_m_ip_dest_ip;
 wire [15:0] cs_m_udp_source_port;
 wire [15:0] cs_m_udp_dest_port;
 wire [15:0] cs_m_udp_length;
 wire [15:0] cs_m_udp_checksum;
 wire [63:0] cs_m_udp_payload_axis_tdata;
 wire [7:0] cs_m_udp_payload_axis_tkeep;
 wire  cs_m_udp_payload_axis_tvalid;
 wire  cs_m_udp_payload_axis_tlast;
 wire  cs_m_udp_payload_axis_tuser;
 wire  cs_busy;
 wire  up_s_udp_hdr_ready;
 wire  up_s_udp_payload_axis_tready;
 wire  up_m_ip_hdr_valid;
 wire [47:0] up_m_eth_dest_mac;
 wire [47:0] up_m_eth_src_mac;
 wire [15:0] up_m_eth_type;
 wire [3:0] up_m_ip_version;
 wire [3:0] up_m_ip_ihl;
 wire [5:0] up_m_ip_dscp;
 wire [1:0] up_m_ip_ecn;
 wire [15:0] up_m_ip_length;
 wire [15:0] up_m_ip_identification;
 wire [2:0] up_m_ip_flags;
 wire [12:0] up_m_ip_fragment_offset;
 wire [7:0] up_m_ip_ttl;
 wire [7:0] up_m_ip_protocol;
 wire [15:0] up_m_ip_header_checksum;
 wire [31:0] up_m_ip_source_ip;
 wire [31:0] up_m_ip_dest_ip;
 wire [63:0] up_m_ip_payload_axis_tdata;
 wire [7:0] up_m_ip_payload_axis_tkeep;
 wire  up_m_ip_payload_axis_tvalid;
 wire  up_m_ip_payload_axis_tlast;
 wire  up_m_ip_payload_axis_tuser;
 wire  up_busy;
 wire  up_error_payload_early_termination;
 wire  ip_s_ip_hdr_ready;
 wire  ip_s_ip_payload_axis_tready;
 wire  ip_m_eth_hdr_valid;
 wire [47:0] ip_m_eth_dest_mac;
 wire [47:0] ip_m_eth_src_mac;
 wire [15:0] ip_m_eth_type;
 wire [63:0] ip_m_eth_payload_axis_tdata;
 wire [7:0] ip_m_eth_payload_axis_tkeep;
 wire  ip_m_eth_payload_axis_tvalid;
 wire  ip_m_eth_payload_axis_tlast;
 wire  ip_m_eth_payload_axis_tuser;
 wire  ip_busy;
 wire  ip_error_payload_early_termination;
 wire  et_s_eth_hdr_ready;
 wire  et_s_eth_payload_axis_tready;
 wire [64-1:0] et_m_axis_tdata;
 wire [8-1:0] et_m_axis_tkeep;
 wire  et_m_axis_tvalid;
 wire  et_m_axis_tlast;
 wire  et_m_axis_tuser;
 wire  et_busy;

 wire cs_s_udp_payload_axis_tready;
 wire [63:0] cd=s_data;wire [7:0] ck=s_keep;wire cv=s_valid,cl=s_last,cu=s_user;
 wire wire_ready=m_ready && udp_resetn;
 assign s_ready=cs_s_udp_payload_axis_tready && udp_resetn;
 assign m_data=et_m_axis_tdata;assign m_keep=et_m_axis_tkeep;
 assign m_valid=et_m_axis_tvalid && udp_resetn;assign m_last=et_m_axis_tlast;assign m_user=et_m_axis_tuser;
 localparam [63:0] MAX64=64'hffffffffffffffff;
 localparam [31:0] F_RESET=1,F_KEEP=2,F_USER=4,F_EARLY=8,F_ORDER=16,F_EXHAUST=32,F_OUTPUT=64;
 reg started=0,reset_event=0;wire runtime_reset=!udp_resetn && started;
 reg [31:0] current_error;
 initial begin accepted_packets=0;completed_packets=0;faults=0;fatal_level=0;end
 always @(posedge udp_clk or posedge runtime_reset)if(runtime_reset)reset_event<=1;
 always @(posedge udp_clk or posedge runtime_reset)
  if(runtime_reset)fatal_level<=1;else fatal_level<=fatal_level || (faults|current_error)!=0;
 always @* begin
  current_error=0;
  if(reset_event || runtime_reset)current_error=current_error|F_RESET;
  if(up_error_payload_early_termination || ip_error_payload_early_termination)current_error=current_error|F_EARLY;
  if(completed_packets>accepted_packets)current_error=current_error|F_ORDER;
  if(s_valid && s_ready)begin
   if(s_keep!=8'hff && (!ALLOW_PARTIAL_LAST || !s_last || s_keep==0 || (s_keep & (s_keep+8'd1))!=0))
    current_error=current_error|F_KEEP;
   if(s_user)current_error=current_error|F_USER;
   if(s_last && accepted_packets==MAX64)current_error=current_error|F_EXHAUST;
  end
  if(m_valid && m_ready)begin
   if(m_user || (m_last ? (m_keep==0 || (m_keep & (m_keep+1'b1))!=0):m_keep!=8'hff))current_error=current_error|F_OUTPUT;
   if(m_last && completed_packets==MAX64)current_error=current_error|F_EXHAUST;
  end
 end
 always @(posedge udp_clk)begin
  if(udp_resetn)begin
   started<=1;
   if(s_valid && s_ready && s_last && accepted_packets!=MAX64)accepted_packets<=accepted_packets+1'b1;
   if(m_valid && m_ready && m_last && completed_packets!=MAX64)completed_packets<=completed_packets+1'b1;
  end
  faults<=faults|current_error;
 end
 // Count equality excludes buffered packets even if a particular engine reports
 // IDLE between its header and payload. No completion is inferred from input.
 assign idle=udp_resetn && faults==0 && !fatal_level && accepted_packets==completed_packets &&
  !s_valid && !cs_busy && !up_busy && !ip_busy && !et_busy && !cs_m_udp_hdr_valid && !cs_m_udp_payload_axis_tvalid &&
  !up_m_ip_hdr_valid && !up_m_ip_payload_axis_tvalid && !ip_m_eth_hdr_valid && !ip_m_eth_payload_axis_tvalid && !et_m_axis_tvalid;
 udp_checksum_gen_64 #(.PAYLOAD_FIFO_DEPTH(9000),.HEADER_FIFO_DEPTH(8)) cs (
 .clk(udp_clk),
 .rst(!udp_resetn),
 .s_udp_hdr_valid(cv),
 .s_udp_hdr_ready(cs_s_udp_hdr_ready),
 .s_eth_dest_mac(dest_mac),
 .s_eth_src_mac(source_mac),
 .s_eth_type(16'h0800),
 .s_ip_version(4'd4),
 .s_ip_ihl(4'd5),
 .s_ip_dscp(6'd0),
 .s_ip_ecn(2'd0),
 .s_ip_identification(16'd0),
 .s_ip_flags(3'd2),
 .s_ip_fragment_offset(13'd0),
 .s_ip_ttl(8'd64),
 .s_ip_header_checksum(16'd0),
 .s_ip_source_ip(source_ip),
 .s_ip_dest_ip(dest_ip),
 .s_udp_source_port(source_port),
 .s_udp_dest_port(dest_port),
 .s_udp_payload_axis_tdata(cd),
 .s_udp_payload_axis_tkeep(ck),
 .s_udp_payload_axis_tvalid(cv),
 .s_udp_payload_axis_tready(cs_s_udp_payload_axis_tready),
 .s_udp_payload_axis_tlast(cl),
 .s_udp_payload_axis_tuser(cu),
 .m_udp_hdr_valid(cs_m_udp_hdr_valid),
 .m_udp_hdr_ready(up_s_udp_hdr_ready),
 .m_eth_dest_mac(cs_m_eth_dest_mac),
 .m_eth_src_mac(cs_m_eth_src_mac),
 .m_eth_type(cs_m_eth_type),
 .m_ip_version(cs_m_ip_version),
 .m_ip_ihl(cs_m_ip_ihl),
 .m_ip_dscp(cs_m_ip_dscp),
 .m_ip_ecn(cs_m_ip_ecn),
 .m_ip_length(cs_m_ip_length),
 .m_ip_identification(cs_m_ip_identification),
 .m_ip_flags(cs_m_ip_flags),
 .m_ip_fragment_offset(cs_m_ip_fragment_offset),
 .m_ip_ttl(cs_m_ip_ttl),
 .m_ip_protocol(cs_m_ip_protocol),
 .m_ip_header_checksum(cs_m_ip_header_checksum),
 .m_ip_source_ip(cs_m_ip_source_ip),
 .m_ip_dest_ip(cs_m_ip_dest_ip),
 .m_udp_source_port(cs_m_udp_source_port),
 .m_udp_dest_port(cs_m_udp_dest_port),
 .m_udp_length(cs_m_udp_length),
 .m_udp_checksum(cs_m_udp_checksum),
 .m_udp_payload_axis_tdata(cs_m_udp_payload_axis_tdata),
 .m_udp_payload_axis_tkeep(cs_m_udp_payload_axis_tkeep),
 .m_udp_payload_axis_tvalid(cs_m_udp_payload_axis_tvalid),
 .m_udp_payload_axis_tready(up_s_udp_payload_axis_tready),
 .m_udp_payload_axis_tlast(cs_m_udp_payload_axis_tlast),
 .m_udp_payload_axis_tuser(cs_m_udp_payload_axis_tuser),
 .busy(cs_busy)
 );
 udp_ip_tx_64 up (
 .clk(udp_clk),
 .rst(!udp_resetn),
 .s_udp_hdr_valid(cs_m_udp_hdr_valid),
 .s_udp_hdr_ready(up_s_udp_hdr_ready),
 .s_eth_dest_mac(cs_m_eth_dest_mac),
 .s_eth_src_mac(cs_m_eth_src_mac),
 .s_eth_type(cs_m_eth_type),
 .s_ip_version(cs_m_ip_version),
 .s_ip_ihl(cs_m_ip_ihl),
 .s_ip_dscp(cs_m_ip_dscp),
 .s_ip_ecn(cs_m_ip_ecn),
 .s_ip_identification(cs_m_ip_identification),
 .s_ip_flags(cs_m_ip_flags),
 .s_ip_fragment_offset(cs_m_ip_fragment_offset),
 .s_ip_ttl(cs_m_ip_ttl),
 .s_ip_protocol(cs_m_ip_protocol),
 .s_ip_header_checksum(cs_m_ip_header_checksum),
 .s_ip_source_ip(cs_m_ip_source_ip),
 .s_ip_dest_ip(cs_m_ip_dest_ip),
 .s_udp_source_port(cs_m_udp_source_port),
 .s_udp_dest_port(cs_m_udp_dest_port),
 .s_udp_length(cs_m_udp_length),
 .s_udp_checksum(cs_m_udp_checksum),
 .s_udp_payload_axis_tdata(cs_m_udp_payload_axis_tdata),
 .s_udp_payload_axis_tkeep(cs_m_udp_payload_axis_tkeep),
 .s_udp_payload_axis_tvalid(cs_m_udp_payload_axis_tvalid),
 .s_udp_payload_axis_tready(up_s_udp_payload_axis_tready),
 .s_udp_payload_axis_tlast(cs_m_udp_payload_axis_tlast),
 .s_udp_payload_axis_tuser(cs_m_udp_payload_axis_tuser),
 .m_ip_hdr_valid(up_m_ip_hdr_valid),
 .m_ip_hdr_ready(ip_s_ip_hdr_ready),
 .m_eth_dest_mac(up_m_eth_dest_mac),
 .m_eth_src_mac(up_m_eth_src_mac),
 .m_eth_type(up_m_eth_type),
 .m_ip_version(up_m_ip_version),
 .m_ip_ihl(up_m_ip_ihl),
 .m_ip_dscp(up_m_ip_dscp),
 .m_ip_ecn(up_m_ip_ecn),
 .m_ip_length(up_m_ip_length),
 .m_ip_identification(up_m_ip_identification),
 .m_ip_flags(up_m_ip_flags),
 .m_ip_fragment_offset(up_m_ip_fragment_offset),
 .m_ip_ttl(up_m_ip_ttl),
 .m_ip_protocol(up_m_ip_protocol),
 .m_ip_header_checksum(up_m_ip_header_checksum),
 .m_ip_source_ip(up_m_ip_source_ip),
 .m_ip_dest_ip(up_m_ip_dest_ip),
 .m_ip_payload_axis_tdata(up_m_ip_payload_axis_tdata),
 .m_ip_payload_axis_tkeep(up_m_ip_payload_axis_tkeep),
 .m_ip_payload_axis_tvalid(up_m_ip_payload_axis_tvalid),
 .m_ip_payload_axis_tready(ip_s_ip_payload_axis_tready),
 .m_ip_payload_axis_tlast(up_m_ip_payload_axis_tlast),
 .m_ip_payload_axis_tuser(up_m_ip_payload_axis_tuser),
 .busy(up_busy),
 .error_payload_early_termination(up_error_payload_early_termination)
 );
 ip_eth_tx_64 ip (
 .clk(udp_clk),
 .rst(!udp_resetn),
 .s_ip_hdr_valid(up_m_ip_hdr_valid),
 .s_ip_hdr_ready(ip_s_ip_hdr_ready),
 .s_eth_dest_mac(up_m_eth_dest_mac),
 .s_eth_src_mac(up_m_eth_src_mac),
 .s_eth_type(up_m_eth_type),
 .s_ip_dscp(up_m_ip_dscp),
 .s_ip_ecn(up_m_ip_ecn),
 .s_ip_length(up_m_ip_length),
 .s_ip_identification(up_m_ip_identification),
 .s_ip_flags(up_m_ip_flags),
 .s_ip_fragment_offset(up_m_ip_fragment_offset),
 .s_ip_ttl(up_m_ip_ttl),
 .s_ip_protocol(up_m_ip_protocol),
 .s_ip_source_ip(up_m_ip_source_ip),
 .s_ip_dest_ip(up_m_ip_dest_ip),
 .s_ip_payload_axis_tdata(up_m_ip_payload_axis_tdata),
 .s_ip_payload_axis_tkeep(up_m_ip_payload_axis_tkeep),
 .s_ip_payload_axis_tvalid(up_m_ip_payload_axis_tvalid),
 .s_ip_payload_axis_tready(ip_s_ip_payload_axis_tready),
 .s_ip_payload_axis_tlast(up_m_ip_payload_axis_tlast),
 .s_ip_payload_axis_tuser(up_m_ip_payload_axis_tuser),
 .m_eth_hdr_valid(ip_m_eth_hdr_valid),
 .m_eth_hdr_ready(et_s_eth_hdr_ready),
 .m_eth_dest_mac(ip_m_eth_dest_mac),
 .m_eth_src_mac(ip_m_eth_src_mac),
 .m_eth_type(ip_m_eth_type),
 .m_eth_payload_axis_tdata(ip_m_eth_payload_axis_tdata),
 .m_eth_payload_axis_tkeep(ip_m_eth_payload_axis_tkeep),
 .m_eth_payload_axis_tvalid(ip_m_eth_payload_axis_tvalid),
 .m_eth_payload_axis_tready(et_s_eth_payload_axis_tready),
 .m_eth_payload_axis_tlast(ip_m_eth_payload_axis_tlast),
 .m_eth_payload_axis_tuser(ip_m_eth_payload_axis_tuser),
 .busy(ip_busy),
 .error_payload_early_termination(ip_error_payload_early_termination)
 );
 eth_axis_tx #(.DATA_WIDTH(64),.KEEP_ENABLE(1),.KEEP_WIDTH(8)) et (
 .clk(udp_clk),
 .rst(!udp_resetn),
 .s_eth_hdr_valid(ip_m_eth_hdr_valid),
 .s_eth_hdr_ready(et_s_eth_hdr_ready),
 .s_eth_dest_mac(ip_m_eth_dest_mac),
 .s_eth_src_mac(ip_m_eth_src_mac),
 .s_eth_type(ip_m_eth_type),
 .s_eth_payload_axis_tdata(ip_m_eth_payload_axis_tdata),
 .s_eth_payload_axis_tkeep(ip_m_eth_payload_axis_tkeep),
 .s_eth_payload_axis_tvalid(ip_m_eth_payload_axis_tvalid),
 .s_eth_payload_axis_tready(et_s_eth_payload_axis_tready),
 .s_eth_payload_axis_tlast(ip_m_eth_payload_axis_tlast),
 .s_eth_payload_axis_tuser(ip_m_eth_payload_axis_tuser),
 .m_axis_tdata(et_m_axis_tdata),
 .m_axis_tkeep(et_m_axis_tkeep),
 .m_axis_tvalid(et_m_axis_tvalid),
 .m_axis_tready(wire_ready),
 .m_axis_tlast(et_m_axis_tlast),
 .m_axis_tuser(et_m_axis_tuser),
 .busy(et_busy)
 );
endmodule
