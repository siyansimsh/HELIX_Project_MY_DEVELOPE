`timescale 1ps/1ps
// ADC RAM is not cleared by the local packet reset. Warm with SENSE and expose
// the first COMM read address on both branches. The RF timestamp epoch stays up.
module compare_history_tb;
  reg rf=0,axi=0,rn=0,epoch=0,v=0;
  always begin #2034 rf=1;#2035 rf=0;end
  always #3700 axi=~axi;
  reg [1:0] req=0;
  reg [3:0] pop=0;
  reg [31:0] q=0;
  integer count_writes=0;
  wire [1:0] marker,valid,qualified;
  wire [31:0] qo[2],seqnum[4],st[4],lo[4],hi[4],lost[4];
  for(genvar j=0;j<2;j=j+1) begin: branch
    localparam [13:0] lag=10392+j*4;
    packet_sync pkt(.aclk(rf),.aresetn(rn),.syncIn(req[j]),.delayIn(lag),.slotLength(16'd15472),
      .syncOut(marker[j]),.s00_axis_tdata(q),.s00_axis_tvalid(v),.s01_axis_tdata(q),.s01_axis_tvalid(v),
      .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
      .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tvalid(valid[j]),.m01_axis_tdata(qo[j]));
    assign qualified[j]=count_writes>=lag+1;
    for(genvar k=0;k<2;k=k+1) begin: record
      localparam integer idx=2*j+k;
      p1_rx_records fifo(.rf(rf),.axi(axi),.resetn(epoch),.window_open(marker[j]&&(k==0||qualified[j])),
        .pop(pop[idx]),.status(st[idx]),.seq(seqnum[idx]),.lo(lo[idx]),.hi(hi[idx]),.lost_axi(lost[idx]));
    end
  end
  always @(posedge rf) begin
    if(!rn) count_writes<=0;
    else if(v) count_writes<=count_writes+1;
  end
  task automatic examine(input integer id,input integer center,input bit expect_current);
    integer got[2],read_count;
    for(integer j=0;j<2;j=j+1) got[j]=0;
    @(negedge rf);rn=0;req=0;v=0;repeat(24) @(negedge rf);
    for(integer t=0;t<132000;t=t+1) begin
      @(negedge rf);rn=1;v=t>=8 && t%8==0;q=32'h51000019;
    end
    @(negedge rf);rn=0;v=0;repeat(24) @(negedge rf);
    for(integer t=0;t<center+60;t=t+1) begin
      @(negedge rf);rn=1;v=t>=8 && t%8==0;q=32'hc200002a;
      req[0]=t==center-5;req[1]=t==center+27;
      @(posedge rf);#1;
      for(integer j=0;j<2;j=j+1) if(marker[j]) begin
        got[j]=got[j]+1;
        if(!valid[j] || qo[j][31:24] !== (expect_current ? 8'hc2 : 8'h51) || qualified[j]!=expect_current)
          $fatal(1,"unexpected epoch/acceptance");
        $display("HISTORY id=%0d lane=%0d at=%0d pairs=%0d tag=%0d accept=%0d",id,j,t,count_writes,qo[j][31:24],qualified[j]);
      end
    end
    @(negedge rf);req=0;v=0;repeat(16) @(negedge axi);
    for(integer j=0;j<4;j=j+1) begin
      read_count=0;
      while(st[j][0]) begin
        $display("HISTORY_POP id=%0d lane=%0d qualified_path=%0d seq=%0d tick=%0d",id,j/2,j%2,seqnum[j],{hi[j],lo[j]});
        pop[j]=1;@(negedge axi);pop[j]=0;@(negedge axi);read_count=read_count+1;
      end
      if(read_count!=(j%2==0 || expect_current) || lost[j]!==0 || got[j/2]!=1) $fatal(1,"epoch counts");
    end
  endtask
  initial begin
    repeat(100) @(negedge rf);epoch=1;
    examine(0,137,0);
    examine(1,8+10392*8+1-8,0);
    examine(2,8+10392*8+1,1);
    examine(3,8+10392*8+1+8,1);
    $display("HISTORY_END");$finish;
  end
endmodule
