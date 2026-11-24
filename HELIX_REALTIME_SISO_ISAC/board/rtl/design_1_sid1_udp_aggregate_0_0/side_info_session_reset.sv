`timescale 1ps/1fs

// Both write clocks must complete their eight reset edges before either
// side opens. Use local asynchronous assertion and synchronize peer readiness
// as data. AND the two readiness bits after the same two local sampling edges.
module side_info_session_reset (
    input wire udp_clk, adc_clk, raw_resetn,
    output wire udp_resetn, adc_resetn
);
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] adc_raw_release = 0, udp_raw_release = 0;
    always @(posedge adc_clk or negedge raw_resetn) begin
        if (!raw_resetn) adc_raw_release <= 0;
        else adc_raw_release <= {adc_raw_release[0], 1'b1};
    end
    always @(posedge udp_clk or negedge raw_resetn) begin
        if (!raw_resetn) udp_raw_release <= 0;
        else udp_raw_release <= {udp_raw_release[0], 1'b1};
    end

    (* SHREG_EXTRACT = "NO" *) reg [7:0] adc_hold = 0, udp_hold = 0;
    always @(posedge adc_clk or negedge adc_raw_release[1]) begin
        if (!adc_raw_release[1]) adc_hold <= 0;
        else adc_hold <= {adc_hold[6:0], 1'b1};
    end
    always @(posedge udp_clk or negedge udp_raw_release[1]) begin
        if (!udp_raw_release[1]) udp_hold <= 0;
        else udp_hold <= {udp_hold[6:0], 1'b1};
    end

    (* SHREG_EXTRACT = "NO" *) reg [1:0] adc_local_seen = 0, udp_local_seen = 0;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] udp_seen_in_adc = 0, adc_seen_in_udp = 0;
    always @(posedge adc_clk or negedge adc_raw_release[1]) begin
        if (!adc_raw_release[1]) begin
            adc_local_seen <= 0;
            udp_seen_in_adc <= 0;
        end else begin
            adc_local_seen <= {adc_local_seen[0], adc_hold[7]};
            udp_seen_in_adc <= {udp_seen_in_adc[0], udp_hold[7]};
        end
    end
    always @(posedge udp_clk or negedge udp_raw_release[1]) begin
        if (!udp_raw_release[1]) begin
            udp_local_seen <= 0;
            adc_seen_in_udp <= 0;
        end else begin
            udp_local_seen <= {udp_local_seen[0], udp_hold[7]};
            adc_seen_in_udp <= {adc_seen_in_udp[0], adc_hold[7]};
        end
    end

    assign adc_resetn = adc_local_seen[1] && udp_seen_in_adc[1];
    assign udp_resetn = udp_local_seen[1] && adc_seen_in_udp[1];
endmodule
