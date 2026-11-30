`timescale 1ps/1fs
// Rebuild B, CDC row 7 (2026-12-01): differential check of stream_manager_rx_owner.
// orig = board/ip_repo version (module renamed to stream_manager_rx_owner_orig by the runner),
// cand = board/rebuild_b/rtl version (Codex ROW7.diff). Both see the same random stimulus.
// Required each cycle:
//   * every output except legacy_slot_recv is identical (no other behaviour changes);
//   * cand.legacy_slot_recv == orig.legacy_slot_recv one UDP clock earlier, and 0 after a reset edge;
//   * the number of legacy start pulses is the same (each legal legacy completion gives exactly one
//     start, a descriptor completion gives none, because orig masks it with descriptor_owned).
// Covered by construction of the stimulus: fragmenter_done coinciding with descriptor_owned falling,
// back-to-back done pulses (consecutive slots), udp_resetn and fragmenter_resetn pulses at random.
module tb;
  reg clk = 0; always #3200 clk = ~clk;   // 156.25 MHz UDP clock
  reg udp_resetn = 0, fragmenter_resetn = 0;
  reg legacy_trigger = 0, legacy_wait_enabled = 0;
  reg [31:0] legacy_mss = 0, legacy_ifg = 0, legacy_words = 0;
  reg descriptor_valid = 0; reg [63:0] descriptor_slot = 0; reg [31:0] descriptor_words = 0;
  reg [19:0] descriptor_count = 0; reg [2:0] descriptor_profile = 0;
  reg fragmenter_active = 0, fragmenter_done = 0, issue_ready = 0, completion_available = 0;
  reg [7:0] side_faults = 0;
`define OUTS(P) \
  wire P``slot_recv, P``desc_ready, P``owned, P``desc_done, P``ftrig, P``fwait, P``issue_valid, P``consume, P``cancel; \
  wire [3:0] P``desc_fault; wire [31:0] P``mss, P``ifg, P``words; wire [63:0] P``slot; wire [19:0] P``side_count; wire [2:0] P``side_profile;
  `OUTS(o_)
  `OUTS(c_)
