`timescale 1ps/1ps
module compare_ram_edges_tb;
  localparam integer A=96000, T=123776;
  reg rf=0,axi=0,epoch=0,softn=0,vi=0,vq=0,req0=0,req4=0,pop=0;
  always begin #2034 rf=1; #2035 rf=0; end
  always #3700 axi=~axi;
  reg [31:0] di=0,dq=0;
  wire [31:0] oi[2],oq[2],status,seqnum,lo,hi,lost;
  wire [1:0] mark,valid,last;
  for(genvar j=0;j<2;j=j+1) begin: branch
    localparam [13:0] delay_addr=j==0 ? 10392 : 10396;
    packet_sync p(.aclk(rf),.aresetn(softn),.syncIn(j==0?req0:req4),.delayIn(delay_addr),.slotLength(16'd15472),
      .syncOut(mark[j]),.s00_axis_tdata(di),.s00_axis_tvalid(vi),.s01_axis_tdata(dq),.s01_axis_tvalid(vq),
      .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
      .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tdata(oi[j]),.m01_axis_tdata(oq[j]),
      .m00_axis_tvalid(valid[j]),.m00_axis_tlast(last[j]));
  end
  // Testbench permission at output; admission sees actual pair validity since
  // the logical center. The baseline packet receipt retains its separate epoch.
  reg qualified=0;
  p1_rx_records fifo(.rf(rf),.axi(axi),.resetn(epoch),.window_open(mark[1]&&qualified),.pop(pop),
    .status(status),.seq(seqnum),.lo(lo),.hi(hi),.lost_axi(lost));
  reg [63:0] hist[64];
  reg vh[64],lh[64];
  integer expected_seq=0;
  task automatic exercise(input integer id,input integer kind,input reg [7:0] tag);
    integer r,old_m,new_m,pairs,asym,errs,old_count,new_count,closes,accepted,serial,old_at,new_at;
    bit old_last_seen,new_last_seen;
    reg [63:0] first_old,first_new;
    old_m=-1;new_m=-1;pairs=0;asym=0;errs=0;old_count=0;new_count=0;
    closes=0;accepted=0;serial=0;old_last_seen=0;new_last_seen=0;old_at=-1;new_at=-1;
    first_old=0;first_new=0;
    for(integer k=0;k<64;k=k+1) begin hist[k]=0;vh[k]=0;lh[k]=0;end
    for(integer t=0;t<A+T+100;t=t+1) begin
      @(negedge rf);
      // The packet resets locally between roles; RF stamp epoch remains live.
      softn=t>=32 && !(kind==4 && t>=A+80 && t<A+144);
      vi=(t%8==0) && !(kind==1 && t==A+16) && !(kind==3 && t==A+32);
      vq=vi && !(kind==2 && t==A+16);
      if(vi) begin serial=serial+1; di={tag,8'h44,tag,8'h22}; dq=serial; end
      req0=t==A-4;req4=t==A-4+32;
      @(posedge rf); #1;
      if(mark[0]) begin old_m=t; first_old={oi[0],oq[0]};end
      if(old_m>=0 && t>old_m && t<=old_m+32) begin
        if(vi&&vq) pairs=pairs+1;
        if(vi!=vq) asym=asym+1;
      end
      if(mark[1]) begin
        new_m=t;first_new={oi[1],oq[1]};
        qualified=old_m>=0 && new_m==old_m+32 && pairs==4 && asym==0;
        if(qualified) accepted=accepted+1;
      end
      r=(t+32)%64;
      if(t>=32 && (valid[1]!=vh[r] || (valid[1] && ({oi[1],oq[1]}!==hist[r] || last[1]!=lh[r]))))
        errs=errs+1;
      hist[t%64]={oi[0],oq[0]}; vh[t%64]=valid[0]; lh[t%64]=last[0];
      if(valid[0]) old_count=old_count+1;
      if(valid[1]) new_count=new_count+1;
      if(last[0]) begin old_last_seen=1;old_at=t;end
      if(last[1]) begin new_last_seen=1;new_at=t;end
      if(softn==0 && (valid!==0 || mark!==0)) $fatal(1,"packet survived reset");
    end
    @(negedge rf);req0=0;req4=0;vi=0;vq=0;
    repeat(20) @(negedge axi);
    if(accepted) begin
      if(!status[0] || seqnum!==expected_seq+1) $fatal(1,"missing or reordered admitted IQ");
      expected_seq=expected_seq+1;
      pop=1;@(negedge axi);pop=0;@(negedge axi);
    end
    if(status[0] || lost!==0) $fatal(1,"residual or lost after filtering");
    if(kind==0 && (errs!=0 || old_count!=15472 || new_count!=15472 || !old_last_seen || new_at-old_at!=32 ||
                   accepted!=1 || first_old!==first_new)) $fatal(1,"valid cadence did not preserve IQ");
    if(kind>=1 && kind<=3 && accepted!=0) $fatal(1,"irregular input admitted");
    if(kind==4 && (accepted!=1 || old_last_seen || new_last_seen)) $fatal(1,"soft-reset attribution");
    $display("RAM_EDGE id=%0d kind=%0d m=%0d delayed=%0d pairs=%0d asym=%0d diff=%0d old_words=%0d new_words=%0d admitted=%0d seq=%0d last0=%0d last4=%0d",
      id,kind,old_m,new_m,pairs,asym,errs,old_count,new_count,accepted,expected_seq,old_at,new_at);
    $display("RAM_FIRST id=%0d old=%016h delayed=%016h",id,first_old,first_new);
    qualified=0;
  endtask
  initial begin
    repeat(100) @(negedge rf);epoch=1;
    exercise(0,0,8'h51);exercise(1,0,8'hc2);
    exercise(2,1,8'h51);exercise(3,2,8'hc2);exercise(4,3,8'h51);
    exercise(5,4,8'hc2);
    @(negedge rf);epoch=0;softn=0;repeat(100) @(negedge rf);epoch=1;expected_seq=0;
    repeat(20) @(negedge axi);
    if(status[0] || lost!==0) $fatal(1,"dirty epoch");
    exercise(6,0,8'h51);
    $display("RAM_EDGE_END");$finish;
  end
endmodule
