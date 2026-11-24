`timescale 1ns/1ps
// Symbolic PS-facing AXI-Lite window + unchanged single-clock AXT1 engine.
// Channel reset poisons ownership, never resets/rearms the downstream engine.
module axi_transaction_mailbox_tx #(
 parameter [31:0] MAX_CYCLES=4096,
 parameter [31:0] WINDOW_COUNT=3
)(
 input wire clk,cfg_resetn,s_resetn,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output reg [1:0] s_bresp,output reg s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output reg [31:0] s_rdata,output reg [1:0] s_rresp,output reg s_rvalid,input wire s_rready,
 output wire [31:0] m_window,output wire [11:0] m_awaddr,m_araddr,
 output wire [31:0] m_wdata,output wire [3:0] m_wstrb,
 output wire m_awvalid,input wire m_awready,output wire m_wvalid,input wire m_wready,
 input wire m_bvalid,input wire [1:0] m_bresp,output wire m_bready,
 output wire m_arvalid,input wire m_arready,input wire m_rvalid,
 input wire [31:0] m_rdata,input wire [1:0] m_rresp,output wire m_rready
);
 localparam [31:0] F_DECODE=1,F_STROBE=2,F_STAGE=4,F_COMMAND=8,F_RESET=16,F_EXHAUST=32;
 reg aw_have=0,w_have=0;reg [11:0] aw_hold=0;reg [31:0] w_hold=0;reg [3:0] strb_hold=0;
 reg [319:0] staged=0;reg [9:0] masks=0;
 reg [63:0] bound_nonce=0,committed_tag=0,accepted=0,view_sequence=0;
 reg pending=0,view_held=0,ever_up=0,warm_reset=0;
 reg [767:0] view_words=0;reg [31:0] view_engine_faults=0,view_front_faults=0,faults=0,errors;
 wire unexpected_reset=ever_up && !s_resetn;
 always @(posedge clk or posedge unexpected_reset)if(unexpected_reset)warm_reset<=1;
 wire bound,bind_ready,req_ready,bank_valid,draining,exhausted,late_valid;
 wire [767:0] bank_words;wire [31:0] engine_faults,late_data;wire [4:0] live_mask;wire [1:0] late_response;
 wire [31:0] front_faults=faults|(warm_reset?F_RESET:0);
 wire [31:0] status={24'd0,pending,exhausted,(front_faults!=0 || engine_faults!=0),view_held,draining,bank_valid,req_ready,bound};
 assign s_awready=s_resetn && !aw_have && !s_bvalid;
 assign s_wready=s_resetn && !w_have && !s_bvalid;
 assign s_arready=s_resetn && !s_rvalid;
 wire fire=s_resetn && aw_have && w_have && !s_bvalid;
 wire read_known=(s_araddr<=12'h01c) || (s_araddr>=12'h024 && s_araddr<=12'h03c) ||
                 s_araddr==12'h068 || s_araddr==12'h06c ||
                 (s_araddr>=12'h100 && s_araddr<12'h160 && view_held);
 wire read_bad=s_arvalid && s_arready && (s_araddr[1:0]!=0 || !read_known);
 wire command=fire && aw_hold==12'h020 && strb_hold==15 && !read_bad;
 wire clean=front_faults==0 && engine_faults==0;
 wire bind_ok=command && w_hold==1 && clean && masks==3 && staged[0+:64]!=0 && bind_ready && !pending && !view_held;
 wire submit_ok=command && w_hold==2 && clean && masks==10'h3ff && bound && staged[0+:64]==bound_nonce &&
                req_ready && !pending && !view_held && accepted!=64'hffffffffffffffff;
 wire latch_ok=command && w_hold==3 && masks==0 && pending && bank_valid && !view_held && view_sequence!=64'hffffffffffffffff;
 wire release_ok=command && w_hold==4 && masks==12 && pending && bank_valid && view_held &&
                 staged[2*32+:64]==committed_tag && view_words[6*32+:64]==committed_tag;
 axi_transaction_engine_tx #(.MAX_CYCLES(MAX_CYCLES), .WINDOW_COUNT(WINDOW_COUNT)) engine(
  .clk(clk),.cfg_resetn(cfg_resetn),.bind_valid(bind_ok),.bind_nonce(staged[0+:64]),.bind_ready(bind_ready),.bound(bound),
  .req_valid(submit_ok),.req_ready(req_ready),.req_tag(staged[2*32+:64]),
  .req_op(staged[4*32+:32]),.req_window(staged[5*32+:32]),.req_offset(staged[6*32+:32]),
  .req_value(staged[7*32+:32]),.req_strobe(staged[8*32+:32]),.req_cycles(staged[9*32+:32]),
  .release_valid(release_ok),.release_tag(staged[2*32+:64]),.bank_valid(bank_valid),.bank_words(bank_words),.faults(engine_faults),
  .draining(draining),.exhausted(exhausted),.live_mask(live_mask),.late_valid(late_valid),.late_response(late_response),.late_data(late_data),
  .m_window(m_window),.m_awaddr(m_awaddr),.m_araddr(m_araddr),.m_wdata(m_wdata),.m_wstrb(m_wstrb),
  .m_awvalid(m_awvalid),.m_awready(m_awready),.m_wvalid(m_wvalid),.m_wready(m_wready),.m_bvalid(m_bvalid),.m_bresp(m_bresp),.m_bready(m_bready),
  .m_arvalid(m_arvalid),.m_arready(m_arready),.m_rvalid(m_rvalid),.m_rdata(m_rdata),.m_rresp(m_rresp),.m_rready(m_rready));
 initial begin s_bvalid=0;s_bresp=0;s_rvalid=0;s_rresp=0;s_rdata=0;end
 always @(posedge clk)begin
  errors=0;
  if(!s_resetn)begin aw_have<=0;w_have<=0;s_bvalid<=0;s_rvalid<=0;masks<=0;end
  else begin
   ever_up<=1;
   if(s_bvalid && s_bready)s_bvalid<=0;
   if(s_rvalid && s_rready)s_rvalid<=0;
   if(s_awvalid && s_awready)begin aw_have<=1;aw_hold<=s_awaddr;end
   if(s_wvalid && s_wready)begin w_have<=1;w_hold<=s_wdata;strb_hold<=s_wstrb;end
   if(read_bad)errors=errors|F_DECODE;
   if(fire)begin
    aw_have<=0;w_have<=0;s_bvalid<=1;s_bresp<=0;
    if(strb_hold==0)begin end
    else if(aw_hold[1:0]!=0)begin s_bresp<=2;errors=errors|F_DECODE;end
    else if(strb_hold!=15)begin s_bresp<=2;errors=errors|F_STROBE;end
    else if(aw_hold>=12'h040 && aw_hold<=12'h064)begin
     // Only the matching release tag may be staged while a result is pending.
     if(read_bad || (pending && !(view_held && (aw_hold==12'h048 || aw_hold==12'h04c))) ||
        (!pending && !clean) || masks[(aw_hold-12'h040)>>2])begin s_bresp<=2;errors=errors|F_STAGE;end
     else begin staged[(aw_hold-12'h040)*8+:32]<=w_hold;masks[(aw_hold-12'h040)>>2]<=1;end
    end else if(aw_hold==12'h020)begin
     if(bind_ok)begin bound_nonce<=staged[0+:64];masks<=0;end
     else if(submit_ok)begin committed_tag<=staged[2*32+:64];accepted<=accepted+1'b1;pending<=1;masks<=0;end
     else if(latch_ok)begin
      view_words<=bank_words;view_engine_faults<=engine_faults;view_front_faults<=front_faults;
      view_held<=1;view_sequence<=view_sequence+1'b1;
     end else if(release_ok)begin masks<=0;pending<=0;view_held<=0;end
     else begin s_bresp<=2;errors=errors|F_COMMAND;if(view_sequence==64'hffffffffffffffff || accepted==64'hffffffffffffffff)errors=errors|F_EXHAUST;end
    end else begin s_bresp<=2;errors=errors|F_DECODE;end
   end
   if(s_arvalid && s_arready)begin
    s_rvalid<=1;s_rresp<=0;s_rdata<=0;
    if(read_bad)begin s_rresp<=2;end
    else if(s_araddr>=12'h100 && s_araddr<12'h160)s_rdata<=view_words[(s_araddr-12'h100)*8+:32];
    else case(s_araddr)
     12'h000:s_rdata<=32'h314d5841;
     12'h004:s_rdata<=WINDOW_COUNT==5?32'h00010001:32'h00010000;
     12'h008:s_rdata<=status;
     12'h00c:s_rdata<=front_faults;
     12'h010:s_rdata<=engine_faults;
     12'h014:s_rdata<={22'd0,masks};
     12'h018:s_rdata<=accepted[31:0];12'h01c:s_rdata<=accepted[63:32];
     12'h024:s_rdata<=MAX_CYCLES;
     12'h028:s_rdata<=bound_nonce[31:0];12'h02c:s_rdata<=bound_nonce[63:32];
     12'h030:s_rdata<=view_sequence[31:0];12'h034:s_rdata<=view_sequence[63:32];
     12'h038:s_rdata<=view_engine_faults;12'h03c:s_rdata<=view_front_faults;
     12'h068:s_rdata<=committed_tag[31:0];12'h06c:s_rdata<=committed_tag[63:32];
    endcase
   end
  end
  faults<=front_faults|errors;
 end
endmodule
