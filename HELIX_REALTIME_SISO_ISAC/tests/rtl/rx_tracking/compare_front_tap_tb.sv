`timescale 1ns/1ps
// Capture at the inputs/outputs of unchanged P3PDUA packet_sync. Consumers
// replay these samples on their original RF ticks, including the quiet tail.
module compare_front_tap_tb;
  boundary_tb b();
  integer stimulus, packets, fft;
  initial begin
    stimulus=$fopen("front.tsv","w"); packets=$fopen("packet.tsv","w"); fft=$fopen("fft.tsv","w");
    if (!stimulus || !packets || !fft) $fatal(1,"trace open");
  end
  always @(posedge b.clk) if (b.resetn) begin
    if (b.wide_valid || b.candidate || b.marker)
      $fdisplay(stimulus,"%0d %b %08h %08h %b %b",b.cycle,b.wide_valid,
                b.wide_valid ? b.wide_i : 32'b0,b.wide_valid ? b.wide_q : 32'b0,b.candidate,b.marker);
    if (b.packet_valid)
      $fdisplay(packets,"%0d %08h%08h %b %b",b.cycle,b.packet_i,b.packet_q,b.marker,b.packet_last);
    if (b.grid_valid) $fdisplay(fft,"%0d %08h%08h %b",b.cycle,b.grid_i,b.grid_q,b.grid_last);
    if (b.grid_valid && b.grid_last) begin
      $fflush(stimulus); $fflush(packets); $fflush(fft);
      $display("FRONT_GRID t=%0d",b.cycle);
    end
  end
endmodule
