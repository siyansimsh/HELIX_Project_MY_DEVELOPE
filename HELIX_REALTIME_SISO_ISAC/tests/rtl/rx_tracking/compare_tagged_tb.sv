`timescale 1ps/1ps
// IQ path test. Q carries the TX role, copy ordinal and word within the copy.
// Decisions have no access to Q, and the independent output checker trusts no
// ordinal until the first and all subsequent words prove their source.
module compare_tagged_tb;
  localparam integer T=123776,WORDS=15472,START=1024;
  reg rf=0,axi=0,rn=0,epoch=0,v=0;
  always begin #2034 rf=1;#2035 rf=0;end
  always #3700 axi=~axi;
  reg [31:0] di=0,dq=0;
  reg [1:0] req=0,allow_packet=0,pop=0;
  wire [31:0] pi[2],pq[2],st[2],seqnum[2],lo[2],hi[2],lost[2];
  wire [1:0] mark,valid,last;
  for(genvar j=0;j<2;j=j+1) begin: lane
    localparam [13:0] delay_addr=j==0?10392:10396;
    packet_sync dut(.aclk(rf),.aresetn(rn),.syncIn(req[j]),.delayIn(delay_addr),.slotLength(16'd15472),
      .syncOut(mark[j]),.s00_axis_tdata(di),.s00_axis_tvalid(v),.s01_axis_tdata(dq),.s01_axis_tvalid(v),
      .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
      .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tdata(pi[j]),.m01_axis_tdata(pq[j]),
      .m00_axis_tvalid(valid[j]),.m00_axis_tlast(last[j]));
    p1_rx_records records(.rf(rf),.axi(axi),.resetn(epoch),.window_open(mark[j]&&allow_packet[j]),
      .pop(pop[j]),.status(st[j]),.seq(seqnum[j]),.lo(lo[j]),.hi(hi[j]),.lost_axi(lost[j]));
  end
  integer f,count,id,n,tag,a,all_opens[2],sizes[2],when_open[2][65];
  integer received[2],within_slot[2],slot_id[2][65],ticks[2][65],global_seq[2];
  integer source_slot,word_num,now,source_value;
  initial begin
    f=$fopen("tagged.txt","r");
    if(!f || $fscanf(f,"%d",count)!=1) $fatal(1,"tag fixture");
    repeat(100) @(negedge rf);epoch=1;
    global_seq[0]=0;global_seq[1]=0;
    for(id=0;id<count;id=id+1) begin
      if($fscanf(f,"%d %d %d %d %d",n,tag,a,sizes[0],sizes[1])!=5) $fatal(1,"header");
      for(integer j=0;j<2;j=j+1) begin
        received[j]=0;within_slot[j]=0;all_opens[j]=0;
        for(integer k=0;k<sizes[j];k=k+1)
          if($fscanf(f,"%d",when_open[j][k])!=1) $fatal(1,"expected positive decision");
      end
      allow_packet=0;
      // Give the internal speculative RAM candidate an extra, quiet packet.
      // It contains the unique invalid tag FF and may never be published.
      for(integer t=0;t<a+(n+1)*T+64;t=t+1) begin
        @(negedge rf);
        rn=t>=32;v=t%8==0;
        if(v) begin
          if(t>=START && t<START+n*T) begin
            source_slot=(t-START)/T;word_num=((t-START)%T)/8;
            dq={tag[7:0],source_slot[7:0],word_num[15:0]};
            di={tag[7:0],8'h44,source_slot[7:0],8'h22};
          end else begin dq=32'hffffaaaa;di=32'hfe44ff22;end
        end
        req[0]=t>=a-5 && ((t-(a-5))%T)==0;
        req[1]=t>=a+27 && ((t-(a+27))%T)==0;
        @(posedge rf);#1;
        for(integer j=0;j<2;j=j+1) begin
          if(mark[j]) begin
            allow_packet[j]=received[j]<sizes[j] && t==when_open[j][received[j]];
            if(allow_packet[j]) begin
              if(!valid[j] || within_slot[j]!=0 || !pi[j][0] || !pi[j][16]) $fatal(1,"framing");
              slot_id[j][received[j]]=pq[j][23:16];ticks[j][received[j]]=t;
              if(pq[j][31:24]!==tag[7:0] || pq[j][23:16]>=n ||
                 (received[j]>0 && slot_id[j][received[j]]<=slot_id[j][received[j]-1]))
                $fatal(1,"invalid, duplicate or out-of-order TX ordinal");
              received[j]=received[j]+1;
            end
            all_opens[j]=all_opens[j]+1;
          end
          if(allow_packet[j] && valid[j]) begin
            source_value=slot_id[j][received[j]-1];
            if(pq[j]!=={tag[7:0],source_value[7:0],within_slot[j][15:0]} ||
               pi[j][31:24]!==tag[7:0] || pi[j][15:8]!==source_value[7:0])
              $fatal(1,"wrong source IQ id=%0d lane=%0d slot=%0d word=%0d",id,j,source_value,within_slot[j]);
            within_slot[j]=within_slot[j]+1;
            if(last[j]!=(within_slot[j]==WORDS)) $fatal(1,"wrong TLAST");
            if(last[j]) within_slot[j]=0;
          end
        end
      end
      @(negedge rf);req=0;v=0;
      repeat(16) @(negedge axi);
      for(integer j=0;j<2;j=j+1) begin
        if(received[j]!=sizes[j] || within_slot[j]!=0 || all_opens[j]<=received[j]) $fatal(1,"tag coverage");
        for(integer k=0;k<sizes[j];k=k+1) begin
          if(!st[j][0] || seqnum[j]!=global_seq[j]+1) $fatal(1,"missing wrapped IQ stamp");
          global_seq[j]=global_seq[j]+1;
          $display("TAG_POP burst=%0d lane=%0d tx_ordinal=%0d role=%0d words=%0d seq=%0d tick=%0d opened=%0d",
          id,j,slot_id[j][k],tag,WORDS,seqnum[j],{hi[j],lo[j]},ticks[j][k]);
          pop[j]=1;@(negedge axi);pop[j]=0;@(negedge axi);
        end
        if(st[j][0] || lost[j]!==0) $fatal(1,"extra/lost");
      end
    end
    $display("TAGGED_SLOT_END");$finish;
  end
endmodule
