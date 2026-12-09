`timescale 1ps/1ps
module a2_iq_miter_tb;
  reg rf=0, axi=0, epoch=0, rst=0, en=0, gate=0, raw_c=0, iv=0,qv=0,pop=0;
  always begin #2034 rf=1; #2035 rf=0; end
  always #3700 axi=~axi;
  wire marker,pv,pl;
  wire [31:0] pi,pq,seq,lo,hi,status,lost;
  reg [31:0] di=0,dq=0;
  a2_packet_sync dut(.aclk(rf),.aresetn(rst),.epoch_resetn(epoch),.rx_enable(en),.tx_valid(gate),
    .tracking_enable(1'b1),.tracking_k(2'd1),.syncIn(raw_c),.delayIn(14'd10392),.slotLength(16'd15472),
    .syncOut(marker),.s00_axis_tdata(di),.s01_axis_tdata(dq),.s00_axis_tvalid(iv),.s01_axis_tvalid(qv),
    .s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),.s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),
    .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tdata(pi),.m01_axis_tdata(pq),
    .m00_axis_tvalid(pv),.m00_axis_tlast(pl));
  p1_rx_records records(.rf(rf),.axi(axi),.resetn(epoch),.window_open(marker),.pop(pop),
    .status(status),.seq(seq),.lo(lo),.hi(hi),.lost_axi(lost));
  reg [63:0] tick=64'hffffffffffffffff,origin;
  always @(posedge rf) if(!epoch) tick<=64'hffffffffffffffff; else tick<=tick+1;
  integer fd,num,id,fall,phase_,rise2,nc,nt,nb,c[256],ts[256],es[256],rs[256],bad[256];
  integer t,cp,tp,bp,hits,reads;
  // Reference lane uses bd826f51c's already recorded M+5 output schedule.
  // Old and new A2 both read RAM with +4 words at the same physical edge.
  integer exp_file, ref_count, ref_index, old_ticks[256], keep[256], ord[256];
  integer window_index, ref_beats, ref_last;
  reg ref_request=0;
  wire ref_marker,ref_valid,ref_tlast;
  wire [31:0] ref_i,ref_q;
  packet_sync historical_ram(.aclk(rf),.aresetn(rst),.syncIn(ref_request),.delayIn(14'd10396),
    .slotLength(16'd15472),.syncOut(ref_marker),.s00_axis_tdata(di),.s01_axis_tdata(dq),
    .s00_axis_tvalid(iv),.s01_axis_tvalid(qv),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
    .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.m00_axis_tready(1'b1),.m01_axis_tready(1'b1),
    .m00_axis_tdata(ref_i),.m01_axis_tdata(ref_q),.m00_axis_tvalid(ref_valid),.m00_axis_tlast(ref_tlast));
  task reference_case;
    if($fscanf(exp_file,"%d",ref_count)!=1) $fatal(1,"case schedule");
    for(integer j=0;j<ref_count;j++)
      if($fscanf(exp_file,"%d %d %d",old_ticks[j],keep[j],ord[j])!=3) $fatal(1,"old marker");
    ref_index=0;window_index=-1;ref_beats=0;ref_last=0;ref_request=0;
  endtask
  task reference_input;
    ref_request=(ref_index<ref_count && old_ticks[ref_index]==t+1);
    if(ref_request) ref_index++;
  endtask
  task finish_window;
    if(window_index>=0) begin
      $display("IQ_WINDOW id=%0d ordinal=%0d kept=%0d beats=%0d last=%0d",id,ord[window_index],
               keep[window_index],ref_beats,ref_last);
    end
  endtask
  task compare_word;
    if(ref_marker) begin
      finish_window();window_index++;ref_beats=0;ref_last=0;
      if(window_index>=ref_count || t!=old_ticks[window_index]+1) $fatal(1,"reference opening coordinate");
    end
    if(ref_valid) ref_beats++;
    if(ref_tlast) ref_last++;
    if(window_index>=0 && !keep[window_index]) begin
      if({marker,pv,pl}!==3'b000)$fatal(1,"unwanted retained word at id=%0d t=%0d",id,t);
    end else begin
      if({marker,pv,pl}!=={ref_marker,ref_valid,ref_tlast})$fatal(1,"frame control id=%0d t=%0d",id,t);
      if(pv && (((^{pi,pq,ref_i,ref_q})===1'bx) || {pi,pq}!=={ref_i,ref_q}))
        $fatal(1,"IQ data id=%0d t=%0d",id,t);
    end
  endtask

  initial begin
    exp_file=$fopen("expected.txt","r"); if(!exp_file) $fatal(1,"reference file");
    fd=$fopen("cases.txt","r"); if(!fd || $fscanf(fd,"%d",num)!=1) $fatal(1,"cases");
    repeat(100) @(negedge rf);epoch=1; repeat(100) @(negedge rf);
    for(id=0;id<num;id=id+1) begin
      if($fscanf(fd,"%d %d %d %d %d %d",fall,phase_,rise2,nc,nt,nb)!=6) $fatal(1,"header");
      for(integer j=0;j<nc;j++) if($fscanf(fd,"%d",c[j])!=1) $fatal(1,"C");
      for(integer j=0;j<nt;j++) if($fscanf(fd,"%d %d %d",ts[j],es[j],rs[j])!=3) $fatal(1,"control");
      for(integer j=0;j<nb;j++) if($fscanf(fd,"%d",bad[j])!=1) $fatal(1,"bad IQ");
      reference_case();
      cp=0;tp=0;bp=0;hits=0;reads=0;rst=0;en=0;gate=0;raw_c=0;iv=0;qv=0;
      repeat(8) @(negedge rf); en=1;rst=1;
      for(t=-1;t<fall+123776+65;t++) begin
        if(t==0) origin=tick;
        if(tp<nt && ts[tp]==t) begin en=es[tp];rst=rs[tp];tp=tp+1;end
        gate=t>=0 && (t<fall || (rise2>=0 && t>=rise2));
        // Candidate and I/Q registers in the unchanged RAM front end are
        // sampled one edge before their values reach the scheduler.
        raw_c=(cp<nc && c[cp]==t+1); if(raw_c) cp=cp+1;
        iv=((t+1)%8)==phase_; qv=iv;
        if(bp<nb && bad[bp]==t+1) begin qv=0;bp=bp+1;end
        di=t;dq=~di;
        reference_input();
        @(posedge rf);
        compare_word();
        if(marker) begin
          if(!pv || pi[0]!==1 || pi[16]!==1) $fatal(1,"marker without first IQ");
          hits=hits+1;
        end
        @(negedge rf);
      end
      finish_window();
      if(ref_index!=ref_count) $fatal(1,"old schedule not exhausted");
      gate=0;raw_c=0;repeat(12) @(negedge axi);
      while(status[0]) begin
        $display("POP id=%0d seq=%0d tick=%0d",id,seq,{hi,lo}); reads=reads+1;
        pop=1;@(negedge axi);pop=0;@(negedge axi);
      end
      if(lost!==0 || reads!=hits) $fatal(1,"FIFO accounting");
      $display("CLOSED id=%0d origin=%0d n=%0d",id,origin,reads);$fflush();
    end
    $display("A2_IQ_MITER_END");$finish;
  end
endmodule
