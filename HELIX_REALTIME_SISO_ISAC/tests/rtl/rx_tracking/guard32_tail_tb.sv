`timescale 1ns/1ps
// Feasibility bench. The baseline detector supplies the first C. A second
// unmodified packet RAM/demod receives a first request and then one request
// per T while the measured TX envelope is high. The second confirmation is
// held for 32 ticks independently of those requests.
module guard32_tail_tb;
  localparam integer T=123776;
  boundary_tb b();
  integer first_raw=-1, anchor=-1, packet_count=0, grid_count=0, actual_opens=0;
  integer after_fall=0, words=0, late_count=0;
  reg [31:0] delayed_confirmation=0;
  wire can_start=b.resetn && b.cycle>=b.gate_rise+32 && b.cycle<b.gate_fall;
  wire first_pulse=first_raw<0 && b.candidate && can_start;
  wire periodic_pulse=first_raw>=0 && b.cycle>first_raw &&
                      (b.cycle-first_raw)%T==0 && can_start;
  wire [31:0] pi,pq,gi,gq;
  wire marker,pvalid,plast,gvalid,glast;
  packet_sync scheduled_packet(.aclk(b.clk),.aresetn(b.resetn),.syncIn(first_pulse || periodic_pulse),
    .delayIn(14'd10392),.syncOut(marker),.slotLength(16'd15472),
    .s00_axis_tdata(b.wide_i),.s00_axis_tvalid(b.wide_valid),.s00_axis_tkeep(4'hf),.s00_axis_tlast(1'b0),
    .s01_axis_tdata(b.wide_q),.s01_axis_tvalid(b.wide_valid),.s01_axis_tkeep(4'hf),.s01_axis_tlast(1'b0),
    .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),
    .m00_axis_tdata(pi),.m01_axis_tdata(pq),.m00_axis_tvalid(pvalid),.m00_axis_tlast(plast));
  OFDM_demod_TOP_v3 scheduled_demod(.clk(b.clk),.rstn(b.resetn),.GlobalStart(1'b1),
    .dataIn_re(pi),.dataIn_im(pq),.validIn(pvalid),.triggerIn(pi[0]),.triggerIn_TEMP(pi[0]),
    .cpLengths({9'd144,9'd400}),.numOFDMSyms(7'd14),.nullFirst(12'd153),.nullLast(12'd1894),
    .dataOut_re(gi),.dataOut_im(gq),.validOut(gvalid),.lastOut(glast));
  integer packet_file, reference_file, selected_file;
  initial begin
    packet_file=$fopen("packet_tail.tsv","w");
    reference_file=$fopen("reference_grid.hex","w");
    selected_file=$fopen("selected_grid.hex","w");
    if(!packet_file || !reference_file || !selected_file) $fatal(1,"tail files");
  end
  always @(posedge b.clk) if(b.resetn) begin
    if(first_pulse) first_raw<=b.cycle;
    delayed_confirmation<={delayed_confirmation[30:0],b.marker && anchor>=0};
    if(marker!==b.marker || pvalid!==b.packet_valid || (pvalid && plast!==b.packet_last))
      $fatal(1,"packet timing differs at %0d",b.cycle);
    if(marker) begin
      if(!can_start || !pvalid) $fatal(1,"invalid aligned open");
      if(anchor<0) anchor<=b.cycle;
      else if(b.cycle-anchor!=T) $fatal(1,"second aligned open off center");
      actual_opens=actual_opens+1;
      $display("TAIL_OPEN t=%0d",b.cycle);
    end
    if(delayed_confirmation[31]) begin
      if(b.cycle!=anchor+T+32 || b.cycle>=b.gate_fall) $fatal(1,"right endpoint not covered");
      late_count=late_count+1;
      $display("TAIL_RIGHT t=%0d remaining_high=%0d",b.cycle,b.gate_fall-1-b.cycle);
    end
    if(pvalid) begin
      if((^{pi,pq})===1'bx || {pi,pq}!=={b.packet_i,b.packet_q}) $fatal(1,"packet IQ differs");
      packet_count=packet_count+1;
      if(b.cycle>=b.gate_fall) after_fall=after_fall+1;
      if(plast) $fdisplay(packet_file,"%0d %0d %08h%08h",b.cycle,packet_count,pi,pq);
    end
    if(gvalid!==b.grid_valid || (gvalid && glast!==b.grid_last)) $fatal(1,"FFT timing differs");
    if(gvalid) begin
      if((^{gi,gq})===1'bx || {gi,gq}!=={b.grid_i,b.grid_q}) $fatal(1,"FFT IQ differs");
      $fdisplay(reference_file,"%08h%08h",b.grid_i,b.grid_q);
      $fdisplay(selected_file,"%08h%08h",gi,gq);
      words=words+1;
      if(glast) begin
        if(words!=12180) $fatal(1,"grid size");
        grid_count=grid_count+1; words=0;
        $display("TAIL_GRID t=%0d ordinal=%0d word=%08h%08h",b.cycle,grid_count,gi,gq);
        $fflush(packet_file); $fflush(reference_file); $fflush(selected_file);
      end
    end
    if(b.cycle==b.total-2) begin
      if(actual_opens!=2 || late_count!=1 || packet_count!=30944 || !after_fall || grid_count!=2 || words)
        $fatal(1,"tail comparison incomplete");
      $display("TAIL_VERIFIED packet_words=%0d after_fall=%0d grids=%0d",packet_count,after_fall,grid_count);
    end
  end
endmodule
