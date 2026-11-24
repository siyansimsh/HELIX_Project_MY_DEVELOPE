`default_nettype none

// Both lanes share one RF clock and one session reset. The paired producer
// holds its word until both router inputs have accepted their lanes.
module ssb_axis_pair_split_001 (
    input wire clk, resetn,
    input wire s_valid,
    output wire s_ready,
    input wire [1:0] lane_ready,
    output wire [1:0] lane_valid,
    output reg [1:0] accepted_lanes
);
    assign lane_valid={2{s_valid&&resetn}} & ~accepted_lanes;
    assign s_ready=resetn && (&(accepted_lanes | lane_ready));

    always @(posedge clk) begin
        if(!resetn || (s_valid && s_ready))
            accepted_lanes<=0;
        else
            accepted_lanes<=accepted_lanes | (lane_valid & lane_ready);
    end
endmodule

// Keep FIFO order independently on each router output and retire only a
// corresponding I/Q pair. A conflicting qualifier requests session reset.
module ssb_axis_pair_join_fault_001 (
    input wire clk, resetn,
    input wire [63:0] lane_data,
    input wire [7:0] lane_keep,
    input wire [1:0] lane_valid, lane_last,
    output wire [1:0] lane_ready,
    output reg [1:0] buffered_lanes,
    output wire [63:0] m_data,
    output wire [7:0] m_keep,
    output wire m_valid, m_last,
    input wire m_ready,
    output reg fault,
    output wire active_fault,
    output wire fault_when_running
);
    reg [63:0] held_data;
    reg [7:0] held_keep;
    reg [1:0] held_last;
    wire mismatch=(&buffered_lanes) && ((held_last[0]!=held_last[1]) || held_keep!=8'hff);
    wire retire=m_valid && m_ready;
    assign active_fault=fault || (resetn && mismatch);
    assign fault_when_running=fault || mismatch;
    assign m_valid=resetn && (&buffered_lanes) && !mismatch && !fault;
    assign m_last=m_valid && held_last[0];
    assign m_data=m_valid ? held_data : 64'd0;
    assign m_keep=m_valid ? held_keep : 8'd0;
    assign lane_ready={2{resetn && !fault && !mismatch}} & (~buffered_lanes | {2{retire}});

    for(genvar lane=0; lane<2; lane=lane+1) begin: half
        always @(posedge clk) begin
            if(!resetn) begin
                buffered_lanes[lane]<=0;
                held_data[lane*32+:32]<=0;
                held_keep[lane*4+:4]<=0;
                held_last[lane]<=0;
            end else if(lane_ready[lane] && lane_valid[lane]) begin
                buffered_lanes[lane]<=1;
                held_data[lane*32+:32]<=lane_data[lane*32+:32];
                held_keep[lane*4+:4]<=lane_keep[lane*4+:4];
                held_last[lane]<=lane_last[lane];
            end else if(retire) begin
                buffered_lanes[lane]<=0;
            end
        end
    end

    always @(posedge clk) begin
        if(!resetn)
            fault<=0;
        else if(mismatch)
            fault<=1;
    end
endmodule
`default_nettype wire
