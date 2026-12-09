`timescale 1ps/1ps
// The actual board SSB wrapper, including AXI, TX clock sample, packet RAM and FIFO.
// The only behavioral channel is the externally supplied ADC vector.
module a2_wrapper_tb;
    integer half_period=2034,other_half=2035;
    reg rf=0,tx=0,axi=0,epoch=0,axi_resetn=0,rst=0;
    initial begin
        if($test$plusargs("HISTORIC")) begin half_period=2000;other_half=2000;end
        forever begin #(half_period) rf=1;#(other_half) rf=0;end
    end
    initial begin #700;forever begin #(half_period) tx=1;#(other_half) tx=0;end end
    always #5000 axi=~axi;
    integer tick=-1,rise,fall,mode,delay_words,n,cycles,fd,grid,log,reads=0,opens=0,finishes=0,words=0,grids=0,fft_beats=0;
    reg [31:0] di=0,dq=0,control=800,latch_i=0,latch_q=0;
    wire [31:0] ai,aq,wi,wq,pi,pq,gi,gq;
    wire [15:0] fi,fq;
    wire fv,pair,raw_c,opened,valid,last,gv,gl;
    wire source_valid=tick>=rise && tick<fall;
    reg [11:0] addr=0;reg [31:0] data=0;reg aw=0,w=0,ar=0;
    wire awr,wr,b,arr,r;wire [1:0] br,rr;wire [31:0] rd;
    integer gain_trace,previous_gain=256;
    reg [11:0] effective_gain;
    automatic_gain_control_v1_0 agc(.aclk(rf),.aresetn(rst),.axi_resetn(rst),
        .slot_detected(opened),.slot_finished(last),.s00_axis_tdata(di),.s01_axis_tdata(dq),
        .m00_axis_tdata(ai),.m01_axis_tdata(aq));
    reg historic=0;
    always @(posedge rf) begin latch_i<=ai;latch_q<=aq;end
    agc_front front(rf,!rst,historic?ai:latch_i,historic?aq:latch_q,fi,fq,fv,wi,wq,pair);
    SSB_TOP_v2_wrp #(.C_S00_AXI_ADDR_WIDTH(12)) ssb(
        .s00_axi_aclk(axi),.s00_axi_aresetn(axi_resetn),.s00_axi_awaddr(addr),.s00_axi_awprot(3'b0),
        .s00_axi_awvalid(aw),.s00_axi_awready(awr),.s00_axi_wdata(data),.s00_axi_wstrb(4'hf),
        .s00_axi_wvalid(w),.s00_axi_wready(wr),.s00_axi_bvalid(b),.s00_axi_bready(1'b1),.s00_axi_bresp(br),
        .s00_axi_araddr(addr),.s00_axi_arprot(3'b0),.s00_axi_arvalid(ar),.s00_axi_arready(arr),
        .s00_axi_rdata(rd),.s00_axi_rvalid(r),.s00_axi_rready(1'b1),.s00_axi_rresp(rr),
        .tx_clock(tx),.tx_stream_valid(source_valid),.rx_capture_enable(1'b1),.epoch_resetn(epoch),
        .s00_axis_aclk(rf),.s00_axis_aresetn(rst),.s01_axis_aclk(rf),.s01_axis_aresetn(rst),
        .s02_axis_aclk(rf),.s02_axis_aresetn(rst),.s03_axis_aclk(rf),.s03_axis_aresetn(rst),
        .m00_axis_aclk(rf),.m00_axis_aresetn(rst),.m01_axis_aclk(rf),.m01_axis_aresetn(rst),
        .s00_axis_tdata(fi),.s01_axis_tdata(fq),.s00_axis_tvalid(fv),.s01_axis_tvalid(fv),
        .s00_axis_tkeep(2'h3),.s01_axis_tkeep(2'h3),.s00_axis_tlast(1'b0),.s01_axis_tlast(1'b0),
        .s02_axis_tdata(wi),.s03_axis_tdata(wq),.s02_axis_tvalid(pair),.s03_axis_tvalid(pair),
        .s02_axis_tkeep(4'hf),.s03_axis_tkeep(4'hf),.s02_axis_tlast(1'b0),.s03_axis_tlast(1'b0),
        .m00_axis_tready(1'b1),.m01_axis_tready(1'b1),.m00_axis_tdata(pi),.m01_axis_tdata(pq),
        .m00_axis_tvalid(valid),.m00_axis_tlast(last),.triggerIn_TEMP(1'b0),.triggerOut(opened),
        .pssenergyValidOut(raw_c));
    OFDM_demod_TOP_v3 demod(.clk(rf),.rstn(rst),.GlobalStart(1'b1),.dataIn_re(pi),.dataIn_im(pq),
        .validIn(valid),.triggerIn(pi[0]),.triggerIn_TEMP(pi[0]),.cpLengths({9'd144,9'd400}),
        .numOFDMSyms(7'd14),.nullFirst(12'd153),.nullLast(12'd1894),.dataOut_re(gi),.dataOut_im(gq),
        .validOut(gv),.lastOut(gl));
    task write_word(input int a,input int v);
        @(negedge axi);addr=a;data=v;aw=1;w=1;
        do @(posedge axi);while(!awr || !wr);@(negedge axi);aw=0;w=0;
        do @(posedge axi);while(!b);if(br!==0)$fatal(1,"BRESP");
    endtask
    task read_word(input int a,output logic [31:0] v);
        @(negedge axi);addr=a;ar=1;do @(posedge axi);while(!arr);@(negedge axi);ar=0;
        do @(posedge axi);while(!r);if(rr!==0)$fatal(1,"RRESP");v=rd;
    endtask
    logic [31:0] v,seq,lo,hi,cfg;
    logic [63:0] sample;
    initial begin
        historic=$test$plusargs("HISTORIC");
        if(!$value$plusargs("N=%d",n)||!$value$plusargs("RISE=%d",rise)||!$value$plusargs("FALL=%d",fall)||
           !$value$plusargs("CYCLES=%d",cycles)||!$value$plusargs("MODE=%d",mode)||!$value$plusargs("DELAY=%d",delay_words))
          $fatal(1,"missing parameters");
        fd=$fopen("adc.bin","rb");grid=$fopen("fft.hex","w");log=$fopen("events.tsv","w");
        gain_trace=$fopen("effective_gain.tsv","w");
        if(!fd||!grid||!log||!gain_trace)$fatal(1,"file");
        $fdisplay(gain_trace,"first_used_tick\told_q8\tnew_q8");
        force agc.control=control;
        repeat(32) @(negedge axi);axi_resetn=1;
        write_word(0,delay_words);write_word(4,30945);write_word('h28,2+mode);
        repeat(200) @(negedge axi);read_word('h2c,cfg);
        if(cfg[2:0]!==2+mode)$fatal(1,"applied cfg=%h",cfg);
        @(negedge rf);epoch=1;rst=1;
        for(tick=0;tick<cycles;tick++) begin
            if($fread(sample,fd)!=8)$fatal(1,"short adc");
            {di,dq}=sample;if(tick==256)control=32'h80000320;
            @(posedge rf);
            effective_gain=control[31] ? agc.gain_b1 : 12'd256;
            if((^effective_gain)===1'bx)$fatal(1,"unknown effective gain");
            if(effective_gain!=previous_gain) begin
                $fdisplay(gain_trace,"%0d\t%0d\t%0d",tick,previous_gain,effective_gain);
                previous_gain=effective_gain;
            end
            if(raw_c)$fdisplay(log,"DETECTOR %0d",tick);
            if(opened) begin
                if(!valid || pi[0]!==1 || pi[16]!==1 || opens!=finishes)$fatal(1,"overlap");
                opens++;$fdisplay(log,"AGC_START %0d %0d",tick,opens);
            end
            if(valid)words++;
            if(last)begin
                if(!valid || words!=15472 || finishes+1!=opens)$fatal(1,"packet end");
                finishes++;words=0;$fdisplay(log,"AGC_FINISH %0d %0d",tick,finishes);
            end
            if(gv)begin
                if((^{gi,gq})===1'bx)$fatal(1,"unknown grid word");
                $fdisplay(grid,"%08h%08h",gi,gq);fft_beats++;
                if(gl)begin
                    if(fft_beats!=12180)$fatal(1,"short FFT");
                    fft_beats=0;grids++;$fdisplay(log,"GRID %0d %0d",tick,grids);$fflush(log);
                end
            end
            @(negedge rf);
        end
        repeat(150) @(negedge axi);read_word('h10,v);
        while(v[0])begin
            read_word('h14,seq);read_word('h18,lo);read_word('h1c,hi);
            reads++;if(seq!=reads || reads>n)$fatal(1,"FIFO ID");
            $fdisplay(log,"FIFO %0d %0d",seq,{hi,lo});
            write_word('h20,1);read_word('h10,v);
        end
        read_word('h24,v);if(v!==0)$fatal(1,"FIFO lost");
        read_word('h30,v);$fdisplay(log,"COUNT %0d",v);
        read_word('h34,v);$fdisplay(log,"OFFSET %0d",v);
        if(opens!=n || finishes!=n || reads!=n || grids!=n || words || fft_beats)$fatal(1,"counts");
        $fclose(log);$fclose(grid);$fclose(gain_trace);
        $display("A2_WRAPPER_END N=%0d opens=%0d finished=%0d grids=%0d pops=%0d",n,opens,finishes,grids,reads);
        $finish;
    end
    initial begin #100000000;if(tick<0)$fatal(1,"AXI setup timeout");end
endmodule
