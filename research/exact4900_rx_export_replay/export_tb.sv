`timescale 1ps/1fs
`include "run_config.vh"

// Simulation-only AXI-Lite bus master. It replaces the CPU/bus transaction source,
// not the production AXI register banks, FIFOs, route or fragmenter RTL.
module axil_probe_master(input wire clk, input wire resetn,
    output reg [31:0] awaddr=0, output wire [2:0] awprot,
    output reg awvalid=0, input wire awready,
    output reg [31:0] wdata=0, output wire [3:0] wstrb,
    output reg wvalid=0, input wire wready,
    input wire [1:0] bresp, input wire bvalid, output reg bready=0,
    output reg [31:0] araddr=0, output wire [2:0] arprot,
    output reg arvalid=0, input wire arready,
    input wire [31:0] rdata, input wire [1:0] rresp,
    input wire rvalid, output reg rready=0);
    assign awprot=0; assign arprot=0; assign wstrb=4'hf;
    task automatic write_reg(input [31:0] address, input [31:0] value);
        integer n; reg adone,wdone,bdone;
        begin
            adone=0; wdone=0; bdone=0; n=0;
            @(negedge clk); awaddr=address; wdata=value;
            awvalid=1; wvalid=1; bready=1;
            while (!bdone && n<1000) begin
                @(posedge clk); n=n+1;
                if (awvalid && awready) adone=1;
                if (wvalid && wready) wdone=1;
                if (bready && bvalid) begin
                    if (bresp!==0) $fatal(1,"AXI BRESP address=%h",address);
                    bdone=1;
                end
                @(negedge clk);
                if(adone) awvalid=0;
                if(wdone) wvalid=0;
            end
            bready=0;
            if(!bdone || !adone || !wdone) $fatal(1,"AXI write timeout address=%h",address);
            $display("AXI_WRITE %m time_ps=%0t address=%h data=%h",$time,address,value);
        end
    endtask
    task automatic check_reg(input [31:0] address, input [31:0] expected);
        integer n; reg adone,rdone;
        begin
            adone=0; rdone=0; n=0;
            @(negedge clk); araddr=address; arvalid=1; rready=1;
            while(!rdone && n<1000) begin
                @(posedge clk); n=n+1;
                if(arvalid && arready) adone=1;
                if(rready && rvalid) begin
                    if(rresp!==0 || rdata!==expected)
                        $fatal(1,"AXI read mismatch %m address=%h expected=%h actual=%h",address,expected,rdata);
                    rdone=1;
                end
                @(negedge clk); if(adone) arvalid=0;
            end
            rready=0;
            if(!rdone) $fatal(1,"AXI read timeout address=%h",address);
        end
    endtask
endmodule

module export_tb;
    reg rf_clk=0,udp_clk=0,ctrl_clk=0;
    always #2034.5 rf_clk=~rf_clk; // exact prior fixture's 4069 ps period
    always #3200 udp_clk=~udp_clk; // source UDP 156.25 MHz
    always #5000 ctrl_clk=~ctrl_clk; // CPU AXI agent timing, not a CPU model
    reg cold_resetn=0;
    reg fixture_reset=1,fixture_valid=0,fixture_last=0;
    reg [63:0] fixture_data=64'hxxxxxxxxxxxxxxxx;
    integer cycle=0,phase=0,target_cycle=0;
    wire rf_resetn=cold_resetn && !fixture_reset;
    // Replay is already at the RX reset/OFDM-output boundary. Functional reset
    // distribution is explicit; this is not a GPIO synchronizer/metastability test.
    wire export_resetn=cold_resetn && !fixture_reset;
    wire [31:0] route_awaddr,route_wdata,route_araddr,route_rdata;
    wire [2:0] route_awprot,route_arprot;
    wire [3:0] route_wstrb;
    wire [1:0] route_bresp,route_rresp;
    wire route_awvalid,route_awready,route_wvalid,route_wready,route_bvalid,route_bready;
    wire route_arvalid,route_arready,route_rvalid,route_rready;
    wire [31:0] buf_awaddr,buf_wdata,buf_araddr,buf_rdata;
    wire [2:0] buf_awprot,buf_arprot;
    wire [3:0] buf_wstrb;
    wire [1:0] buf_bresp,buf_rresp;
    wire buf_awvalid,buf_awready,buf_wvalid,buf_wready,buf_bvalid,buf_bready;
    wire buf_arvalid,buf_arready,buf_rvalid,buf_rready;
    wire [31:0] sm_awaddr,sm_wdata,sm_araddr,sm_rdata;
    wire [2:0] sm_awprot,sm_arprot;
    wire [3:0] sm_wstrb;
    wire [1:0] sm_bresp,sm_rresp;
    wire sm_awvalid,sm_awready,sm_wvalid,sm_wready,sm_bvalid,sm_bready;
    wire sm_arvalid,sm_arready,sm_rvalid,sm_rready;

