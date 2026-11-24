`timescale 1ns/1ps
`default_nettype none

// The legacy source cannot take backpressure. With the BW_LOW cadence, an
// overlapping marker and (at most) its following sample are sufficient to finish
// the old frame, then replay the true marker/payload during empty ingress edges.
// Any unsupported cadence or stalled admission latches an error before an
// unaccounted word can be presented as a valid continuation. A held AXIS output
// remains stable through a stall until accepted or reset by its owner.
module ssb_overlap_write_tags_observed #(
    parameter integer FRAME_WORDS=15474
)(
    input wire clk,resetn,
    input wire [63:0] s_data,
    input wire [7:0] s_keep,
    input wire [128:0] s_write_tag,
    input wire s_valid,s_start,s_last,
    output wire [63:0] m_data,
    output wire [7:0] m_keep,
    output wire [128:0] m_write_tag,
    output reg m_valid,
    output wire m_last,
    input wire m_ready,
    output reg [3:0] faults,
    output wire [3:0] active_faults,
    output wire fault_when_running,
    output reg replayed,
    output wire idle
);
    localparam integer COUNT_WIDTH=$clog2(FRAME_WORDS+1);
    localparam [1:0] NORMAL=0, FILL_TAIL=1, REPLAY=2;
    localparam [3:0] F_FIELDS=1, F_WINDOW=2, F_NO_ROOM=4, F_REPLAY_COLLISION=8;
    localparam [63:0] CLEAR_MARK_BITS=~64'h0000000000010001;
    reg [COUNT_WIDTH-1:0] words;
    reg [1:0] state;
    reg [63:0] held_data,saved_first,saved_second;
    reg [128:0] held_tag,saved_first_tag,saved_second_tag;
    reg held_last,replay_two,replay_second;
    wire output_room=!m_valid || m_ready;
    // Decode the next window in parallel with the counter update. The
    // qualifier seen by same-edge admission always describes current words.
    reg at_start,is_final,is_overlap_start;
    wire fields_bad = s_keep!=8'hff || s_data[0]!=s_start || s_data[16]!=s_start;
    wire window_bad =
        (state==FILL_TAIL && (s_start || s_last)) ||
        (state==NORMAL && s_start && (s_last || (!at_start && !is_overlap_start))) ||
        (state==NORMAL && !s_start && (at_start || s_last!=is_final));
    reg [3:0] rejected;

    // Use the same pre-edge classification for admission and the sticky
    // diagnostic. A rejected input and a downstream grid LAST can coincide.
    always @* begin
        rejected=0;
        if (resetn && faults==0 && s_valid) begin
            if (fields_bad)
                rejected=F_FIELDS;
            else if (state==REPLAY)
                rejected=F_REPLAY_COLLISION;
            else if (!output_room)
                rejected=F_NO_ROOM;
            else if (window_bad)
                rejected=F_WINDOW;
        end
    end
    assign active_faults=faults | rejected;
    // The parent applies rf_resetn to this boolean. Keep the priority-coded
    // diagnostic and queued data on their original clock edges.
    assign fault_when_running = (faults!=0) ||
        (s_valid && (fields_bad || state==REPLAY || !output_room || window_bad));

    assign m_data=m_valid ? held_data : 64'd0;
    assign m_keep=m_valid ? 8'hff : 8'd0;
    assign m_write_tag=m_valid ? held_tag : 129'd0;
    assign m_last=m_valid && held_last;
    assign idle=resetn && state==NORMAL && at_start && !m_valid && !s_valid;

    task automatic clear_words;
        words<=0;
        at_start<=1;
        is_final<=COUNT_WIDTH'(FRAME_WORDS-1)==0;
        is_overlap_start<=COUNT_WIDTH'(FRAME_WORDS-1)==0 || COUNT_WIDTH'(FRAME_WORDS-2)==0;
    endtask

    task automatic advance_words;
        words<=words+1'b1;
        at_start<=&words;
        is_final<=words==COUNT_WIDTH'(FRAME_WORDS-2);
        is_overlap_start<=words==COUNT_WIDTH'(FRAME_WORDS-2) || words==COUNT_WIDTH'(FRAME_WORDS-3);
    endtask

    task automatic put_word(input [63:0] data,input last,input [128:0] tag);
        held_data<=data;
        held_tag<=tag;
        held_last<=last;
        m_valid<=1;
    endtask

    always @(posedge clk) begin
        replayed<=0;
        if (!resetn) begin
            clear_words();
            state<=NORMAL;
            saved_first<=0;
            saved_second<=0;
            held_data<=0;
            held_tag<=0;
            saved_first_tag<=0;
            saved_second_tag<=0;
            held_last<=0;
            m_valid<=0;
            replay_two<=0;
            replay_second<=0;
            faults<=0;
        end else begin
            if (output_room) m_valid<=0;
            faults<=active_faults;
            if (active_faults==0) begin
                if (state==REPLAY && output_room) begin
                    put_word(replay_second ? saved_second : saved_first,1'b0,
                             replay_second ? saved_second_tag : saved_first_tag);
                    replayed<=1;
                    advance_words();
                    if (replay_two && !replay_second)
                        replay_second<=1;
                    else
                        state<=NORMAL;
                end else if (s_valid) begin
                    if (state==FILL_TAIL) begin
                        saved_second<=s_data;
                        saved_second_tag<=s_write_tag;
                        put_word(s_data & CLEAR_MARK_BITS,1'b1,s_write_tag);
                        state<=REPLAY;
                        clear_words();
                    end else if (s_start && !at_start) begin
                        saved_first<=s_data;
                        saved_first_tag<=s_write_tag;
                        replay_two<=!is_final;
                        replay_second<=0;
                        put_word(s_data & CLEAR_MARK_BITS,is_final,s_write_tag);
                        state<=is_final ? REPLAY : FILL_TAIL;
                        clear_words();
                    end else begin
                        put_word(s_data,s_last,s_write_tag);
                        if(s_last) clear_words();
                        else advance_words();
                    end
                end
            end
        end
    end
endmodule
`default_nettype wire
