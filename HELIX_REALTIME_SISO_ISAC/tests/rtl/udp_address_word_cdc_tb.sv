`timescale 1ns/1ps
module udp_address_word_cdc_tb;
    reg src_clk = 0, dst_clk = 0, dst_running = 0, resetn = 0;
    always #5 src_clk = ~src_clk;
    always #3.2 if (dst_running) dst_clk = ~dst_clk;
    wire [11:0] awaddr, araddr;
    wire [31:0] wdata, rdata, ip, gw, dst_ip, dst_gw;
    wire [3:0] wstrb;
    wire [1:0] bresp, rresp;
    wire awvalid, awready, wvalid, wready, bvalid, bready, arvalid, arready, rvalid, rready;
    wire ip_space, gw_space, ip_write, gw_write;

    isq_register_bfm master (
        .axi_clk(src_clk), .s_awaddr(awaddr), .s_awvalid(awvalid), .s_awready(awready),
        .s_wdata(wdata), .s_wstrb(wstrb), .s_wvalid(wvalid), .s_wready(wready),
        .s_bresp(bresp), .s_bvalid(bvalid), .s_bready(bready), .s_araddr(araddr),
        .s_arvalid(arvalid), .s_arready(arready), .s_rdata(rdata), .s_rresp(rresp),
        .s_rvalid(rvalid), .s_rready(rready)
    );
    udp_stack_64b_v1_0_S00_AXI csr (
        .local_ip(ip), .local_gw(gw), .ifg(), .mss(), .ip_space(ip_space),
        .gateway_space(gw_space), .ip_write(ip_write), .gateway_write(gw_write),
        .S_AXI_ACLK(src_clk), .S_AXI_ARESETN(resetn),
        .S_AXI_AWADDR(awaddr[3:0]), .S_AXI_AWPROT(3'd0), .S_AXI_AWVALID(awvalid),
        .S_AXI_AWREADY(awready), .S_AXI_WDATA(wdata), .S_AXI_WSTRB(wstrb),
        .S_AXI_WVALID(wvalid), .S_AXI_WREADY(wready), .S_AXI_BRESP(bresp),
        .S_AXI_BVALID(bvalid), .S_AXI_BREADY(bready), .S_AXI_ARADDR(araddr[3:0]),
        .S_AXI_ARPROT(3'd0), .S_AXI_ARVALID(arvalid), .S_AXI_ARREADY(arready),
        .S_AXI_RDATA(rdata), .S_AXI_RRESP(rresp), .S_AXI_RVALID(rvalid), .S_AXI_RREADY(rready)
    );
    isac_udp_address_word_cdc local_ip (
        .src_clk(src_clk), .src_resetn(resetn), .src_word(ip), .src_write(ip_write),
        .src_space(ip_space), .dst_clk(dst_clk), .dst_word(dst_ip)
    );
    isac_udp_address_word_cdc gateway (
        .src_clk(src_clk), .src_resetn(resetn), .src_word(gw), .src_write(gw_write),
        .src_space(gw_space), .dst_clk(dst_clk), .dst_word(dst_gw)
    );

    reg [31:0] gateways [0:9];
    reg [31:0] local_ips [0:1];
    integer gw_count = 0, ip_count = 0, gw_writes = 0, ip_writes = 0;
    integer full_cycles = 0, warm_full_cycles = 0;
    always @(posedge src_clk) if (resetn) begin
        if (gw_write) gw_writes++;
        if (ip_write) ip_writes++;
    end
    always @(negedge dst_clk) begin
        if (gateway.transfer.dest_req) begin
            if (gw_count >= 10 || dst_gw !== gateways[gw_count])
                $fatal(1, "gateway publication %0d: %h", gw_count, dst_gw);
            $display("GW_PUBLISH %0d %08h", gw_count, dst_gw);
            gw_count++;
        end
        if (local_ip.transfer.dest_req) begin
            if (ip_count >= 2 || dst_ip !== local_ips[ip_count])
                $fatal(1, "local IP publication %0d: %h", ip_count, dst_ip);
            $display("IP_PUBLISH %0d %08h", ip_count, dst_ip);
            ip_count++;
        end
        if (gw_count && dst_gw !== gateways[gw_count-1]) $fatal(1, "unpublished gateway");
        if (ip_count && dst_ip !== local_ips[ip_count-1]) $fatal(1, "unpublished local IP");
    end

    task automatic write_word(input [11:0] address, input [31:0] data, input [3:0] strobe);
        reg [1:0] response;
        master.write_reg(address, data, strobe, address == 0 ? 1 : 2, 1, response);
        if (response !== 0) $fatal(1, "AXI write response at %h", address);
    endtask
    task automatic read_word(input [11:0] address, input [31:0] expected);
        reg [31:0] data;
        reg [1:0] response;
        master.read_reg(address, 2, data, response);
        if (response !== 0 || data !== expected) $fatal(1, "AXI read %h = %h", address, data);
    endtask
    task automatic check_stalled(input [31:0] held_word);
        if (!(awvalid && wvalid && !awready && !wready && !gw_space) ||
            awaddr !== 4 || wdata !== held_word || wstrb !== 4'hf)
            $fatal(1, "gateway write accepted or changed while both slots occupied");
    endtask

    initial begin
        gateways[0]=32'h11111111; gateways[1]=32'h22222222; gateways[2]=32'h33333333;
        gateways[3]=32'h33333344; gateways[4]=32'h33335544;
        gateways[5]=32'h33665544; gateways[6]=32'h77665544;
        gateways[7]=32'habcdef01; gateways[8]=0; gateways[9]=32'h12345678;
        local_ips[0]=32'hc6336402; local_ips[1]=0;
        repeat (15) @(negedge src_clk);
        resetn = 1;
        write_word(4, gateways[0], 15);
        write_word(4, gateways[1], 15);
        write_word(0, local_ips[0], 15);
        write_word(4, 32'hffffffff, 0);
        write_word(8, 32'h12340000, 15);
        write_word(12, 32'h00005678, 15);
        read_word(8, 32'h12340000);
        read_word(12, 32'h00005678);
        if (dst_gw !== 0 || dst_ip !== 0 || gw_space) $fatal(1, "cold stopped destination");
        fork
            write_word(4, gateways[2], 15);
            begin
                wait (awvalid && wvalid);
                repeat (10) begin @(posedge src_clk); check_stalled(gateways[2]); full_cycles++; end
                read_word(4, gateways[1]);
                check_stalled(gateways[2]);
                dst_running = 1;
            end
        join
        wait (gw_count == 3 && ip_count == 1);
        write_word(4, 32'h00000044, 1);
        write_word(4, 32'h00005500, 2);
        write_word(4, 32'h00660000, 4);
        write_word(4, 32'h77000000, 8);
        read_word(4, gateways[6]);
        wait (gw_count == 7 && gateway.state == 0 && local_ip.state == 0);
        @(negedge dst_clk); dst_running = 0;
        write_word(4, gateways[7], 15);
        write_word(4, 32'hdeadbeef, 15);
        read_word(4, 32'hdeadbeef);
        if (gw_space || !gateway.transfer.src_sendd_ff) $fatal(1, "warm reset precondition");
        @(negedge src_clk); resetn = 0;
        repeat (15) @(negedge src_clk);
        resetn = 1;
        read_word(0, 0); read_word(4, 0);
        if (dst_gw !== gateways[6] || dst_ip !== local_ips[0]) $fatal(1, "stopped warm reset");
        fork
            write_word(4, gateways[9], 15);
            begin
                wait (awvalid && wvalid);
                repeat (10) begin @(posedge src_clk); check_stalled(gateways[9]); warm_full_cycles++; end
                @(negedge src_clk); dst_running = 1;
            end
        join
        wait (gw_count == 10 && ip_count == 2 && gateway.state == 0 && local_ip.state == 0);
        repeat (16) @(negedge dst_clk);
        read_word(4, gateways[9]);
        if (gw_writes != 10 || ip_writes != 1 || full_cycles != 10 || warm_full_cycles != 10)
            $fatal(1, "transfer counts %0d/%0d, stall %0d/%0d", gw_writes, ip_writes, full_cycles, warm_full_cycles);
        $display("UDP_ADDRESS_AXI_ORDER_RESET_PASS %0d %0d %0d %0d", gw_count, ip_count, full_cycles, warm_full_cycles);
        $finish;
    end
    initial begin #20000; $fatal(1, "UDP address test timeout"); end
endmodule
