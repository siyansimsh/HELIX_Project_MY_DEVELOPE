`timescale 1ns/1ps
module isq_register_bfm #(parameter SINGLE_OUTSTANDING=1) (
 input wire axi_clk,
 output reg [11:0] s_awaddr,output reg s_awvalid,input wire s_awready,
 output reg [31:0] s_wdata,output reg [3:0] s_wstrb,output reg s_wvalid,input wire s_wready,
 input wire [1:0] s_bresp,input wire s_bvalid,output reg s_bready,
 output reg [11:0] s_araddr,output reg s_arvalid,input wire s_arready,
 input wire [31:0] s_rdata,input wire [1:0] s_rresp,input wire s_rvalid,output reg s_rready
);
 initial begin s_awaddr=0;s_awvalid=0;s_wdata=0;s_wstrb=0;s_wvalid=0;s_bready=0;s_araddr=0;s_arvalid=0;s_rready=0;end
 task address(input [11:0] a,input integer delay_cycles);integer n;reg accepted;begin
  repeat(delay_cycles)@(negedge axi_clk);@(negedge axi_clk);s_awaddr=a;s_awvalid=1;n=0;accepted=0;
  while(!accepted)begin @(posedge axi_clk);accepted=s_awready;n=n+1;if(n>512)$fatal(1,"AW timeout");end
  @(negedge axi_clk);s_awvalid=0;
 end endtask
 task data(input [31:0] d,input [3:0] strobe,input integer delay_cycles);integer n;reg accepted;begin
  repeat(delay_cycles)@(negedge axi_clk);@(negedge axi_clk);s_wdata=d;s_wstrb=strobe;s_wvalid=1;n=0;accepted=0;
  while(!accepted)begin @(posedge axi_clk);accepted=s_wready;n=n+1;if(n>512)$fatal(1,"W timeout");end
  @(negedge axi_clk);s_wvalid=0;
 end endtask
 task write_reg(input [11:0] a,input [31:0] d,input [3:0] strobe,input integer mode,input integer stalls,output [1:0] response);integer n;reg [1:0] held;begin
  fork address(a,mode==2?3:0);data(d,strobe,mode==1?3:0);join
  n=0;while(!s_bvalid)begin @(negedge axi_clk);n=n+1;if(n>512)$fatal(1,"B timeout");end
  held=s_bresp;
  repeat(stalls)begin @(negedge axi_clk);if(!s_bvalid || s_bresp!==held || (SINGLE_OUTSTANDING && (s_awready || s_wready)))$fatal(1,"B response/backpressure changed");end
  response=held;@(negedge axi_clk);s_bready=1;@(posedge axi_clk);if(!s_bvalid)$fatal(1,"B disappeared");@(negedge axi_clk);s_bready=0;
 end endtask
 task read_reg(input [11:0] a,input integer stalls,output [31:0] d,output [1:0] response);integer n;reg accepted;reg [31:0] held;reg [1:0] held_resp;begin
  @(negedge axi_clk);s_araddr=a;s_arvalid=1;accepted=0;n=0;
  while(!accepted)begin @(posedge axi_clk);accepted=s_arready;n=n+1;if(n>512)$fatal(1,"AR timeout");end
  @(negedge axi_clk);s_arvalid=0;n=0;
  while(!s_rvalid)begin @(negedge axi_clk);n=n+1;if(n>512)$fatal(1,"R timeout");end
  held=s_rdata;held_resp=s_rresp;
  repeat(stalls)begin @(negedge axi_clk);if(!s_rvalid || s_rdata!==held || s_rresp!==held_resp || (SINGLE_OUTSTANDING && s_arready))$fatal(1,"R response/backpressure changed");end
  d=held;response=held_resp;@(negedge axi_clk);s_rready=1;@(posedge axi_clk);if(!s_rvalid)$fatal(1,"R disappeared");@(negedge axi_clk);s_rready=0;
 end endtask
endmodule
