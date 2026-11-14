`timescale 1ns/1ps
// Passive lane1 frame-origin queue. Completion is the original MAC owner's
// digital TERM count, never serialized LAST, FIFO IOC or a nearby timestamp.
module legacy_frame_tracker #(parameter BITS=3)(
 input wire clk,resetn,valid,ready,last,user,origin_ps,
 input wire [63:0] ps_ticket,input wire ps_tapped,
 input wire [63:0] lane_enqueued,lane_completed,
 output reg [63:0] ps_enqueued,ps_completed,completed_ticket,
 output reg [31:0] faults,output wire [BITS:0] pending
);
 localparam DEPTH=1<<BITS;
 reg [63:0] tickets[0:DEPTH-1];reg [BITS-1:0] wr=0,rd=0;
 reg [BITS:0] count=0;reg [63:0] observed_enqueued=0,observed_completed=0;
 reg locked=0,origin=0,armed=0,reset_event=0;reg [31:0] events;
 initial begin ps_enqueued=0;ps_completed=0;completed_ticket=0;faults=0;end
 always @(posedge clk)if(resetn)armed<=1;
 wire runtime_reset=!resetn && armed;
 always @(posedge clk or posedge runtime_reset)if(runtime_reset)reset_event<=1;
 wire enabled=resetn && !reset_event && faults==0;
 wire push=valid && ready && last,pop=lane_completed==observed_completed+1'b1;
 assign pending=count;
 always @(posedge clk)begin
  events=0;
  if(reset_event || runtime_reset)events=events|1;
  if(enabled)begin
   if(lane_enqueued!=observed_enqueued || lane_completed<observed_completed || lane_completed>observed_completed+1'b1)events=events|2;
   if(valid && ready && (user || locked && origin_ps!=origin))events=events|4;
   if(push && (count==DEPTH && !pop || observed_enqueued==64'hffffffffffffffff))events=events|8;
   if(pop && count==0)events=events|16;
   if(push && origin_ps && (!ps_tapped || ps_ticket==0 || ps_enqueued!=ps_completed || ps_enqueued==64'hffffffffffffffff))events=events|32;
   if(pop && count!=0 && tickets[rd]!=0 && (ps_completed==64'hffffffffffffffff || ps_completed>=ps_enqueued || tickets[rd]<=completed_ticket))events=events|64;
   if(events==0)begin
    if(valid)begin locked<=1;origin<=origin_ps;if(push)locked<=0;end
    if(push)begin
     tickets[wr]<=origin_ps?ps_ticket:0;wr<=wr+1'b1;observed_enqueued<=observed_enqueued+1'b1;
     if(origin_ps)ps_enqueued<=ps_enqueued+1'b1;
    end
    if(pop)begin
     rd<=rd+1'b1;observed_completed<=observed_completed+1'b1;
     if(tickets[rd]!=0)begin ps_completed<=ps_completed+1'b1;completed_ticket<=tickets[rd];end
    end
    case({push,pop})2'b10:count<=count+1'b1;2'b01:count<=count-1'b1;default:begin end endcase
   end
  end
  faults<=faults|events;
 end
 initial if(BITS<1 || BITS>8)$fatal(1,"legacy origin queue geometry");
endmodule
