`timescale 1ns/1ps
module envelope_agent #(parameter integer MODE=0,parameter [63:0] SEED=1)(input wire clk,output reg done=0);
 reg resetn=0,hdr_valid=0,s_valid=0,s_last=0,s_user=0,m_ready=1;
 reg [31:0] source_ip=0;reg [15:0] source_port=0,dest_port=0,udp_length=0;
 reg [63:0] s_data=0;reg [7:0] s_keep=0;
 wire hdr_ready,s_ready,m_valid,m_last,fault,exhausted;wire [63:0] m_data,accepted,emitted,rejected;wire [7:0] m_keep;wire [31:0] last_rejection;
 control_udp_envelope #(.PEER_IP(32'hc0000201),.PEER_PORT(42000),.LOCAL_PORT(10000),.FRAME_CYCLES(128),.FIRST_SEQUENCE(SEED)) dut(.*);
 integer fd,beats=0;reg held=0;reg [63:0] held_data;reg held_last;
 initial fd=$fopen($sformatf("ENVELOPE_%0d.hex",MODE),"w");
 always @(posedge clk)if(resetn)begin
  if(held && (!m_valid || m_data!==held_data || m_keep!==8'hff || m_last!==held_last))$fatal(1,"envelope stalled output changed");
  held=m_valid && !m_ready;held_data=m_data;held_last=m_last;
  if(m_valid && m_ready)begin
   if(m_keep!==8'hff || m_last!==(beats%12==11))$fatal(1,"envelope keep/LAST geometry");
   $fwrite(fd,"%016x\n",m_data);beats=beats+1;
   if(m_last)$fflush(fd);
  end
 end
 function automatic [511:0] request(input [63:0] transaction,input bit write_op);
  reg [511:0] q;begin
   q=0;q[0+:32]=32'h31435248;q[32+:16]=1;q[48+:16]=write_op?2:1;
   q[64+:64]=101;q[128+:64]=202;q[192+:64]=transaction;q[256+:32]=1;
   q[320+:32]=write_op?42:0;q[352+:32]=write_op?15:0;q[384+:32]=25000;
   request=q;
  end
 endfunction
 task header(input integer bad_field);integer n;begin
  @(negedge clk);source_ip=bad_field==1?32'hc0000202:32'hc0000201;
  source_port=bad_field==2?42001:42000;dest_port=bad_field==3?10001:10000;
  udp_length=bad_field==4?71:72;hdr_valid=1;n=0;
  do begin @(posedge clk);n=n+1;if(n>256)$fatal(1,"header timeout");end while(!hdr_ready);
  @(negedge clk);hdr_valid=0;
  // Model a subsequent/unrelated live header changing. Envelope must retain old tuple.
  source_ip=32'hdeadbeef;source_port=7;dest_port=8;udp_length=9;
 end endtask
 task payload(input [511:0] q,input integer count,input integer mode);integer i,n;begin
  for(i=0;i<count;i=i+1)begin
   if(mode==4)repeat(3)@(negedge clk);
   @(negedge clk);s_data=i<8?q[i*64+:64]:64'hfeed;
   s_keep=(mode==1 && i==count-1)?8'h7f:8'hff;
   s_user=mode==2 && i==count-1;s_last=mode!=3 && i==count-1;s_valid=1;n=0;
   do begin @(posedge clk);n=n+1;if(n>256)$fatal(1,"payload timeout");end while(!s_ready);
   @(negedge clk);s_valid=0;s_last=0;s_user=0;
  end
 end endtask
 task settled(input integer a,input integer r);integer n;begin
  n=0;
  while(emitted!=a || (!hdr_ready && !exhausted))begin
   @(negedge clk);n=n+1;if(n>256)$fatal(1,"envelope settle timeout");
  end
  if(accepted!=a || rejected!=r || fault)$fatal(1,"envelope counters mismatch mode %0d a%0d r%0d",MODE,accepted,rejected);
 end endtask
 reg [511:0] q;integer i;
 initial begin
  repeat(3)@(negedge clk);resetn=1;@(negedge clk);
  if(MODE==0)begin
   m_ready=0;header(0);payload(request(1,1),8,0);
   repeat(6)@(negedge clk);
   if(!m_valid || accepted!=1 || emitted!=0 || hdr_ready)$fatal(1,"whole frame capture/stall");
   m_ready=1;settled(1,0);$display("PASS envelope_header_capture_and_stall");
   header(0);payload(request(2,0),7,0);settled(1,1);$display("PASS envelope_short");
   header(0);payload(request(2,0),9,0);settled(1,2);$display("PASS envelope_long");
   header(0);payload(request(2,0),8,1);settled(1,3);$display("PASS envelope_keep");
   header(0);payload(request(2,0),8,2);settled(1,4);$display("PASS envelope_user_error");
   for(i=1;i<=4;i=i+1)begin
    header(i);payload(request(2,0),8,0);settled(1,4+i);$display("PASS envelope_header_reject_%0d",i);
   end
   q=request(2,0);q[31:0]=0;header(0);payload(q,8,0);settled(1,9);$display("PASS envelope_magic");
   header(0);payload(request(2,0),8,4);settled(2,9);$display("PASS envelope_sparse_valid");
   header(0);payload(request(3,0),2,3);repeat(140)@(negedge clk);
   if(!fault || hdr_ready || s_ready || m_valid || accepted!=2 || emitted!=2 || rejected!=10 || !(last_rejection&64))$fatal(1,"envelope absolute frame timeout");
   $display("PASS envelope_no_last_timeout");
  end else if(MODE==1)begin
   for(i=1;i<=3;i=i+1)begin header(0);payload(request(i,i==1),8,0);settled(i,0);end
   $display("PASS envelope_constructed_32bit_carry");
  end else begin
   header(0);payload(request(1,1),8,0);settled(1,0);repeat(3)@(negedge clk);
   if(!exhausted || hdr_ready || m_valid || emitted!=1)$fatal(1,"envelope sequence exhaustion");
   $display("PASS envelope_constructed_max64");
  end
  $fclose(fd);done=1;
 end
endmodule
module control_envelope_tb;
 reg clk=0;always #3.2 clk=~clk;
 wire a,b,c;
 envelope_agent #(.MODE(0)) normal(clk,a);
 envelope_agent #(.MODE(1),.SEED(64'hfffffffe)) carry(clk,b);
 envelope_agent #(.MODE(2),.SEED(64'hffffffffffffffff)) exhaustion(clk,c);
 initial begin wait(a&&b&&c);$display("RESULT PASS control_envelope_tb");$finish;end
 initial begin #100000;$fatal(1,"control envelope simulation timeout");end
endmodule
