`timescale 1ns/1ps
// Isolated observer wrapper. Original P3 permit/busy/control logic is retained.
module isac_sequence_candidate (
 input wire rf_clk, rf_resetn, axi_clk,
 input wire [31:0] cfg_timer, cfg_bw, cfg_key,
 input wire collecting, grid_commit, grid_release, frame_fault,
 input wire [2:0] frame_fault_code,
 input wire starvation, cp_valid, cp_ready, cp_last, out_valid, out_ready,
 input wire instance_valid,
 input wire [63:0] instance_nonce,
 input wire latch_valid, release_valid,
 input wire [63:0] latch_cookie, release_cookie,
 output wire permit, busy,
 output wire [31:0] status_axi,
 output wire latch_ready, bank_valid, command_fault,
 output wire [1023:0] bank_words
);
 wire [31:0] status_rf_tap;
 wire start_event,complete_event;
 wire [1023:0] state_words;
 isac_p3_event_tap reference_p3 (.*);
 isac_sequence_core core(.rf_clk(rf_clk),.rf_resetn(rf_resetn),.instance_valid(instance_valid),.instance_nonce(instance_nonce),
  .commit_event(grid_commit),.release_event(grid_release),.start_event(start_event),.complete_event(complete_event),
  .p3_status_rf(status_rf_tap),.state_words(state_words));
 isac_snapshot_port snapshots(.*);
endmodule
