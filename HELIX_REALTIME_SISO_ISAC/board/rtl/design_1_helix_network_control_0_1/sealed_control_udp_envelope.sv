`timescale 1ns/1ps
// Dedicated HRC1 control candidate, not inserted in the shared UDP stack.
// Header fields are captured on handshake. No guessed peer or length metadata.
module sealed_control_udp_envelope #(
 parameter [15:0] LOCAL_PORT=16'd10000,
 parameter integer FRAME_CYCLES=4096,
 parameter [63:0] FIRST_SEQUENCE=1
)(
 input wire [31:0] peer_ip_cfg,
 input wire [15:0] peer_port_cfg,
 input wire clk,resetn,
 input wire hdr_valid,output wire hdr_ready,
 input wire [31:0] source_ip,
 input wire [15:0] source_port,dest_port,udp_length,
 input wire [63:0] s_data,input wire [7:0] s_keep,
 input wire s_valid,output wire s_ready,input wire s_last,s_user,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_valid,input wire m_ready,output wire m_last,
 output reg [63:0] accepted=0,emitted=0,rejected=0,
 output reg [31:0] last_rejection=0,
 output reg fault=0,exhausted=0
);
 localparam IDLE=0,CAPTURE=1,DRAIN=2,OUTPUT=3,HALTED=4;
 localparam [31:0] BAD_PEER=1,BAD_LENGTH=2,BAD_KEEP=4,BAD_USER=8,BAD_MAGIC=16,BAD_LAST=32,TIMEOUT=64;
 reg [2:0] state=IDLE;
 reg [3:0] word_index=0,out_index=0;
 reg [31:0] age=0,reasons=0;
 reg [31:0] ip_hold=0;
 reg [15:0] source_hold=0,dest_hold=0;
 reg [63:0] next_sequence=FIRST_SEQUENCE;
 reg [63:0] memory[0:11];
 reg [31:0] bad;
 assign hdr_ready=resetn && state==IDLE && !fault && !exhausted;
 assign s_ready=resetn && (state==CAPTURE || state==DRAIN);
 assign m_valid=resetn && state==OUTPUT;
 assign m_data=memory[out_index];
 assign m_keep=8'hff;
 assign m_last=out_index==11;
 initial begin
  if(!LOCAL_PORT || !FIRST_SEQUENCE || FRAME_CYCLES<2)
   $fatal(1,"explicit control envelope binding required");
 end
 always @(posedge clk)begin
  if(!resetn)begin
   state<=IDLE;word_index<=0;out_index<=0;age<=0;reasons<=0;
   next_sequence<=FIRST_SEQUENCE;accepted<=0;emitted<=0;rejected<=0;
   last_rejection<=0;fault<=0;exhausted<=0;
  end else begin
   if(hdr_valid && hdr_ready)begin
    ip_hold<=source_ip;source_hold<=source_port;dest_hold<=dest_port;
    bad=0;
    if(source_ip!=peer_ip_cfg || source_port!=peer_port_cfg || dest_port!=LOCAL_PORT)bad=bad|BAD_PEER;
    if(udp_length!=72)bad=bad|BAD_LENGTH;
    reasons<=bad;state<=bad==0 ? CAPTURE:DRAIN;word_index<=0;age<=0;
   end
   if(state==CAPTURE || state==DRAIN)begin
    // Absolute model-clock frame age, including valid holes/drain. Deadline wins.
    if(age==FRAME_CYCLES-1)begin
     fault<=1;state<=HALTED;last_rejection<=reasons|TIMEOUT;
     if(rejected!=64'hffffffffffffffff)rejected<=rejected+1'b1;
    end else begin
     age<=age+1'b1;
     if(s_valid && s_ready)begin
      bad=reasons;
      if(s_keep!=8'hff)bad=bad|BAD_KEEP;
      if(s_user)bad=bad|BAD_USER;
      if(state==CAPTURE)begin
       memory[4+word_index]<=s_data;
       if(word_index==0 && s_data[31:0]!=32'h31435248)bad=bad|BAD_MAGIC;
       if(s_last && word_index!=7)bad=bad|BAD_LAST;
       if(!s_last && word_index==7)bad=bad|BAD_LAST;
      end
      reasons<=bad;
      if(s_last)begin
       if(state==CAPTURE && word_index==7 && bad==0)begin
        memory[0]<=64'h0001000131455248; // HRE1, version1, flags1
        memory[1]<=next_sequence;
        memory[2]<={dest_hold,source_hold,ip_hold};memory[3]<=64'd64;
        out_index<=0;state<=OUTPUT;accepted<=accepted+1'b1;
        if(next_sequence==64'hffffffffffffffff)exhausted<=1;
        else next_sequence<=next_sequence+1'b1;
       end else begin
        last_rejection<=bad;
        if(rejected==64'hffffffffffffffff)begin fault<=1;state<=HALTED;end
        else begin rejected<=rejected+1'b1;state<=IDLE;end
       end
      end else if(bad!=0 || state==DRAIN)state<=DRAIN;
      else word_index<=word_index+1'b1;
     end
    end
   end
   if(m_valid && m_ready)begin
    if(m_last)begin
     emitted<=emitted+1'b1;state<=exhausted ? HALTED:IDLE;out_index<=0;
    end else out_index<=out_index+1'b1;
   end
  end
 end
endmodule
