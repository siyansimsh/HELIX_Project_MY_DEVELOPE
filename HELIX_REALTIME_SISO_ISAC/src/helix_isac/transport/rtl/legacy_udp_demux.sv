`timescale 1ns/1ps
// One UDP header owns the payload through its accepted LAST, including holes.
// No payload transfer or route change is permitted before header acceptance.
module legacy_udp_demux(
 input wire clk,resetn,
 input wire hdr_valid,output wire hdr_ready,input wire [15:0] dest_port,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,s_user,output wire s_ready,
 output wire [63:0] rf_data,output wire [7:0] rf_keep,output wire rf_valid,rf_last,rf_user,input wire rf_ready,
 output wire [63:0] ps_data,output wire [7:0] ps_keep,output wire ps_valid,ps_last,ps_user,input wire ps_ready
);
 reg active=0;reg [1:0] route=0;
 assign hdr_ready=resetn && !active;
 assign s_ready=resetn && active && (route==1?rf_ready:route==2?ps_ready:1'b1);
 assign rf_valid=resetn && active && route==1 && s_valid;
 assign ps_valid=resetn && active && route==2 && s_valid;
 assign rf_data=s_data;assign ps_data=s_data;assign rf_keep=s_keep;assign ps_keep=s_keep;
 assign rf_last=s_last;assign ps_last=s_last;assign rf_user=s_user;assign ps_user=s_user;
 always @(posedge clk)begin
  if(!resetn)begin active<=0;route<=0;end
  else begin
   if(hdr_valid && hdr_ready)begin active<=1;route<=dest_port==10001?1:dest_port==10000?2:0;end
   if(s_valid && s_ready && s_last)begin active<=0;route<=0;end
  end
 end
endmodule
