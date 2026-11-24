`timescale 1ns/1ps
module rx_packet_sync_tag_mount (
    input wire adc_clk,
    input wire owner_resetn, ssb_resetn, fft_data_resetn, fft_event_resetn,
    input wire pipeline_drained,
    input wire [29:0] bram_access,
    output wire tag_enabled,
    output wire [63:0] clock_epoch,
    output wire [128:0] axis_write_tag
);
    wire lifetime_enabled;
    reg [63:0] local_tick;
    wire exhausted = &local_tick;
    wire [63:0] valid_epoch = tag_enabled ? clock_epoch : 64'd0;

    rx_tag_lifetime lifetime (
        .adc_clk(adc_clk), .owner_resetn(owner_resetn), .ssb_resetn(ssb_resetn),
        .fft_data_resetn(fft_data_resetn), .fft_event_resetn(fft_event_resetn),
        .pipeline_drained(pipeline_drained), .tag_enabled(lifetime_enabled),
        .epoch(clock_epoch), .epoch_exhausted()
    );
    assign tag_enabled = lifetime_enabled && !exhausted;

    // This is the local BRAM clock tick. Physical rate and phase are
    // qualified separately at the RXM1 publisher.
    always @(posedge adc_clk) begin
        if (!owner_resetn)
            local_tick <= 0;
        else if (!exhausted)
            local_tick <= local_tick + 1'b1;
    end

    wire read_tag_valid;
    wire [63:0] read_tick, read_epoch;
    packet_sync_write_time bram_history (
        .clk(adc_clk), .resetn(owner_resetn && ssb_resetn), .tick(local_tick), .epoch(valid_epoch),
        .write_valid(bram_access[29]), .write_known(tag_enabled), .write_address(bram_access[27:14]),
        .read_valid(bram_access[28]), .read_address(bram_access[13:0]),
        .tag_valid(read_tag_valid), .tag_write_tick(read_tick), .tag_epoch(read_epoch)
    );

    // The BRAM read tag appears with the BRAM data and needs the same final
    // register as the SSB AXI output before the two can be associated.
    reg [128:0] delayed_read_tag;
    always @(posedge adc_clk) begin
        if (tag_enabled && read_tag_valid && read_epoch == clock_epoch)
            delayed_read_tag <= {1'b1, read_epoch, read_tick};
        else
            delayed_read_tag <= 0;
    end
    assign axis_write_tag = tag_enabled && delayed_read_tag[127:64] == clock_epoch ? delayed_read_tag : 129'd0;
endmodule
