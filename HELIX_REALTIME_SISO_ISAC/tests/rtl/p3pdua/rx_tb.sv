`timescale 1ns/1ps
module rx_tb;
  reg clk=0, rstn=0, armed=0;
  always #2 clk=~clk;
  reg [31:0] i=0,q=0,control=800;
  wire [31:0] ci,cq,oi,oq;
  wire det,fin;
  automatic_gain_control_v1_0 candidate (.aclk(clk),.aresetn(rstn),.axi_resetn(rstn),
    .slot_detected(det),.slot_finished(fin),.s00_axis_tdata(i),.s01_axis_tdata(q),
    .m00_axis_tdata(ci),.m01_axis_tdata(cq));
  agc_parent parent (.aclk(clk),.aresetn(rstn),.axi_resetn(rstn),
    .slot_detected(det),.slot_finished(fin),.s00_axis_tdata(i),.s01_axis_tdata(q),
    .m00_axis_tdata(oi),.m01_axis_tdata(oq));
  integer old,nominal,n,cycle=0,events=0,completed=0,words=0,negative=0,nz=0,paired=0;
  wire [15:0] fi,fq;
  wire [31:0] wi,wq,pi,pq,gi,gq;
  wire fv,wv,pv,pss,gv,gl,fe;
  agc_front front(clk,!rstn,old?oi:ci,old?oq:cq,fi,fq,fv,wi,wq,wv);
  SSB_TOP_v3 ssb(.clk(clk),.reset(!rstn),.clk_enable(1'b1),.dataIn_re(fi),.dataIn_im(fq),
    .validIn(fv),.BW_sel(1'b1),.pssenergyValidOut(pss));
  packet_sync gate(.aclk(clk),.aresetn(rstn),.syncIn(pss),.delayIn(14'd10447),
    .syncOut(det),.slotLength(16'd15472),.s00_axis_tdata(wi),.s00_axis_tvalid(wv),
    .s01_axis_tdata(wq),.s01_axis_tvalid(wv),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
    .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.m00_axis_tready(1'b1),.m01_axis_tready(1'b1),
    .m00_axis_tdata(pi),.m01_axis_tdata(pq),.m00_axis_tlast(fin),.m00_axis_tvalid(pv));
  OFDM_demod_TOP_v3 ofdm(.clk(clk),.rstn(rstn),.GlobalStart(1'b1),
    .dataIn_re(pi),.dataIn_im(pq),.validIn(pv),.triggerIn(pi[0]),.triggerIn_TEMP(pi[0]),
    .cpLengths({9'd144,9'd400}),.numOFDMSyms(7'd14),.nullFirst(12'd153),.nullLast(12'd1894),
    .dataOut_re(gi),.dataOut_im(gq),.lastOut(gl),.validOut(gv),.fifoErrorOut(fe));
  integer f,g,ev,k,expected,clock_count;
  reg [63:0] record;
  initial begin
    if (!$value$plusargs("OLD=%d",old) || !$value$plusargs("NOMINAL=%d",nominal) ||
        !$value$plusargs("N=%d",n) || !$value$plusargs("CLOCKS=%d",clock_count)) $fatal;
    force parent.control=control;
    force candidate.control=control;
    f=$fopen("adc.bin","rb"); g=$fopen("grid.hex","w");ev=$fopen("windows.txt","w");
    repeat(32) @(negedge clk);
    rstn=1;
    for (cycle=0;cycle<clock_count;cycle=cycle+1) begin
      k=$fread(record,f); if(k!=8) $fatal(1,"short ADC input at %d",cycle);
      {i,q}=record;
      if(cycle==256) begin control=32'h80000320;armed=1;end
      @(posedge clk);
      if(armed && cycle>256) begin
        if(nominal) begin
          if ((^{oi,oq,ci,cq})===1'bx || {ci,cq}!=={oi,oq}) $fatal(1,"AGC miter %d",cycle);
          paired=paired+1;
        end
        if((old && parent.gain_b1[11]) || (!old && candidate.gain_b1[11])) negative=negative+1;
        if(det) begin events=events+1; $fdisplay(ev,"%d",cycle); end
        if(gv) begin
          if((^{gi,gq})===1'bx) $fatal(1,"unknown at FFT output");
          $fdisplay(g,"%08h%08h",gi,gq); words=words+1;
          if({gi,gq}!=0) nz=nz+1;
          if(gl) completed=completed+1;
        end
      end
      @(negedge clk);
    end
    $fclose(f);$fclose(g);$fclose(ev);
    $display("RX_RESULT events=%0d raw_words=%0d nonzero=%0d tlast=%0d negative=%0d miter=%0d",events,words,nz,completed,negative,paired);
    expected=old && !nominal?0:n;
    if(events!=expected || (!old && negative>0) ||
       (nominal && (words!=n*12180 || nz==0 || paired!=clock_count-257))) $fatal(1,"RX count");
    $display("RX_PASS");$finish;
  end
endmodule
