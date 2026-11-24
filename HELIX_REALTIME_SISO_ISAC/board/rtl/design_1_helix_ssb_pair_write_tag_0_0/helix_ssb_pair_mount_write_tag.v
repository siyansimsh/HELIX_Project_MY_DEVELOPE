`timescale 1ns/1ps
`default_nettype none
module helix_ssb_pair_mount_write_tag (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 RF_CLK CLK" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_CLK, ASSOCIATED_BUSIF s00_axis:s01_axis:s02_axis:s03_axis:m00_axis:m01_axis:m02_axis:m03_axis, ASSOCIATED_RESET rf_resetn" *)
    input wire rf_clk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 RF_RESETN RST" *)
    (* X_INTERFACE_PARAMETER = "XIL_INTERFACENAME RF_RESETN, POLARITY ACTIVE_LOW" *)
    input wire rf_resetn,
    input wire rx_enable,
    input wire fft_input_fault,
    input wire [128:0] ssb_write_tag,
    output wire [128:0] fft_input_write_tag,
    output wire input_write_tag_fault,
    output wire input_fault,
    output wire overlap_replayed,
    output wire drain_bridge_idle,
    output wire [1:0] drain_router_admitted,
    output wire drain_pair_retired,
    input wire [31:0] s00_axis_tdata,
    input wire [3:0] s00_axis_tkeep,
    input wire s00_axis_tvalid,
    input wire s00_axis_tlast,
    output wire s00_axis_tready,
    input wire [31:0] s01_axis_tdata,
    input wire [3:0] s01_axis_tkeep,
    input wire s01_axis_tvalid,
    input wire s01_axis_tlast,
    output wire s01_axis_tready,
    input wire [31:0] s02_axis_tdata,
    input wire [3:0] s02_axis_tkeep,
    input wire s02_axis_tvalid,
    input wire s02_axis_tlast,
    output wire s02_axis_tready,
    input wire [31:0] s03_axis_tdata,
    input wire [3:0] s03_axis_tkeep,
    input wire s03_axis_tvalid,
    input wire s03_axis_tlast,
    output wire s03_axis_tready,
    output wire [31:0] m00_axis_tdata,
    output wire [3:0] m00_axis_tkeep,
    output wire m00_axis_tvalid,
    output wire m00_axis_tlast,
    input wire m00_axis_tready,
    output wire [31:0] m01_axis_tdata,
    output wire [3:0] m01_axis_tkeep,
    output wire m01_axis_tvalid,
    output wire m01_axis_tlast,
    input wire m01_axis_tready,
    output wire [31:0] m02_axis_tdata,
    output wire [3:0] m02_axis_tkeep,
    output wire m02_axis_tvalid,
    output wire m02_axis_tlast,
    input wire m02_axis_tready,
    output wire [31:0] m03_axis_tdata,
    output wire [3:0] m03_axis_tkeep,
    output wire m03_axis_tvalid,
    output wire m03_axis_tlast,
    input wire m03_axis_tready
);
    // SSB emits without waiting for TREADY. Feed the registered bridge only
    // complete pairs and report a malformed or unserviceable source edge.
    wire [63:0] pair_data;
    wire [7:0] pair_keep;
    wire [128:0] pair_write_tag;
    wire pair_valid, pair_last, pair_ready;
    wire any_raw = s00_axis_tvalid || s01_axis_tvalid;
    wire raw_skew = (s00_axis_tvalid != s01_axis_tvalid) ||
        (any_raw && s00_axis_tlast != s01_axis_tlast);
    reg raw_fault = 0;
    reg seen_marker = 0;
    reg enable_lost = 0;
    wire start_marker = s00_axis_tdata[0];
    wire source_pair = rx_enable && !enable_lost && s00_axis_tvalid && s01_axis_tvalid && !raw_fault && !raw_skew;
    always @(posedge rf_clk) begin
        if (!rf_resetn) begin
            raw_fault <= 0;
            seen_marker <= 0;
            enable_lost <= 0;
        end else begin
            if (rx_enable && raw_skew) raw_fault <= 1;
            if (source_pair && start_marker) seen_marker <= 1;
            if (seen_marker && !rx_enable) enable_lost <= 1;
        end
    end
    assign s00_axis_tready=1'b1;
    assign s01_axis_tready=1'b1;
    wire overlap_bad_running;
    ssb_overlap_write_tags_observed overlap (
        .clk(rf_clk),.resetn(rf_resetn),.s_data({s01_axis_tdata,s00_axis_tdata}),
        .s_keep({s01_axis_tkeep,s00_axis_tkeep}),
        .s_valid(source_pair && (seen_marker || start_marker)),
        .s_start(start_marker),.s_last(s00_axis_tlast),.m_data(pair_data),
        .s_write_tag(ssb_write_tag),.m_write_tag(pair_write_tag),
        .m_keep(pair_keep),.m_valid(pair_valid),.m_last(pair_last),.m_ready(pair_ready),
        .faults(),.active_faults(),.fault_when_running(overlap_bad_running),.replayed(overlap_replayed),
        .idle(drain_bridge_idle)
    );
    ssb_axis_pair_split_001 to_router (
        .clk(rf_clk),.resetn(rf_resetn),.s_valid(pair_valid),.s_ready(pair_ready),
        .lane_ready({m01_axis_tready,m00_axis_tready}),
        .lane_valid({m01_axis_tvalid,m00_axis_tvalid}),.accepted_lanes()
    );
    assign {m01_axis_tdata,m00_axis_tdata}=pair_data;
    assign {m01_axis_tkeep,m00_axis_tkeep}=pair_keep;
    assign {m01_axis_tlast,m00_axis_tlast}={2{pair_last}};

    wire fft_pair_valid, fft_pair_last, join_bad_running;
    ssb_axis_pair_join_fault_001 from_router (
        .clk(rf_clk),.resetn(rf_resetn),.lane_data({s03_axis_tdata,s02_axis_tdata}),
        .lane_keep({s03_axis_tkeep,s02_axis_tkeep}),.lane_valid({s03_axis_tvalid,s02_axis_tvalid}),
        .lane_last({s03_axis_tlast,s02_axis_tlast}),.lane_ready({s03_axis_tready,s02_axis_tready}),
        .buffered_lanes(),.m_data({m03_axis_tdata,m02_axis_tdata}),.m_keep({m03_axis_tkeep,m02_axis_tkeep}),
        .m_valid(fft_pair_valid),.m_last(fft_pair_last),.m_ready(m02_axis_tready && m03_axis_tready),
        .fault(),.active_fault(),.fault_when_running(join_bad_running)
    );
    // The original guarded OFDM asserts both READY continuously. If that
    // contract changes, neither half may retire alone and the receiver stops.
    wire fft_ready_skew=fft_pair_valid && (m02_axis_tready!=m03_axis_tready);
    reg ready_skew_latched=0;
    always @(posedge rf_clk) begin
        if(!rf_resetn) ready_skew_latched<=0;
        else if(fft_ready_skew) ready_skew_latched<=1;
    end
    assign {m03_axis_tvalid,m02_axis_tvalid}={2{fft_pair_valid && !fft_ready_skew && !ready_skew_latched}};
    assign {m03_axis_tlast,m02_axis_tlast}={2{fft_pair_last}};
    // Observe the exact transfers accepted by the original endpoints.
    assign drain_router_admitted={m01_axis_tvalid && m01_axis_tready,
                                  m00_axis_tvalid && m00_axis_tready};
    assign drain_pair_retired=m02_axis_tvalid && m02_axis_tready &&
                              m03_axis_tvalid && m03_axis_tready;
    // Both router lanes own this tag before it is queued. The joined
    // handshake identifies the exact input accepted by the FFT wrapper.
    // Invalid tags still occupy one queue slot so epoch changes cannot
    // shift the alignment. Metadata failures do not control DATA or READY.
    wire [31:0] write_tag_faults;
    rx_input_context_queue #(.DEPTH(8),.CONTEXT_WIDTH(129)) write_tags (
        .clk(rf_clk),.resetn(rf_resetn),.first_input(pair_valid && pair_ready),
        .all_source_sof(drain_pair_retired),.abort_lifetime(input_fault),
        .upstream_faults(32'd0),.input_context(pair_write_tag),.enqueue_accepted(),.retire_accepted(),
        .source_context(fft_input_write_tag),.source_token_ordinal(),.source_faults(write_tag_faults),
        .faults(),.upstream_faults_latched(),.observed_inputs(),.observed_source_starts(),.queued()
    );
    assign input_write_tag_fault = write_tag_faults != 0;
    assign input_fault=fft_input_fault || (rf_resetn && ((rx_enable && raw_skew) || raw_fault ||
        (seen_marker && !rx_enable) || enable_lost || overlap_bad_running || join_bad_running || fft_ready_skew || ready_skew_latched));
endmodule
`default_nettype wire