`define INST(M, P) \
  M P``dut (.clk(clk), .udp_resetn(udp_resetn), .fragmenter_resetn(fragmenter_resetn), \
    .legacy_trigger(legacy_trigger), .legacy_wait_enabled(legacy_wait_enabled), .legacy_mss(legacy_mss), \
    .legacy_ifg(legacy_ifg), .legacy_words(legacy_words), .legacy_slot_recv(P``slot_recv), \
    .descriptor_valid(descriptor_valid), .descriptor_ready(P``desc_ready), .descriptor_slot(descriptor_slot), \
    .descriptor_words(descriptor_words), .descriptor_count(descriptor_count), .descriptor_profile(descriptor_profile), \
    .descriptor_owned(P``owned), .descriptor_done(P``desc_done), .descriptor_fault(P``desc_fault), \
    .fragmenter_trigger(P``ftrig), .fragmenter_wait_enabled(P``fwait), .fragmenter_mss(P``mss), \
    .fragmenter_ifg(P``ifg), .fragmenter_words(P``words), .fragmenter_active(fragmenter_active), \
    .fragmenter_done(fragmenter_done), .issue_valid(P``issue_valid), .issue_ready(issue_ready), .slot(P``slot), \
    .side_count(P``side_count), .side_profile(P``side_profile), .completion_available(completion_available), \
    .side_faults(side_faults), .consume(P``consume), .cancel_side_window(P``cancel));
  `INST(stream_manager_rx_owner_orig, o_)
  `INST(stream_manager_rx_owner, c_)

  wire [255:0] o_rest = {o_desc_ready, o_owned, o_desc_done, o_ftrig, o_fwait, o_issue_valid, o_consume, o_cancel,
                         o_desc_fault, o_mss, o_ifg, o_words, o_slot, o_side_count, o_side_profile};
  wire [255:0] c_rest = {c_desc_ready, c_owned, c_desc_done, c_ftrig, c_fwait, c_issue_valid, c_consume, c_cancel,
                         c_desc_fault, c_mss, c_ifg, c_words, c_slot, c_side_count, c_side_profile};

  integer seed = 20261201, cycles = 0, errors = 0, o_pulses = 0, c_pulses = 0, coincide = 0, b2b = 0,
          resets = 0, owned_done = 0, owned_cycles = 0;
  reg o_prev = 0, rst_prev = 0, o_prev2 = 0;
  string OUT; integer fd;
  task automatic err(input string m);
    errors++; if (errors <= 20) $display("ERROR t=%0t %s", $realtime, m);
  endtask
  // checks are sampled at the falling edge (all registered outputs settled after the rising edge)
  always @(negedge clk) if (cycles > 2) begin
    if (o_rest !== c_rest) err($sformatf("other outputs differ o=%h c=%h", o_rest, c_rest));
    if (c_slot_recv !== (rst_prev ? 1'b0 : o_prev)) err($sformatf("slot_recv c=%b expected %b (orig prev, reset prev %b)", c_slot_recv, o_prev, rst_prev));
  end
  always @(posedge clk) begin
    // values seen by the candidate's register at this edge
    o_prev2 <= o_prev;
    o_prev <= o_slot_recv; rst_prev <= !udp_resetn;
    if (udp_resetn && o_slot_recv) o_pulses++;
    if (c_slot_recv) c_pulses++;
    if (fragmenter_done && o_owned) owned_done++;
    if (o_owned) owned_cycles++;
    if (o_slot_recv && o_prev) b2b++;
  end
  always @(posedge clk) if (fragmenter_done && o_owned && !(o_desc_done || o_desc_fault != 0) == 0) coincide++;

  initial begin
    if (!$value$plusargs("OUT=%s", OUT)) OUT = "row7_results.tsv";
    fd = $fopen(OUT, "w");
    process::self().srandom(seed);   // seed once (row7_xsim_002 reseeded every call: TB bug)
    $fwrite(fd, "check\tresult\tdetail\n");
    repeat (4) @(posedge clk);
    udp_resetn <= 1; fragmenter_resetn <= 1;
    legacy_mss <= 8192; legacy_ifg <= 12; legacy_words <= 1024;
    repeat (200000) begin
      @(posedge clk); cycles++;
      // rare resets
      if ($urandom % 5000 == 0) begin udp_resetn <= 0; resets++; end else udp_resetn <= 1;
      fragmenter_resetn <= ($urandom % 3000 != 0);
      // legacy trigger held for a few cycles at a time
      if ($urandom % 40 == 0) legacy_trigger <= ~legacy_trigger;
      legacy_wait_enabled <= ($urandom % 50 != 0) ? legacy_wait_enabled : ~legacy_wait_enabled;
      if ($urandom % 2000 == 0) begin legacy_mss <= ($urandom % 4) ? 8192 : 0; legacy_ifg <= ($urandom % 4) ? 12 : 0; end
      legacy_words <= ($urandom % 100 == 0) ? $urandom : legacy_words;
      // descriptors
      descriptor_valid <= ($urandom % 30 == 0) ? 1'b1 : (c_desc_ready ? 1'b0 : descriptor_valid);
      descriptor_slot <= {$urandom, $urandom}; descriptor_words <= 1 + $urandom % 2048;
      descriptor_count <= $urandom % 64; descriptor_profile <= $urandom % 8;
      // fragmenter: random activity, done pulses incl. back-to-back ones
      fragmenter_active <= ($urandom % 4 != 0);
      fragmenter_done <= ($urandom % 25 == 0) || (fragmenter_done && $urandom % 3 == 0);
      issue_ready <= ($urandom % 3 != 0);
      completion_available <= ($urandom % 6 == 0);
      side_faults <= ($urandom % 400 == 0) ? (8'h1 << ($urandom % 8)) : 8'h0;
    end
    @(posedge clk); fragmenter_done <= 0; legacy_trigger <= 0; descriptor_valid <= 0;
    repeat (4) @(posedge clk);   // drain: the candidate's last pulse arrives one clock after the original's
    $fwrite(fd, "cycles\tINFO\t%0d\n", cycles);
    $fwrite(fd, "coverage\tINFO\tresets=%0d done_while_owned=%0d owned_cycles=%0d back_to_back_slot_recv=%0d done_and_owner_release_same_cycle=%0d\n",
            resets, owned_done, owned_cycles, b2b, coincide);
    $fwrite(fd, "other_outputs_identical_and_slot_recv_delayed_one_clock\t%s\terrors=%0d\n", errors == 0 ? "PASS" : "FAIL", errors);
    $fwrite(fd, "start_pulse_count_equal\t%s\torig=%0d cand=%0d\n", (o_pulses == c_pulses) ? "PASS" : "FAIL", o_pulses, c_pulses);
    $fwrite(fd, "coverage_nonzero\t%s\t\n", (resets > 0 && owned_done > 0 && b2b > 0 && coincide > 0 && o_pulses > 100) ? "PASS" : "FAIL");
    if (errors == 0 && o_pulses == c_pulses && resets > 0 && owned_done > 0 && b2b > 0 && coincide > 0 && o_pulses > 100)
      $fwrite(fd, "DONE\tPASS\t\n");
    else
      $fwrite(fd, "DONE\tFAIL\t\n");
    $fclose(fd); $finish;
  end
endmodule
