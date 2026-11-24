`timescale 1ns/1ps
// RXR1 symbolic 4KiB AXI-Lite window. No physical base or RF reset/bind write.
// Configuration owns lifetime state. AXI reset clears channels, never ownership.
module rxs1_register_frontend (
 input wire axi_clk,axi_resetn,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output reg [1:0] s_bresp,output reg s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output reg [31:0] s_rdata,output reg [1:0] s_rresp,output reg s_rvalid,input wire s_rready,
 input wire command_ready,bank_valid,command_fault,input wire [1023:0] bank_words,
 output wire command_valid,cancel_valid,release_valid,
 output wire [7:0] command_op,output wire [63:0] command_cookie,command_nonce,ticket_cookie,release_cookie
);
 localparam [31:0] F_DECODE=1,F_STROBE=2,F_STAGE=4,F_COMMAND=8,F_PORT=16,F_CANCEL=32,F_RESET=64,F_EXHAUST=128;
 reg aw_have=0,w_have=0;reg [11:0] aw_hold=0;reg [31:0] w_hold=0;reg [3:0] strb_hold=0;
 reg [63:0] cookie_stage=0,nonce_stage=0,ticket_stage=0,last_cookie=0,bus_epoch=0,info_generation=0;
 reg [5:0] masks=0;reg [7:0] last_op=0;
 reg [31:0] faults=0,new_faults;
 reg pending=0,info_held=0,cancelled=0,reset_seen=0,ever_up=0,warm_reset=0;
 reg [511:0] info_words=0;
 wire unexpected_reset=!axi_resetn && ever_up;
 // Retain even an entire reset pulse while AXI clock is stopped. Physical
 // pulse width and propagation to RF remain unqualified.
 always @(posedge axi_clk or posedge unexpected_reset)if(unexpected_reset)warm_reset<=1;
 initial begin s_bvalid=0;s_bresp=0;s_rvalid=0;s_rresp=0;s_rdata=0;end
 assign s_awready=axi_resetn && !aw_have && !s_bvalid;
 assign s_wready=axi_resetn && !w_have && !s_bvalid;
 assign s_arready=axi_resetn && !s_rvalid;
 wire [31:0] live_faults=faults | (command_fault ? F_PORT:0) | (warm_reset ? F_RESET:0);
 wire ready=command_ready && !pending && !info_held && live_faults==0;
 wire [31:0] status={25'd0,command_ready,cancelled,pending,info_held,(live_faults!=0),bank_valid,ready};
 wire read_aligned=s_araddr[1:0]==0;
 wire read_known=(s_araddr<=12'h00c) || s_araddr==12'h02c ||
  (s_araddr>=12'h040 && s_araddr<12'h080 && info_held) ||
  (s_araddr>=12'h100 && s_araddr<12'h180 && bank_valid);
 wire read_bad=s_arvalid && s_arready && (!read_aligned || !read_known);
 wire fire=axi_resetn && aw_have && w_have && !s_bvalid;
 wire full_command=fire && aw_hold==12'h028 && strb_hold==4'hf;
 wire issue_ok=masks==6'h3f && cookie_stage!=0 && cookie_stage>last_cookie && nonce_stage!=0 &&
  (w_hold==2 ? ticket_stage!=0:ticket_stage==0) && ready && !read_bad;
 wire release_ok=masks==3 && pending && bank_valid && !info_held && live_faults==0 && !read_bad &&
  cookie_stage==last_cookie && bank_words[8*32+:64]==last_cookie;
 assign command_valid=full_command && w_hold>=1 && w_hold<=4 && issue_ok;
 assign release_valid=full_command && w_hold==5 && release_ok;
 assign command_op=w_hold[7:0];assign command_cookie=cookie_stage;assign command_nonce=nonce_stage;
 assign ticket_cookie=ticket_stage;assign release_cookie=cookie_stage;
 // Cancellation bypasses mailbox readiness and all staging. Any frontend
 // error poisons the session, including a malformed read concurrent with START.
 wire accept_cancel=fire && aw_hold==12'h030 && strb_hold==4'hf && w_hold==32'd1;
 assign cancel_valid=accept_cancel || cancelled || live_faults!=0 || read_bad;
 always @(posedge axi_clk)begin
  new_faults=0;
  if(!axi_resetn)begin
   aw_have<=0;w_have<=0;s_bvalid<=0;s_rvalid<=0;masks<=0;
   if(!reset_seen)begin
    if(bus_epoch==64'hffffffffffffffff)new_faults=new_faults|F_EXHAUST;
    else bus_epoch<=bus_epoch+1'b1;
   end
   reset_seen<=1;
  end else begin
   reset_seen<=0;ever_up<=1;
   if(s_bvalid && s_bready)s_bvalid<=0;
   if(s_rvalid && s_rready)s_rvalid<=0;
   if(s_awvalid && s_awready)begin aw_have<=1;aw_hold<=s_awaddr;end
   if(s_wvalid && s_wready)begin w_have<=1;w_hold<=s_wdata;strb_hold<=s_wstrb;end
   if(fire)begin
    aw_have<=0;w_have<=0;s_bvalid<=1;s_bresp<=0;
    if(strb_hold==0)begin end
    else if(aw_hold[1:0]!=0)begin s_bresp<=2;new_faults=new_faults|F_DECODE;end
    else if(strb_hold!=15)begin s_bresp<=2;new_faults=new_faults|F_STROBE;end
    else if(aw_hold==12'h030)begin
     if(!accept_cancel)begin s_bresp<=2;new_faults=new_faults|F_COMMAND;end
     else begin cancelled<=1;new_faults=new_faults|F_CANCEL;end
    end else if(aw_hold>=12'h010 && aw_hold<=12'h024)begin
     if(live_faults!=0 || (info_held && aw_hold>=12'h018) || (pending && aw_hold>=12'h018))begin s_bresp<=2;new_faults=new_faults|F_COMMAND;end
     else case(aw_hold)
      12'h010:begin cookie_stage[31:0]<=w_hold;masks[0]<=1;end
      12'h014:begin cookie_stage[63:32]<=w_hold;masks[1]<=1;end
      12'h018:begin nonce_stage[31:0]<=w_hold;masks[2]<=1;end
      12'h01c:begin nonce_stage[63:32]<=w_hold;masks[3]<=1;end
      12'h020:begin ticket_stage[31:0]<=w_hold;masks[4]<=1;end
      12'h024:begin ticket_stage[63:32]<=w_hold;masks[5]<=1;end
     endcase
    end else if(aw_hold==12'h028)case(w_hold)
     1,2,3,4:begin
      if(!issue_ok)begin s_bresp<=2;new_faults=new_faults|(masks!=6'h3f ? F_STAGE:F_COMMAND);end
      else begin masks<=0;pending<=1;last_cookie<=cookie_stage;last_op<=w_hold[7:0];end
     end
     5:begin
      if(!release_ok)begin s_bresp<=2;new_faults=new_faults|(masks!=3 ? F_STAGE:F_COMMAND);end
      else begin masks<=0;pending<=0;end
     end
     6:begin
      if(info_held || masks!=0 || info_generation==64'hffffffffffffffff)begin
       s_bresp<=2;new_faults=new_faults|(masks!=0 ? F_STAGE:(info_held ? F_COMMAND:F_EXHAUST));
      end else begin
       info_held<=1;info_generation<=info_generation+1'b1;info_words<=0;
       info_words[0+:32]<=32'h31495852;info_words[32+:32]<=32'h00010010;
       info_words[2*32+:32]<=status | (read_bad ? 4:0);info_words[3*32+:32]<=live_faults | (read_bad ? F_DECODE:0);
       info_words[4*32+:64]<=info_generation+1'b1;info_words[6*32+:64]<=last_cookie;
       info_words[8*32+:64]<=bank_valid ? bank_words[8*32+:64]:64'd0;
       info_words[10*32+:64]<=bus_epoch;info_words[12*32+:32]<=15;info_words[13*32+:32]<=32;
       info_words[14*32+:32]<={24'd0,last_op};
      end
     end
     7:begin
      if(!info_held || masks!=3 || cookie_stage!=info_generation)begin s_bresp<=2;new_faults=new_faults|(masks!=3 ? F_STAGE:F_COMMAND);end
      else begin masks<=0;info_held<=0;end
     end
     default:begin s_bresp<=2;new_faults=new_faults|F_COMMAND;end
    endcase
    else begin s_bresp<=2;new_faults=new_faults|F_DECODE;end
   end
   if(s_arvalid && s_arready)begin
    s_rvalid<=1;s_rresp<=0;s_rdata<=0;
    if(read_bad)begin s_rresp<=2;new_faults=new_faults|F_DECODE;end
    else if(s_araddr>=12'h040 && s_araddr<12'h080)s_rdata<=info_words[(s_araddr-12'h040)*8+:32];
    else if(s_araddr>=12'h100 && s_araddr<12'h180)s_rdata<=bank_words[(s_araddr-12'h100)*8+:32];
    else case(s_araddr)
     12'h000:s_rdata<=32'h31525852;
     12'h004:s_rdata<=32'h00010000;
     12'h008:s_rdata<=status;
     12'h00c:s_rdata<=live_faults;
     12'h02c:s_rdata<={26'd0,masks};
    endcase
   end
  end
  faults<=live_faults|new_faults;
 end
endmodule
