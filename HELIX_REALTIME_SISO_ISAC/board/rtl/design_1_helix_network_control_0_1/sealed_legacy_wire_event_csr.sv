`timescale 1ns/1ps
// LWE1: explicit lifetime + RX ticket + global TX sequence + exact u32 value.
// Staged commit precedes DMA, and a frozen bank precedes software retirement.
module sealed_lwe #(parameter [31:0] MAX_CYCLES=1048576)(
 input wire profile_ready,
 input wire [63:0] profile_nonce,
 input wire clk,resetn,input wire [31:0] reply_data,
 input wire reply_offer,reply_valid,reply_ready,
 input wire [63:0] accepted,serialized,enqueued,completed,completed_ticket,
 input wire reply_idle,input wire [31:0] source_faults,
 output wire permit,irq,output wire [31:0] fatal,
 output wire [63:0] ticket,output wire tapped,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output reg [1:0] s_bresp,output reg s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output reg [31:0] s_rdata,output reg [1:0] s_rresp,output reg s_rvalid,input wire s_rready
);
 localparam IDLE=0,ACTIVE=1,DONE=2;
 reg [1:0] phase=IDLE;reg bound=0,ever_up=0,warm_reset=0,view_held=0,tap_done=0;
 reg [31:0] faults=0,age=0,errors,value=0;
 reg [63:0] nonce=0,expected_ticket=0,tx_sequence=0,last_ticket=0,last_tx=0,retired=0,view_sequence=0;
 reg [127:0] staged=0;reg [31:0] staged_value=0;reg [6:0] masks=0;
 reg [1023:0] bank=0;
 reg aw_have=0,w_have=0;reg [11:0] aw_hold=0;reg [31:0] w_hold=0;reg [3:0] strb_hold=0;
 wire unexpected_reset=ever_up && !resetn;
 always @(posedge clk or posedge unexpected_reset)if(unexpected_reset)warm_reset<=1;
 assign fatal=faults|(warm_reset?32'd16:0)|(source_faults!=0?32'd32:0);
 assign irq=fatal!=0 || phase==DONE;assign ticket=expected_ticket;assign tapped=tap_done;
 wire mismatch=reply_offer && (phase!=ACTIVE || tap_done || reply_data!=value);
 assign permit=bound && resetn && profile_ready && phase==ACTIVE && fatal==0 && !tap_done && !mismatch;
 wire tap=reply_valid && reply_ready;
 wire [63:0] target=retired+1'b1;
 wire all_retired=accepted==retired && serialized==retired && enqueued==retired && completed==retired;
 wire all_target=accepted==target && serialized==target && enqueued==target && completed==target;
 wire counters_bad=accepted<retired || accepted>target || serialized<retired || serialized>accepted || enqueued<retired || enqueued>serialized || completed<retired || completed>enqueued;
 wire complete_now=bound && phase==ACTIVE && tap_done && all_target && completed_ticket==expected_ticket && reply_idle;
 wire [31:0] status=(bound?1:0)|(phase==ACTIVE?2:0)|(phase==DONE?4:0)|(fatal!=0?8:0)|(view_held?16:0)|(bound && phase==IDLE && fatal==0 && reply_idle?32:0);
 assign s_awready=resetn && !aw_have && !s_bvalid;assign s_wready=resetn && !w_have && !s_bvalid;assign s_arready=resetn && !s_rvalid;
 wire fire=resetn && aw_have && w_have && !s_bvalid;
 wire known=s_araddr<=12'h03c || (s_araddr>=12'h060 && s_araddr<=12'h080) || (s_araddr>=12'h100 && s_araddr<12'h180 && view_held);
 wire read_bad=s_arvalid && s_arready && (s_araddr[1:0]!=0 || !known);
 initial begin s_bvalid=0;s_bresp=0;s_rvalid=0;s_rresp=0;s_rdata=0;if(MAX_CYCLES<32)$fatal(1,"LWE deadline");end
 always @(posedge clk)begin
  errors=0;
  if(bound)begin
   if(mismatch)errors=errors|64;
   if(source_faults!=0)errors=errors|32;
   if(counters_bad || phase==IDLE && !all_retired)errors=errors|128;
   if(tap)begin if(phase!=ACTIVE || tap_done || reply_data!=value)errors=errors|64;else tap_done<=1;end
   if(phase==ACTIVE && age>=MAX_CYCLES-1 && !complete_now)errors=errors|256;
   if(phase==ACTIVE && completed==target && completed_ticket!=expected_ticket)errors=errors|128;
  end else if(tap || accepted || serialized || enqueued || completed)errors=errors|128;
  if(warm_reset)errors=errors|16;if(read_bad)errors=errors|1;
  if(!resetn)begin aw_have<=0;w_have<=0;s_bvalid<=0;s_rvalid<=0;masks<=0;end
  else begin
   ever_up<=1;
   if(s_bvalid && s_bready)s_bvalid<=0;if(s_rvalid && s_rready)s_rvalid<=0;
   if(s_awvalid && s_awready)begin aw_have<=1;aw_hold<=s_awaddr;end
   if(s_wvalid && s_wready)begin w_have<=1;w_hold<=s_wdata;strb_hold<=s_wstrb;end
   if(fire)begin
    aw_have<=0;w_have<=0;s_bvalid<=1;s_bresp<=0;
    if(strb_hold==0)begin end
    else if(aw_hold[1:0]!=0 || strb_hold!=15)begin s_bresp<=2;errors=errors|2;end
    else if(aw_hold>=12'h040 && aw_hold<=12'h058)begin
     if(fatal!=0 || errors!=0 || view_held || phase!=IDLE || masks[(aw_hold-12'h040)>>2] ||
       (!bound && aw_hold>=12'h048) || (bound && aw_hold<12'h048))begin s_bresp<=2;errors=errors|4;end
     else begin
      masks[(aw_hold-12'h040)>>2]<=1;
      if(aw_hold==12'h058)staged_value<=w_hold;
      else if(aw_hold<12'h048)staged[(aw_hold-12'h040)*8+:32]<=w_hold;
      else staged[(aw_hold-12'h048)*8+:32]<=w_hold;
     end
    end else if(aw_hold==12'h020)begin
     if(w_hold==1 && !bound && masks==3 && profile_ready && staged[63:0]==profile_nonce && all_retired && reply_idle && !reply_offer && fatal==0 && errors==0)begin nonce<=staged[63:0];bound<=1;masks<=0;end
     else if(w_hold==2 && bound && profile_ready && phase==IDLE && !view_held && masks==7'h7c && fatal==0 && errors==0 && all_retired && reply_idle && !reply_offer &&
       staged[63:0]>last_ticket && staged[127:64]>last_tx && staged[63:0]!=64'hffffffffffffffff && staged[127:64]!=64'hffffffffffffffff && retired!=64'hffffffffffffffff)begin
      expected_ticket<=staged[63:0];tx_sequence<=staged[127:64];value<=staged_value;tap_done<=0;phase<=ACTIVE;age<=0;masks<=0;
     end else if(w_hold==3 && !view_held && masks==0 && view_sequence!=64'hffffffffffffffff)begin
      bank<=0;bank[0+:32]<=32'h3145574c;bank[32+:32]<=32'h10000;bank[64+:32]<=status|16|(errors!=0?8:0);bank[96+:32]<=fatal|errors;
      bank[128+:64]<=nonce;bank[192+:64]<=expected_ticket;bank[256+:64]<=tx_sequence;bank[320+:32]<=value;bank[352+:32]<={31'd0,tap_done};
      bank[384+:64]<=accepted;bank[448+:64]<=serialized;bank[512+:64]<=enqueued;bank[576+:64]<=completed;bank[640+:64]<=completed_ticket;
      bank[704+:64]<=retired;bank[768+:64]<=view_sequence+1'b1;bank[832+:32]<=age;bank[864+:32]<=source_faults;bank[896+:64]<=last_ticket;bank[960+:64]<=last_tx;
      view_held<=1;view_sequence<=view_sequence+1'b1;
     end else if(w_hold==4 && view_held && masks==0)begin view_held<=0;end
     else if(w_hold==5 && bound && phase==DONE && !view_held && masks==0 && fatal==0 && errors==0 && all_target && completed_ticket==expected_ticket && reply_idle)begin
      retired<=target;last_ticket<=expected_ticket;last_tx<=tx_sequence;expected_ticket<=0;tx_sequence<=0;value<=0;tap_done<=0;phase<=IDLE;age<=0;
     end else if(w_hold==6 && bound)errors=errors|1024;
     else begin s_bresp<=2;errors=errors|8;end
    end else begin s_bresp<=2;errors=errors|1;end
   end
   if(s_arvalid && s_arready)begin
    s_rvalid<=1;s_rresp<=0;s_rdata<=0;
    if(read_bad)s_rresp<=2;
    else if(s_araddr>=12'h100 && s_araddr<12'h180)s_rdata<=bank[(s_araddr-12'h100)*8+:32];
    else case(s_araddr)
     12'h000:s_rdata<=32'h3145574c;12'h004:s_rdata<=32'h10000;12'h008:s_rdata<=status;12'h00c:s_rdata<=fatal;
     12'h010:s_rdata<=source_faults;12'h014:s_rdata<={25'd0,masks};12'h018:s_rdata<=retired[31:0];12'h01c:s_rdata<=retired[63:32];
     12'h024:s_rdata<=MAX_CYCLES;12'h028:s_rdata<=nonce[31:0];12'h02c:s_rdata<=nonce[63:32];
     12'h030:s_rdata<=view_sequence[31:0];12'h034:s_rdata<=view_sequence[63:32];12'h038:s_rdata<=last_ticket[31:0];12'h03c:s_rdata<=last_ticket[63:32];
     12'h060:s_rdata<=expected_ticket[31:0];12'h064:s_rdata<=expected_ticket[63:32];12'h068:s_rdata<=tx_sequence[31:0];12'h06c:s_rdata<=tx_sequence[63:32];
     12'h070:s_rdata<=value;12'h074:s_rdata<={31'd0,tap_done};12'h078:s_rdata<={31'd0,reply_idle};
     12'h07c:s_rdata<=last_tx[31:0];12'h080:s_rdata<=last_tx[63:32];
    endcase
   end
   if(bound && phase==ACTIVE && fatal==0 && errors==0)begin if(complete_now)phase<=DONE;else if(age<MAX_CYCLES)age<=age+1'b1;end
  end
  faults<=faults|errors;
 end
endmodule
