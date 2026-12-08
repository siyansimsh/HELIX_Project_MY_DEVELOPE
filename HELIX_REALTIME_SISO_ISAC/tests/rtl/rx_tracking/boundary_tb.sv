`timescale 1ns/1ps
// Observation bench only. The baseline detector produces the marker and the
// baseline demod consumes IQ through TLAST, even after the last TX-valid beat.
module boundary_tb;
  reg clk=0, resetn=0;
  initial begin
    if ($test$plusargs("RF_PERIOD")) forever begin #2.034 clk=1; #2.035 clk=0; end
    else forever begin #2 clk=1; #2 clk=0; end
  end
  reg [31:0] adc_i=0, adc_q=0, control=800;
  wire [31:0] agc_i,agc_q,wide_i,wide_q,packet_i,packet_q,grid_i,grid_q;
  wire [15:0] filtered_i,filtered_q;
  wire filtered_valid,wide_valid,candidate,marker,packet_valid,packet_last,grid_valid,grid_last;
  automatic_gain_control_v1_0 agc(.aclk(clk),.aresetn(resetn),.axi_resetn(resetn),
    .slot_detected(marker),.slot_finished(packet_last),.s00_axis_tdata(adc_i),.s01_axis_tdata(adc_q),
    .m00_axis_tdata(agc_i),.m01_axis_tdata(agc_q));
  reg [31:0] cfo_i=0,cfo_q=0;
  reg cfo_bypass_reg=0;
  // 12/08 R0=1: CFO correction disabled, divide-by-one, registered output.
  always @(posedge clk) begin cfo_i<=agc_i; cfo_q<=agc_q; end
  agc_front front(clk,!resetn,cfo_bypass_reg?cfo_i:agc_i,cfo_bypass_reg?cfo_q:agc_q,
    filtered_i,filtered_q,filtered_valid,wide_i,wide_q,wide_valid);
  SSB_TOP_v3 ssb(.clk(clk),.reset(!resetn),.clk_enable(1'b1),.dataIn_re(filtered_i),
    .dataIn_im(filtered_q),.validIn(filtered_valid),.BW_sel(1'b1),.pssenergyValidOut(candidate));
  packet_sync packet(.aclk(clk),.aresetn(resetn),.syncIn(candidate),.delayIn(14'd10392),
    .syncOut(marker),.slotLength(16'd15472),.s00_axis_tdata(wide_i),.s00_axis_tvalid(wide_valid),
    .s01_axis_tdata(wide_q),.s01_axis_tvalid(wide_valid),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
    .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.m00_axis_tready(1'b1),.m01_axis_tready(1'b1),
    .m00_axis_tdata(packet_i),.m01_axis_tdata(packet_q),.m00_axis_tlast(packet_last),.m00_axis_tvalid(packet_valid));
  OFDM_demod_TOP_v3 demod(.clk(clk),.rstn(resetn),.GlobalStart(1'b1),
    .dataIn_re(packet_i),.dataIn_im(packet_q),.validIn(packet_valid),.triggerIn(packet_i[0]),.triggerIn_TEMP(packet_i[0]),
    .cpLengths({9'd144,9'd400}),.numOFDMSyms(7'd14),.nullFirst(12'd153),.nullLast(12'd1894),
    .dataOut_re(grid_i),.dataOut_im(grid_q),.validOut(grid_valid),.lastOut(grid_last));
  reg [63:0] sample;
  integer total,fd,events,cycle,words=0;
  integer gate_rise=0,gate_fall=0,expected_slots=1,first_candidate=-1,compared_words=0,tail_words=0,injections=0;
  reg compare_gate=0;
  // The finite gate acts only on initiating a window. Give a second copy of
  // the deployed packet RAM a spurious request at the first quiet center.
  // EXPECTED schedules the test injector and grades counts; only observed TX
  // edges control eligibility. The last accepted payload survives the fall.
  wire extra_request = first_candidate>=0 && cycle==first_candidate+expected_slots*123776;
  wire gated_candidate = (candidate || extra_request)
                         && cycle>=gate_rise && cycle<gate_fall;
  wire [31:0] checked_i,checked_q;
  wire checked_marker,checked_valid,checked_last;
  packet_sync checked_packet(.aclk(clk),.aresetn(resetn),.syncIn(gated_candidate),.delayIn(14'd10392),
    .syncOut(checked_marker),.slotLength(16'd15472),.s00_axis_tdata(wide_i),.s00_axis_tvalid(wide_valid),
    .s01_axis_tdata(wide_q),.s01_axis_tvalid(wide_valid),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
    .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.m00_axis_tready(1'b1),.m01_axis_tready(1'b1),
    .m00_axis_tdata(checked_i),.m01_axis_tdata(checked_q),.m00_axis_tlast(checked_last),.m00_axis_tvalid(checked_valid));
  initial begin
    if (!$value$plusargs("CYCLES=%d",total)) $fatal(1,"missing cycle limit");
    cfo_bypass_reg=$test$plusargs("CFO_BYPASS_REG");
    compare_gate=$test$plusargs("GATE_MITER");
    if (!$value$plusargs("EXPECTED=%d",expected_slots)) expected_slots=1;
    if (compare_gate && (!$value$plusargs("RISE=%d",gate_rise) || !$value$plusargs("FALL=%d",gate_fall)))
      $fatal(1,"missing measured TX interval");
    fd=$fopen("adc.bin","rb"); events=$fopen("rx_events.tsv","w");
    if(!fd || !events) $fatal(1,"boundary capture file");
    force agc.control=control;
    repeat(32) @(negedge clk);
    resetn=1;
    for(cycle=0;cycle<total;cycle=cycle+1) begin
      if($fread(sample,fd)!=8) $fatal(1,"short stimulus at %d",cycle);
      {adc_i,adc_q}=sample;
      if(cycle==256) control=32'h80000320;
      @(posedge clk);
      if(compare_gate) begin
        if(candidate && first_candidate<0) first_candidate=cycle;
        if(extra_request) begin
          if(cycle<gate_fall || gated_candidate!==1'b0) $fatal(1,"extra request passed the TX gate");
          injections=injections+1;
        end
        if({checked_marker,checked_valid,checked_last} !== {marker,packet_valid,packet_last})
          $fatal(1,"gated packet framing differs at %d",cycle);
        if(packet_valid) begin
          if({checked_i,checked_q} !== {packet_i,packet_q}) $fatal(1,"gated payload differs at %d",cycle);
          compared_words=compared_words+1;
          if(cycle>=gate_fall) tail_words=tail_words+1;
        end
      end
      if(candidate) $fdisplay(events,"PSS\t%0d\t0",cycle);
      if(marker) $fdisplay(events,"MARKER\t%0d\t0",cycle);
      if(packet_last && packet_valid) $fdisplay(events,"PACKET_LAST\t%0d\t0",cycle);
      if(grid_valid) begin
        if ((^{grid_i,grid_q})===1'bx) $fatal(1,"unknown grid sample");
        words=words+1;
        if(grid_last) begin
          $fdisplay(events,"GRID_LAST\t%0d\t%0d",cycle,words);
          $fflush(events);
          words=0;
        end
      end
      @(negedge clk);
    end
    $fclose(fd); $fclose(events);
    if(words!=0) $fatal(1,"unfinished grid");
    if(compare_gate) begin
      if(compared_words!=expected_slots*15472 || tail_words==0 || injections!=1) $fatal(1,"incomplete tail comparison");
      $display("GATE_PACKET_PASS words=%0d after_fall=%0d quiet_requests=%0d",compared_words,tail_words,injections);
    end
    $display("BOUNDARY_CAPTURE_END"); $finish;
  end
endmodule
