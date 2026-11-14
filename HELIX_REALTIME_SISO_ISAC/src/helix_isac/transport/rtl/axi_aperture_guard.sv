`timescale 1ns/1ps
// Full 40-bit address check BEFORE translating to the 16-bit PS aperture.
// BASE_VALID deliberately defaults false: production mapping is external.
module axi_aperture_guard #(
 parameter BASE_VALID=0,parameter [39:0] BASE_ADDR=40'd0
)(
 input wire clk,resetn,
 input wire [39:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output wire [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [39:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output wire [31:0] s_rdata,output wire [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 output wire [15:0] m_awaddr,m_araddr,output wire [31:0] m_wdata,output wire [3:0] m_wstrb,
 output wire m_awvalid,input wire m_awready,output wire m_wvalid,input wire m_wready,
 input wire [1:0] m_bresp,input wire m_bvalid,output wire m_bready,
 output wire m_arvalid,input wire m_arready,input wire [31:0] m_rdata,input wire [1:0] m_rresp,input wire m_rvalid,output wire m_rready
);
 localparam IDLE=0,WRITE=1,READ=2,B=3,R=4;
 reg [2:0] state=IDLE;reg aw_have=0,w_have=0,aw_pending=0,w_pending=0,ar_pending=0;
 reg [39:0] aw_hold=0;reg [15:0] offset=0;reg [31:0] data_hold=0,read_hold=0;reg [3:0] strobe_hold=0;reg [1:0] response=0;
 initial if(!BASE_VALID || BASE_ADDR[12:0]!=0)$fatal(1,"explicit 8KiB-aligned test or platform mapping required");
 assign s_awready=resetn && state==IDLE && !aw_have;
 assign s_wready=resetn && state==IDLE && !w_have;
 assign s_arready=resetn && state==IDLE && !aw_have && !w_have && !s_awvalid && !s_wvalid;
 assign s_bvalid=resetn && state==B;assign s_bresp=response;
 assign s_rvalid=resetn && state==R;assign s_rresp=response;assign s_rdata=read_hold;
 assign m_awaddr=offset;assign m_araddr=offset;assign m_wdata=data_hold;assign m_wstrb=strobe_hold;
 assign m_awvalid=resetn && state==WRITE && aw_pending;
 assign m_wvalid=resetn && state==WRITE && w_pending;
 assign m_bready=resetn && state==WRITE && !aw_pending && !w_pending;
 assign m_arvalid=resetn && state==READ && ar_pending;
 assign m_rready=resetn && state==READ && !ar_pending;
 wire aw_inside=aw_hold>=BASE_ADDR && (aw_hold-BASE_ADDR)<40'h2000;
 wire ar_inside=s_araddr>=BASE_ADDR && (s_araddr-BASE_ADDR)<40'h2000;
 always @(posedge clk)begin
  if(!resetn)begin state<=IDLE;aw_have<=0;w_have<=0;aw_pending<=0;w_pending<=0;ar_pending<=0;end
  else case(state)
   IDLE:begin
    if(s_awvalid && s_awready)begin aw_hold<=s_awaddr;aw_have<=1;end
    if(s_wvalid && s_wready)begin data_hold<=s_wdata;strobe_hold<=s_wstrb;w_have<=1;end
    if(aw_have && w_have)begin
     aw_have<=0;w_have<=0;
     if(!aw_inside)begin state<=B;response<=3;end
     else begin state<=WRITE;offset<=aw_hold-BASE_ADDR;aw_pending<=1;w_pending<=1;end
    end
    if(s_arvalid && s_arready)begin
     if(!ar_inside)begin state<=R;response<=3;read_hold<=0;end
     else begin state<=READ;offset<=s_araddr-BASE_ADDR;ar_pending<=1;end
    end
   end
   WRITE:begin
    if(m_awvalid && m_awready)aw_pending<=0;
    if(m_wvalid && m_wready)w_pending<=0;
    if(m_bvalid && m_bready)begin response<=m_bresp;state<=B;end
   end
   READ:begin
    if(m_arvalid && m_arready)ar_pending<=0;
    if(m_rvalid && m_rready)begin read_hold<=m_rdata;response<=m_rresp;state<=R;end
   end
   B:if(s_bready)state<=IDLE;
   R:if(s_rready)state<=IDLE;
  endcase
 end
endmodule
