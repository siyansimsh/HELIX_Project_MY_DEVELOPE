`timescale 1ns/1ps
// Negative comparison only: original fragmenter + pinned cached REG_CONFIG1
// slice. Its XCI says REG_CONFIG0; neither is a deployed-identity assertion.
module rxm1_legacy_case #(parameter ID=0)(output reg done);
 initial done=0;
 reg clk=0;always #3.2 clk=~clk;
 reg resetn=0,trigger=0,valid=0,last=0;reg [63:0] data=0;
 wire ready,ov,ol,init;wire [63:0] od;wire [31:0] mss=ID==0 ? 1024:1040;
 reg [64:0] stimulus [0:37115];integer i,n,file,counts,words=0,packets=0;
 packet_fragmentation reference(.clk(clk),.arst(resetn),.s_axis_tdata(data),.s_axis_tvalid(valid),.s_axis_tready(ready),.s_axis_tlast(last),.s_axis_tuser(1'b0),
  .m_axis_tdata(od),.m_axis_tvalid(ov),.m_axis_tready(1'b1),.m_axis_tlast(ol),.m_axis_tuser(),
  .trigger(trigger),.side_info_enabled(1'b0),.side_info_completed(1'b0),.mss(mss),.ifg(32'd4),.transfer_size(32'd24744),
  .transfer_init(init),.transfer_completed(),.slot_processed(),.reset_out());
 always @(posedge clk)if(ov)begin $fdisplay(file,"%016h %1h",od,ol);words=words+1;if(ol)packets=packets+1;end
 initial begin
  $readmemh("RXM1_INPUT.hex",stimulus);file=$fopen($sformatf("LEGACY_%0d.hex",ID),"w");
  repeat(16)@(negedge clk);resetn=1;repeat(8)@(negedge clk);trigger=1;wait(init);repeat(4)@(negedge clk);
  for(i=0;i<24744;i=i+1)begin
   @(negedge clk);valid=1;data=stimulus[i][63:0];last=stimulus[i][64];
   n=0;do begin @(posedge clk);n=n+1;if(n>1000)$fatal(1,"legacy input stalled");end while(!ready);
  end
  // This is a negative comparison. Do not assume the old fragmenter preserves
  // the input word count; wait for its actual finite transfer to terminate.
  @(negedge clk);valid=0;wait(!init);repeat(32)@(negedge clk);$fclose(file);
  counts=$fopen($sformatf("LEGACY_COUNTS_%0d.json",ID),"w");
  $fdisplay(counts,"{\"case\":%0d,\"mss_words\":%0d,\"output_words\":%0d,\"packets\":%0d}",ID,mss,words,packets);$fclose(counts);
  done=1;$display("PASS original_fragmentation_negative_case_%0d",ID);
 end
endmodule
module rxm1_legacy_fragmentation_tb;
 wire [1:0] complete;reg done=0;
 rxm1_legacy_case #(.ID(0)) a(.done(complete[0]));rxm1_legacy_case #(.ID(1)) b(.done(complete[1]));
 initial begin wait(&complete);done=1;$display("RESULT PASS rxm1_legacy_fragmentation_tb");$finish;end
 initial begin #3000000;$fatal(1,"legacy deadline");end
endmodule
