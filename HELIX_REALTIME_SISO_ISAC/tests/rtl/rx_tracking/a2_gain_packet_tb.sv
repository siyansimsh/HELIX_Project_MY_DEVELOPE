`timescale 1ps/1ps
// Compare the actual data presented to OFDM at each valid paired word.
// 0/1 use the original packet_sync, 2/3/4 use the conservative A2 RAM.
module a2_gain_packet_tb;
    reg clk=0, rstn=0, tx=0, paired=0, c=0;
    always begin #2034 clk=1; #2035 clk=0; end
    reg [63:0] input_iq[5];
    wire [31:0] i_out[5],q_out[5];
    wire marker[5],valid[5],last[5];
    for(genvar k=0;k<5;k++) begin: lane
`define STREAM_PORTS .aclk(clk),.aresetn(rstn),.syncIn(c),.delayIn(14'd10392),.slotLength(16'd15472), \
            .s00_axis_tdata(input_iq[k][63:32]),.s01_axis_tdata(input_iq[k][31:0]), \
            .s00_axis_tvalid(paired),.s01_axis_tvalid(paired),.s00_axis_tkeep(4'hf),.s01_axis_tkeep(4'hf), \
            .s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),.m00_axis_tready(1'b1),.m01_axis_tready(1'b1), \
            .m00_axis_tdata(i_out[k]),.m01_axis_tdata(q_out[k]),.m00_axis_tvalid(valid[k]), \
            .m00_axis_tlast(last[k]),.syncOut(marker[k])
        if(k<2) begin
            packet_sync packet(`STREAM_PORTS);
        end else begin
            a2_packet_sync packet(`STREAM_PORTS,.epoch_resetn(rstn),.rx_enable(1'b1),.tx_valid(tx),
                .tracking_enable(1'b1),.tracking_k(2'd1));
        end
`undef STREAM_PORTS
    end
    integer src,out,when_tick,v,detector,tick,cycles,rise,fall,window[5],word_index[5];
    reg [63:0] sample[5];
    task get_row;
        if($fscanf(src,"%d %d %d %h %h %h %h %h",when_tick,v,detector,sample[0],sample[1],
                   sample[2],sample[3],sample[4])!=8) begin
            if(!$feof(src)) $fatal(1,"bad packet input");
            when_tick=-1;
        end
    endtask
    initial begin
        if(!$value$plusargs("CYCLES=%d",cycles)||!$value$plusargs("RISE=%d",rise)||!$value$plusargs("FALL=%d",fall))
            $fatal(1,"missing envelope");
        src=$fopen("ram_input.txt","r");out=$fopen("packet_words.tsv","w");
        if(!src||!out)$fatal(1,"packet files");
        for(integer k=0;k<5;k++) begin window[k]=-1;word_index[k]=0;input_iq[k]=0;end
        get_row();repeat(32)@(negedge clk);rstn=1;
        for(tick=0;tick<cycles;tick++) begin
            tx=tick>=rise && tick<fall;paired=0;c=0;
            if(tick==when_tick) begin
                paired=v;c=detector;
                for(integer k=0;k<5;k++) input_iq[k]=sample[k];
                get_row();
            end
            @(posedge clk);
            for(integer k=0;k<5;k++) begin
                if(marker[k]) begin
                    if(!valid[k] || word_index[k]!=0) $fatal(1,"unaligned marker");
                    window[k]++;
                end
                if(valid[k]) begin
                    if(window[k]<0 || (^{i_out[k],q_out[k]})===1'bx) $fatal(1,"invalid packet IQ");
                    $fdisplay(out,"%0d %0d %0d %0d %08h%08h",k,window[k],word_index[k],tick,i_out[k],q_out[k]);
                    word_index[k]++;
                    if(last[k]) begin
                        if(word_index[k]!=15472) $fatal(1,"short packet");
                        word_index[k]=0;
                    end
                end
            end
            @(negedge clk);
        end
        for(integer k=0;k<5;k++) if(window[k]!=1 || word_index[k]!=0) $fatal(1,"incomplete packet captures");
        $fclose(src);$fclose(out);$display("GAIN_PACKET_END lanes=5 windows=2 words_per_window=15472");$finish;
    end
endmodule
