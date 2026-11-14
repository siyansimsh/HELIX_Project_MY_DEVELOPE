`timescale 1ns/1ps
// Only complete MM2S frames: exact 4-byte reply or 96-byte original HRT1.
module ps_dma_tx_router #(parameter IDLE_CYCLES=1048576)(
 input wire clk,resetn,input wire [63:0] s_data,input wire [7:0] s_keep,
 input wire s_valid,s_last,output wire s_ready,
 output wire [63:0] hrt_data,output wire hrt_valid,hrt_last,input wire hrt_ready,
 output wire [31:0] reply_data,output wire reply_valid,input wire reply_ready,
 output reg [31:0] faults,output reg [63:0] hrt_delivered,reply_delivered
);
 initial begin faults=0;hrt_delivered=0;reply_delivered=0;end
 reg [63:0] memory[0:11];reg [3:0] position=0,cursor=0;
 reg offered=0,ascii=0,armed=0,reset_event=0;reg [31:0] idle_age=0,events;
 always @(posedge clk)if(resetn)armed<=1;
 wire runtime_reset=!resetn && armed;
 always @(posedge clk or posedge runtime_reset)if(runtime_reset)reset_event<=1;
 wire enabled=resetn && !reset_event && faults==0;
 assign s_ready=enabled && !offered;
 assign hrt_data=memory[cursor];assign hrt_valid=enabled && offered && !ascii;assign hrt_last=cursor==11;
 assign reply_data=memory[0][31:0];assign reply_valid=enabled && offered && ascii;
 wire output_fire=hrt_valid && hrt_ready || reply_valid && reply_ready;
 always @(posedge clk)begin
  events=0;if(reset_event || runtime_reset)events=events|8;
  if(enabled)begin
   if(s_valid && s_ready)begin
    idle_age<=0;
    if(position==0 && s_last && s_keep==8'h0f)begin memory[0]<=s_data;offered<=1;ascii<=1;end
    else if(s_keep!=255 || s_last!=(position==11) || (position==0 && s_data!=64'h0001000131545248))events=events|1;
    else begin
     memory[position]<=s_data;
     if(s_last)begin offered<=1;ascii<=0;position<=0;cursor<=0;end
     else position<=position+1'b1;
    end
   end else if(position!=0 && s_ready && !s_valid)begin
    if(idle_age==IDLE_CYCLES-1)events=events|2;else idle_age<=idle_age+1'b1;
   end
   if(output_fire)begin
    if(ascii || hrt_last)begin
     offered<=0;cursor<=0;
     if(ascii)begin if(reply_delivered==64'hffffffffffffffff)events=events|4;else reply_delivered<=reply_delivered+1'b1;end
     else begin if(hrt_delivered==64'hffffffffffffffff)events=events|4;else hrt_delivered<=hrt_delivered+1'b1;end
    end else cursor<=cursor+1'b1;
   end
  end
  faults<=faults|events;
 end
endmodule
