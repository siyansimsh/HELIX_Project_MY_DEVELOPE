`timescale 1ns/1ps
`default_nettype none
module helix_rxr_drain_path_mount (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 UDP_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_CLK, ASSOCIATED_RESET udp_resetn, ASSOCIATED_BUSIF s_rxs:m_rxr" *)
    input wire udp_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 UDP_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME UDP_RESETN, POLARITY ACTIVE_LOW" *)
    input wire udp_resetn,
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
    input wire rf_clk,
    input wire rf_run_resetn,
    input wire fft_data_resetn,
    input wire [63:0] event_data,
    input wire [7:0] event_keep,
    input wire event_fire,
    input wire event_sof,
    input wire event_last,
    input wire [511:0] event_context,
    input wire [31:0] source_faults,
    input wire source_admission_fault,
    output wire capture_ready_rf,
    output wire capture_running,
    output wire capture_in_grid,
    output wire rx_commit_last_rf,
    output wire [31:0] session_faults,
    input wire profile_ready,
    input wire [175:0] net_tuple,
    input wire [191:0] owner_enqueued,
    input wire [191:0] owner_completed,
    input wire [2:0] owner_idle,
    input wire [31:0] mac_faults,
    output wire egress_fault_udp,
    output wire [31:0] route_drain_causes_udp,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_rxs, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] s_rxs_awaddr,
    input wire [2:0] s_rxs_awprot,
    input wire s_rxs_awvalid,
    output wire s_rxs_awready,
    input wire [31:0] s_rxs_wdata,
    input wire [3:0] s_rxs_wstrb,
    input wire s_rxs_wvalid,
    output wire s_rxs_wready,
    output wire [1:0] s_rxs_bresp,
    output wire s_rxs_bvalid,
    input wire s_rxs_bready,
    input wire [11:0] s_rxs_araddr,
    input wire [2:0] s_rxs_arprot,
    input wire s_rxs_arvalid,
    output wire s_rxs_arready,
    output wire [31:0] s_rxs_rdata,
    output wire [1:0] s_rxs_rresp,
    output wire s_rxs_rvalid,
    input wire s_rxs_rready,
    output wire [63:0] m_rxr_tdata,
    output wire [7:0] m_rxr_tkeep,
    output wire m_rxr_tvalid,
    input wire m_rxr_tready,
    output wire m_rxr_tlast,
    output wire m_rxr_tuser
);
    wire [63:0] bind_nonce;
    wire bind_valid, bind_ack;
    reg nonce_send = 0;
    reg profile_claimed = 0;
    reg rf_bound = 0;

    // NET1 retains its committed tuple for the full cold lifetime, including
    // while PFS drains or fences a fault. Only the claim crosses to RF.
    always @(posedge udp_clk) begin
        if (!profile_claimed && udp_resetn && profile_ready) begin
            profile_claimed <= 1;
            nonce_send <= 1;
        end else if (nonce_send && bind_ack) begin
            nonce_send <= 0;
        end
    end
    xpm_cdc_handshake #(
        .DEST_EXT_HSK(0), .DEST_SYNC_FF(3), .SRC_SYNC_FF(3),
        .INIT_SYNC_FF(1), .SIM_ASSERT_CHK(1), .WIDTH(64)
    ) receive_nonce (
        .src_clk(udp_clk), .src_in(net_tuple[63:0]), .src_send(nonce_send), .src_rcv(bind_ack),
        .dest_clk(rf_clk), .dest_out(bind_nonce), .dest_req(bind_valid), .dest_ack(1'b0)
    );
    always @(posedge rf_clk) begin
        if (bind_valid) rf_bound <= 1;
    end
    // First bind must occur with the logical producer in reset. A later RF
    // reset never republishes the cold NET1 identity as a new binding.
    wire transport_run_rf, receiver_run_rf;
    legacy_domain_reset_release transport_release (
        .clk(rf_clk), .permitn(rf_run_resetn), .resetn(transport_run_rf)
    );
    legacy_domain_reset_release receiver_release (
        .clk(rf_clk), .permitn(transport_run_rf && rf_bound && fft_data_resetn), .resetn(receiver_run_rf)
    );

    wire [63:0] payload_data;
    wire [7:0] payload_keep;
    wire payload_valid, payload_last, payload_user, payload_ready;
    wire serializer_idle, serializer_fatal;
    wire [31:0] serializer_faults;
    wire [31:0] udp_path_faults = mac_faults | serializer_faults |
        (profile_claimed && !profile_ready ? 32'h80000000 : 32'd0);
    assign egress_fault_udp = serializer_fatal;
    reg udp_fault_level = 0;
    (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [1:0] udp_fault_sync = 0;
    always @(posedge udp_clk) udp_fault_level <= udp_fault_level || udp_path_faults != 0;
    always @(posedge rf_clk) udp_fault_sync <= {udp_fault_sync[0], udp_fault_level};
    wire [31:0] rf_faults = source_faults | (udp_fault_sync[1] ? 32'h40000000 : 32'd0);
    // An admission predicate can be high while the upstream counters
    // describe a hypothetical SOF. Only an actual event or a source fault
    // starts a fault lifetime. Existing network faults still fence promptly.
    wire route_fault_rf = source_faults != 0 || (event_fire && source_admission_fault);
    reg route_fault_retained = 0;
    always @(posedge rf_clk)
        if (route_fault_rf) route_fault_retained <= 1;
    wire capture_admission_fault = source_admission_fault || rf_faults != 0 || route_fault_retained;
    assign capture_ready_rf = receiver_run_rf && !capture_admission_fault;
    // Only RXR owns the upper counters, before and after XGMII TERM.
    wire egress_idle = serializer_idle && owner_idle[2] &&
        owner_enqueued[128+:64] == owner_completed[128+:64];

    wire recorded_last_rf, publication_decision_udp, publication_allow_udp;
    rx_route_drain_pfs_001 route_drain (
        .rf_clk(rf_clk), .udp_clk(udp_clk), .rf_route_fault(route_fault_rf),
        .recorded_last_rf(recorded_last_rf), .run_udp_resetn(udp_resetn),
        .publication_decision_udp(publication_decision_udp), .publication_allow_udp(publication_allow_udp),
        .rx_egress_idle_udp(egress_idle), .rx_enqueued_udp(owner_enqueued[128+:64]),
        .rx_completed_udp(owner_completed[128+:64]), .draining_udp(),
        .drain_target_udp(), .drain_age_udp(), .udp_route_causes(route_drain_causes_udp)
    );

    rxs1_pfs_register_001 receiver (
        .rf_clk(rf_clk), .rf_resetn(receiver_run_rf), .axis_resetn(transport_run_rf),
        .udp_clk(udp_clk), .udp_resetn(udp_resetn), .ctrl_clk(udp_clk), .axi_resetn(udp_resetn),
        .bind_valid(bind_valid), .bind_nonce(bind_nonce),
        .event_fire(event_fire), .event_data(event_data), .event_keep(event_keep),
        .event_sof(event_sof), .event_last(event_last), .source_faults(rf_faults),
        .source_admission_fault(capture_admission_fault),
        .rx_commit_last_rf(rx_commit_last_rf), .recorded_last_rf(recorded_last_rf),
        .publication_decision_udp(publication_decision_udp), .publication_allow_udp(publication_allow_udp),
        .meta_flags(event_context[31:0]), .meta_tick(event_context[95:32]),
        .meta_sync_epoch(event_context[159:96]), .meta_cfo_epoch(event_context[223:160]),
        .meta_cpe_epoch(event_context[287:224]), .meta_nco_epoch(event_context[351:288]),
        .meta_clock_epoch(event_context[415:352]), .meta_tick_num(event_context[447:416]),
        .meta_tick_den(event_context[479:448]), .meta_tick_domain(event_context[511:480]),
        .m_data(payload_data), .m_keep(payload_keep), .m_valid(payload_valid),
        .m_last(payload_last), .m_user(payload_user), .m_ready(payload_ready),
        .egress_completed(owner_completed[128+:64]), .egress_idle(egress_idle),
        .udp_path_faults(udp_path_faults),
        .capture_running(capture_running), .capture_in_grid(capture_in_grid), .session_faults(session_faults),
        .s_awaddr(s_rxs_awaddr),
        .s_awvalid(s_rxs_awvalid),
        .s_awready(s_rxs_awready),
        .s_wdata(s_rxs_wdata),
        .s_wstrb(s_rxs_wstrb),
        .s_wvalid(s_rxs_wvalid),
        .s_wready(s_rxs_wready),
        .s_bresp(s_rxs_bresp),
        .s_bvalid(s_rxs_bvalid),
        .s_bready(s_rxs_bready),
        .s_araddr(s_rxs_araddr),
        .s_arvalid(s_rxs_arvalid),
        .s_arready(s_rxs_arready),
        .s_rdata(s_rxs_rdata),
        .s_rresp(s_rxs_rresp),
        .s_rvalid(s_rxs_rvalid),
        .s_rready(s_rxs_rready)
    );

    sealed_eth_egress serializer (
        .dest_mac(net_tuple[175:128]), .source_mac(48'h020000000000),
        .source_ip(net_tuple[95:64]), .dest_ip(net_tuple[127:96]),
        .source_port(16'd10001), .dest_port(16'd10001), .udp_clk(udp_clk), .udp_resetn(udp_resetn),
        .s_data(payload_data), .s_keep(payload_keep), .s_valid(payload_valid),
        .s_last(payload_last), .s_user(payload_user), .s_ready(payload_ready),
        .m_data(m_rxr_tdata), .m_keep(m_rxr_tkeep), .m_valid(m_rxr_tvalid),
        .m_last(m_rxr_tlast), .m_user(m_rxr_tuser), .m_ready(m_rxr_tready),
        .accepted_packets(), .completed_packets(), .idle(serializer_idle),
        .faults(serializer_faults), .fatal_level(serializer_fatal)
    );

endmodule
`default_nettype wire
