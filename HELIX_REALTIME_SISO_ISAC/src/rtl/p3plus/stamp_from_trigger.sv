module stamp_from_trigger(input wire clk,resetn,trigger_out,
    output reg [63:0] stamp=0, output reg [31:0] seq=0, output reg pushed=0);
 // trigger_out registers the opening edge. At the following sample,
 // previous_edge is the tick of that opening. Its first useful value is zero.
 reg [63:0] previous_edge=64'hffffffffffffffff;
 always @(posedge clk) begin
   if(!resetn) begin
     previous_edge<=64'hffffffffffffffff;stamp<=0;seq<=0;pushed<=0;
   end else begin
     previous_edge<=previous_edge+1'b1;
     pushed<=trigger_out;
     if(trigger_out) begin stamp<=previous_edge;seq<=seq+1'b1;end
   end
 end
endmodule
