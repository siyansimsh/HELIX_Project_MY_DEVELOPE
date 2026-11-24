`timescale 1ns/1ps
`default_nettype none
module helix_tx_owner_mount_board (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 CTRL_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME CTRL_CLK, ASSOCIATED_BUSIF s_tgp:s_tcc, ASSOCIATED_RESET ctrl_resetn" *)
    input wire ctrl_clk,
    input wire ctrl_resetn,
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 DAC_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME DAC_CLK, ASSOCIATED_BUSIF s_stream:m_grid:s_cp:m_cp:s_raw:m_dac:m_ofdm_cfg:m_ups_cfg" *)
    input wire dac_clk,
    input wire rf_cfg_resetn,
    input wire raw_axis_resetn,
    input wire raw_producer_resetn,
    input wire owner_permit,
    input wire run_rf_resetn,
    input wire emergency,
    input wire ofdm_busy,
    input wire ups_starvation,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_tgp, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp AWADDR" *)
    input wire [11:0] s_tgp_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp AWPROT" *)
    input wire [2:0] s_tgp_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp AWVALID" *)
    input wire s_tgp_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp AWREADY" *)
    output wire s_tgp_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp WDATA" *)
    input wire [31:0] s_tgp_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp WSTRB" *)
    input wire [3:0] s_tgp_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp WVALID" *)
    input wire s_tgp_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp WREADY" *)
    output wire s_tgp_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp BRESP" *)
    output wire [1:0] s_tgp_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp BVALID" *)
    output wire s_tgp_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp BREADY" *)
    input wire s_tgp_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp ARADDR" *)
    input wire [11:0] s_tgp_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp ARPROT" *)
    input wire [2:0] s_tgp_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp ARVALID" *)
    input wire s_tgp_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp ARREADY" *)
    output wire s_tgp_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp RDATA" *)
    output wire [31:0] s_tgp_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp RRESP" *)
    output wire [1:0] s_tgp_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp RVALID" *)
    output wire s_tgp_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tgp RREADY" *)
    input wire s_tgp_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME s_tcc, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc AWADDR" *)
    input wire [11:0] s_tcc_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc AWPROT" *)
    input wire [2:0] s_tcc_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc AWVALID" *)
    input wire s_tcc_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc AWREADY" *)
    output wire s_tcc_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc WDATA" *)
    input wire [31:0] s_tcc_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc WSTRB" *)
    input wire [3:0] s_tcc_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc WVALID" *)
    input wire s_tcc_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc WREADY" *)
    output wire s_tcc_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc BRESP" *)
    output wire [1:0] s_tcc_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc BVALID" *)
    output wire s_tcc_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc BREADY" *)
    input wire s_tcc_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc ARADDR" *)
    input wire [11:0] s_tcc_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc ARPROT" *)
    input wire [2:0] s_tcc_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc ARVALID" *)
    input wire s_tcc_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc ARREADY" *)
    output wire s_tcc_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc RDATA" *)
    output wire [31:0] s_tcc_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc RRESP" *)
    output wire [1:0] s_tcc_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc RVALID" *)
    output wire s_tcc_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 s_tcc RREADY" *)
    input wire s_tcc_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_ofdm_cfg, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg AWADDR" *)
    output wire [11:0] m_ofdm_cfg_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg AWPROT" *)
    output wire [2:0] m_ofdm_cfg_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg AWVALID" *)
    output wire m_ofdm_cfg_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg AWREADY" *)
    input wire m_ofdm_cfg_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg WDATA" *)
    output wire [31:0] m_ofdm_cfg_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg WSTRB" *)
    output wire [3:0] m_ofdm_cfg_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg WVALID" *)
    output wire m_ofdm_cfg_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg WREADY" *)
    input wire m_ofdm_cfg_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg BRESP" *)
    input wire [1:0] m_ofdm_cfg_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg BVALID" *)
    input wire m_ofdm_cfg_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg BREADY" *)
    output wire m_ofdm_cfg_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg ARADDR" *)
    output wire [11:0] m_ofdm_cfg_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg ARPROT" *)
    output wire [2:0] m_ofdm_cfg_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg ARVALID" *)
    output wire m_ofdm_cfg_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg ARREADY" *)
    input wire m_ofdm_cfg_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg RDATA" *)
    input wire [31:0] m_ofdm_cfg_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg RRESP" *)
    input wire [1:0] m_ofdm_cfg_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg RVALID" *)
    input wire m_ofdm_cfg_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ofdm_cfg RREADY" *)
    output wire m_ofdm_cfg_rready,
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME m_ups_cfg, PROTOCOL AXI4LITE, ADDR_WIDTH 12, DATA_WIDTH 32, NUM_READ_OUTSTANDING 1, NUM_WRITE_OUTSTANDING 1" *)
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg AWADDR" *)
    output wire [11:0] m_ups_cfg_awaddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg AWPROT" *)
    output wire [2:0] m_ups_cfg_awprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg AWVALID" *)
    output wire m_ups_cfg_awvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg AWREADY" *)
    input wire m_ups_cfg_awready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg WDATA" *)
    output wire [31:0] m_ups_cfg_wdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg WSTRB" *)
    output wire [3:0] m_ups_cfg_wstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg WVALID" *)
    output wire m_ups_cfg_wvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg WREADY" *)
    input wire m_ups_cfg_wready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg BRESP" *)
    input wire [1:0] m_ups_cfg_bresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg BVALID" *)
    input wire m_ups_cfg_bvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg BREADY" *)
    output wire m_ups_cfg_bready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg ARADDR" *)
    output wire [11:0] m_ups_cfg_araddr,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg ARPROT" *)
    output wire [2:0] m_ups_cfg_arprot,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg ARVALID" *)
    output wire m_ups_cfg_arvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg ARREADY" *)
    input wire m_ups_cfg_arready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg RDATA" *)
    input wire [31:0] m_ups_cfg_rdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg RRESP" *)
    input wire [1:0] m_ups_cfg_rresp,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg RVALID" *)
    input wire m_ups_cfg_rvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:aximm:1.0 m_ups_cfg RREADY" *)
    output wire m_ups_cfg_rready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_stream TDATA" *)
    input wire [63:0] s_stream_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_stream TLAST" *)
    input wire s_stream_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_stream TVALID" *)
    input wire s_stream_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_stream TREADY" *)
    output wire s_stream_tready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TDATA" *)
    output wire [63:0] m_grid_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TKEEP" *)
    output wire [7:0] m_grid_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TLAST" *)
    output wire m_grid_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TVALID" *)
    output wire m_grid_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_grid TREADY" *)
    input wire m_grid_tready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TDATA" *)
    input wire [63:0] s_cp_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TKEEP" *)
    input wire [7:0] s_cp_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TLAST" *)
    input wire s_cp_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TVALID" *)
    input wire s_cp_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_cp TREADY" *)
    output wire s_cp_tready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TDATA" *)
    output wire [63:0] m_cp_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TKEEP" *)
    output wire [7:0] m_cp_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TLAST" *)
    output wire m_cp_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TVALID" *)
    output wire m_cp_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_cp TREADY" *)
    input wire m_cp_tready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TDATA" *)
    input wire [63:0] s_raw_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TKEEP" *)
    input wire [7:0] s_raw_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TLAST" *)
    input wire s_raw_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TVALID" *)
    input wire s_raw_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_raw TREADY" *)
    output wire s_raw_tready,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TDATA" *)
    output wire [63:0] m_dac_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TKEEP" *)
    output wire [7:0] m_dac_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TLAST" *)
    output wire m_dac_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TVALID" *)
    output wire m_dac_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_dac TREADY" *)
    input wire m_dac_tready,
    output wire dac_axis_resetn,
    output wire rf_dac_clock_valid,
    output wire ups_trigger,
    output wire ready_violation,
    output wire reset_violation,
    output wire profile_ready,
    output wire [63:0] profile_version,
    output wire [31:0] profile_faults,
    output wire [31:0] frontend_faults,
    output wire command_fault,
    output wire owner_fault
);
    wire [3:0] awaddr,araddr,wstrb;
    wire [31:0] wdata;
    wire [1:0] awvalid,awready,wvalid,wready,bvalid,bready,arvalid,arready,rvalid,rready;
    wire [3:0] bresp,rresp;
    wire [63:0] rdata;
    wire [63:0] data_in;
    wire [7:0] keep_in;
    wire valid_in,last_in,ready_in;
    wire permit,buffer_fault,grid_commit,grid_release;
    wire bank_write,bank_final_slot,bank_commit_receipt;
    wire seal_valid,seal_bank,publish_valid,publish_bank;

    wire runtime_fault,core_fault_on_sample;
    // Two retained source-domain bits feed the existing async PFS request.
    // END and normal retirement leave these clear. A poisoned owner remains
    // visible after the PFS reset has closed the target and DAC paths.
    reg rf_owner_fault=1'b0, ctrl_owner_fault=1'b0;
    wire rf_fault_on_edge = core_fault_on_sample || runtime_fault || profile_faults!=0 || buffer_fault || ready_violation || reset_violation;
    always @(posedge dac_clk)
        if (rf_fault_on_edge)
            rf_owner_fault<=1'b1;
    always @(posedge ctrl_clk)
        if (ctrl_resetn && (frontend_faults!=0 || command_fault))
            ctrl_owner_fault<=1'b1;
    assign owner_fault=rf_owner_fault || ctrl_owner_fault;

    // A physical LAST seals the bank. Only a matching CTRL grant publishes it.
    tx_register_candidate #(.COMMIT_FROM_STREAM_LAST(1'b1),
                         .MOUNTED_RETIRE_VETO(1'b1),
                         .MOUNTED_FIRST_FAULT_SAMPLING(1'b1)) owner (
        .ctrl_clk(ctrl_clk),.ctrl_resetn(ctrl_resetn),.rf_clk(dac_clk),.rf_resetn(dac_axis_resetn),
        .cfg_ctrl_resetn(ctrl_resetn),.cfg_rf_resetn(rf_cfg_resetn),.axi_resetn(ctrl_resetn),
        .datapath_busy(ofdm_busy || m_grid_tvalid || s_cp_tvalid || m_dac_tvalid),
        .c_awaddr(s_tgp_awaddr),
        .c_awvalid(s_tgp_awvalid),
        .c_awready(s_tgp_awready),
        .c_wdata(s_tgp_wdata),
        .c_wstrb(s_tgp_wstrb),
        .c_wvalid(s_tgp_wvalid),
        .c_wready(s_tgp_wready),
        .c_bresp(s_tgp_bresp),
        .c_bvalid(s_tgp_bvalid),
        .c_bready(s_tgp_bready),
        .c_araddr(s_tgp_araddr),
        .c_arvalid(s_tgp_arvalid),
        .c_arready(s_tgp_arready),
        .c_rdata(s_tgp_rdata),
        .c_rresp(s_tgp_rresp),
        .c_rvalid(s_tgp_rvalid),
        .c_rready(s_tgp_rready),
        .t_awaddr(s_tcc_awaddr),
        .t_awvalid(s_tcc_awvalid),
        .t_awready(s_tcc_awready),
        .t_wdata(s_tcc_wdata),
        .t_wstrb(s_tcc_wstrb),
        .t_wvalid(s_tcc_wvalid),
        .t_wready(s_tcc_wready),
        .t_bresp(s_tcc_bresp),
        .t_bvalid(s_tcc_bvalid),
        .t_bready(s_tcc_bready),
        .t_araddr(s_tcc_araddr),
        .t_arvalid(s_tcc_arvalid),
        .t_arready(s_tcc_arready),
        .t_rdata(s_tcc_rdata),
        .t_rresp(s_tcc_rresp),
        .t_rvalid(s_tcc_rvalid),
        .t_rready(s_tcc_rready),
        .f_awaddr(awaddr),.f_araddr(araddr),.f_wdata(wdata),.f_wstrb(wstrb),
        .f_awvalid(awvalid),.f_awready(awready),.f_wvalid(wvalid),.f_wready(wready),
        .f_bresp(bresp),.f_bvalid(bvalid),.f_bready(bready),.f_arvalid(arvalid),.f_arready(arready),
        .f_rdata(rdata),.f_rresp(rresp),.f_rvalid(rvalid),.f_rready(rready),
        .profile_ready(profile_ready),.profile_version(profile_version),.locked(),.sealed(),.faults(profile_faults),
        .bank_valid(),.command_fault(command_fault),.bank_words(),.frontend_faults(frontend_faults),
        // Upstream RF UDP admission commits only whole FF-KEEP words. The
        // original stream manager supplies the grid boundary using TLAST.
        .s_data(s_stream_tdata),.s_keep(8'hff),.s_valid(s_stream_tvalid),.s_last(s_stream_tlast),.s_ready(s_stream_tready),
        .m_data(data_in),.m_keep(keep_in),.m_valid(valid_in),.m_last(last_in),.m_ready(ready_in),
        .bank_write(bank_write),.bank_final_slot(bank_final_slot),.bank_commit_receipt(bank_commit_receipt),
        .seal_valid(seal_valid),.seal_bank(seal_bank),.publish_valid(publish_valid),.publish_bank(publish_bank),
        .grid_commit(grid_commit),.grid_release(grid_release),.frame_fault(buffer_fault),.starvation(ups_starvation),
        .cp_valid(s_cp_tvalid),.cp_ready(s_cp_tready),.cp_last(s_cp_tlast),.out_valid(m_dac_tvalid),.out_ready(m_dac_tready),
        .permit(permit),.busy(),.runtime_fault(runtime_fault),.credits(),.core_fault_on_sample(core_fault_on_sample)
    );

    // CTRL owner fault is sticky until configuration. Stop the writer even
    // while the DAC clock is stopped or the shared DAC reset is in flight.
    wire write_blocked;
    FDPE #(.INIT(1'b0), .IS_PRE_INVERTED(1'b0)) ctrl_write_veto_latch (
        .C(1'b0), .CE(1'b0), .D(1'b0), .PRE(ctrl_owner_fault), .Q(write_blocked)
    );
    tx_continuous_grid_buffer buffer (
        .clk(dac_clk),.resetn(dac_axis_resetn),.permit(permit && !write_blocked),.collecting(),
        .bank_write(bank_write),.bank_final_slot(bank_final_slot),.bank_commit_receipt(bank_commit_receipt),
        .seal_valid(seal_valid),.seal_bank(seal_bank),
        .publish_valid(publish_valid && !rf_fault_on_edge && !rf_owner_fault),.publish_bank(publish_bank),
        .grid_commit(grid_commit),.grid_release(grid_release),.frame_fault(buffer_fault),.fault_code(),.committed_banks(),
        .s_data(data_in),.s_keep(keep_in),.s_last(last_in),.s_valid(valid_in),.s_ready(ready_in),
        .m_data(m_grid_tdata),.m_last(m_grid_tlast),.m_valid(m_grid_tvalid),.m_ready(m_grid_tready)
    );
    assign m_grid_tkeep=8'hff;
    assign m_cp_tdata=s_cp_tdata;
    assign m_cp_tkeep=s_cp_tkeep;
    assign m_cp_tvalid=s_cp_tvalid;
    assign m_cp_tlast=s_cp_tlast;
    assign s_cp_tready=m_cp_tready;
    assign ups_trigger=m_cp_tvalid;

    tx_dac_emergency_boundary_candidate_002 boundary (
        .dac_clk(dac_clk),.raw_axis_resetn(raw_axis_resetn),.raw_producer_resetn(raw_producer_resetn),
        .owner_permit(owner_permit),.run_rf_resetn(run_rf_resetn),.emergency(emergency),
        .local_owner_fault(rf_owner_fault),.local_fault_on_edge(rf_fault_on_edge),
        .rf_dac_clock_valid(rf_dac_clock_valid),
        .producer_data(s_raw_tdata),.producer_keep(s_raw_tkeep),.producer_last(s_raw_tlast),
        .producer_valid(s_raw_tvalid),.producer_ready(s_raw_tready),
        .dac_data(m_dac_tdata),.dac_keep(m_dac_tkeep),.dac_last(m_dac_tlast),.dac_valid(m_dac_tvalid),
        .dac_ready(m_dac_tready),.axis_resetn(dac_axis_resetn),
        .ready_violation(ready_violation),.reset_violation(reset_violation)
    );
    assign m_ofdm_cfg_awaddr={8'd0,awaddr};
    assign m_ofdm_cfg_awprot=3'd0;
    assign m_ofdm_cfg_awvalid=awvalid[0];
    assign awready[0]=m_ofdm_cfg_awready;
    assign m_ofdm_cfg_wdata=wdata;
    assign m_ofdm_cfg_wstrb=wstrb;
    assign m_ofdm_cfg_wvalid=wvalid[0];
    assign wready[0]=m_ofdm_cfg_wready;
    assign bresp[0+:2]=m_ofdm_cfg_bresp;
    assign bvalid[0]=m_ofdm_cfg_bvalid;
    assign m_ofdm_cfg_bready=bready[0];
    assign m_ofdm_cfg_araddr={8'd0,araddr};
    assign m_ofdm_cfg_arprot=3'd0;
    assign m_ofdm_cfg_arvalid=arvalid[0];
    assign arready[0]=m_ofdm_cfg_arready;
    assign rdata[0+:32]=m_ofdm_cfg_rdata;
    assign rresp[0+:2]=m_ofdm_cfg_rresp;
    assign rvalid[0]=m_ofdm_cfg_rvalid;
    assign m_ofdm_cfg_rready=rready[0];
    assign m_ups_cfg_awaddr={8'd0,awaddr};
    assign m_ups_cfg_awprot=3'd0;
    assign m_ups_cfg_awvalid=awvalid[1];
    assign awready[1]=m_ups_cfg_awready;
    assign m_ups_cfg_wdata=wdata;
    assign m_ups_cfg_wstrb=wstrb;
    assign m_ups_cfg_wvalid=wvalid[1];
    assign wready[1]=m_ups_cfg_wready;
    assign bresp[2+:2]=m_ups_cfg_bresp;
    assign bvalid[1]=m_ups_cfg_bvalid;
    assign m_ups_cfg_bready=bready[1];
    assign m_ups_cfg_araddr={8'd0,araddr};
    assign m_ups_cfg_arprot=3'd0;
    assign m_ups_cfg_arvalid=arvalid[1];
    assign arready[1]=m_ups_cfg_arready;
    assign rdata[32+:32]=m_ups_cfg_rdata;
    assign rresp[2+:2]=m_ups_cfg_rresp;
    assign rvalid[1]=m_ups_cfg_rvalid;
    assign m_ups_cfg_rready=rready[1];
endmodule
`default_nettype wire
