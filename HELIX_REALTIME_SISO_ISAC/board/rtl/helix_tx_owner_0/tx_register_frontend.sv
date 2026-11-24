`timescale 1ns/1ps
// TCR1 symbolic AXI-Lite window. One actor/lifetime, no physical base address.
module tx_register_frontend(
 input wire ctrl_clk,axi_resetn,
 input wire [11:0] s_awaddr,s_araddr,input wire s_awvalid,s_wvalid,s_arvalid,
 output wire s_awready,s_wready,s_arready,input wire [31:0] s_wdata,input wire [3:0] s_wstrb,
 output reg [1:0] s_bresp,s_rresp,output reg s_bvalid,s_rvalid,
 output reg [31:0] s_rdata,input wire s_bready,s_rready,
 input wire command_ready,bank_valid,command_fault,input wire [1407:0] bank_words,
 output wire command_valid,cancel_valid,release_valid,output wire [7:0] command_op,
 output wire [31:0] command_key,output wire [63:0] command_cookie,command_nonce,command_epoch,command_sequence,command_profile,release_cookie,
 output wire [31:0] frontend_faults
);
 localparam [31:0] F_DECODE=1,F_STROBE=2,F_STAGE=4,F_COMMAND=8,F_PORT=16,F_CANCEL=32,F_RESET=64,F_EXHAUST=128;
 initial begin s_bresp=0;s_rresp=0;s_bvalid=0;s_rvalid=0;s_rdata=0;end
 reg aw_have=0,w_have=0;reg [11:0] wa=0;reg [31:0] wd=0;reg [3:0] ws=0;
 reg [383:0] staging=0;reg [11:0] masks=0;
 reg [63:0] last_cookie=0,info_generation=0,bus_epoch=0;reg [7:0] last_op=0;
 reg pending=0,info_held=0,ever_up=0,reset_event=0,reset_recorded=0;
 reg [511:0] info_words=0;reg [31:0] faults=0,errors;
 always @(posedge ctrl_clk or negedge axi_resetn)
  if(!axi_resetn)reset_event<=1;else if(!ever_up)reset_event<=0;
 wire warm_reset=ever_up&&(!axi_resetn||reset_event);
 wire [31:0] live_faults=faults|(command_fault?F_PORT:0)|(warm_reset?F_RESET:0);
 wire issue_ready=command_ready&&!pending&&!info_held&&live_faults==0;
 wire [31:0] status={26'd0,command_ready,info_held,pending,live_faults!=0,bank_valid,issue_ready};
 assign frontend_faults=live_faults;
 assign s_awready=axi_resetn&&!aw_have&&!s_bvalid;
 assign s_wready=axi_resetn&&!w_have&&!s_bvalid;
 assign s_arready=axi_resetn&&!s_rvalid;
 wire read_known=s_araddr<=12'h00c||s_araddr==12'h048||
  (s_araddr>=12'h080&&s_araddr<12'h0c0&&info_held)||
  (s_araddr>=12'h100&&s_araddr<12'h1b0&&bank_valid);
 wire read_bad=s_arvalid&&s_arready&&(s_araddr[1:0]!=0||!read_known);
 wire fire=axi_resetn&&aw_have&&w_have&&!s_bvalid;
 wire action=fire&&wa==12'h040&&ws==15;
 assign command_cookie=staging[0+:64];assign command_nonce=staging[64+:64];assign command_epoch=staging[128+:64];
 assign command_sequence=staging[192+:64];assign command_profile=staging[256+:64];assign command_key=staging[320+:32];assign command_op=staging[352+:8];
 assign release_cookie=command_cookie;
 wire issue_ok=issue_ready&&!read_bad&&masks==12'hfff&&command_cookie!=0&&command_cookie>last_cookie&&command_nonce!=0&&
  staging[360+:24]==0&&command_op>=1&&command_op<=4;
 wire release_ok=pending&&bank_valid&&!info_held&&live_faults==0&&!read_bad&&masks==3&&command_cookie==last_cookie&&bank_words[8*32+:64]==last_cookie;
 assign command_valid=action&&wd==1&&issue_ok;
 assign release_valid=action&&wd==2&&release_ok;
 // Any malformed read concurrent with submit suppresses that submit on the
 // same edge. Cancellation is a retained ingress fence, never RF_STOP proof.
 assign cancel_valid=live_faults!=0||read_bad||(fire&&wa==12'h044&&ws==15&&wd==1);
 always @(posedge ctrl_clk)begin
  errors=0;
  if(!axi_resetn)begin aw_have<=0;w_have<=0;s_bvalid<=0;s_rvalid<=0;masks<=0;end
  else begin
   if(!ever_up)begin ever_up<=1;bus_epoch<=1;end
   if(s_bvalid&&s_bready)s_bvalid<=0;
   if(s_rvalid&&s_rready)s_rvalid<=0;
   if(s_awvalid&&s_awready)begin wa<=s_awaddr;aw_have<=1;end
   if(s_wvalid&&s_wready)begin wd<=s_wdata;ws<=s_wstrb;w_have<=1;end
   if(fire)begin
    aw_have<=0;w_have<=0;s_bvalid<=1;s_bresp<=0;
    if(ws==0)begin end
    else if(wa[1:0]!=0)begin s_bresp<=2;errors=F_DECODE;end
    else if(ws!=15)begin s_bresp<=2;errors=F_STROBE;end
    else if(wa==12'h044)begin
     if(wd==1)errors=F_CANCEL;else begin s_bresp<=2;errors=F_COMMAND;end
    end else if(wa>=12'h010&&wa<=12'h03c)begin
     if(live_faults!=0||((pending||info_held)&&wa>=12'h018))begin s_bresp<=2;errors=F_COMMAND;end
     else begin staging[(wa-12'h010)*8+:32]<=wd;masks[(wa-12'h010)>>2]<=1;end
    end else if(wa==12'h040)case(wd)
     1:if(issue_ok)begin masks<=0;pending<=1;last_cookie<=command_cookie;last_op<=command_op;end
       else begin s_bresp<=2;errors=masks!=12'hfff ? F_STAGE : F_COMMAND;end
     2:if(release_ok)begin masks<=0;pending<=0;end
       else begin s_bresp<=2;errors=masks!=3?F_STAGE:F_COMMAND;end
     3:if(info_held||masks!=0||info_generation==64'hffffffffffffffff)begin
        s_bresp<=2;errors=masks!=0?F_STAGE:info_held?F_COMMAND:F_EXHAUST;
       end else begin
        info_held<=1;info_generation<=info_generation+1'b1;info_words<=0;
        info_words[0+:32]<=32'h31494354;info_words[32+:32]<=32'h00010010;
        info_words[2*32+:32]<=status|(read_bad?4:0);info_words[3*32+:32]<=live_faults|(read_bad?F_DECODE:0);
        info_words[4*32+:64]<=info_generation+1'b1;info_words[6*32+:64]<=last_cookie;
        info_words[8*32+:64]<=bank_valid?bank_words[8*32+:64]:64'd0;
        info_words[10*32+:64]<=bus_epoch;info_words[12*32+:32]<={20'd0,masks};info_words[13*32+:32]<=44;
        info_words[14*32+:32]<={24'd0,last_op};
       end
     4:if(info_held&&masks==3&&command_cookie==info_generation&&!read_bad)begin info_held<=0;masks<=0;end
       else begin s_bresp<=2;errors=masks!=3?F_STAGE:F_COMMAND;end
     default:begin s_bresp<=2;errors=F_COMMAND;end
    endcase
    else begin s_bresp<=2;errors=F_DECODE;end
   end
   if(s_arvalid&&s_arready)begin
    s_rvalid<=1;s_rresp<=0;s_rdata<=0;
    if(read_bad)begin s_rresp<=2;errors=errors|F_DECODE;end
    else if(s_araddr>=12'h080&&s_araddr<12'h0c0)s_rdata<=info_words[(s_araddr-12'h080)*8+:32];
    else if(s_araddr>=12'h100&&s_araddr<12'h1b0)s_rdata<=bank_words[(s_araddr-12'h100)*8+:32];
    else case(s_araddr)
     12'h000:s_rdata<=32'h31524354;
     12'h004:s_rdata<=32'h00010000;
     12'h008:s_rdata<=status;
     12'h00c:s_rdata<=live_faults;
     12'h048:s_rdata<={20'd0,masks};
    endcase
   end
  end
  if(warm_reset&&!reset_recorded)begin
   reset_recorded<=1;errors=errors|F_RESET;
   if(bus_epoch==64'hffffffffffffffff)errors=errors|F_EXHAUST;else bus_epoch<=bus_epoch+1'b1;
  end
  faults<=live_faults|errors;
 end
endmodule
