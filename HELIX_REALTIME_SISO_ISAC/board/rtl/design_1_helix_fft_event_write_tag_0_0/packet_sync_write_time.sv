// Recover the write tick for an address in the current packet-sync BRAM
// generation. The supplied tick belongs to the local write/read clock.
module packet_sync_write_time #(
    parameter integer ADDRESS_BITS = 14,
    parameter [63:0] WRITE_STEP = 64'd8
) (
    input wire clk, resetn,
    input wire [63:0] tick, epoch,
    input wire write_valid, write_known,
    input wire [ADDRESS_BITS-1:0] write_address,
    input wire read_valid,
    input wire [ADDRESS_BITS-1:0] read_address,
    output reg tag_valid,
    output reg [63:0] tag_write_tick, tag_epoch
);
    localparam [ADDRESS_BITS:0] DEPTH = {1'b1, {ADDRESS_BITS{1'b0}}};
    reg [ADDRESS_BITS:0] consecutive_writes;
    reg [ADDRESS_BITS-1:0] last_address;
    reg [63:0] last_tick, active_epoch;
    reg [63:0] previous_tick;
    reg clock_invalid;

    wire [ADDRESS_BITS-1:0] next_address = last_address + 1'b1;
    wire [ADDRESS_BITS-1:0] address_distance = last_address - read_address;
    wire [63:0] age = { {(64-ADDRESS_BITS){1'b0}}, address_distance } * WRITE_STEP;
    wire epoch_matches = epoch != 0 && epoch == active_epoch;
    wire clock_regressed = epoch_matches && tick < previous_tick;
    wire clock_valid = epoch != 0 && (!epoch_matches || (!clock_invalid && !clock_regressed));
    wire clock_forward = tick > last_tick;
    wire next_write = clock_valid && epoch_matches && consecutive_writes != 0 && clock_forward &&
                      tick - last_tick == WRITE_STEP && write_address == next_address;
    wire safe_read = clock_valid && epoch_matches && clock_forward && {1'b0, address_distance} < consecutive_writes &&
                     age <= last_tick &&
                     (!write_valid || (write_known && next_write && write_address != read_address));

    always @(posedge clk) begin
        tag_valid <= 1'b0;
        if (!resetn) begin
            last_tick <= 0;
            last_address <= 0;
            active_epoch <= 0;
            previous_tick <= 0;
            clock_invalid <= 1'b0;
            consecutive_writes <= 0;
            tag_write_tick <= 0;
            tag_epoch <= 0;
        end else begin
            previous_tick <= tick;
            if (!epoch_matches)
                clock_invalid <= 1'b0;
            else if (clock_regressed)
                clock_invalid <= 1'b1;
            if (read_valid && safe_read) begin
                tag_valid <= 1'b1;
                tag_write_tick <= last_tick - age;
                tag_epoch <= active_epoch;
            end
            if (!epoch_matches || !clock_valid) begin
                active_epoch <= epoch;
                consecutive_writes <= 0;
            end
            if (write_valid) begin
                last_address <= write_address;
                last_tick <= tick;
                if (!write_known || !clock_valid)
                    consecutive_writes <= 0;
                else if (!next_write)
                    consecutive_writes <= 1;
                else if (consecutive_writes < DEPTH)
                    consecutive_writes <= consecutive_writes + 1'b1;
            end
        end
    end
endmodule
