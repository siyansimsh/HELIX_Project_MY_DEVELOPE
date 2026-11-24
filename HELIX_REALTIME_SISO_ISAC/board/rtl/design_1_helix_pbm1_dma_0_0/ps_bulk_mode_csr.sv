`timescale 1ns/1ps
// Logical UDP-domain target; the PS bus clock converter/base are external.
// A commit is accepted only at the path's explicit enter/leave boundary.
module ps_bulk_mode_csr #(parameter FIFO_BYTES=32768)(
 input wire clk,resetn,enter_ready,leave_ready,deferred_header,
 input wire [31:0] remaining_in,remaining_out,path_faults,
 output reg bound,bulk_active,output reg [63:0] lifetime,upload,
 output reg [31:0] total,output reg enter_pulse,leave_pulse,
 output wire fatal,output wire [31:0] local_faults,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output reg [1:0] s_bresp,output reg s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output reg [31:0] s_rdata,output reg [1:0] s_rresp,output reg s_rvalid,input wire s_rready
);
 reg armed=0,warm_reset=0,aw_have=0,w_have=0;
 reg [31:0] faults=0,events;reg [159:0] staged=0;reg [4:0] masks=0;
 reg [11:0] aw_hold=0;reg [31:0] w_hold=0;reg [3:0] strb_hold=0;
 initial begin bound=0;bulk_active=0;lifetime=0;upload=0;total=0;enter_pulse=0;leave_pulse=0;s_bresp=0;s_bvalid=0;s_rdata=0;s_rresp=0;s_rvalid=0;end
 always @(posedge clk)if(resetn)armed<=1;
 wire unexpected_reset=armed && !resetn;
 always @(posedge clk or posedge unexpected_reset)if(unexpected_reset)warm_reset<=1;
 assign local_faults=faults|(warm_reset?32'd1:0);
 assign fatal=local_faults!=0 || path_faults!=0;
 wire [31:0] status=(bound?1:0)|(bulk_active?2:0)|(enter_ready?4:0)|(leave_ready?8:0)|(deferred_header?16:0)|(fatal?32:0);
 assign s_awready=resetn && !aw_have && !s_bvalid;
 assign s_wready=resetn && !w_have && !s_bvalid;
 assign s_arready=resetn && !s_rvalid;
 wire fire=resetn && aw_have && w_have && !s_bvalid;
 wire read_bad=s_arvalid && s_arready && (s_araddr[1:0]!=0 || s_araddr>12'h03c);
 always @(posedge clk)begin
  events=0;enter_pulse<=0;leave_pulse<=0;
  if(warm_reset)events=events|1;
  if(read_bad)events=events|2;
  if(!resetn)begin aw_have<=0;w_have<=0;s_bvalid<=0;s_rvalid<=0;masks<=0;end
  else begin
   if(s_bvalid && s_bready)s_bvalid<=0;if(s_rvalid && s_rready)s_rvalid<=0;
   if(s_awvalid && s_awready)begin aw_hold<=s_awaddr;aw_have<=1;end
   if(s_wvalid && s_wready)begin w_hold<=s_wdata;strb_hold<=s_wstrb;w_have<=1;end
   if(fire)begin
    aw_have<=0;w_have<=0;s_bvalid<=1;s_bresp<=0;
    if(strb_hold==0)begin end
    else if(strb_hold!=15 || aw_hold[1:0]!=0)begin s_bresp<=2;events=events|2;end
    else if(aw_hold>=12'h040 && aw_hold<=12'h050 && !bulk_active && !fatal && events==0 && !masks[(aw_hold-12'h040)>>2])begin
     staged[(aw_hold-12'h040)*8+:32]<=w_hold;masks[(aw_hold-12'h040)>>2]<=1;
    end else if(aw_hold==12'h038 && w_hold==1 && !bulk_active && !fatal && events==0 && masks==31 &&
      staged[63:0]!=0 && staged[127:64]!=0 && (!bound || staged[63:0]==lifetime && staged[127:64]>upload) &&
      staged[159:128]!=0 && staged[159:128]<=262144 && staged[131:128]==0 && enter_ready)begin
     lifetime<=staged[63:0];upload<=staged[127:64];total<=staged[159:128];bound<=1;bulk_active<=1;enter_pulse<=1;masks<=0;
    end else if(aw_hold==12'h038 && w_hold==2 && bound && bulk_active && !fatal && events==0 && leave_ready && masks==0)begin
     bulk_active<=0;leave_pulse<=1;
    end else begin s_bresp<=2;events=events|4;end
   end
   if(s_arvalid && s_arready)begin
    s_rvalid<=1;s_rdata<=0;s_rresp<=0;
    if(read_bad)s_rresp<=2;
    else case(s_araddr)
     12'h000:s_rdata<=32'h314d4250;12'h004:s_rdata<=32'h10000;12'h008:s_rdata<=status;
     12'h00c:s_rdata<=local_faults;12'h010:s_rdata<=lifetime[31:0];12'h014:s_rdata<=lifetime[63:32];
     12'h018:s_rdata<=upload[31:0];12'h01c:s_rdata<=upload[63:32];12'h020:s_rdata<=total;
     12'h024:s_rdata<=remaining_in;12'h028:s_rdata<=remaining_out;12'h02c:s_rdata<={27'd0,masks};
     12'h030:s_rdata<=8192;12'h034:s_rdata<=FIFO_BYTES;12'h038:s_rdata<=0;12'h03c:s_rdata<=path_faults;
    endcase
   end
  end
  faults<=faults|events;
 end
endmodule
