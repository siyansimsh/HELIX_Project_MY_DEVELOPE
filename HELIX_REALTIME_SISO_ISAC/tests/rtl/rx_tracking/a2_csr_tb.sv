`timescale 1ps/1ps
module a2_csr_tb;
    reg axi=0,rf=0,axi_resetn=0,epoch_resetn=0,gate=0,idle=1,win=0;
    always #5000 axi=~axi;
    always begin #2034 rf=1; #2035 rf=0; end
    reg [11:0] addr=0;
    reg [31:0] data=0;
    reg [3:0] strobe=15;
    reg aw=0,w=0,ar=0;
    wire awr,wr,b,arr,r,pop,credit_rf,credit,credit_sample;
    wire [1:0] br,rr;
    wire [31:0] rd,lane0,lane1,status,seq,lo,hi,lost,count_axi,offset_axi;
    wire [8:0] state_axi;
    wire [2:0] applied;
    wire [13:0] delay_rf;
    wire [16:0] profile_rf;
    wire [19:0] stable;
    wire [19:0] launched={lane1[5:0],lane0[13:0]};
    wire [8:0] state_rf={1'b0,3'b001,2'b01,applied};
    reg [31:0] pattern=32'h01234567;
    always @(posedge rf) pattern<=pattern+32'h00010001;
    wire [31:0] offset_rf=pattern^32'h69969669;
    SSB_AXI_LITE bus(.s_axi_aclk(axi),.s_axi_aresetn(axi_resetn),.s_axi_awaddr(addr),.s_axi_awprot(3'b0),
        .s_axi_awvalid(aw),.s_axi_awready(awr),.s_axi_wdata(data),.s_axi_wstrb(strobe),.s_axi_wvalid(w),
        .s_axi_wready(wr),.s_axi_bvalid(b),.s_axi_bready(1'b1),.s_axi_bresp(br),.s_axi_araddr(addr),
        .s_axi_arprot(3'b0),.s_axi_arvalid(ar),.s_axi_arready(arr),.s_axi_rdata(rd),.s_axi_rvalid(r),
        .s_axi_rready(1'b1),.s_axi_rresp(rr),.meta_status(status),.head_seq(seq),.head_lo(lo),.head_hi(hi),
        .lost32(lost),.pop(pop),.r0(lane0),.r1(lane1),.track_state_axi(state_axi),.track_count_axi(count_axi),
        .track_offset_axi(offset_axi),.credit(credit),.credit_sample(credit_sample));
    for(genvar i=0;i<20;i++) begin: lanes
        vt_single_sync #(.STAGES(2),.STARTUP_VALUE(1'b0)) sync(.clk(rf),.port_i(launched[i]),.port_o(stable[i]));
    end
    a2_config_sink sink(.clk(rf),.tx_valid(gate),.packet_idle(idle),.carrier(stable),.credit(credit_rf),
        .delay_rf(delay_rf),.profile_rf(profile_rf),.applied_cfg(applied));
    a2_rx_records fifo(.rf(rf),.axi(axi),.resetn(epoch_resetn),.window_open(win),.pop(pop),.state_rf(state_rf),
        .count_rf(pattern),.offset_rf(offset_rf),.credit_rf(credit_rf),.credit_axi(credit),.credit_sample(credit_sample),
        .state_axi(state_axi),.count_axi(count_axi),.offset_axi(offset_axi),.status(status),.seq(seq),
        .lo(lo),.hi(hi),.lost_axi(lost));
    integer checks=0,pops=0,frames=0,rf_edge_checks=0;
    reg [13:0] shadow0=0,d0a=0,d0b=0;
    reg [16:0] shadow1=0,d1a=0,d1b=0;
    reg compare_legacy=0;
    // The reference samples a legacy CSR directly through two RF flops,
    // starting at the AXI acceptance edge, as in the frozen wrapper.
    always @(posedge axi) begin
        reg [31:0] merged;
        if(!axi_resetn) begin shadow0<=0;shadow1<=0;end
        else if(aw && w && awr && wr && (addr==0 || addr==4)) begin
            merged=addr==0?shadow0:shadow1;
            for(integer j=0;j<4;j++) if(strobe[j]) merged[j*8+:8]=data[j*8+:8];
            if(addr==0) shadow0<=merged[13:0];else shadow1<=merged[16:0];
        end
        if(pop) pops++;
    end
    always @(posedge rf) begin d0a<=shadow0;d0b<=d0a;d1a<=shadow1;d1b<=d1a;end
    always @(negedge rf) if(compare_legacy) begin
        if({d0b,d1b}!=={delay_rf,profile_rf}) $fatal(1,"legacy RF CSR effective edge");
        rf_edge_checks++;
    end
    always @(negedge axi) if(count_axi!=0) begin
        if((count_axi^offset_axi)!==32'h69969669) $fatal(1,"noncoherent snapshot");
        frames++;
    end
    task write_word(input int a,input logic [31:0] v,input logic [3:0] bytes=15);
        @(negedge axi);addr=a;data=v;strobe=bytes;aw=1;w=1;
        do @(posedge axi);while(!awr || !wr);
        @(negedge axi);aw=0;w=0;
        do @(posedge axi);while(!b);
        if(br!==0) $fatal(1,"BRESP");
    endtask
    task read_word(input int a,output logic [31:0] v);
        @(negedge axi);addr=a;ar=1;
        do @(posedge axi);while(!arr);
        @(negedge axi);ar=0;
        do @(posedge axi);while(!r);
        if(rr!==0) $fatal(1,"RRESP");
        v=rd;
    endtask
    task expect_word(input int a,input logic [31:0] v);
        logic [31:0] observed;
        read_word(a,observed);
        if(observed!==v)$fatal(1,"read %03x = %08x expected %08x",a,observed,v);
        checks++;
    endtask
    task settle;
        repeat(190) @(negedge axi);
    endtask
    logic [31:0] lost_count;
    integer kept;
    initial begin
        repeat(20) @(negedge axi);axi_resetn=1;epoch_resetn=1;settle();
        expect_word('h28,2);expect_word('h2c,'h2a);expect_word('h128,0);
        compare_legacy=1;
        write_word(0,10392);write_word(4,30945);write_word(8,'h11223344);
        write_word(12,'h55667788);write_word(0,'h12340000,12);write_word(4,'hff000000,8);
        expect_word(0,'h12342898);expect_word(4,'hff0078e1);
        expect_word(8,'h11223344);expect_word(12,'h55667788);
        write_word('h128,7);write_word('h28,7,2);expect_word('h28,2);
        write_word('h28,3);settle();expect_word('h2c,'h2b);
        gate=1;idle=0;write_word('h28,6);expect_word('h28,6);settle();expect_word('h2c,'h2b);
        gate=0;settle();expect_word('h2c,'h2b);idle=1;settle();expect_word('h2c,'h2e);
        write_word('h28,7);write_word(4,16);settle();expect_word('h2c,'h2e);
        write_word(4,30945);settle();expect_word('h2c,'h2f);
        write_word(0,16380);settle();expect_word('h2c,'h2e);
        write_word(0,10392);settle();expect_word('h2c,'h2f);
        // Reset at multiple points in a pending write's outbound/credit cycle.
        for(integer k=0;k<9;k++) begin
            write_word(0,100+k);repeat(k+1) @(negedge axi);
            compare_legacy=0;axi_resetn=0;repeat(2) @(negedge axi);axi_resetn=1;
            write_word(0,10392);write_word(4,30945);settle();
            expect_word(0,10392);expect_word(4,30945);expect_word('h28,2);expect_word('h2c,'h2a);
            compare_legacy=1;
        end
        expect_word('h10,0);
        repeat(300) begin @(negedge rf);win=1;@(negedge rf);win=0;end
        settle();read_word('h24,lost_count);kept=300-lost_count;
        if(kept<255 || kept>258) $fatal(1,"FIFO capacity");
        write_word('h120,1);write_word('h20,1,2);expect_word('h14,1);
        for(integer j=1;j<=kept;j++) begin expect_word('h14,j);write_word('h20,1,1);end
        expect_word('h10,0);expect_word('h24,lost_count);
        if(pops!=kept || !frames || !rf_edge_checks) $fatal(1,"coverage");
        $display("A2_CSR_END checks=%0d RF_edges=%0d snapshot_checks=%0d kept=%0d lost=%0d resets=9",checks,rf_edge_checks,frames,kept,lost_count);
        $finish;
    end
    initial begin #500000000; $fatal(1,"AXI or command credit timeout"); end
endmodule
