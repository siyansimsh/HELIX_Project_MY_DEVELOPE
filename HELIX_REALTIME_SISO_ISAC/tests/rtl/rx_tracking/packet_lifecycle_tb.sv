`timescale 1ps/1ps
// Packet-control boundary only. Role and serial labels travel through the
// deployed VHDL/RAM. The production RF stamp FIFO has its own continuous epoch.
module packet_lifecycle_tb;
  localparam integer T=123776, A=100000, WORDS=15472;
  reg rf=0, axi=0, epoch_resetn=0, soft_resetn=0, enabled=0, pop=0;
  always begin #2034 rf=1; #2035 rf=0; end
  always #3700 axi=~axi;
  reg v=0, request=0;
  reg [31:0] di=0,dq=0;
  wire [31:0] pi,pq,status,seqnum,lo,hi,lost;
  wire marker,pvalid,plast;
  packet_sync packet(.aclk(rf),.aresetn(soft_resetn),.syncIn(request),.delayIn(14'd10392),
    .slotLength(16'd15472),.syncOut(marker),.s00_axis_tdata(di),.s00_axis_tvalid(v),
    .s01_axis_tdata(dq),.s01_axis_tvalid(v),.s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),
    .s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),.m00_axis_tready(1'b1),.m01_axis_tready(1'b1),
    .m00_axis_tdata(pi),.m01_axis_tdata(pq),.m00_axis_tvalid(pvalid),.m00_axis_tlast(plast));
  p1_rx_records fifo(.rf(rf),.axi(axi),.resetn(epoch_resetn),.window_open(marker),
    .pop(pop),.status(status),.seq(seqnum),.lo(lo),.hi(hi),.lost_axi(lost));

  integer serial=0, total_seq=0;
  reg [63:0] previous_stamp=0;

  task automatic exercise(input integer id,input integer n,input reg [7:0] tag,
                          input bit disable_first,input bit reset_in_packet);
    integer t,age,within_frame,opens,frames,tail_words,aborted,reads;
    reg [31:0] previous_q;
    bit tx_valid,c;
    age=0; within_frame=0; opens=0; frames=0; tail_words=0; aborted=0;
    $display("PACKET_CASE id=%0d copies=%0d tag=%02h",id,n,tag);
    for(t=0;t<n*T+A+32;t=t+1) begin
      @(negedge rf);
      tx_valid=(t<n*T);
      enabled=!(disable_first && t<A+64);
      soft_resetn=!(reset_in_packet && t>=A+64 && t<A+96);
      c=t>=A && (t-A)%T==0 && (t-A)/T<n;
      v=t%8==0;
      if(v) begin serial=serial+1; di={tag,8'h55,tag,8'h22}; dq=serial; end
      request=c && v && enabled && soft_resetn && tx_valid && age>=32;
      if(!tx_valid || !soft_resetn) age=0;
      else if(age<32) age=age+1;
      @(posedge rf); #1;
      if(!soft_resetn) begin
        if(marker!==0 || pvalid!==0 || plast!==0) $fatal(1,"packet stayed active on soft reset");
        if(within_frame>0) begin
          aborted=aborted+1;
          $display("ABORTED id=%0d words=%0d t=%0d",id,within_frame,t);
          within_frame=0;
        end
      end else begin
        if(marker) begin
          if(!enabled || !pvalid || within_frame!=0) $fatal(1,"unexpected opening");
          opens=opens+1;
        end
        if(pvalid) begin
          if((^{pi,pq})===1'bx || pi[31:24]!==tag || pi[15:8]!==tag)
            $fatal(1,"wrong role or unknown I/Q at id=%0d t=%0d",id,t);
          if(within_frame==0 && !marker) $fatal(1,"IQ without new window");
          if(within_frame>0 && pq!==previous_q+32'd1)
            $fatal(1,"out of order Q at id=%0d t=%0d",id,t);
          previous_q=pq; within_frame=within_frame+1;
          if(!tx_valid) tail_words=tail_words+1;
          if(plast) begin
            if(within_frame!=WORDS) $fatal(1,"short packet TLAST");
            frames=frames+1; within_frame=0;
            $display("LAST_IQ id=%0d ordinal=%0d t=%0d word=%08h%08h",id,frames,t,pi,pq);
          end
        end
      end
    end
    @(negedge rf); request=0; v=0;
    repeat(16) @(negedge axi); reads=0;
    while(status[0]) begin
      if(seqnum!==total_seq+1 || {hi,lo}<=previous_stamp) $fatal(1,"epoch/seq changed across roles or soft reset");
      total_seq=total_seq+1; previous_stamp={hi,lo}; reads=reads+1;
      pop=1; @(negedge axi); pop=0; @(negedge axi);
    end
    if(reads!=opens || opens!=n-disable_first || frames!=opens-reset_in_packet ||
       aborted!=reset_in_packet || lost!==0 || within_frame!=0 || tail_words==0)
      $fatal(1,"lifecycle count mismatch id=%0d",id);
    $display("LIFECYCLE id=%0d opens=%0d full=%0d aborted=%0d after_fall=%0d last_seq=%0d lost=%0d",
             id,opens,frames,aborted,tail_words,total_seq,lost);
  endtask

  initial begin
    repeat(100) @(negedge rf); epoch_resetn=1; soft_resetn=1;
    repeat(100) @(negedge rf);
    exercise(1,16,8'h51,0,0);
    exercise(2,2,8'hc2,0,0);
    exercise(3,16,8'h51,0,0);
    exercise(4,2,8'hc2,1,0);
    exercise(5,2,8'h51,0,1);
    exercise(6,2,8'hc2,0,0);
    $display("PACKET_LIFECYCLE_END"); $finish;
  end
endmodule
