`timescale 1ps/1fs
module row7_phase_tb;
  reg udp_clk = 0, udp_resetn = 0, frag_resetn = 1, done = 0, descriptor = 0;
  wire legacy, owned, descriptor_ready;
  always #3200 udp_clk = ~udp_clk;
  stream_manager_rx_owner owner (
    .clk(udp_clk), .udp_resetn(udp_resetn), .fragmenter_resetn(frag_resetn),
    .legacy_trigger(1'b0), .legacy_wait_enabled(1'b0), .legacy_mss(32'd8192),
    .legacy_ifg(32'd12), .legacy_words(32'd100), .legacy_slot_recv(legacy),
    .descriptor_valid(descriptor), .descriptor_ready(descriptor_ready),
    .descriptor_slot(64'd1), .descriptor_words(32'd16), .descriptor_count(20'd2),
    .descriptor_profile(3'd3), .descriptor_owned(owned), .fragmenter_active(1'b0),
    .fragmenter_done(done), .issue_ready(1'b1), .completion_available(1'b0), .side_faults(8'd0)
  );
  integer count[32];
  for (genvar i=0; i<32; i++) begin : phases
    reg dest_clk=0;
    wire start;
    initial begin
      count[i]=0;
      #(1.0+i*4069.0/32.0);
      forever #2034.5 dest_clk=~dest_clk;
    end
    row7_receiver rx(.clk(dest_clk), .triggerIN(legacy), .start(start));
    always @(negedge dest_clk) if (start===1'b1) count[i]++;
  end
  task automatic check_count(input integer expected, input string label_);
    repeat (6) @(negedge udp_clk);
    for (int i=0;i<32;i++) if (count[i]!==expected)
      $fatal(1,"%s phase %0d count %0d wanted %0d",label_,i,count[i],expected);
    $display("ROW7_PHASE %s 32 %0d",label_,expected);
  endtask
  initial begin
    repeat(5) @(negedge udp_clk); udp_resetn=1; check_count(0,"cold");
    // Stress independent slots down to one full UDP low cycle between consecutive pulses.
    repeat(32) begin done=1; @(negedge udp_clk); done=0; @(negedge udp_clk); end
    check_count(32,"min_gap");
    if (!descriptor_ready) $fatal(1,"descriptor never ready");
    descriptor=1; @(negedge udp_clk); descriptor=0;
    if (!owned) $fatal(1,"descriptor not admitted");
    done=1; @(negedge udp_clk); done=0;
    check_count(32,"descriptor_suppressed");
    // Reset clears ownership and disallows a high completion on that same UDP edge.
    udp_resetn=0; done=1; @(negedge udp_clk); done=0; udp_resetn=1;
    check_count(32,"reset_suppressed");
    done=1; @(negedge udp_clk); done=0;
    check_count(33,"after_reset");
    $display("PASS_ROW7_PHASE32"); $finish;
  end
endmodule
