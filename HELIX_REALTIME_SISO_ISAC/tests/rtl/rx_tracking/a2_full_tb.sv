`timescale 1ps/1ps
module a2_full_tb;
  reg rf=0, axi=0, rst=0;
  always begin #2034 rf=1; #2035 rf=0; end
  always #5000 axi=~axi;
  reg [31:0] adc_i=0,adc_q=0,control=800;
  wire [31:0] agc_i,agc_q,wide_i,wide_q,pi,pq,gi,gq;
  reg [31:0] cfo_i=0,cfo_q=0;
  wire [15:0] fi,fq;
  wire fv,pair,natural_pss,marker,valid,last,gv,gl,idle;
  integer cycle,cycles,rise,fall,mode,shift,perturb,first_pss=-1,fixed_gain;
  integer gain_file,previous_gain=256;
  integer data_probe=0;
  reg [11:0] effective_gain;
  wire tx_valid=cycle>=rise && cycle<fall;
  wire c = !perturb || first_pss<0 ? natural_pss : (cycle==first_pss+123776+shift);
  automatic_gain_control_v1_0 agc(.aclk(rf),.aresetn(rst),.axi_resetn(rst),
    .slot_detected(marker),.slot_finished(last),.s00_axis_tdata(adc_i),.s01_axis_tdata(adc_q),
    .m00_axis_tdata(agc_i),.m01_axis_tdata(agc_q));
  always @(posedge rf) begin cfo_i<=agc_i; cfo_q<=agc_q; end
  agc_front front(rf,!rst,cfo_i,cfo_q,fi,fq,fv,wide_i,wide_q,pair);
  SSB_TOP_v3 detector(.clk(rf),.reset(!rst),.clk_enable(1'b1),.dataIn_re(fi),.dataIn_im(fq),
                      .validIn(fv),.BW_sel(1'b1),.pssenergyValidOut(natural_pss));
  a2_packet_sync dut(.aclk(rf),.aresetn(rst),.epoch_resetn(rst),.rx_enable(1'b1),.tx_valid(tx_valid),
    .tracking_enable(mode[0]),.tracking_k(2'd1),.packet_idle(idle),
    .syncIn(c),.delayIn(14'd10392),.slotLength(16'd15472),.syncOut(marker),
    .s00_axis_tdata(wide_i),.s01_axis_tdata(wide_q),.s00_axis_tvalid(pair),.s01_axis_tvalid(pair),
    .s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),.s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),
    .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tdata(pi),.m01_axis_tdata(pq),
    .m00_axis_tvalid(valid),.m00_axis_tlast(last));
  OFDM_demod_TOP_v3 demod(.clk(rf),.rstn(rst),.GlobalStart(1'b1),.dataIn_re(pi),.dataIn_im(pq),
    .validIn(valid),.triggerIn(pi[0]),.triggerIn_TEMP(pi[0]),.cpLengths({9'd144,9'd400}),
    .numOFDMSyms(7'd14),.nullFirst(12'd153),.nullLast(12'd1894),
    .dataOut_re(gi),.dataOut_im(gq),.validOut(gv),.lastOut(gl));
  wire [31:0] status,seq,lo,hi,lost;
  reg pop=0;
  p1_rx_records records(.rf(rf),.axi(axi),.resetn(rst),.window_open(marker),.pop(pop),
    .status(status),.seq(seq),.lo(lo),.hi(hi),.lost_axi(lost));
  integer input_fd,output_fd,trace,slots=0,finished=0,grids=0,count=0,words=0,reads=0;
  reg [63:0] sample;
  initial begin
    if(!$value$plusargs("CYCLES=%d",cycles) || !$value$plusargs("RISE=%d",rise) ||
       !$value$plusargs("FALL=%d",fall) || !$value$plusargs("MODE=%d",mode) ||
       !$value$plusargs("PERTURB=%d",perturb) || !$value$plusargs("SHIFT=%d",shift)) $fatal(1,"inputs");
    input_fd=$fopen("adc.bin","rb"); output_fd=$fopen("fft.hex","w"); trace=$fopen("events.tsv","w");
    gain_file=$fopen("effective_gain.tsv","w");
    if($test$plusargs("DATA_PROBE")) begin
      data_probe=$fopen("data_probe.tsv","w");
      if(!data_probe) $fatal(1,"data probe file");
    end
    if(!input_fd || !output_fd || !trace || !gain_file) $fatal(1,"file open");
    $fdisplay(gain_file,"first_used_tick\told_q8\tnew_q8");
    force agc.control=control;
    if($value$plusargs("FIXED_GAIN=%d",fixed_gain)) begin
      if(fixed_gain<1 || fixed_gain>2047) $fatal(1,"fixed test multiplier gain out of range");
      force agc.gain_b1=fixed_gain[11:0];
      $display("A2_FIXED_GAIN q8=%0d",fixed_gain);
    end
    repeat(32) @(negedge rf);
    rst=1;
    for(cycle=0;cycle<cycles;cycle=cycle+1) begin
      if($fread(sample,input_fd)!=8) $fatal(1,"short adc.bin");
      {adc_i,adc_q}=sample;
      if(cycle==256) control=32'h80000320;
      @(posedge rf);
      effective_gain=control[31] ? agc.gain_b1 : 12'd256;
      if((^effective_gain)===1'bx) $fatal(1,"unknown effective gain");
      if(effective_gain!=previous_gain) begin
        $fdisplay(gain_file,"%0d\t%0d\t%0d",cycle,previous_gain,effective_gain);
        previous_gain=effective_gain;
      end
      if(data_probe) begin
        if(pair) $fdisplay(data_probe,"F %0d %08h%08h",cycle,wide_i,wide_q);
        if(valid) $fdisplay(data_probe,"P %0d %08h%08h %0d %0d",cycle,pi,pq,marker,last);
        if((cycle>=104890 && cycle<=105050) || (cycle>=228660 && cycle<=228810))
          $fdisplay(data_probe,"G %0d %0d %0d %0d %0d %08h%08h %08h%08h",cycle,agc.gain_b0,
                    effective_gain,marker,last,adc_i,adc_q,agc_i,agc_q);
      end
      if(c) $fdisplay(trace,"C_IN %0d",cycle);
      if(natural_pss) begin
        $fdisplay(trace,"DETECTOR %0d",cycle);
        if(first_pss<0) first_pss<=cycle;
      end
      if(marker) begin
        if(!valid || pi[0]!==1 || pi[16]!==1 || finished!=slots) $fatal(1,"overlapping accepted slots");
        slots=slots+1; $fdisplay(trace,"AGC_START %0d %0d",cycle,slots);
      end
      if(valid) count=count+1;
      if(last) begin
        if(!valid || finished+1!=slots || count!=15472) $fatal(1,"unmatched AGC finish");
        finished=finished+1; count=0; $fdisplay(trace,"AGC_FINISH %0d %0d",cycle,finished);
      end
      if(gv) begin
        if((^{gi,gq})===1'bx) $fatal(1,"unknown FFT IQ");
        $fdisplay(output_fd,"%08h%08h",gi,gq); words=words+1;
        if(gl) begin
          if(words!=12180) $fatal(1,"short FFT");
          words=0; grids=grids+1; $fdisplay(trace,"GRID %0d %0d",cycle,grids);
        end
      end
      @(negedge rf);
    end
    repeat(16) @(negedge axi);
    while(status[0]) begin
      reads=reads+1; if(seq!=reads || reads>2) $fatal(1,"FIFO sequence");
      $fdisplay(trace,"FIFO %0d %0d",seq,{hi,lo});
      pop=1; @(negedge axi); pop=0; @(negedge axi);
    end
    $fclose(trace); $fclose(output_fd); $fclose(input_fd); $fclose(gain_file);
    if(data_probe) $fclose(data_probe);
    if(lost!==0 || words || count || slots!=2 || finished!=slots || grids!=slots || reads!=slots)
      $fatal(1,"events opens=%0d finish=%0d grids=%0d pop=%0d",slots,finished,grids,reads);
    $display("A2_FULL_END opens=%0d finish=%0d grids=%0d pops=%0d",slots,finished,grids,reads);
    $finish;
  end
endmodule
