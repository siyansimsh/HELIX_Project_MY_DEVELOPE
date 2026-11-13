`timescale 1ns/1ps
module rxm1_cdc_fault_case #(parameter ID=0)(output reg done);
 initial done=0;
 reg sc=0,mc=0,sc_enable=1,mc_enable=1;always #2.035 if(sc_enable)sc=~sc;always #3.2 if(mc_enable)mc=~mc;
 reg sr=1,mr=1,sv=0,sl=0,su=0,ready=1;reg [63:0] data=0;reg [7:0] keep=255;
 wire sready,mvalid,mlast,muser;wire [63:0] mdata;wire [7:0] mkeep;
 wire [31:0] sf,mf;wire [63:0] committed,delivered;
 integer i,n=0,output_beats=0,outfile;reg [31:0] required_source=0,required_dest=0;
 rxm1_datagram_cdc dut(.s_clk(sc),.s_reset(sr),.m_clk(mc),.m_reset(mr),
  .s_data(data),.s_keep(keep),.s_valid(sv),.s_last(sl),.s_user(su),.s_ready(sready),
  .m_data(mdata),.m_keep(mkeep),.m_valid(mvalid),.m_last(mlast),.m_user(muser),.m_ready(ready),
  .s_faults(sf),.m_faults(mf),.s_committed(committed),.m_delivered(delivered));
 always @(posedge mc)if(mvalid && ready)begin
  output_beats=output_beats+1;
  if(ID==0 && (mdata!=output_beats-1 || mlast!=(output_beats==4) || mkeep!=255 || muser))$fatal(1,"partial-frame holding changed bytes");
 end
 task automatic token(input integer word_index,input is_last);
  begin
   @(negedge sc);sv=1;data=word_index;sl=is_last;
   n=0;do begin @(posedge sc);n=n+1;if(n>10000)$fatal(1,"fault input deadline ID=%0d",ID);end while(!sready);
   @(negedge sc);sv=0;
  end
 endtask
 initial begin
  repeat(16)@(negedge sc);sr=0;mr=0;repeat(16)@(negedge sc);
  case(ID)
   0:begin
    for(i=0;i<3;i=i+1)token(i,0);
    repeat(30)@(negedge mc);if(mvalid || output_beats)$fatal(1,"uncommitted frame escaped");
    token(3,1);wait(delivered==1);repeat(20)@(negedge sc);
    if(output_beats!=4 || committed!=1 || sf || mf)$fatal(1,"hold denominator");
   end
   1:begin su=1;token(0,1);required_source=2;required_dest=32;end
   2:begin keep=15;token(0,1);required_source=16;required_dest=32;end
   3:begin for(i=0;i<2050;i=i+1)token(i,i==2049);required_source=1;required_dest=32;end
   4:begin token(0,0);@(negedge sc);sr=1;repeat(8)@(negedge sc);sr=0;required_source=4;required_dest=32;end
   5:begin token(0,0);@(negedge mc);mr=1;repeat(8)@(negedge mc);mr=0;required_source=32;required_dest=4;end
   6:begin dut.s_committed=64'hffffffffffffffff;token(0,1);required_source=8;required_dest=32;end
   7:begin dut.m_delivered=64'hffffffffffffffff;token(0,1);required_source=32;required_dest=8;end
   8:begin token(0,0);@(negedge mc);mc_enable=0;#1;mr=1;#1;mr=0;repeat(100)@(negedge sc);
    if(!(sf & 32))$fatal(1,"stopped destination reset was invisible at source");mc_enable=1;required_source=32;required_dest=4;end
   9:begin token(0,0);@(negedge sc);sc_enable=0;#1;sr=1;#1;sr=0;repeat(100)@(negedge mc);
    if(!(mf & 32))$fatal(1,"stopped source reset was invisible at destination");sc_enable=1;required_source=4;required_dest=32;end
  endcase
  repeat(100)@(negedge sc);
  if((sf & required_source)!=required_source || (mf & required_dest)!=required_dest)$fatal(1,"fault mismatch %0d %h/%h",ID,sf,mf);
  if((ID>=1 && ID<=5 || ID>=8) && (output_beats!=0 || committed!=0 || delivered!=0))$fatal(1,"invalid/partial frame escaped %0d",ID);
  if(ID!=0 && sready)$fatal(1,"fatal transport auto-healed");
  if(ID==6 && committed!=64'hffffffffffffffff || ID==7 && delivered!=64'hffffffffffffffff)$fatal(1,"counter wrapped");
  outfile=$fopen($sformatf("CDC_FAULT_%0d.json",ID),"w");
  $fdisplay(outfile,"{\"case\":%0d,\"s_faults\":%0d,\"m_faults\":%0d,\"committed\":%0d,\"delivered\":%0d,\"output_beats\":%0d}",ID,sf,mf,committed,delivered,output_beats);$fclose(outfile);
  done=1;$display("PASS retained_cdc_fault_case_%0d",ID);
 end
endmodule
module rxm1_cdc_fault_tb;
 wire [9:0] complete;genvar n;reg done=0;
 generate for(n=0;n<10;n=n+1)begin rxm1_cdc_fault_case #(.ID(n)) unit(.done(complete[n]));end endgenerate
 initial begin wait(&complete);done=1;$display("RESULT PASS rxm1_cdc_fault_tb");$finish;end
 initial begin #3000000;$fatal(1,"CDC fault deadline");end
endmodule
