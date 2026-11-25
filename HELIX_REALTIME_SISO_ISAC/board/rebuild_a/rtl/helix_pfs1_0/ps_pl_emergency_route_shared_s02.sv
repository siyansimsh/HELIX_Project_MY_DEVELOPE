`timescale 1ns/1ps

// Logical stop boundary for fabric traffic. The caller owns the physical
// GPIO routes, clocks and resets. provider_fault_seen is a separate sticky
// observation, outside the existing PFS1 snapshot layout.
module ps_pl_emergency_route_shared_s02 #(
    parameter [31:0] WATCHDOG_TIMEOUT_CYCLES = 0,
    parameter integer ARM_EMIO = -1, HEARTBEAT_EMIO = -1,
    parameter integer OWNER_FAULT_EMIO = -1, PROVIDER_EMIO = -1,
    // F2 cold-start qualification, passed to the watchdog (monitor_clk) and fence tap (udp_clk).
    parameter integer QUAL_CYCLES = 262144
)(
    input wire monitor_clk, cfg_monitor_resetn, ps_resetn,
    input wire [94:0] emio_gpio_o, emio_gpio_t,
    input wire local_owner_fault,
    output wire gpio_outputs_enabled,
    input wire udp_clk, rf_clk, ps_clk,
    input wire udp_resetn, mac_rx_resetn, cfg_rf_resetn,
    input wire [31:0] udp_causes, rf_causes, ps_causes,
    input wire [191:0] owner_enqueued, owner_completed,
    output wire owner_permit, watchdog_emergency,
    output wire [31:0] watchdog_faults,
    output wire provider_fault_seen,
    output wire run_udp_resetn, run_rf_resetn, fault_irq_ps,
    output wire [31:0] first_causes,
    output wire snapshot_valid_ps,
    output wire [447:0] snapshot_ps,
    output wire s02_fabric_ready_udp, raw_lifetime_valid, retained_lifetime_valid,
    output wire [31:0] raw_reset_faults,
    output wire [4:0] startup_status_ps,
    // F2: sticky diagnostic, a reset was seen during a qualification window (PS-synchronized).
    output wire pre_qual_reset_ps
);
    // Neither a monitor edge nor a reset release is required to record this
    // request. Only FPGA configuration initializes the retained flag to zero.
    reg provider_event = 1'b0;
    wire provider_gpio_async, owner_fault_gpio_async, arm_gpio_async, heartbeat_gpio_async;
    localparam bit VALID_BINDING =
        ARM_EMIO >= 7 && ARM_EMIO < 95 && HEARTBEAT_EMIO >= 7 && HEARTBEAT_EMIO < 95 &&
        OWNER_FAULT_EMIO >= 7 && OWNER_FAULT_EMIO < 95 && PROVIDER_EMIO >= 7 && PROVIDER_EMIO < 95 &&
        ARM_EMIO != HEARTBEAT_EMIO && ARM_EMIO != OWNER_FAULT_EMIO && ARM_EMIO != PROVIDER_EMIO &&
        HEARTBEAT_EMIO != OWNER_FAULT_EMIO && HEARTBEAT_EMIO != PROVIDER_EMIO && OWNER_FAULT_EMIO != PROVIDER_EMIO;
    if (VALID_BINDING) begin : selected
        assign gpio_outputs_enabled = !(emio_gpio_t[ARM_EMIO] || emio_gpio_t[HEARTBEAT_EMIO] ||
                                        emio_gpio_t[OWNER_FAULT_EMIO] || emio_gpio_t[PROVIDER_EMIO]);
        assign arm_gpio_async = emio_gpio_o[ARM_EMIO];
        assign heartbeat_gpio_async = emio_gpio_o[HEARTBEAT_EMIO];
        // Each fault input is independently live whenever that output is driven.
        assign provider_gpio_async = !emio_gpio_t[PROVIDER_EMIO] && emio_gpio_o[PROVIDER_EMIO];
        assign owner_fault_gpio_async = !emio_gpio_t[OWNER_FAULT_EMIO] && emio_gpio_o[OWNER_FAULT_EMIO];
    end else begin : invalid
        assign {gpio_outputs_enabled, arm_gpio_async, heartbeat_gpio_async,
                provider_gpio_async, owner_fault_gpio_async} = 5'b0;
        initial $fatal(1,"Invalid or unallocated EMIO stop mapping");
    end
    always @(posedge monitor_clk or posedge provider_gpio_async)
        if (provider_gpio_async)
            provider_event <= 1'b1;

    assign provider_fault_seen = provider_gpio_async || provider_event;
    wire watchdog_permit;
    wire watchdog_armed, watchdog_arm_low_seen;
    // Runtime output disable is retained even if the monitor clock is stopped.
    wire output_disabled_while_armed = watchdog_armed && !gpio_outputs_enabled;
    wire watchdog_request_async = owner_fault_gpio_async || provider_fault_seen ||
                                  local_owner_fault || output_disabled_while_armed;
    wire [31:0] watchdog_age;
    wire [63:0] watchdog_heartbeat_count;

    wire watchdog_pre_qual_reset_seen, raw_pre_qual_reset_seen;
    ps_sideband_watchdog_emio_candidate_002 #(
        .TIMEOUT_CYCLES(WATCHDOG_TIMEOUT_CYCLES),
        .QUAL_CYCLES(QUAL_CYCLES)
    ) watchdog (
        .monitor_clk(monitor_clk),
        .cfg_monitor_resetn(cfg_monitor_resetn),
        .ps_resetn(ps_resetn),
        .fault_request_async(watchdog_request_async),
        .arm_level_async(arm_gpio_async),
        .arm_source_enabled_async(gpio_outputs_enabled),
        .heartbeat_toggle_async(heartbeat_gpio_async),
        .permit(watchdog_permit),
        .emergency_fault(watchdog_emergency),
        .armed(watchdog_armed),
        .arm_low_seen(watchdog_arm_low_seen),
        .faults(watchdog_faults),
        .age_cycles(watchdog_age),
        .heartbeat_count(watchdog_heartbeat_count),
        .pre_qual_reset_seen(watchdog_pre_qual_reset_seen)
    );

    // A sticky single-bit witness avoids decoding a changing Gray-unrelated
    // binary counter across a destination reset boundary.
    reg first_heartbeat_seen = 1'b0;
    always @(posedge monitor_clk)
        if (watchdog_heartbeat_count != 0)
            first_heartbeat_seen <= 1'b1;
    assign owner_permit = gpio_outputs_enabled && watchdog_permit && first_heartbeat_seen;
    wire retained_ps_emergency = provider_fault_seen || watchdog_emergency;

    // This observation captures a fault even with every clock stopped.
    // The fabric inhibit continues to consume the original asynchronous level.
    reg startup_fault_event = 1'b0;
    always @(posedge monitor_clk or posedge retained_ps_emergency)
        if (retained_ps_emergency)
            startup_fault_event <= 1'b1;

    // A heartbeat is only counted once armed. The first-heartbeat witness
    // therefore represents monitor-side readiness until a retained fault.
    // Each PS synchronizer sees a single launch register.
    wire [4:0] startup_levels = {startup_fault_event, watchdog_heartbeat_count[0],
                                 first_heartbeat_seen, watchdog_armed, watchdog_arm_low_seen};
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [4:0] startup_sync0 = 0;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [4:0] startup_sync1 = 0;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [4:0] startup_sync2 = 0;
    always @(posedge ps_clk) begin
        startup_sync0 <= startup_levels;
        startup_sync1 <= startup_sync0;
        startup_sync2 <= startup_sync1;
    end
    wire fabric_fault_irq_ps;
    assign fault_irq_ps = startup_sync2[4] | fabric_fault_irq_ps;
    assign startup_status_ps = {fault_irq_ps, startup_sync2[3],
                                 startup_sync2[2] && !startup_sync2[4], startup_sync2[1:0]};

    platform_fault_fence_shared_s02 #(.QUAL_CYCLES(QUAL_CYCLES)) fabric_fence (
        .udp_clk(udp_clk), .rf_clk(rf_clk), .ps_clk(ps_clk),
        .udp_resetn(udp_resetn), .mac_rx_resetn(mac_rx_resetn),
        .cfg_rf_resetn(cfg_rf_resetn),
        .retained_ps_emergency(retained_ps_emergency),
        .emergency_event(startup_fault_event),
        .udp_causes(udp_causes), .rf_causes(rf_causes), .ps_causes(ps_causes),
        .owner_enqueued(owner_enqueued), .owner_completed(owner_completed),
        .run_udp_resetn(run_udp_resetn), .run_rf_resetn(run_rf_resetn),
        .fault_irq_ps(fabric_fault_irq_ps), .first_causes(first_causes),
        .snapshot_valid_ps(snapshot_valid_ps), .snapshot_ps(snapshot_ps),
        .s02_fabric_ready_udp(s02_fabric_ready_udp), .raw_lifetime_valid(raw_lifetime_valid), .retained_lifetime_valid(retained_lifetime_valid),
        .raw_reset_faults(raw_reset_faults),
        .raw_pre_qual_reset_seen(raw_pre_qual_reset_seen)
    );
    // F2: each sticky witness is a single launch register; synchronize separately, OR in PS.
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] pre_qual_sync0 = 0;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] pre_qual_sync1 = 0;
    (* ASYNC_REG = "TRUE", SHREG_EXTRACT = "NO" *) reg [1:0] pre_qual_sync2 = 0;
    always @(posedge ps_clk) begin
        pre_qual_sync0 <= {raw_pre_qual_reset_seen, watchdog_pre_qual_reset_seen};
        pre_qual_sync1 <= pre_qual_sync0;
        pre_qual_sync2 <= pre_qual_sync1;
    end
    assign pre_qual_reset_ps = |pre_qual_sync2;
endmodule
