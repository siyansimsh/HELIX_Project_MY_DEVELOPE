`timescale 1ns/1ps
module ps_control_bfm(
 input wire ps_clk,
 output reg [15:0] s_awaddr,output reg s_awvalid,input wire s_awready,
 output reg [31:0] s_wdata,output reg [3:0] s_wstrb,output reg s_wvalid,input wire s_wready,
 input wire [1:0] s_bresp,input wire s_bvalid,output reg s_bready,
 output reg [15:0] s_araddr,output reg s_arvalid,input wire s_arready,
 input wire [31:0] s_rdata,input wire [1:0] s_rresp,input wire s_rvalid,output reg s_rready
);
 initial begin s_awaddr=0;s_awvalid=0;s_wdata=0;s_wstrb=0;s_wvalid=0;s_bready=0;s_araddr=0;s_arvalid=0;s_rready=0;end
 task address(input [15:0] a,input integer delay_cycles=0);integer n;reg accepted;begin
  repeat(delay_cycles)@(negedge ps_clk);@(negedge ps_clk);s_awaddr=a;s_awvalid=1;n=0;accepted=0;
  while(!accepted)begin @(posedge ps_clk);accepted=s_awready;n=n+1;if(n>768)$fatal(1,"PS AW timeout");end
  @(negedge ps_clk);s_awvalid=0;
 end endtask
 task data(input [31:0] d,input [3:0] strobe=15,input integer delay_cycles=0);integer n;reg accepted;begin
  repeat(delay_cycles)@(negedge ps_clk);@(negedge ps_clk);s_wdata=d;s_wstrb=strobe;s_wvalid=1;n=0;accepted=0;
  while(!accepted)begin @(posedge ps_clk);accepted=s_wready;n=n+1;if(n>768)$fatal(1,"PS W timeout");end
  @(negedge ps_clk);s_wvalid=0;
 end endtask
 task take_b(input integer stalls,output [1:0] response);integer n;reg [1:0] held;begin
  n=0;while(!s_bvalid)begin @(negedge ps_clk);n=n+1;if(n>768)$fatal(1,"PS B timeout");end
  held=s_bresp;
  repeat(stalls)begin @(negedge ps_clk);if(!s_bvalid || s_bresp!==held || s_awready || s_wready || s_arready)$fatal(1,"PS B changed under stall");end
  response=held;@(negedge ps_clk);s_bready=1;@(posedge ps_clk);if(!s_bvalid)$fatal(1,"PS B disappeared");@(negedge ps_clk);s_bready=0;
 end endtask
 task write_reg(input [15:0] a,input [31:0] d,input [3:0] strobe,input integer mode,stalls,output [1:0] response);begin
  fork address(a,mode==2?4:0);data(d,strobe,mode==1?4:0);join
  take_b(stalls,response);
 end endtask
 task read_reg(input [15:0] a,input integer stalls,output [31:0] d,output [1:0] response);integer n;reg accepted;reg [31:0] held;reg [1:0] held_resp;begin
  @(negedge ps_clk);s_araddr=a;s_arvalid=1;accepted=0;n=0;
  while(!accepted)begin @(posedge ps_clk);accepted=s_arready;n=n+1;if(n>768)$fatal(1,"PS AR timeout");end
  @(negedge ps_clk);s_arvalid=0;n=0;
  while(!s_rvalid)begin @(negedge ps_clk);n=n+1;if(n>768)$fatal(1,"PS R timeout");end
  held=s_rdata;held_resp=s_rresp;
  repeat(stalls)begin @(negedge ps_clk);if(!s_rvalid || s_rdata!==held || s_rresp!==held_resp || s_awready || s_wready || s_arready)$fatal(1,"PS R changed under stall");end
  d=held;response=held_resp;@(negedge ps_clk);s_rready=1;@(posedge ps_clk);if(!s_rvalid)$fatal(1,"PS R disappeared");@(negedge ps_clk);s_rready=0;
 end endtask
endmodule
