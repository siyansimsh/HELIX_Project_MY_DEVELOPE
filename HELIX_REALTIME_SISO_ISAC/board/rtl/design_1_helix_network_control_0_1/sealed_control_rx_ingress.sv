`timescale 1ns/1ps
// Complete HRC1 UDP datagram before exposing any header/payload to HRE.
// Dedicated control candidate; not a replacement for RF/ARP/legacy routing.
module sealed_udp_guard #(
 parameter [47:0] LOCAL_MAC=0,
 parameter [15:0] LOCAL_PORT=16'd10000,
 parameter integer FRAME_CYCLES=256
)(
 input wire [31:0] peer_ip_cfg,
 input wire [15:0] peer_port_cfg,
 input wire [31:0] local_ip_cfg,
 input wire [47:0] peer_mac_cfg,
 input wire clk,resetn,
 input wire s_hdr_valid,output wire s_hdr_ready,
 input wire [47:0] s_eth_src_mac,s_eth_dest_mac,input wire [15:0] s_eth_type,
 input wire [3:0] s_ip_version,s_ip_ihl,input wire [2:0] s_ip_flags,input wire [12:0] s_ip_fragment_offset,
 input wire [7:0] s_ip_protocol,input wire [15:0] s_ip_length,
 input wire [31:0] s_ip_source_ip,s_ip_dest_ip,
 input wire [15:0] s_udp_source_port,s_udp_dest_port,s_udp_length,s_udp_checksum,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire m_hdr_valid,input wire m_hdr_ready,
 output wire [31:0] source_ip,output wire [15:0] source_port,dest_port,udp_length,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,input wire m_ready,
 output reg [63:0] accepted,forwarded,rejected,output reg [31:0] last_rejection,output reg fault
);
 localparam IDLE=0,CAPTURE=1,CHECK=2,HEADER=3,PAYLOAD=4,HALTED=5;
 localparam [31:0] FORMAT=1,TUPLE=2,CHECKSUM=4,NO_CHECKSUM=8,KEEP=16,USER=32,LENGTH=64,TIMEOUT=128,EXHAUST=256;
 reg [2:0] state=IDLE;reg [3:0] index=0;reg [2:0] out_index=0;reg [31:0] age=0,sum=0,reasons=0,bad;
 reg [31:0] ip_hold=0;reg [15:0] source_hold=0,dest_hold=0,length_hold=0;
 reg [63:0] memory[0:7];wire [31:0] folded=(sum&32'hffff)+(sum>>16);
 wire [31:0] folded_again=(folded&32'hffff)+(folded>>16);
 assign s_hdr_ready=resetn && state==IDLE && !fault;
 assign s_ready=resetn && state==CAPTURE;
 assign m_hdr_valid=resetn && state==HEADER;
 assign source_ip=ip_hold;assign source_port=source_hold;assign dest_port=dest_hold;assign udp_length=length_hold;
 assign m_data=memory[out_index];assign m_keep=8'hff;assign m_valid=resetn && state==PAYLOAD;assign m_last=out_index==7;
 initial begin
  accepted=0;forwarded=0;rejected=0;last_rejection=0;fault=0;
  if(!LOCAL_MAC || !LOCAL_PORT || FRAME_CYCLES<2)$fatal(1,"explicit RX control guard binding required");
 end
 always @(posedge clk)begin
  if(!resetn)begin state<=IDLE;index<=0;out_index<=0;age<=0;sum<=0;reasons<=0;accepted<=0;forwarded<=0;rejected<=0;last_rejection<=0;fault<=0;end
  else begin
   if(s_hdr_valid && s_hdr_ready)begin
    ip_hold<=s_ip_source_ip;source_hold<=s_udp_source_port;dest_hold<=s_udp_dest_port;length_hold<=s_udp_length;
    bad=0;
    if(s_eth_type!=16'h0800 || s_ip_version!=4 || s_ip_ihl!=5 || s_ip_length!=92 || s_ip_protocol!=17 ||
       (s_ip_flags&3'b101)!=0 || s_ip_fragment_offset!=0 || s_udp_length!=72)bad=bad|FORMAT;
    if(s_eth_dest_mac!=LOCAL_MAC || s_eth_src_mac!=peer_mac_cfg || s_ip_dest_ip!=local_ip_cfg || s_ip_source_ip!=peer_ip_cfg || s_udp_dest_port!=LOCAL_PORT || s_udp_source_port!=peer_port_cfg)bad=bad|TUPLE;
    // IPv4 allows an absent UDP checksum; this dedicated HRC ABI requires one.
    if(s_udp_checksum==0)bad=bad|NO_CHECKSUM;
    sum<={16'd0,s_ip_source_ip[31:16]}+{16'd0,s_ip_source_ip[15:0]}+{16'd0,s_ip_dest_ip[31:16]}+{16'd0,s_ip_dest_ip[15:0]}+
         {24'd0,s_ip_protocol}+{16'd0,s_udp_length}+{16'd0,s_udp_source_port}+{16'd0,s_udp_dest_port}+{16'd0,s_udp_length}+{16'd0,s_udp_checksum};
    reasons<=bad;age<=0;index<=0;state<=CAPTURE;
   end
   if(state==CAPTURE)begin
    if(age==FRAME_CYCLES-1)begin
     last_rejection<=reasons|TIMEOUT;fault<=1;state<=HALTED;
     if(rejected!=64'hffffffffffffffff)rejected<=rejected+1'b1;
    end else begin
     age<=age+1'b1;
     if(s_valid && s_ready)begin
      bad=reasons;
      if(s_keep!=8'hff)bad=bad|KEEP;if(s_user)bad=bad|USER;
      if(index<8)begin
       memory[index]<=s_data;
       sum<=sum+{16'd0,s_data[7:0],s_data[15:8]}+{16'd0,s_data[23:16],s_data[31:24]}+
                {16'd0,s_data[39:32],s_data[47:40]}+{16'd0,s_data[55:48],s_data[63:56]};
      end else bad=bad|LENGTH;
      if(s_last)begin if(index!=7)bad=bad|LENGTH;state<=CHECK;end
      else if(index<8)index<=index+1'b1;
      reasons<=bad;
     end
    end
   end
   if(state==CHECK)begin
    bad=reasons;if(folded_again!=32'hffff)bad=bad|CHECKSUM;
    if(bad!=0)begin
     last_rejection<=bad;
     if(rejected==64'hffffffffffffffff)begin fault<=1;state<=HALTED;end
     else begin rejected<=rejected+1'b1;state<=IDLE;end
    end else if(accepted==64'hffffffffffffffff)begin fault<=1;last_rejection<=EXHAUST;state<=HALTED;end
    else begin accepted<=accepted+1'b1;state<=HEADER;end
   end
   if(m_hdr_valid && m_hdr_ready)begin out_index<=0;state<=PAYLOAD;end
   if(m_valid && m_ready)begin
    if(m_last)begin forwarded<=forwarded+1'b1;state<=IDLE;end
    else out_index<=out_index+1'b1;
   end
  end
 end
endmodule

// Original parsers are kept intact. UDP integrity/policy precedes HRE admission.
module sealed_control_rx #(
 parameter [47:0] LOCAL_MAC=0,
 parameter [15:0] LOCAL_PORT=16'd10000,
 parameter [63:0] FIRST_SEQUENCE=1
)(
 input wire [31:0] peer_ip_cfg,
 input wire [15:0] peer_port_cfg,
 input wire [31:0] local_ip_cfg,
 input wire [47:0] peer_mac_cfg,
 input wire clk,resetn,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,input wire m_ready,
 output wire [63:0] validated,rejected,envelopes,output wire [31:0] last_rejection,output wire fault,
 output wire [6:0] parser_errors,output wire observed_header,
 output wire [31:0] observed_source_ip,observed_dest_ip,
 output wire [15:0] observed_source_port,observed_dest_port,observed_udp_length,observed_checksum,observed_ip_id,
 output wire [2:0] observed_flags,output wire [12:0] observed_fragment_offset
);
 wire rst=!resetn;
 wire [47:0] e_dest_mac;
 wire [47:0] e_src_mac;
 wire [15:0] e_type;
 wire e_hdr_valid,e_hdr_ready,e_valid,e_ready,e_last,e_user;wire [63:0] e_data;wire [7:0] e_keep;
 wire [47:0] i_dest_mac;
 wire [47:0] i_src_mac;
 wire [15:0] i_type;
 wire [3:0] i_ip_version;
 wire [3:0] i_ip_ihl;
 wire [5:0] i_ip_dscp;
 wire [1:0] i_ip_ecn;
 wire [15:0] i_ip_length;
 wire [15:0] i_ip_identification;
 wire [2:0] i_ip_flags;
 wire [12:0] i_ip_fragment_offset;
 wire [7:0] i_ip_ttl;
 wire [7:0] i_ip_protocol;
 wire [15:0] i_ip_header_checksum;
 wire [31:0] i_ip_source_ip;
 wire [31:0] i_ip_dest_ip;
 wire i_hdr_valid,i_hdr_ready,i_valid,i_ready,i_last,i_user;wire [63:0] i_data;wire [7:0] i_keep;
 wire [47:0] u_dest_mac;
 wire [47:0] u_src_mac;
 wire [15:0] u_type;
 wire [3:0] u_ip_version;
 wire [3:0] u_ip_ihl;
 wire [5:0] u_ip_dscp;
 wire [1:0] u_ip_ecn;
 wire [15:0] u_ip_length;
 wire [15:0] u_ip_identification;
 wire [2:0] u_ip_flags;
 wire [12:0] u_ip_fragment_offset;
 wire [7:0] u_ip_ttl;
 wire [7:0] u_ip_protocol;
 wire [15:0] u_ip_header_checksum;
 wire [31:0] u_ip_source_ip;
 wire [31:0] u_ip_dest_ip;
 wire [15:0] u_udp_source_port;
 wire [15:0] u_udp_dest_port;
 wire [15:0] u_udp_length;
 wire [15:0] u_udp_checksum;
 wire u_hdr_valid,u_hdr_ready,u_valid,u_ready,u_last,u_user;wire [63:0] u_data;wire [7:0] u_keep;
 eth_axis_rx #(.DATA_WIDTH(64),.KEEP_ENABLE(1),.KEEP_WIDTH(8)) ethernet(
  .clk(clk),
  .rst(rst),
  .s_axis_tdata(s_data),
  .s_axis_tkeep(s_keep),
  .s_axis_tvalid(s_valid),
  .s_axis_tready(s_ready),
  .s_axis_tlast(s_last),
  .s_axis_tuser(s_user),
  .m_eth_hdr_valid(e_hdr_valid),
  .m_eth_hdr_ready(e_hdr_ready),
  .m_eth_dest_mac(e_dest_mac),
  .m_eth_src_mac(e_src_mac),
  .m_eth_type(e_type),
  .m_eth_payload_axis_tdata(e_data),
  .m_eth_payload_axis_tkeep(e_keep),
  .m_eth_payload_axis_tvalid(e_valid),
  .m_eth_payload_axis_tready(e_ready),
  .m_eth_payload_axis_tlast(e_last),
  .m_eth_payload_axis_tuser(e_user),
  .busy(),
  .error_header_early_termination(parser_errors[0]));
 ip_eth_rx_64 ipv4(
  .clk(clk),
  .rst(rst),
  .s_eth_hdr_valid(e_hdr_valid),
  .s_eth_hdr_ready(e_hdr_ready),
  .s_eth_dest_mac(e_dest_mac),
  .s_eth_src_mac(e_src_mac),
  .s_eth_type(e_type),
  .s_eth_payload_axis_tdata(e_data),
  .s_eth_payload_axis_tkeep(e_keep),
  .s_eth_payload_axis_tvalid(e_valid),
  .s_eth_payload_axis_tready(e_ready),
  .s_eth_payload_axis_tlast(e_last),
  .s_eth_payload_axis_tuser(e_user),
  .m_ip_hdr_valid(i_hdr_valid),
  .m_ip_hdr_ready(i_hdr_ready),
  .m_eth_dest_mac(i_dest_mac),
  .m_eth_src_mac(i_src_mac),
  .m_eth_type(i_type),
  .m_ip_version(i_ip_version),
  .m_ip_ihl(i_ip_ihl),
  .m_ip_dscp(i_ip_dscp),
  .m_ip_ecn(i_ip_ecn),
  .m_ip_length(i_ip_length),
  .m_ip_identification(i_ip_identification),
  .m_ip_flags(i_ip_flags),
  .m_ip_fragment_offset(i_ip_fragment_offset),
  .m_ip_ttl(i_ip_ttl),
  .m_ip_protocol(i_ip_protocol),
  .m_ip_header_checksum(i_ip_header_checksum),
  .m_ip_source_ip(i_ip_source_ip),
  .m_ip_dest_ip(i_ip_dest_ip),
  .m_ip_payload_axis_tdata(i_data),
  .m_ip_payload_axis_tkeep(i_keep),
  .m_ip_payload_axis_tvalid(i_valid),
  .m_ip_payload_axis_tready(i_ready),
  .m_ip_payload_axis_tlast(i_last),
  .m_ip_payload_axis_tuser(i_user),
  .busy(),
  .error_header_early_termination(parser_errors[1]),
  .error_payload_early_termination(parser_errors[2]),
  .error_invalid_header(parser_errors[3]),
  .error_invalid_checksum(parser_errors[4]));
 udp_ip_rx_64 udp(
  .clk(clk),
  .rst(rst),
  .s_ip_hdr_valid(i_hdr_valid),
  .s_ip_hdr_ready(i_hdr_ready),
  .s_eth_dest_mac(i_dest_mac),
  .s_eth_src_mac(i_src_mac),
  .s_eth_type(i_type),
  .s_ip_version(i_ip_version),
  .s_ip_ihl(i_ip_ihl),
  .s_ip_dscp(i_ip_dscp),
  .s_ip_ecn(i_ip_ecn),
  .s_ip_length(i_ip_length),
  .s_ip_identification(i_ip_identification),
  .s_ip_flags(i_ip_flags),
  .s_ip_fragment_offset(i_ip_fragment_offset),
  .s_ip_ttl(i_ip_ttl),
  .s_ip_protocol(i_ip_protocol),
  .s_ip_header_checksum(i_ip_header_checksum),
  .s_ip_source_ip(i_ip_source_ip),
  .s_ip_dest_ip(i_ip_dest_ip),
  .s_ip_payload_axis_tdata(i_data),
  .s_ip_payload_axis_tkeep(i_keep),
  .s_ip_payload_axis_tvalid(i_valid),
  .s_ip_payload_axis_tready(i_ready),
  .s_ip_payload_axis_tlast(i_last),
  .s_ip_payload_axis_tuser(i_user),
  .m_udp_hdr_valid(u_hdr_valid),
  .m_udp_hdr_ready(u_hdr_ready),
  .m_eth_dest_mac(u_dest_mac),
  .m_eth_src_mac(u_src_mac),
  .m_eth_type(u_type),
  .m_ip_version(u_ip_version),
  .m_ip_ihl(u_ip_ihl),
  .m_ip_dscp(u_ip_dscp),
  .m_ip_ecn(u_ip_ecn),
  .m_ip_length(u_ip_length),
  .m_ip_identification(u_ip_identification),
  .m_ip_flags(u_ip_flags),
  .m_ip_fragment_offset(u_ip_fragment_offset),
  .m_ip_ttl(u_ip_ttl),
  .m_ip_protocol(u_ip_protocol),
  .m_ip_header_checksum(u_ip_header_checksum),
  .m_ip_source_ip(u_ip_source_ip),
  .m_ip_dest_ip(u_ip_dest_ip),
  .m_udp_source_port(u_udp_source_port),
  .m_udp_dest_port(u_udp_dest_port),
  .m_udp_length(u_udp_length),
  .m_udp_checksum(u_udp_checksum),
  .m_udp_payload_axis_tdata(u_data),
  .m_udp_payload_axis_tkeep(u_keep),
  .m_udp_payload_axis_tvalid(u_valid),
  .m_udp_payload_axis_tready(u_ready),
  .m_udp_payload_axis_tlast(u_last),
  .m_udp_payload_axis_tuser(u_user),
  .busy(),
  .error_header_early_termination(parser_errors[5]),
  .error_payload_early_termination(parser_errors[6]));
 wire h_valid,h_ready,p_valid,p_ready,p_last;wire [63:0] p_data,forwarded,accepted_hre,rejected_hre;wire [7:0] p_keep;
 wire [31:0] held_ip,hre_reason;wire [15:0] held_source,held_dest,held_length;wire guard_fault,hre_fault,hre_exhausted;
 sealed_udp_guard #(.LOCAL_MAC(LOCAL_MAC),.LOCAL_PORT(LOCAL_PORT)) guard(
  .local_ip_cfg(local_ip_cfg),.peer_ip_cfg(peer_ip_cfg),.peer_mac_cfg(peer_mac_cfg),.peer_port_cfg(peer_port_cfg),
  .clk(clk),
  .resetn(resetn),
  .s_hdr_valid(u_hdr_valid),
  .s_hdr_ready(u_hdr_ready),
  .s_eth_src_mac(u_src_mac),
  .s_eth_dest_mac(u_dest_mac),
  .s_eth_type(u_type),
  .s_ip_version(u_ip_version),
  .s_ip_ihl(u_ip_ihl),
  .s_ip_flags(u_ip_flags),
  .s_ip_fragment_offset(u_ip_fragment_offset),
  .s_ip_protocol(u_ip_protocol),
  .s_ip_length(u_ip_length),
  .s_ip_source_ip(u_ip_source_ip),
  .s_ip_dest_ip(u_ip_dest_ip),
  .s_udp_source_port(u_udp_source_port),
  .s_udp_dest_port(u_udp_dest_port),
  .s_udp_length(u_udp_length),
  .s_udp_checksum(u_udp_checksum),
  .s_data(u_data),
  .s_keep(u_keep),
  .s_valid(u_valid),
  .s_ready(u_ready),
  .s_last(u_last),
  .s_user(u_user),
  .m_hdr_valid(h_valid),
  .m_hdr_ready(h_ready),
  .source_ip(held_ip),
  .source_port(held_source),
  .dest_port(held_dest),
  .udp_length(held_length),
  .m_data(p_data),
  .m_keep(p_keep),
  .m_valid(p_valid),
  .m_ready(p_ready),
  .m_last(p_last),
  .accepted(validated),
  .forwarded(forwarded),
  .rejected(rejected),
  .last_rejection(last_rejection),
  .fault(guard_fault));
 sealed_control_udp_envelope #(.LOCAL_PORT(LOCAL_PORT),.FIRST_SEQUENCE(FIRST_SEQUENCE)) envelope(
  .peer_ip_cfg(peer_ip_cfg),.peer_port_cfg(peer_port_cfg),
  .clk(clk),.resetn(resetn),.hdr_valid(h_valid),.hdr_ready(h_ready),.source_ip(held_ip),.source_port(held_source),.dest_port(held_dest),.udp_length(held_length),
  .s_data(p_data),.s_keep(p_keep),.s_valid(p_valid),.s_ready(p_ready),.s_last(p_last),.s_user(1'b0),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_ready(m_ready),
  .accepted(accepted_hre),.emitted(envelopes),.rejected(rejected_hre),.last_rejection(hre_reason),.fault(hre_fault),.exhausted(hre_exhausted));
 assign fault=guard_fault|hre_fault;
 assign observed_header=u_hdr_valid && u_hdr_ready;
 assign observed_source_ip=u_ip_source_ip;assign observed_dest_ip=u_ip_dest_ip;
 assign observed_source_port=u_udp_source_port;assign observed_dest_port=u_udp_dest_port;
 assign observed_udp_length=u_udp_length;assign observed_checksum=u_udp_checksum;assign observed_ip_id=u_ip_identification;
 assign observed_flags=u_ip_flags;assign observed_fragment_offset=u_ip_fragment_offset;
endmodule
