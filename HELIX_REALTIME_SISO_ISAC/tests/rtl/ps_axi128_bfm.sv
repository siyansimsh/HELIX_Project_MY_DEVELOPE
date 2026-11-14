`timescale 1ns/1ps
module ps_axi128_bfm(input wire ps_clk,
 output reg [15:0] s_axi_awid,
 output reg [39:0] s_axi_awaddr,
 output reg [7:0] s_axi_awlen,
 output reg [2:0] s_axi_awsize,
 output reg [1:0] s_axi_awburst,
 output reg [0:0] s_axi_awlock,
 output reg [3:0] s_axi_awcache,
 output reg [2:0] s_axi_awprot,
 output reg [3:0] s_axi_awregion,
 output reg [3:0] s_axi_awqos,
 output reg s_axi_awvalid,
 input wire s_axi_awready,
 output reg [127:0] s_axi_wdata,
 output reg [15:0] s_axi_wstrb,
 output reg s_axi_wlast,
 output reg s_axi_wvalid,
 input wire s_axi_wready,
 input wire [15:0] s_axi_bid,
 input wire [1:0] s_axi_bresp,
 input wire s_axi_bvalid,
 output reg s_axi_bready,
 output reg [15:0] s_axi_arid,
 output reg [39:0] s_axi_araddr,
 output reg [7:0] s_axi_arlen,
 output reg [2:0] s_axi_arsize,
 output reg [1:0] s_axi_arburst,
 output reg [0:0] s_axi_arlock,
 output reg [3:0] s_axi_arcache,
 output reg [2:0] s_axi_arprot,
 output reg [3:0] s_axi_arregion,
 output reg [3:0] s_axi_arqos,
 output reg s_axi_arvalid,
 input wire s_axi_arready,
 input wire [15:0] s_axi_rid,
 input wire [127:0] s_axi_rdata,
 input wire [1:0] s_axi_rresp,
 input wire s_axi_rlast,
 input wire s_axi_rvalid,
 output reg s_axi_rready);
 initial begin s_axi_awid=0;s_axi_awaddr=0;s_axi_awlen=0;s_axi_awsize=0;s_axi_awburst=0;s_axi_awlock=0;s_axi_awcache=0;s_axi_awprot=0;s_axi_awregion=0;s_axi_awqos=0;s_axi_awvalid=0;s_axi_wdata=0;s_axi_wstrb=0;s_axi_wlast=0;s_axi_wvalid=0;s_axi_bready=0;s_axi_arid=0;s_axi_araddr=0;s_axi_arlen=0;s_axi_arsize=0;s_axi_arburst=0;s_axi_arlock=0;s_axi_arcache=0;s_axi_arprot=0;s_axi_arregion=0;s_axi_arqos=0;s_axi_arvalid=0;s_axi_rready=0;s_axi_awburst=1;s_axi_arburst=1;s_axi_awsize=2;s_axi_arsize=2;end
 reg [127:0] beats[0:3];reg [1:0] responses[0:3];
 task send_aw(input [39:0] a,input [15:0] id,input [7:0] len,input [2:0] size,input integer delay_cycles=0);integer n;reg ok;begin
  repeat(delay_cycles)@(negedge ps_clk);@(negedge ps_clk);s_axi_awaddr=a;s_axi_awid=id;s_axi_awlen=len;s_axi_awsize=size;s_axi_awvalid=1;n=0;ok=0;
  while(!ok)begin @(posedge ps_clk);ok=s_axi_awready;n=n+1;if(n>16384)$fatal(1,"128 AW timeout");end
  @(negedge ps_clk);s_axi_awvalid=0;
 end endtask
 task send_w(input [127:0] d,input [15:0] strb,input last,input integer delay_cycles=0);integer n;reg ok;begin
  repeat(delay_cycles)@(negedge ps_clk);@(negedge ps_clk);s_axi_wdata=d;s_axi_wstrb=strb;s_axi_wlast=last;s_axi_wvalid=1;n=0;ok=0;
  while(!ok)begin @(posedge ps_clk);ok=s_axi_wready;n=n+1;if(n>16384)$fatal(1,"128 W timeout");end
  @(negedge ps_clk);s_axi_wvalid=0;
 end endtask
 task take_b(input [15:0] id,input integer stalls,output [1:0] resp);integer n;reg [17:0] held;begin
  n=0;while(!s_axi_bvalid)begin @(negedge ps_clk);n=n+1;if(n>16384)$fatal(1,"128 B timeout");end
  held={s_axi_bid,s_axi_bresp};
  repeat(stalls)begin @(negedge ps_clk);if(!s_axi_bvalid || {s_axi_bid,s_axi_bresp}!==held)$fatal(1,"128 B/ID unstable");end
  if(held[17:2]!==id)$fatal(1,"128 BID lost: %h expected %h",held[17:2],id);resp=held[1:0];
  @(negedge ps_clk);s_axi_bready=1;@(posedge ps_clk);if(!s_axi_bvalid)$fatal(1,"128 B disappeared");@(negedge ps_clk);s_axi_bready=0;
 end endtask
 task write32(input [39:0] a,input [31:0] d,input [15:0] id,input [3:0] strb,input integer mode,stalls,output [1:0] resp);reg [127:0] data;reg [15:0] strobes;begin
  data=0;strobes=0;data[a[3:2]*32+:32]=d;strobes[a[3:2]*4+:4]=strb;
  fork send_aw(a,id,0,2,mode==2?4:0);send_w(data,strobes,1,mode==1?4:0);join
  take_b(id,stalls,resp);
 end endtask
 task write128(input [39:0] a,input [127:0] d,input [15:0] id,input [15:0] strb,output [1:0] resp);begin
  fork send_aw(a,id,0,4);send_w(d,strb,1,3);join
  take_b(id,11,resp);
 end endtask
 task send_ar(input [39:0] a,input [15:0] id,input [7:0] len,input [2:0] size);integer n;reg ok;begin
  @(negedge ps_clk);s_axi_araddr=a;s_axi_arid=id;s_axi_arlen=len;s_axi_arsize=size;s_axi_arvalid=1;n=0;ok=0;
  while(!ok)begin @(posedge ps_clk);ok=s_axi_arready;n=n+1;if(n>16384)$fatal(1,"128 AR timeout");end
  @(negedge ps_clk);s_axi_arvalid=0;
 end endtask
 task receive_read(input [15:0] id,input integer count,stalls);integer n,k;reg [146:0] held;begin
  if(count<1 || count>4)$fatal(1,"bounded BFM read count");
  for(k=0;k<count;k=k+1)begin
   n=0;while(!s_axi_rvalid)begin @(negedge ps_clk);n=n+1;if(n>16384)$fatal(1,"128 R timeout");end
   held={s_axi_rid,s_axi_rdata,s_axi_rresp,s_axi_rlast};
   repeat(stalls)begin @(negedge ps_clk);if(!s_axi_rvalid || {s_axi_rid,s_axi_rdata,s_axi_rresp,s_axi_rlast}!==held)$fatal(1,"128 R/ID/LAST unstable");end
   if(held[146:131]!==id || held[0]!=(k==count-1))$fatal(1,"128 RID/LAST incorrect");
   beats[k]=held[130:3];responses[k]=held[2:1];
   @(negedge ps_clk);s_axi_rready=1;@(posedge ps_clk);if(!s_axi_rvalid)$fatal(1,"128 R disappeared");@(negedge ps_clk);s_axi_rready=0;
  end
 end endtask
 task read32(input [39:0] a,input [15:0] id,input integer stalls,output [31:0] data,output [1:0] resp);begin
  send_ar(a,id,0,2);receive_read(id,1,stalls);data=beats[0][a[3:2]*32+:32];resp=responses[0];
 end endtask
endmodule
