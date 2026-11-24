`timescale 1ns/1ps
`default_nettype none
module helix_tx_cfg_guard (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 PS_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_CLK, ASSOCIATED_BUSIF s_legacy:s_owner:m_native, ASSOCIATED_RESET ps_resetn" *)
    input wire ps_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 PS_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME PS_RESETN, POLARITY ACTIVE_LOW" *)
    input wire ps_resetn,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_legacy, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy AWADDR" *)
    input wire [11:0] s_legacy_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy AWPROT" *)
    input wire [2:0] s_legacy_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy AWVALID" *)
    input wire s_legacy_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy AWREADY" *)
    output wire s_legacy_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy WDATA" *)
    input wire [31:0] s_legacy_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy WSTRB" *)
    input wire [3:0] s_legacy_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy WVALID" *)
    input wire s_legacy_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy WREADY" *)
    output wire s_legacy_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy BRESP" *)
    output wire [1:0] s_legacy_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy BVALID" *)
    output wire s_legacy_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy BREADY" *)
    input wire s_legacy_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy ARADDR" *)
    input wire [11:0] s_legacy_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy ARPROT" *)
    input wire [2:0] s_legacy_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy ARVALID" *)
    input wire s_legacy_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy ARREADY" *)
    output wire s_legacy_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RDATA" *)
    output wire [31:0] s_legacy_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RRESP" *)
    output wire [1:0] s_legacy_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RVALID" *)
    output wire s_legacy_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_legacy RREADY" *)
    input wire s_legacy_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_owner, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner AWADDR" *)
    input wire [11:0] s_owner_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner AWPROT" *)
    input wire [2:0] s_owner_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner AWVALID" *)
    input wire s_owner_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner AWREADY" *)
    output wire s_owner_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner WDATA" *)
    input wire [31:0] s_owner_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner WSTRB" *)
    input wire [3:0] s_owner_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner WVALID" *)
    input wire s_owner_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner WREADY" *)
    output wire s_owner_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner BRESP" *)
    output wire [1:0] s_owner_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner BVALID" *)
    output wire s_owner_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner BREADY" *)
    input wire s_owner_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner ARADDR" *)
    input wire [11:0] s_owner_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner ARPROT" *)
    input wire [2:0] s_owner_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner ARVALID" *)
    input wire s_owner_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner ARREADY" *)
    output wire s_owner_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner RDATA" *)
    output wire [31:0] s_owner_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner RRESP" *)
    output wire [1:0] s_owner_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner RVALID" *)
    output wire s_owner_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_owner RREADY" *)
    input wire s_owner_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_native, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native AWADDR" *)
    output wire [11:0] m_native_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native AWPROT" *)
    output wire [2:0] m_native_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native AWVALID" *)
    output wire m_native_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native AWREADY" *)
    input wire m_native_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native WDATA" *)
    output wire [31:0] m_native_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native WSTRB" *)
    output wire [3:0] m_native_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native WVALID" *)
    output wire m_native_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native WREADY" *)
    input wire m_native_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native BRESP" *)
    input wire [1:0] m_native_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native BVALID" *)
    input wire m_native_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native BREADY" *)
    output wire m_native_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native ARADDR" *)
    output wire [11:0] m_native_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native ARPROT" *)
    output wire [2:0] m_native_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native ARVALID" *)
    output wire m_native_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native ARREADY" *)
    input wire m_native_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native RDATA" *)
    input wire [31:0] m_native_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native RRESP" *)
    input wire [1:0] m_native_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native RVALID" *)
    input wire m_native_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_native RREADY" *)
    output wire m_native_rready
);
    localparam [1:0] DECERR = 2'b11;
    localparam [1:0] READ_IDLE = 2'd0, READ_ADDRESS = 2'd1, READ_DATA = 2'd2;

    reg legacy_aw_seen, legacy_w_seen, legacy_b_pending;
    reg [1:0] read_state;
    reg read_for_owner;
    reg [11:0] read_address;
    reg [2:0] read_prot;
    reg legacy_r_pending, owner_r_pending;
    reg [31:0] legacy_r_data, owner_r_data;
    reg [1:0] legacy_r_resp, owner_r_resp;

    // The TGP-side converter is the only source of native writes. Legacy AW
    // and W can arrive independently and are consumed solely for a DECERR.
    assign m_native_awaddr = s_owner_awaddr;
    assign m_native_awprot = s_owner_awprot;
    assign m_native_awvalid = ps_resetn && s_owner_awvalid;
    assign s_owner_awready = ps_resetn && m_native_awready;
    assign m_native_wdata = s_owner_wdata;
    assign m_native_wstrb = s_owner_wstrb;
    assign m_native_wvalid = ps_resetn && s_owner_wvalid;
    assign s_owner_wready = ps_resetn && m_native_wready;
    assign s_owner_bresp = m_native_bresp;
    assign s_owner_bvalid = ps_resetn && m_native_bvalid;
    assign m_native_bready = ps_resetn && s_owner_bready;

    assign s_legacy_awready = ps_resetn && !legacy_aw_seen && !legacy_b_pending;
    assign s_legacy_wready = ps_resetn && !legacy_w_seen && !legacy_b_pending;
    assign s_legacy_bresp = DECERR;
    assign s_legacy_bvalid = ps_resetn && legacy_b_pending;
    wire legacy_aw = s_legacy_awvalid && s_legacy_awready;
    wire legacy_w = s_legacy_wvalid && s_legacy_wready;

    // Each caller has its own response slot. A stalled legacy RREADY cannot
    // hold the native read channel or postpone a TGP seal readback.
    assign s_owner_arready = ps_resetn && read_state == READ_IDLE && !owner_r_pending;
    assign s_legacy_arready = ps_resetn && read_state == READ_IDLE && !legacy_r_pending &&
                               !(s_owner_arvalid && s_owner_arready);
    assign m_native_araddr = read_address;
    assign m_native_arprot = read_prot;
    assign m_native_arvalid = ps_resetn && read_state == READ_ADDRESS;
    assign m_native_rready = ps_resetn && read_state == READ_DATA;
    assign s_legacy_rvalid = ps_resetn && legacy_r_pending;
    assign s_legacy_rresp = legacy_r_resp;
    assign s_legacy_rdata = legacy_r_data;
    assign s_owner_rvalid = ps_resetn && owner_r_pending;
    assign s_owner_rresp = owner_r_resp;
    assign s_owner_rdata = owner_r_data;
    wire legacy_read_offset = s_legacy_araddr[11:4] == 8'd0 && s_legacy_araddr[1:0] == 2'd0;

    always @(posedge ps_clk or negedge ps_resetn) begin
        if (!ps_resetn) begin
            legacy_aw_seen <= 1'b0;
            legacy_w_seen <= 1'b0;
            legacy_b_pending <= 1'b0;
        end else begin
            if (legacy_aw) legacy_aw_seen <= 1'b1;
            if (legacy_w) legacy_w_seen <= 1'b1;
            if (legacy_b_pending && s_legacy_bready) legacy_b_pending <= 1'b0;
            if ((legacy_aw_seen || legacy_aw) && (legacy_w_seen || legacy_w)) begin
                legacy_aw_seen <= 1'b0;
                legacy_w_seen <= 1'b0;
                legacy_b_pending <= 1'b1;
            end
        end
    end

    always @(posedge ps_clk or negedge ps_resetn) begin
        if (!ps_resetn) begin
            read_state <= READ_IDLE;
            read_for_owner <= 1'b0;
            read_address <= 12'd0;
            read_prot <= 3'd0;
            legacy_r_pending <= 1'b0;
            legacy_r_resp <= 2'd0;
            legacy_r_data <= 32'd0;
            owner_r_pending <= 1'b0;
            owner_r_resp <= 2'd0;
            owner_r_data <= 32'd0;
        end else begin
            if (legacy_r_pending && s_legacy_rready) legacy_r_pending <= 1'b0;
            if (owner_r_pending && s_owner_rready) owner_r_pending <= 1'b0;
            case (read_state)
                READ_IDLE: begin
                    if (s_owner_arready && s_owner_arvalid) begin
                        read_for_owner <= 1'b1;
                        read_address <= s_owner_araddr;
                        read_prot <= s_owner_arprot;
                        read_state <= READ_ADDRESS;
                    end else if (s_legacy_arready && s_legacy_arvalid) begin
                        if (legacy_read_offset) begin
                            read_for_owner <= 1'b0;
                            read_address <= s_legacy_araddr;
                            read_prot <= s_legacy_arprot;
                            read_state <= READ_ADDRESS;
                        end else begin
                            legacy_r_data <= 32'd0;
                            legacy_r_resp <= DECERR;
                            legacy_r_pending <= 1'b1;
                        end
                    end
                end
                READ_ADDRESS: if (m_native_arready) read_state <= READ_DATA;
                READ_DATA: if (m_native_rvalid) begin
                    if (read_for_owner) begin
                        owner_r_data <= m_native_rdata;
                        owner_r_resp <= m_native_rresp;
                        owner_r_pending <= 1'b1;
                    end else begin
                        legacy_r_data <= m_native_rdata;
                        legacy_r_resp <= m_native_rresp;
                        legacy_r_pending <= 1'b1;
                    end
                    read_state <= READ_IDLE;
                end
                default: read_state <= READ_IDLE;
            endcase
        end
    end
endmodule
`default_nettype wire
