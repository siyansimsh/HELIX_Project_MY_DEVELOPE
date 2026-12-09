`timescale 1ps/1ps
// Replay exactly the archived, post-AGC input and compare both output buses
// with the original, older receiver at a fixed 32 RF clock delay.
module a2_frozen_front_tb;
    reg rf=0, rst=0, gate=0, candidate=0, paired=0;
    always begin #2034 rf=1; #2035 rf=0; end
    reg [31:0] di=0, dq=0;
    wire [31:0] pi, pq, gi, gq;
    wire marker, packet_valid, packet_last, fft_valid, fft_last;
    a2_packet_sync packet(.aclk(rf),.aresetn(rst),.epoch_resetn(rst),.rx_enable(1'b1),
        .tx_valid(gate),.tracking_enable(1'b1),.tracking_k(2'd1),.delayIn(14'd10392),
        .syncIn(candidate),.slotLength(16'd15472),.syncOut(marker),
        .s00_axis_tdata(di),.s01_axis_tdata(dq),.s00_axis_tvalid(paired),.s01_axis_tvalid(paired),
        .s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf),.s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),
        .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tdata(pi),.m01_axis_tdata(pq),
        .m00_axis_tvalid(packet_valid),.m00_axis_tlast(packet_last));
    OFDM_demod_TOP_v3 demod(.clk(rf),.rstn(rst),.GlobalStart(1'b1),.dataIn_re(pi),.dataIn_im(pq),
        .validIn(packet_valid),.triggerIn(pi[0]),.triggerIn_TEMP(pi[0]),.cpLengths({9'd144,9'd400}),
        .numOFDMSyms(7'd14),.nullFirst(12'd153),.nullLast(12'd1894),
        .dataOut_re(gi),.dataOut_im(gq),.validOut(fft_valid),.lastOut(fft_last));

    integer f_in,f_packet,f_fft,cycle,cycles,rise,fall;
    integer in_tick,in_valid,in_pss,in_marker,packet_tick,ref_marker,ref_last,fft_tick,ref_fft_last;
    integer packet_beats=0,fft_beats=0,packet_ends=0,fft_ends=0;
    reg [31:0] in_i,in_q;
    reg [63:0] ref_packet,ref_fft;
    task read_input;
        if($fscanf(f_in,"%d %d %h %h %d %d",in_tick,in_valid,in_i,in_q,in_pss,in_marker)!=6) begin
            if(!$feof(f_in)) $fatal(1,"damaged input");in_tick=-1;
        end
    endtask
    task read_packet;
        if($fscanf(f_packet,"%d %h %d %d",packet_tick,ref_packet,ref_marker,ref_last)!=4) begin
            if(!$feof(f_packet)) $fatal(1,"damaged packet oracle");packet_tick=-1;
        end
    endtask
    task read_fft;
        if($fscanf(f_fft,"%d %h %d",fft_tick,ref_fft,ref_fft_last)!=3) begin
            if(!$feof(f_fft)) $fatal(1,"damaged FFT oracle");fft_tick=-1;
        end
    endtask
    initial begin
        if(!$value$plusargs("CYCLES=%d",cycles)||!$value$plusargs("RISE=%d",rise)||!$value$plusargs("FALL=%d",fall))
            $fatal(1,"missing clock bounds");
        f_in=$fopen("front.tsv","r");f_packet=$fopen("packet.tsv","r");f_fft=$fopen("fft.tsv","r");
        if(!f_in || !f_packet || !f_fft) $fatal(1,"missing input or reference");
        read_input();read_packet();read_fft();
        repeat(32) @(negedge rf);rst=1;
        for(cycle=0;cycle<cycles;cycle++) begin
            di=0;dq=0;candidate=0;paired=0;gate=cycle>=rise && cycle<fall;
            if(cycle==in_tick) begin di=in_i;dq=in_q;candidate=in_pss;paired=in_valid;read_input();end
            @(posedge rf);
            if(packet_tick>=0 && cycle==packet_tick+32) begin
                if({packet_valid,marker,packet_last,pi,pq}!=={1'b1,ref_marker[0],ref_last[0],ref_packet})
                    $fatal(1,"packet mismatch at RF tick %0d",cycle);
                packet_beats++;packet_ends+=ref_last;read_packet();
            end else if({packet_valid,marker,packet_last}!==0) $fatal(1,"extra packet beat at %0d",cycle);
            if(fft_tick>=0 && cycle==fft_tick+32) begin
                if({fft_valid,fft_last,gi,gq}!=={1'b1,ref_fft_last[0],ref_fft})
                    $fatal(1,"FFT mismatch at RF tick %0d",cycle);
                fft_beats++;fft_ends+=ref_fft_last;read_fft();
            end else if(fft_valid===1'b1) $fatal(1,"extra FFT beat at %0d",cycle);
            @(negedge rf);
        end
        if(in_tick>=0 || packet_tick>=0 || fft_tick>=0 || packet_beats!=30944 || fft_beats!=24360 ||
           packet_ends!=2 || fft_ends!=2) $fatal(1,"incomplete reference or data");
        $display("FROZEN_END packet=%0d fft=%0d grid=%0d offset=32",packet_beats,fft_beats,fft_ends);
        $finish;
    end
endmodule
