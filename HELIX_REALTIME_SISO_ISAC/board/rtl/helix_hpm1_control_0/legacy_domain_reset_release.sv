`timescale 1ns/1ps
// Asynchronous invalidation, two destination-clock edges before release.
// INIT0 is required for an unclocked cold domain. Physical reset timing and
// minimum pulse widths still require implementation review.
module legacy_domain_reset_release(
 input wire clk,permitn,
 output wire resetn
);
 (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [1:0] release_pipe=2'b00;
 always @(posedge clk or negedge permitn)
  if(!permitn)release_pipe<=2'b00;
  else release_pipe<={release_pipe[0],1'b1};
 assign resetn=release_pipe[1];
endmodule
