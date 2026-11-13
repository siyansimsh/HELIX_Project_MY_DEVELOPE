`timescale 1ns/1ps
// Ignore initial startup only. A subsequent raw domain-reset assertion is
// retained even with clk stopped and cannot be cleared by a software reset.
// This is a digital lifetime fence, not a physical RF_STOP implementation.
module legacy_reset_lifetime(
 input wire clk,udp_resetn,rx_resetn,rf_resetn,
 output reg armed=0,
 output wire [31:0] faults,
 output wire fatal,valid
);
 reg udp_event=0,rx_event=0,rf_event=0;
 always @(posedge clk or negedge udp_resetn)
  if(!udp_resetn)udp_event<=1;else if(!armed)udp_event<=0;
 always @(posedge clk or negedge rx_resetn)
  if(!rx_resetn)rx_event<=1;else if(!armed)rx_event<=0;
 always @(posedge clk or negedge rf_resetn)
  if(!rf_resetn)rf_event<=1;else if(!armed)rf_event<=0;
 // Wait one additional edge after clearing startup events. Setting armed on
 // the same edge as those clears could expose a transient cold-start fault.
 always @(posedge clk)
  if(!armed && udp_resetn && rx_resetn && rf_resetn && !udp_event && !rx_event && !rf_event)armed<=1;
 assign faults=armed?{29'd0,rf_event,rx_event,udp_event}:32'd0;
 assign fatal=|faults;
 assign valid=armed && !fatal && udp_resetn && rx_resetn && rf_resetn;
endmodule
