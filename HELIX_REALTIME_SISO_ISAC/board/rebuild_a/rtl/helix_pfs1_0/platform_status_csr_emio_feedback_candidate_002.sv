`timescale 1ns/1ps
// PS-domain logical CSR. IRQ may precede the immutable fenced snapshot.
// No reset/rearm/ACK command. The nonce binds one configuration lifetime;
// it is not deployed BOOT identity or a hardware DMA-quiescence assertion.
module platform_status_csr_emio_feedback_candidate_002 #(
 // F2 cold-start qualification: resetn must stay released for QUAL_CYCLES consecutive clk
 // edges before a later assertion counts as a warm reset. 2^18 pl_clk0 cycles ~= 2.62 ms.
 parameter integer QUAL_CYCLES=262144
)(
 input wire clk,resetn,fault_irq_ps,snapshot_valid_ps,
 input wire [447:0] snapshot_ps,
 input wire [4:0] startup_status_ps,
 // F2: sticky "reset seen during the qualification window" from the other domains (PS-synchronized).
 input wire pre_qual_reset_ps,
 output wire irq,output wire [31:0] local_faults,
 input wire [11:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output reg [1:0] s_bresp,output reg s_bvalid,input wire s_bready,
 input wire [11:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output reg [31:0] s_rdata,output reg [1:0] s_rresp,output reg s_rvalid,input wire s_rready
);
 reg armed=0,warm_reset=0,bound=0,captured=0,aw_have=0,w_have=0;
 reg [63:0] nonce=0,staged=0;reg [1:0] masks=0;
 reg [447:0] bank=0;reg [31:0] faults=0,errors;
 reg [11:0] aw_hold=0;reg [31:0] w_hold=0;reg [3:0] strb_hold=0;
 // F2: resetn is the synchronous proc_sys_reset output of this clock. A reset pulse before
 // qualification restarts the count and is only recorded in pre_qual_reset_seen (0x200 bit5).
 localparam integer QW=$clog2(QUAL_CYCLES+1);
 reg [QW-1:0] qual_count=0;
 reg seen_released=0,pre_qual_reset_seen=0;
 always @(posedge clk)
  if(!armed)begin
   if(!resetn)begin
    qual_count<=0;
    if(seen_released)pre_qual_reset_seen<=1;
   end else begin
    seen_released<=1;
    if(qual_count==QUAL_CYCLES-1)armed<=1;
    else qual_count<=qual_count+1;
   end
  end
 wire unexpected_reset=armed && !resetn;
 always @(posedge clk or posedge unexpected_reset)if(unexpected_reset)warm_reset<=1;
 assign local_faults=faults|(warm_reset?32'd1:0);
 assign irq=fault_irq_ps || local_faults!=0;
 wire [31:0] status=(bound?1:0)|(irq?2:0)|(captured?4:0)|(local_faults!=0?8:0);
 assign s_awready=resetn && !aw_have && !s_bvalid;
 assign s_wready=resetn && !w_have && !s_bvalid;
 assign s_arready=resetn && !s_rvalid;
 wire fire=resetn && aw_have && w_have && !s_bvalid;
 wire bank_address=s_araddr>=12'h100 && s_araddr<12'h138;
 wire read_known=s_araddr==0 || s_araddr==4 || s_araddr==8 || s_araddr==12 || s_araddr==16 || s_araddr==20 || s_araddr==24 || s_araddr==28 || s_araddr==12'h200 || bank_address && captured;
 wire read_bad=s_arvalid && s_arready && (s_araddr[1:0]!=0 || !read_known);
 initial begin s_bresp=0;s_bvalid=0;s_rdata=0;s_rresp=0;s_rvalid=0;end
 always @(posedge clk)begin
  errors=0;
  if(warm_reset)errors=errors|1;
  if(read_bad)errors=errors|2;
  if(snapshot_valid_ps && !fault_irq_ps || captured && (!snapshot_valid_ps || snapshot_ps!==bank))errors=errors|8;
  if(snapshot_valid_ps && fault_irq_ps && !captured)begin bank<=snapshot_ps;captured<=1;end
  if(!resetn)begin aw_have<=0;w_have<=0;s_bvalid<=0;s_rvalid<=0;masks<=0;end
  else begin
   if(s_bvalid && s_bready)s_bvalid<=0;if(s_rvalid && s_rready)s_rvalid<=0;
   if(s_awvalid && s_awready)begin aw_have<=1;aw_hold<=s_awaddr;end
   if(s_wvalid && s_wready)begin w_have<=1;w_hold<=s_wdata;strb_hold<=s_wstrb;end
   if(fire)begin
    aw_have<=0;w_have<=0;s_bvalid<=1;s_bresp<=0;
    if(strb_hold==0)begin end
    else if(strb_hold!=15 || aw_hold[1:0]!=0)begin s_bresp<=2;errors=errors|2;end
    else if((aw_hold==12'h028 || aw_hold==12'h02c) && !bound && !irq && !snapshot_valid_ps && local_faults==0 && errors==0 && !masks[aw_hold[2]])begin
     staged[aw_hold[2]*32+:32]<=w_hold;masks[aw_hold[2]]<=1;
    end else if(aw_hold==12'h020 && w_hold==1 && !bound && !irq && !snapshot_valid_ps && local_faults==0 && errors==0 && masks==3 && staged!=0)begin
     nonce<=staged;bound<=1;masks<=0;
    end else begin s_bresp<=2;errors=errors|4;end
   end
   if(s_arvalid && s_arready)begin
    s_rdata<=0;s_rvalid<=1;s_rresp<=0;
    if(read_bad)s_rresp<=2;
    else if(bank_address)s_rdata<=bank[(s_araddr-12'h100)*8+:32];
    else case(s_araddr)
     12'h000:s_rdata<=32'h31534650;12'h004:s_rdata<=32'h10000;12'h008:s_rdata<=status;
     12'h00c:s_rdata<=local_faults;12'h010:s_rdata<=nonce[31:0];12'h014:s_rdata<=nonce[63:32];
     12'h200:s_rdata<=32'h53470100 | {26'd0,(pre_qual_reset_seen | pre_qual_reset_ps),(startup_status_ps[4] | irq),startup_status_ps[3:0]};
     12'h018:s_rdata<={30'd0,masks};12'h01c:s_rdata<=14;
    endcase
   end
  end
  faults<=faults|errors;
 end
endmodule
