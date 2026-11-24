`timescale 1ns/1ps
// Full HRT1 DMA frame -> exact HRA1 UDP payload. One explicitly bound peer.
// No legacy last-RX-header dependency. Submission is NOT MAC wire completion.
module sealed_control_reply_stream #(
 parameter [15:0] LOCAL_PORT=16'd10000,
 parameter [63:0] FIRST_SEQUENCE=1,
 parameter integer FRAME_CYCLES=4096
)(
 input wire [31:0] peer_ip_cfg,
 input wire [15:0] peer_port_cfg,
 input wire clk,resetn,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,m_user,input wire m_ready,
 output wire [31:0] peer_ip,output wire [15:0] peer_port,local_port,
 output reg [63:0] accepted,submitted,
 output reg [31:0] faults,output reg exhausted
);
 localparam IDLE=0,CAPTURE=1,DRAIN=2,OUTPUT=3,HALTED=4;
 reg [2:0] state=IDLE;
 reg [3:0] index=0,out_index=0;
 reg [31:0] age=0,reasons=0,bad;
 reg [63:0] next_sequence=FIRST_SEQUENCE;
 reg [63:0] memory[0:11];
 initial begin
  accepted=0;submitted=0;faults=0;exhausted=0;
  if(!LOCAL_PORT || !FIRST_SEQUENCE || FRAME_CYCLES<2)
   $fatal(1,"explicit control reply binding required");
 end
 assign s_ready=resetn && (state==IDLE || state==CAPTURE || state==DRAIN) && faults==0 && !exhausted;
 assign m_valid=resetn && state==OUTPUT;
 assign m_data=memory[4+out_index];assign m_keep=8'hff;assign m_last=out_index==7;assign m_user=0;
 assign peer_ip=memory[2][31:0];assign peer_port=memory[2][47:32];assign local_port=memory[2][63:48];
 always @(posedge clk)begin
  if(!resetn)begin
   state<=IDLE;index<=0;out_index<=0;age<=0;reasons<=0;
   next_sequence<=FIRST_SEQUENCE;accepted<=0;submitted<=0;faults<=0;exhausted<=0;
  end else begin
   if(state==CAPTURE || state==DRAIN)begin
    if(age==FRAME_CYCLES-1)begin faults<=reasons|32'h100;state<=HALTED;end
    else age<=age+1'b1;
   end
   if(s_valid && s_ready && !((state==CAPTURE || state==DRAIN) && age==FRAME_CYCLES-1))begin
    if(state==IDLE)age<=0;
    bad=state==IDLE ? 0:reasons;
    if(s_keep!=8'hff)bad=bad|1;
    if(s_user)bad=bad|2;
    if(state!=DRAIN)begin
     memory[index]<=s_data;
     case(index)
      0:if(s_data!=64'h0001000131545248)bad=bad|4;
      1:if(s_data!=next_sequence)bad=bad|8;
      2:if(s_data!={LOCAL_PORT,peer_port_cfg,peer_ip_cfg})bad=bad|16;
      3:if(s_data!=64'd64)bad=bad|32;
      4:if(s_data[47:0]!=48'h000131415248 || (s_data[63:48]!=1 && s_data[63:48]!=2))bad=bad|64;
      5,6,7:if(s_data==0)bad=bad|64;
      default:begin end
     endcase
     if(s_last && index!=11 || !s_last && index==11)bad=bad|128;
    end
    reasons<=bad;
    if(s_last)begin
     if(state!=DRAIN && index==11 && bad==0)begin
      state<=OUTPUT;out_index<=0;accepted<=accepted+1'b1;
      if(next_sequence==64'hffffffffffffffff)exhausted<=1;
      else next_sequence<=next_sequence+1'b1;
     end else begin state<=HALTED;faults<=bad==0?32'h200:bad;end
    end else if(bad!=0 || state==DRAIN)state<=DRAIN;
    else begin
     if(state==IDLE)begin state<=CAPTURE;age<=0;end
     index<=index+1'b1;
    end
   end
   if(m_valid && m_ready)begin
    if(m_last)begin
     submitted<=submitted+1'b1;state<=exhausted?HALTED:IDLE;index<=0;out_index<=0;
    end else out_index<=out_index+1'b1;
   end
  end
 end
endmodule
