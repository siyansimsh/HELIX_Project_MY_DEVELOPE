`timescale 1ns/1ps
`default_nettype none
module helix_fft_config_mount (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_CLK, ASSOCIATED_RESET rf_resetn:fft_data_resetn, ASSOCIATED_BUSIF s_legacy:s_fcg:m_fft" *)
    input wire rf_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 RF_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_RESETN, POLARITY ACTIVE_LOW" *)
    input wire rf_resetn,
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 CTRL_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME CTRL_CLK, ASSOCIATED_RESET ctrl_resetn" *)
    input wire ctrl_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 CTRL_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME CTRL_RESETN, POLARITY ACTIVE_LOW" *)
    input wire ctrl_resetn,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_legacy, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] s_legacy_awaddr,
    input wire [2:0] s_legacy_awprot,
    input wire s_legacy_awvalid,
    output wire s_legacy_awready,
    input wire [31:0] s_legacy_wdata,
    input wire [3:0] s_legacy_wstrb,
    input wire s_legacy_wvalid,
    output wire s_legacy_wready,
    output wire [1:0] s_legacy_bresp,
    output wire s_legacy_bvalid,
    input wire s_legacy_bready,
    input wire [11:0] s_legacy_araddr,
    input wire [2:0] s_legacy_arprot,
    input wire s_legacy_arvalid,
    output wire s_legacy_arready,
    output wire [31:0] s_legacy_rdata,
    output wire [1:0] s_legacy_rresp,
    output wire s_legacy_rvalid,
    input wire s_legacy_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_fcg, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    input wire [11:0] s_fcg_awaddr,
    input wire [2:0] s_fcg_awprot,
    input wire s_fcg_awvalid,
    output wire s_fcg_awready,
    input wire [31:0] s_fcg_wdata,
    input wire [3:0] s_fcg_wstrb,
    input wire s_fcg_wvalid,
    output wire s_fcg_wready,
    output wire [1:0] s_fcg_bresp,
    output wire s_fcg_bvalid,
    input wire s_fcg_bready,
    input wire [11:0] s_fcg_araddr,
    input wire [2:0] s_fcg_arprot,
    input wire s_fcg_arvalid,
    output wire s_fcg_arready,
    output wire [31:0] s_fcg_rdata,
    output wire [1:0] s_fcg_rresp,
    output wire s_fcg_rvalid,
    input wire s_fcg_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_fft, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    output wire [11:0] m_fft_awaddr,
    output wire [2:0] m_fft_awprot,
    output wire m_fft_awvalid,
    input wire m_fft_awready,
    output wire [31:0] m_fft_wdata,
    output wire [3:0] m_fft_wstrb,
    output wire m_fft_wvalid,
    input wire m_fft_wready,
    input wire [1:0] m_fft_bresp,
    input wire m_fft_bvalid,
    output wire m_fft_bready,
    output wire [11:0] m_fft_araddr,
    output wire [2:0] m_fft_arprot,
    output wire m_fft_arvalid,
    input wire m_fft_arready,
    input wire [31:0] m_fft_rdata,
    input wire [1:0] m_fft_rresp,
    input wire m_fft_rvalid,
    output wire m_fft_rready,
    input wire legacy_data_resetn,
    input wire rf_run_resetn,
    input wire [31:0] external_rf_causes,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 FFT_DATA_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME FFT_DATA_RESETN, POLARITY ACTIVE_LOW" *)
    output wire fft_data_resetn,
    output wire profile_ready,
    output wire profile_locked,
    output wire profile_sealed,
    output wire [31:0] config_faults,
    output wire [31:0] rf_causes
);
    wire data_release_request = profile_ready && rf_run_resetn && legacy_data_resetn;
    wire hold_data = !data_release_request;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [2:0] data_release_pipe = 0;
    always @(posedge rf_clk or posedge hold_data)
        if (hold_data) data_release_pipe <= 0;
        else data_release_pipe <= {data_release_pipe[1:0], 1'b1};
    assign fft_data_resetn = data_release_pipe[2];
    assign rf_causes = external_rf_causes | (config_faults != 0 ? 32'h00000100 : 32'd0);

    wire [3:0] guard_awaddr, guard_araddr;
    wire guard_arvalid, guard_arready;
    wire guard_rvalid, guard_rready;
    fft_config_guard_cp400_001 guard (
        .rf_clk(rf_clk),.cfg_rf_resetn(rf_resetn),.ctrl_clk(ctrl_clk),.cfg_ctrl_resetn(ctrl_resetn),
        .data_release_request(data_release_request),.profile_ready(profile_ready),
        .locked(profile_locked),.sealed(profile_sealed),.faults(config_faults),
        .s_awaddr(s_fcg_awaddr),
        .s_awvalid(s_fcg_awvalid),
        .s_awready(s_fcg_awready),
        .s_wdata(s_fcg_wdata),
        .s_wstrb(s_fcg_wstrb),
        .s_wvalid(s_fcg_wvalid),
        .s_wready(s_fcg_wready),
        .s_bresp(s_fcg_bresp),
        .s_bvalid(s_fcg_bvalid),
        .s_bready(s_fcg_bready),
        .s_araddr(s_fcg_araddr),
        .s_arvalid(s_fcg_arvalid),
        .s_arready(s_fcg_arready),
        .s_rdata(s_fcg_rdata),
        .s_rresp(s_fcg_rresp),
        .s_rvalid(s_fcg_rvalid),
        .s_rready(s_fcg_rready),
        .m_awaddr(guard_awaddr),.m_awvalid(m_fft_awvalid),.m_awready(m_fft_awready),
        .m_wdata(m_fft_wdata),.m_wstrb(m_fft_wstrb),.m_wvalid(m_fft_wvalid),.m_wready(m_fft_wready),
        .m_bresp(m_fft_bresp),.m_bvalid(m_fft_bvalid),.m_bready(m_fft_bready),
        .m_araddr(guard_araddr),.m_arvalid(guard_arvalid),.m_arready(guard_arready),
        .m_rdata(m_fft_rdata),.m_rresp(m_fft_rresp),.m_rvalid(guard_rvalid),.m_rready(guard_rready)
    );
    assign m_fft_awaddr = {8'd0, guard_awaddr};
    assign m_fft_awprot = 0;
    assign m_fft_arprot = 0;

    // The original address aperture can read the actual OFDM registers.
    // Independent legacy AW and W are retired locally and never reach the FFT.
    reg aw_saved = 0, w_saved = 0;
    reg [3:0] legacy_strobe = 0;
    reg legacy_bvalid = 0;
    reg [1:0] legacy_bresp = 0;
    assign s_legacy_awready = rf_resetn && !aw_saved && !legacy_bvalid;
    assign s_legacy_wready = rf_resetn && !w_saved && !legacy_bvalid;
    assign s_legacy_bvalid = legacy_bvalid;
    assign s_legacy_bresp = legacy_bresp;
    always @(posedge rf_clk) begin
        if (!rf_resetn) begin
            aw_saved <= 0;
            w_saved <= 0;
            legacy_bvalid <= 0;
        end else begin
            if (s_legacy_awvalid && s_legacy_awready) aw_saved <= 1;
            if (s_legacy_wvalid && s_legacy_wready) begin
                w_saved <= 1;
                legacy_strobe <= s_legacy_wstrb;
            end
            if (legacy_bvalid && s_legacy_bready) legacy_bvalid <= 0;
            if (aw_saved && w_saved && !legacy_bvalid) begin
                aw_saved <= 0;
                w_saved <= 0;
                legacy_bvalid <= 1;
                legacy_bresp <= legacy_strobe == 0 ? 2'b00 : 2'b10;
            end
        end
    end

    // Hold one read owner from AR presentation through accepted R. The
    // original VHDL slave must never see a second AR while its R is stalled.
    localparam [1:0] READ_IDLE = 0, READ_OFFER = 1, READ_RETURN = 2;
    reg [1:0] read_state = READ_IDLE;
    reg guard_owner = 0;
    reg legacy_read_pending = 0, legacy_rvalid = 0;
    reg [3:0] legacy_address = 0;
    reg [31:0] legacy_rdata = 0;
    reg [1:0] legacy_rresp = 0;
    assign s_legacy_arready = rf_resetn && !legacy_read_pending && !legacy_rvalid;
    assign s_legacy_rvalid = legacy_rvalid;
    assign s_legacy_rdata = legacy_rdata;
    assign s_legacy_rresp = legacy_rresp;
    assign m_fft_araddr = {8'd0, (guard_owner ? guard_araddr : legacy_address)};
    assign m_fft_arvalid = rf_resetn && read_state == READ_OFFER && (guard_owner ? guard_arvalid : legacy_read_pending);
    assign m_fft_rready = rf_resetn && read_state == READ_RETURN && (guard_owner ? guard_rready : !legacy_rvalid);
    assign guard_arready = read_state == READ_OFFER && guard_owner && m_fft_arready;
    assign guard_rvalid = read_state == READ_RETURN && guard_owner && m_fft_rvalid;
    always @(posedge rf_clk) begin
        if (!rf_resetn) begin
            legacy_read_pending <= 0;
            legacy_rvalid <= 0;
            read_state <= READ_IDLE;
        end else begin
            if (s_legacy_rvalid && s_legacy_rready) legacy_rvalid <= 0;
            if (s_legacy_arvalid && s_legacy_arready) begin
                if (s_legacy_araddr <= 12'd12 && s_legacy_araddr[1:0] == 0) begin
                    legacy_address <= s_legacy_araddr[3:0];
                    legacy_read_pending <= 1;
                end else begin
                    legacy_rvalid <= 1;
                    legacy_rresp <= 2'b11;
                    legacy_rdata <= 0;
                end
            end
            case (read_state)
                READ_IDLE: if (guard_arvalid || legacy_read_pending) begin
                    guard_owner <= guard_arvalid;
                    read_state <= READ_OFFER;
                end
                READ_OFFER: if (m_fft_arvalid && m_fft_arready) read_state <= READ_RETURN;
                READ_RETURN: if (m_fft_rvalid && m_fft_rready) begin
                    if (!guard_owner) begin
                        legacy_rdata <= m_fft_rdata;
                        legacy_rresp <= m_fft_rresp;
                        legacy_read_pending <= 0;
                        legacy_rvalid <= 1;
                    end
                    read_state <= READ_IDLE;
                end
                default: read_state <= READ_IDLE;
            endcase
        end
    end

endmodule
`default_nettype wire
