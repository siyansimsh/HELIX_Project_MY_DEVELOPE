`timescale 1ps/1ps
// Offline packet-RAM experiment. Data and C come from a matched P3PDUA
// frontend. Only testbench muxes select candidate packets. No project RTL.
module compare_packet_tb;
  localparam integer T=123776;
  reg rf=0, axi=0, resetn=0, v=0;
  always begin #2034 rf=1; #2035 rf=0; end
  always #3700 axi=~axi;
  reg [31:0] di=0,dq=0;
  reg [3:0] request=0,permit=0;
  wire [31:0] pi[4],pq[4],oi[4],oq[4],gi[2],gq[2],status[2],seqnum[2],lo[2],hi[2],lost[2];
  wire [3:0] marker,pvalid,plast,ov,om,ol;
  wire [1:0] gv,gl;
  reg [1:0] pop=0;
  for(genvar j=0;j<4;j=j+1) begin: paths
    localparam [13:0] delay_addr = 10392 + ((j==0) ? 0 : (j==3) ? 5 : 4);
    packet_sync packer(.aclk(rf),.aresetn(resetn),.syncIn(request[j]),.delayIn(delay_addr),.slotLength(16'd15472),
      .syncOut(marker[j]),.s00_axis_tdata(di),.s00_axis_tvalid(v),.s01_axis_tdata(dq),.s01_axis_tvalid(v),
      .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),
      .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tdata(pi[j]),.m01_axis_tdata(pq[j]),
      .m00_axis_tvalid(pvalid[j]),.m00_axis_tlast(plast[j]));
    assign ov[j]=permit[j] && pvalid[j];
    assign om[j]=permit[j] && marker[j];
    assign ol[j]=permit[j] && plast[j];
    assign oi[j]=ov[j] ? pi[j] : 32'b0;
    assign oq[j]=ov[j] ? pq[j] : 32'b0;
    if(j<2) begin: actual_demod
      OFDM_demod_TOP_v3 demod(.clk(rf),.rstn(resetn),.GlobalStart(1'b1),
        .dataIn_re(oi[j]),.dataIn_im(oq[j]),.validIn(ov[j]),.triggerIn(oi[j][0]),.triggerIn_TEMP(oi[j][0]),
        .cpLengths({9'd144,9'd400}),.numOFDMSyms(7'd14),.nullFirst(12'd153),.nullLast(12'd1894),
        .dataOut_re(gi[j]),.dataOut_im(gq[j]),.validOut(gv[j]),.lastOut(gl[j]));
      p1_rx_records fifo(.rf(rf),.axi(axi),.resetn(resetn),.window_open(om[j]),.pop(pop[j]),
        .status(status[j]),.seq(seqnum[j]),.lo(lo[j]),.hi(hi[j]),.lost_axi(lost[j]));
    end
  end

  integer cycle,total,file_in,next_t,next_v,next_raw,next_c,raw,c,scan,rise,fall,arrive,n;
  reg [31:0] next_i,next_q;
  integer source_raw=-1, anchor=-1, lead=-1, delayed=-1, rel, m, left_s,right_s,first_slot,last_slot;
  integer stamped[2], packet[4], fft[2];
  bit hit=0, confirmation, gate, release_ok, center_gate=0, gate_at_five=0;
  task automatic read_next;
    scan=$fscanf(file_in,"%d %d %h %h %d %d",next_t,next_v,next_i,next_q,next_raw,next_c);
    if(scan!=6) begin
      if(!$feof(file_in)) $fatal(1,"malformed front trace");
      next_t=-1;
    end
  endtask
  initial begin
    if(!$value$plusargs("CYCLES=%d",total) || !$value$plusargs("RISE=%d",rise) ||
       !$value$plusargs("FALL=%d",fall) || !$value$plusargs("DESC=%d",arrive) ||
       !$value$plusargs("COPIES=%d",n)) $fatal(1,"missing RX clock inputs");
    file_in=$fopen("front.tsv","r"); if(!file_in) $fatal(1,"missing trace");
    for(integer j=0;j<4;j=j+1) packet[j]=$fopen($sformatf("packet%0d.tsv",j),"w");
    for(integer j=0;j<2;j=j+1) begin fft[j]=$fopen($sformatf("fft%0d.tsv",j),"w"); stamped[j]=0; end
    read_next();
    repeat(32) @(negedge rf); resetn=1;
    for(cycle=0;cycle<total;cycle=cycle+1) begin
      di=0; dq=0; v=0; raw=0; c=0;
      if(next_t==cycle) begin di=next_i; dq=next_q; v=next_v; raw=next_raw; c=next_c; read_next(); end
      request=0; confirmation=0; gate=cycle>=rise && cycle<fall;
      if(raw && source_raw<0) begin source_raw=cycle; request[0]=1; end
      if(c) begin
        if(anchor<0) begin
          if(!gate || cycle-rise<32 || source_raw<0) $fatal(1,"acquisition");
          anchor=cycle; lead=anchor-source_raw; confirmation=1;
        end else delayed=cycle+32; // perturb only the real final PSS observation
      end
      if(cycle==delayed) confirmation=1;
      if(anchor>=0) begin
        rel=(cycle-anchor)%T;
        if(rel==0) begin center_gate=gate; gate_at_five=0; end
        if(rel==5) gate_at_five=gate && center_gate;
        if(rel==T-32) hit=0;
        if(confirmation) hit=1;
        // Pre-read a private packet; only a qualified output may reach the
        // first IQ beat, both embedded marker bits, demod and record FIFO.
        if(rel==T-lead) request[0]=1;
        if(rel==32-lead) request[1]=1;
        if(rel==32) begin
          release_ok=gate && hit;
          // The independent tail-witness trial distinguishes the two rules
          // near a falling edge. For this captured waveform assert equivalence.
          if(release_ok!=(gate_at_five && hit)) $fatal(1,"distinct tail decisions on matched waveform");
          request[2]=release_ok; request[3]=release_ok;
        end
      end
      if(marker[0]) begin
        m=cycle;
        left_s=(rise-5>arrive-10) ? rise-5 : arrive-10;
        right_s=(rise-2<arrive-3) ? rise-2 : arrive-3;
        first_slot=(m-right_s)/T; last_slot=(m-left_s)/T;
        permit[0]=gate && cycle>=arrive && m>=right_s && first_slot==last_slot && first_slot>=0 && first_slot<n;
      end
      if(marker[1]) begin
        permit[1]=release_ok && rel==32;
        if(permit[1]) $display("A2_RELEASE at=%0d logical=%0d current_C=%0d",cycle,cycle-32,confirmation);
      end
      permit[2]=1; permit[3]=1;
      @(posedge rf);
      for(integer j=0;j<4;j=j+1) begin
        if(ov[j]) $fdisplay(packet[j],"%0d %08h%08h %0d %0d",cycle,oi[j],oq[j],om[j],ol[j]);
        if(om[j]) begin
          if(!ov[j] || !oi[j][0] || !oi[j][16]) $fatal(1,"marker/IQ mismatch");
          $display("OPEN path=%0d at=%0d",j,cycle);
        end
      end
      for(integer j=0;j<2;j=j+1) begin
        if(om[j]) stamped[j]=stamped[j]+1;
        if(gv[j]) $fdisplay(fft[j],"%0d %08h%08h %0d",cycle,gi[j],gq[j],gl[j]);
      end
      @(negedge rf);
    end
    if(next_t>=0 || anchor<0 || lead<=0 || lead>=8) $fatal(1,"input/timing");
    repeat(16) @(negedge axi);
    for(integer j=0;j<2;j=j+1) begin
      for(integer k=0;k<stamped[j];k=k+1) begin
        if(!status[j][0] || seqnum[j]!=k+1) $fatal(1,"missing or reordered stamp");
        $display("TAIL_POP path=%0d seq=%0d tick=%0d",j,seqnum[j],{hi[j],lo[j]});
        pop[j]=1; @(negedge axi); pop[j]=0; @(negedge axi);
      end
      if(status[j][0] || lost[j]!==0) $fatal(1,"unmatched tail stamp");
    end
    $display("MATCHED_PACKET_COMPARISON_END anchor=%0d lead=%0d",anchor,lead); $finish;
  end
endmodule
