`timescale 1ns/1ps
// Single UDP/MAC clock. INIT creates one lifetime; warm reset never rearms it.
// Only one explicitly begun HRT is admitted. Digital MAC TERM is not PHY/ACK.
module sealed_hwe #(
 parameter [15:0] LOCAL_PORT=16'd10000,
 parameter [31:0] MAX_CYCLES=1048576
)(
 input wire [31:0] peer_ip_cfg,
 input wire [15:0] peer_port_cfg,
 input wire profile_ready,
 input wire [63:0] profile_nonce,
 input wire clk,resetn,
 input wire [63:0] hrt_data,input wire [7:0] hrt_keep,
 input wire hrt_valid,hrt_offer,hrt_ready,hrt_last,hrt_user,
 input wire [63:0] accepted,submitted,serialized,enqueued,completed,
 input wire hrt_idle,input wire [31:0] source_faults,
 output wire permit,irq,output wire [31:0] fatal,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output reg [1:0] s_bresp,output reg s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output reg [31:0] s_rdata,output reg [1:0] s_rresp,output reg s_rvalid,input wire s_rready
);
 localparam IDLE=0,ACTIVE=1,DONE=2;
 localparam [31:0] F_DECODE=1,F_STROBE=2,F_STAGE=4,F_COMMAND=8,F_RESET=16,
  F_SOURCE=32,F_TAP=64,F_COUNT=128,F_TIMEOUT=256,F_EXHAUST=512,F_CANCEL=1024;
 reg bound=0,ever_up=0,warm_reset=0,view_held=0,tap_done=0;
 reg [1:0] phase=IDLE;reg [3:0] words=0,masks=0;
 reg [31:0] faults=0,age=0,errors;
 reg [63:0] nonce=0,expected=0,observed=0,next_sequence=1,retired=0,snap_sequence=0;
 reg [127:0] staged=0;reg [1023:0] bank=0;
 // The B response fences each staged write before BEGIN can fire.
 // Only IDLE permits writes. ACTIVE and DONE read the same frozen packet.
 reg [767:0] packet_staged=0;reg [23:0] packet_mask=0;
 reg aw_have=0,w_have=0;reg [11:0] aw_hold=0;reg [31:0] w_hold=0;reg [3:0] strb_hold=0;
 wire unexpected_reset=ever_up && !resetn;
 always @(posedge clk or posedge unexpected_reset)if(unexpected_reset)warm_reset<=1;
 assign fatal=faults|(warm_reset?F_RESET:0)|(source_faults!=0?F_SOURCE:0);
 assign irq=fatal!=0 || phase==DONE;
 // Compare the raw offer independently of gated VALID/READY. A mismatch is
 // fenced before core acceptance, with no combinational READY feedback.
 wire tap_mismatch=bound && phase==ACTIVE && !tap_done && hrt_offer &&
  (hrt_data!=packet_staged[words*64+:64] || hrt_keep!=8'hff || hrt_user || hrt_last!=(words==11));
 assign permit=bound && resetn && profile_ready && fatal==0 && phase==ACTIVE && !tap_done && !tap_mismatch;
 wire tap=hrt_valid && hrt_ready;
 wire [63:0] target=retired+1'b1;
 wire all_retired=accepted==retired && submitted==retired && serialized==retired && enqueued==retired && completed==retired;
 wire all_target=accepted==target && submitted==target && serialized==target && enqueued==target && completed==target;
 wire counters_bad=accepted<retired || accepted>target || submitted<retired || submitted>accepted ||
  serialized<retired || serialized>submitted || enqueued<retired || enqueued>serialized || completed<retired || completed>enqueued;
 wire complete_now=bound && phase==ACTIVE && tap_done && words==12 && observed==expected && all_target && hrt_idle;
 wire [31:0] status=(bound?1:0)|(phase==ACTIVE?2:0)|(phase==DONE?4:0)|(fatal!=0?8:0)|
  (view_held?16:0)|(bound && phase==IDLE && fatal==0 && hrt_idle?32:0);
 assign s_awready=resetn && !aw_have && !s_bvalid;
 assign s_wready=resetn && !w_have && !s_bvalid;
 assign s_arready=resetn && !s_rvalid;
 wire fire=resetn && aw_have && w_have && !s_bvalid;
 wire [4:0] packet_word_index=aw_hold[6:2];
 reg packet_write_pending=0;
 reg [4:0] packet_write_index=0;
 // Once a staging write has been accepted, AW/W stay occupied by its B
 // response until this copy has committed. The mask remains visible at
 // the original edge. Authorization still uses the live fault operands.
 for(genvar slot=0;slot<24;slot=slot+1)begin : packet_words
  always @(posedge clk)
   if(packet_write_pending && packet_write_index==slot)
    packet_staged[slot*32+:32]<=w_hold;
 end
 wire [1:0] control_word_index=aw_hold[3:2];
 reg control_write_pending=0;
 reg [1:0] control_write_index=0;
 // AXI retains the accepted W holding register while its B response is
 // outstanding. Commit the private word before another transaction fires.
 for(genvar slot=0;slot<4;slot=slot+1)begin : control_words
  always @(posedge clk)
   if(control_write_pending && control_write_index==slot)
    staged[slot*32+:32]<=w_hold;
 end
 wire read_known=s_araddr<=12'h01c || s_araddr==12'h024 || (s_araddr>=12'h028 && s_araddr<=12'h03c) ||
  (s_araddr>=12'h050 && s_araddr<=12'h064) || (s_araddr>=12'h100 && s_araddr<12'h180 && view_held) ||
  (s_araddr>=12'h200 && s_araddr<12'h260 && bound && phase!=IDLE);
 wire read_bad=s_arvalid && s_arready && (s_araddr[1:0]!=0 || !read_known);
 wire command=fire && aw_hold==12'h020 && strb_hold==15;
 initial begin
  s_bvalid=0;s_bresp=0;s_rvalid=0;s_rresp=0;s_rdata=0;
  if(MAX_CYCLES<32 || !LOCAL_PORT)$fatal(1,"explicit wire-event geometry required");
 end
 always @(posedge clk)begin
  packet_write_pending<=0;
  control_write_pending<=0;
  errors=0;
  if(bound)begin
   if(tap_mismatch)errors=errors|F_TAP;
   if(source_faults!=0)errors=errors|F_SOURCE;
   if(counters_bad || (phase==IDLE && !all_retired))errors=errors|F_COUNT;
   if(tap)begin
    if(phase!=ACTIVE || tap_done || words>11 || hrt_keep!=8'hff || hrt_user)errors=errors|F_TAP;
    if(hrt_last!=(words==11))errors=errors|F_TAP;
    case(words)
     0:if(hrt_data!=64'h0001000131545248)errors=errors|F_TAP;
     1:if(hrt_data!=expected)errors=errors|F_TAP;
     2:if(hrt_data!={LOCAL_PORT,peer_port_cfg,peer_ip_cfg})errors=errors|F_TAP;
     3:if(hrt_data!=64'd64)errors=errors|F_TAP;
     4:if(hrt_data[47:0]!=48'h000131415248 || (hrt_data[63:48]!=1 && hrt_data[63:48]!=2))errors=errors|F_TAP;
     5,6,7:if(hrt_data==0)errors=errors|F_TAP;
     default:begin end
    endcase
    if(fatal==0 && phase==ACTIVE && !tap_done)begin
     words<=words+1'b1;if(words==1)observed<=hrt_data;if(hrt_last)tap_done<=1;
    end
   end
   if(phase==ACTIVE && age>=MAX_CYCLES-1 && !complete_now)errors=errors|F_TIMEOUT;
  end else if(tap || accepted || submitted || serialized || enqueued || completed)errors=errors|F_COUNT;
  if(warm_reset)errors=errors|F_RESET;
  if(read_bad)errors=errors|F_DECODE;
  if(!resetn)begin aw_have<=0;w_have<=0;s_bvalid<=0;s_rvalid<=0;masks<=0;packet_mask<=0;end
  else begin
   ever_up<=1;
   if(s_bvalid && s_bready)s_bvalid<=0;
   if(s_rvalid && s_rready)s_rvalid<=0;
   if(s_awvalid && s_awready)begin aw_have<=1;aw_hold<=s_awaddr;end
   if(s_wvalid && s_wready)begin w_have<=1;w_hold<=s_wdata;strb_hold<=s_wstrb;end
   if(fire)begin
    aw_have<=0;w_have<=0;s_bvalid<=1;s_bresp<=0;
    if(strb_hold==0)begin end
    else if(aw_hold[1:0]!=0)begin s_bresp<=2;errors=errors|F_DECODE;end
    else if(strb_hold!=15)begin s_bresp<=2;errors=errors|F_STROBE;end
    else if(aw_hold>=12'h080 && aw_hold<12'h0e0)begin
     if(!bound || phase!=IDLE || view_held || fatal!=0 || errors!=0 || masks!=0 || packet_mask[packet_word_index])begin
      s_bresp<=2;errors=errors|F_STAGE;
     end else begin
      packet_mask[packet_word_index]<=1;
      packet_write_pending<=1;
      packet_write_index<=packet_word_index;
     end
    end
    else if(aw_hold>=12'h040 && aw_hold<=12'h04c)begin
     if(fatal!=0 || errors!=0 || view_held || masks[control_word_index] ||
       (bound && (aw_hold<12'h048 || phase==ACTIVE)) || (!bound && aw_hold>=12'h048))begin
      s_bresp<=2;errors=errors|F_STAGE;
     end else begin
      masks[control_word_index]<=1;
      control_write_pending<=1;
      control_write_index<=control_word_index;
     end
    end else if(command)begin
     if(w_hold==1 && !bound && fatal==0 && errors==0 && masks==3 && packet_mask==0 && profile_ready && staged[63:0]==profile_nonce &&
       all_retired && retired==0 && hrt_idle && !hrt_offer)begin nonce<=staged[63:0];bound<=1;masks<=0;end
     else if(w_hold==2 && bound && phase==IDLE && !view_held && fatal==0 && errors==0 && masks==0 && packet_mask==24'hffffff &&
       packet_staged[0+:64]==64'h0001000131545248 && packet_staged[64+:64]==next_sequence &&
       packet_staged[128+:64]=={LOCAL_PORT,peer_port_cfg,peer_ip_cfg} && profile_ready &&
       next_sequence!=64'hffffffffffffffff && all_retired && hrt_idle && !hrt_offer)begin
      expected<=packet_staged[64+:64];observed<=0;words<=0;tap_done<=0;phase<=ACTIVE;age<=0;masks<=0;packet_mask<=0;
     end else if(w_hold==3 && !view_held && masks==0 && packet_mask==0 && snap_sequence!=64'hffffffffffffffff)begin
      bank<=0;bank[0+:32]<=32'h31455748;bank[32+:32]<=32'h20000;
      bank[64+:32]<=status|16|(errors!=0?8:0);bank[96+:32]<=fatal|errors;bank[128+:32]<=source_faults;
      bank[160+:32]<={28'd0,words};bank[192+:64]<=nonce;bank[256+:64]<=expected;bank[320+:64]<=observed;
      bank[384+:64]<=snap_sequence+1'b1;bank[448+:64]<=retired;
      bank[512+:64]<=accepted;bank[576+:64]<=submitted;bank[640+:64]<=serialized;bank[704+:64]<=enqueued;bank[768+:64]<=completed;
      bank[832+:32]<=96;bank[864+:32]<={31'd0,hrt_idle};bank[896+:32]<=age;bank[928+:32]<={31'd0,tap_done};
      view_held<=1;snap_sequence<=snap_sequence+1'b1;
     end else if(w_hold==4 && view_held && masks==0 && packet_mask==0)begin view_held<=0;end
     else if(w_hold==5 && bound && phase==DONE && !view_held && fatal==0 && errors==0 && masks==12 &&
       staged[127:64]==expected && observed==expected && all_target && hrt_idle)begin
      retired<=target;next_sequence<=next_sequence+1'b1;expected<=0;observed<=0;words<=0;tap_done<=0;phase<=IDLE;age<=0;masks<=0;packet_mask<=0;
     end else if(w_hold==6 && bound)begin errors=errors|F_CANCEL;end
     else begin s_bresp<=2;errors=errors|F_COMMAND;if(snap_sequence==64'hffffffffffffffff || next_sequence==64'hffffffffffffffff)errors=errors|F_EXHAUST;end
    end else begin s_bresp<=2;errors=errors|F_DECODE;end
   end
   if(s_arvalid && s_arready)begin
    s_rvalid<=1;s_rresp<=0;s_rdata<=0;
    if(read_bad)s_rresp<=2;
    else if(s_araddr>=12'h100 && s_araddr<12'h180)s_rdata<=bank[(s_araddr-12'h100)*8+:32];
    else if(s_araddr>=12'h200 && s_araddr<12'h260)s_rdata<=packet_staged[(s_araddr-12'h200)*8+:32];
    else case(s_araddr)
     12'h000:s_rdata<=32'h31455748;12'h004:s_rdata<=32'h20000;12'h008:s_rdata<=status;
     12'h00c:s_rdata<=fatal;12'h010:s_rdata<=source_faults;12'h014:s_rdata<={28'd0,masks};
     12'h018:s_rdata<=retired[31:0];12'h01c:s_rdata<=retired[63:32];12'h024:s_rdata<=MAX_CYCLES;
     12'h028:s_rdata<=nonce[31:0];12'h02c:s_rdata<=nonce[63:32];12'h030:s_rdata<=snap_sequence[31:0];12'h034:s_rdata<=snap_sequence[63:32];
     12'h038:s_rdata<=next_sequence[31:0];12'h03c:s_rdata<=next_sequence[63:32];
     12'h050:s_rdata<=expected[31:0];12'h054:s_rdata<=expected[63:32];12'h058:s_rdata<=observed[31:0];12'h05c:s_rdata<=observed[63:32];
     12'h060:s_rdata<={28'd0,words};
     12'h064:s_rdata<={8'd0,packet_mask};
    endcase
   end
   if(bound && phase==ACTIVE && fatal==0 && errors==0)begin
    if(complete_now)phase<=DONE;else if(age<MAX_CYCLES)age<=age+1'b1;
   end
  end
  faults<=faults|errors;
 end
endmodule