`define AXIL_MASTER(P,C) \
    axil_probe_master P``_master(.clk(C),.resetn(cold_resetn), \
    .awaddr(P``_awaddr),.awprot(P``_awprot),.awvalid(P``_awvalid),.awready(P``_awready), \
    .wdata(P``_wdata),.wstrb(P``_wstrb),.wvalid(P``_wvalid),.wready(P``_wready), \
    .bresp(P``_bresp),.bvalid(P``_bvalid),.bready(P``_bready), \
    .araddr(P``_araddr),.arprot(P``_arprot),.arvalid(P``_arvalid),.arready(P``_arready), \
    .rdata(P``_rdata),.rresp(P``_rresp),.rvalid(P``_rvalid),.rready(P``_rready));
    `AXIL_MASTER(route,ctrl_clk)
    `AXIL_MASTER(buf,ctrl_clk)
    `AXIL_MASTER(sm,udp_clk)
`undef AXIL_MASTER

    wire lane0_ready,lane1_ready;
    wire [63:0] routed_data,buffer_data,export_data;
    wire routed_valid,routed_last,routed_ready;
    wire buffer_valid,buffer_last,buffer_ready;
    wire export_valid,export_last,export_user;
    wire export_ready=1'b1; // fixed MAC-ready fixture, identical in the A/B pair
    wire rx_init,tx_init,slot_recv,tx_rst_out,rx_rst_out;

    rx_route_bd_wrapper route_dut(
        .rf_aclk(rf_clk),.aresetn(rf_resetn),.ctrl_aclk(ctrl_clk),.ctrl_aresetn(cold_resetn),
        .s0_tdata(fixture_data[31:0]),.s0_tvalid(fixture_valid),.s0_tlast(fixture_last),.s0_tready(lane0_ready),
        .s1_tdata(fixture_data[63:32]),.s1_tvalid(fixture_valid),.s1_tlast(fixture_last),.s1_tready(lane1_ready),
        .m0_tdata(routed_data),.m0_tvalid(routed_valid),.m0_tlast(routed_last),.m0_tready(routed_ready),
        // Generated vendor switch control interface omits PROT and WSTRB.
        .s_axi_ctrl_awaddr(route_awaddr[6:0]),
        .s_axi_ctrl_awvalid(route_awvalid),.s_axi_ctrl_awready(route_awready),
        .s_axi_ctrl_wdata(route_wdata),
        .s_axi_ctrl_wvalid(route_wvalid),.s_axi_ctrl_wready(route_wready),
        .s_axi_ctrl_bresp(route_bresp),.s_axi_ctrl_bvalid(route_bvalid),.s_axi_ctrl_bready(route_bready),
        .s_axi_ctrl_araddr(route_araddr[6:0]),
        .s_axi_ctrl_arvalid(route_arvalid),.s_axi_ctrl_arready(route_arready),
        .s_axi_ctrl_rdata(route_rdata),.s_axi_ctrl_rresp(route_rresp),
        .s_axi_ctrl_rvalid(route_rvalid),.s_axi_ctrl_rready(route_rready));

    rx_controlled_buffer_v1_0 #(.FIFO_DEPTH(32768)) buffer_dut(
        .aclk(rf_clk),.arst(rf_resetn),.axi_lite_clk(ctrl_clk),.axi_lite_arst(cold_resetn),
        .s00_axi_awaddr(buf_awaddr[3:0]),.s00_axi_awprot(buf_awprot),
        .s00_axi_awvalid(buf_awvalid),.s00_axi_awready(buf_awready),
        .s00_axi_wdata(buf_wdata),.s00_axi_wstrb(buf_wstrb),
        .s00_axi_wvalid(buf_wvalid),.s00_axi_wready(buf_wready),
        .s00_axi_bresp(buf_bresp),.s00_axi_bvalid(buf_bvalid),.s00_axi_bready(buf_bready),
        .s00_axi_araddr(buf_araddr[3:0]),.s00_axi_arprot(buf_arprot),
        .s00_axi_arvalid(buf_arvalid),.s00_axi_arready(buf_arready),
        .s00_axi_rdata(buf_rdata),.s00_axi_rresp(buf_rresp),
        .s00_axi_rvalid(buf_rvalid),.s00_axi_rready(buf_rready),
        .s00_axis_tdata(routed_data),.s00_axis_tvalid(routed_valid),.s00_axis_tlast(routed_last),.s00_axis_tready(routed_ready),
        .m00_axis_tdata(buffer_data),.m00_axis_tvalid(buffer_valid),.m00_axis_tlast(buffer_last),.m00_axis_tready(buffer_ready));

    stream_manager_top stream_dut(
        .udp_aclk(udp_clk),.udp_aresetn(cold_resetn),.rf_aclk(rf_clk),.rf_aresetn(rf_resetn),
        .s00_axi_awaddr(sm_awaddr[4:0]),.s00_axi_awprot(sm_awprot),
        .s00_axi_awvalid(sm_awvalid),.s00_axi_awready(sm_awready),
        .s00_axi_wdata(sm_wdata),.s00_axi_wstrb(sm_wstrb),
        .s00_axi_wvalid(sm_wvalid),.s00_axi_wready(sm_wready),
        .s00_axi_bresp(sm_bresp),.s00_axi_bvalid(sm_bvalid),.s00_axi_bready(sm_bready),
        .s00_axi_araddr(sm_araddr[4:0]),.s00_axi_arprot(sm_arprot),
        .s00_axi_arvalid(sm_arvalid),.s00_axi_arready(sm_arready),
        .s00_axi_rdata(sm_rdata),.s00_axi_rresp(sm_rresp),
        .s00_axi_rvalid(sm_rvalid),.s00_axi_rready(sm_rready),
        .s00_udp_axis_tdata(64'b0),.s00_udp_axis_tvalid(1'b0),.s00_udp_axis_tlast(1'b0),.s00_udp_axis_tready(),
        .s01_rf_axis_tdata(buffer_data),.s01_rf_axis_tvalid(buffer_valid),.s01_rf_axis_tlast(buffer_last),.s01_rf_axis_tready(buffer_ready),
        .m00_udp_axis_tdata(export_data),.m00_udp_axis_tvalid(export_valid),.m00_udp_axis_tlast(export_last),
        .m00_udp_axis_tready(export_ready),.m00_udp_axis_tuser(export_user),
        .m01_rf_axis_tdata(),.m01_rf_axis_tvalid(),.m01_rf_axis_tlast(),.m01_rf_axis_tready(1'b1),.m01_rf_axis_tuser(),
        .tx_init(tx_init),.rx_init(rx_init),.slot_recv(slot_recv),.tx_rst_out(tx_rst_out),.rx_rst_out(rx_rst_out),
        .tx_arst_in(export_resetn),.rx_arst_in(export_resetn),.side_info_completed(1'b0));

    integer trace_fd,state_fd,receipt_fd,input_fd,rc,n;
    integer input_c,input_phase,input_target,input_reset,input_valid,input_last;
    reg [63:0] input_data;
    reg initialized=0,recording=0,arm_finished=0;
    integer udp_cycle=0;
    task automatic row(input string domain_name,input integer cyc,input string stage_name,
        input reg rst,input reg v,input reg r,input reg last,input [63:0] data);
        $fdisplay(trace_fd,"%s,%0d,%0d,%0d,%0d,%b,%s,%b,%b,%b,ff,%016h",
            domain_name,cyc,$time,phase,target_cycle,rst,stage_name,v,r,last,data);
    endtask

    initial begin
        trace_fd=$fopen(`TRACE_PATH,"w");
        state_fd=$fopen(`STATE_PATH,"w");
        if(!trace_fd || !state_fd) $fatal(1,"cannot create traces");
        $fdisplay(trace_fd,"domain,cycle,time_ps,phase,target_cycle,reset,stage,valid,ready,last,keep,data");
        $fdisplay(state_fd,"cycle,time_ps,phase,target_cycle,reset,buffer_count0,buffer_count1,buffer_count_reg,buffer_full,buffer_wr_en,buffer_fifo_ready,rx_init,rx_init_s,control,fragment_state,transfer_count,mss_count,trigger_r,trigger_edge");
        repeat(64) @(negedge ctrl_clk);
        cold_resetn=1;
        repeat(64) @(negedge ctrl_clk);
        // Exact current RX7.2x route, dynamic-buffer threshold, MSS/IFG units.
        route_master.write_reg(0,0);
        route_master.write_reg('h40,0);
        route_master.write_reg('h44,1);
        for(n=2;n<8;n=n+1) route_master.write_reg('h40+4*n,32'h80000000);
        route_master.write_reg('h60,2);
        route_master.write_reg('h64,3);
        route_master.write_reg(0,2);
        route_master.check_reg('h60,2);
        route_master.check_reg('h64,3);
        buf_master.write_reg(0,'hd06c);
        buf_master.check_reg(0,'hd06c);
        sm_master.write_reg(0,0);
        sm_master.write_reg(4,1024);
        sm_master.write_reg(8,102);
        sm_master.write_reg(12,12180);
        sm_master.check_reg(4,1024);
        sm_master.check_reg(8,102);
        sm_master.check_reg(12,12180);
        initialized=1;
    end

    initial begin
        wait(initialized);
        wait(cycle>=`ARM_CYCLE);
        sm_master.write_reg(0,0);
        #1000000; // firmware's usleep(1); AXI agent also has explicit bus latency
        sm_master.write_reg(12,12180);
        $display("MODEL_ACK_BEFORE_TRIGGER time_ps=%0t",$time);
        sm_master.write_reg(0,32'h80000000);
        arm_finished=1;
    end

    initial begin
        wait(initialized);
        input_fd=$fopen(`INPUT_PATH,"r");
        if(!input_fd) $fatal(1,"cannot open fixed fixture");
        while(!$feof(input_fd)) begin
            rc=$fscanf(input_fd,"%d %d %d %d %d %d %h\n",input_c,input_phase,input_target,input_reset,input_valid,input_last,input_data);
            if(rc!=7) $fatal(1,"fixture parse rc=%0d",rc);
            @(negedge rf_clk);
            if(input_c!=cycle+1) $fatal(1,"fixture cycle discontinuity");
            cycle=input_c; phase=input_phase; target_cycle=input_target;
            fixture_reset=input_reset; fixture_valid=input_valid; fixture_last=input_last; fixture_data=input_data;
            recording=1;
        end
        @(negedge rf_clk); recording=0;
        if(cycle!=653144 || !arm_finished) $fatal(1,"incomplete replay");
        $fclose(input_fd); $fclose(trace_fd); $fclose(state_fd);
        receipt_fd=$fopen(`RECEIPT_PATH,"w");
        $fdisplay(receipt_fd,"status=COMPLETE\ncycles=%0d\narm_cycle=%0d\nfunctional_pass=ANALYZER_REQUIRED",cycle,`ARM_CYCLE);
        $fclose(receipt_fd);
        $finish;
    end
    always @(posedge rf_clk) if(recording) begin
        row("rf",cycle,"grid_in",!rf_resetn,fixture_valid,lane0_ready&&lane1_ready,fixture_last,fixture_data);
        row("rf",cycle,"route_out",!rf_resetn,routed_valid,routed_ready,routed_last,routed_data);
        row("rf",cycle,"buffer_out",!rf_resetn,buffer_valid,buffer_ready,buffer_last,buffer_data);
        row("rf",cycle,"cdc_in",!stream_dut.rx_arst_in_s,stream_dut.rf_tvalid,stream_dut.rf_tready,buffer_last,buffer_data);
        if(cycle%64==0 || fixture_valid || fixture_reset)
            $fdisplay(state_fd,"%0d,%0d,%0d,%0d,%b,%0d,%0d,%0d,%b,%b,%b,%b,%b,%h,%0d,%0d,%0d,%b,%b",
                cycle,$time,phase,target_cycle,!rf_resetn,buffer_dut.fifo_count_0,buffer_dut.fifo_count_1,
                buffer_dut.fifo_count0_reg,buffer_dut.fifo_full,buffer_dut.wr_en,buffer_dut.fifo_ready,
                rx_init,stream_dut.rx_init_s,stream_dut.control_o,stream_dut.packet_fragmentation_RX.state_w,
                stream_dut.packet_fragmentation_RX.transfer_size_count,stream_dut.packet_fragmentation_RX.mss_count,
                stream_dut.packet_fragmentation_RX.trigger_r,stream_dut.packet_fragmentation_RX.trigger_rising_edge);
    end
    always @(posedge udp_clk) begin
        udp_cycle=udp_cycle+1;
        if(recording) begin
            row("udp",udp_cycle,"cdc_out",!export_resetn,stream_dut.rx2udp_tvalid,stream_dut.rx2udp_tready,stream_dut.rx2udp_tlast,stream_dut.rx2udp_tdata);
            row("udp",udp_cycle,"export_out",!export_resetn,export_valid,export_ready,export_last,export_data);
        end
    end
    initial begin #(64'd4000000000); $fatal(1,"simulation watchdog"); end
endmodule
