`timescale 1ps/1ps
// Rebuild A netlist constant check (port-only; no defparam, no hierarchical reference).
// The same TB is elaborated twice: against the RTL (board/ + rebuild_a overlay) and against the
// write_verilog -mode funcsim netlists of the rebuilt PFS1 and HPM1 child DCPs. Event times seen on
// ports must be identical, which shows the netlists carry the RTL constants:
//   W-a     WATCHDOG_TIMEOUT_CYCLES = 12,500,000 -> last heartbeat edge to watchdog_faults[5] (F_TIMEOUT)
//   F2      QUAL_CYCLES / STARTUP_QUAL_CYCLES = 262,144 -> run_udp_resetn / run_rf_resetn release,
//           first HPM1 ctrl_arready (the bridge does not accept AR before startup_armed)
// Stimulus follows results/pfs1_f2_candidate_001/tb/tb_f2.sv (standard FSBL pl_resetn0 sequence,
// L0=0, follow-mode PHY reset, config_gpio, ARM + heartbeat, heartbeat stop).
// Plusargs: CASE, OUT, APP_NS, ARM_NS, HB_PERIOD_NS, HB_STOP_NS, T_END_NS (all relative to t_final).
module netcheck_tb;
  real CLK0_NS = 10.00001, CLK1_NS = 8.00008, UDP_NS = 6.4, RF_NS = 4.0690104;
  real APP, ARM, HB_PERIOD, HB_STOP, T_END;
  string CASE_ID, OUT;
  initial begin
    if (!$value$plusargs("CASE=%s", CASE_ID)) CASE_ID = "N1";
    if (!$value$plusargs("OUT=%s", OUT)) OUT = "netcheck.tsv";
    if (!$value$plusargs("APP_NS=%f", APP)) APP = 5000000.0;
    if (!$value$plusargs("ARM_NS=%f", ARM)) ARM = 5500000.0;
    if (!$value$plusargs("HB_PERIOD_NS=%f", HB_PERIOD)) HB_PERIOD = 5000.0;
    if (!$value$plusargs("HB_STOP_NS=%f", HB_STOP)) HB_STOP = 6000000.0;
    if (!$value$plusargs("T_END_NS=%f", T_END)) T_END = 110000000.0;
  end

  reg pl_clk0 = 0, pl_clk1 = 0, udp_clk = 0, rf_clk = 0, pl_resetn0 = 0, udp_base = 0;
  reg [94:0] emio_o = 95'd0, emio_t = {95{1'b1}};
  realtime t_final = 0;
  initial begin #(1.3*1000); forever #(CLK0_NS*500.0) pl_clk0 = ~pl_clk0; end
  initial begin #(2.7*1000); forever #(CLK1_NS*500.0) pl_clk1 = ~pl_clk1; end
  initial begin #(0.9*1000); forever #(UDP_NS*500.0) udp_clk = ~udp_clk; end
  initial begin #(0.4*1000); forever #(RF_NS*500.0) rf_clk = ~rf_clk; end
  // FSBL: low 5 us, high 1 us, low 1 us, high (L0 = 0, MODE = std)
  initial begin
    #(5000.0*1000); pl_resetn0 = 1; #(1000.0*1000); pl_resetn0 = 0; #(1000.0*1000); pl_resetn0 = 1;
    t_final = $realtime;
  end
  // PHY reset follows pl_resetn0 with 3 us delay (UDPMODE = follow)
  integer gen = 0;
  always @(pl_resetn0) begin
    gen = gen + 1;
    if (!pl_resetn0) udp_base = 0;
    else fork automatic integer g = gen; begin #(3000.0*1000); if (g == gen && pl_resetn0) udp_base = 1; end join_none
  end
  wire udp_resetn = udp_base, mac_rx_resetn = udp_base;
  realtime t_last_hb = -1;
  initial begin
    wait (t_final != 0);
    #(APP*1000); emio_t = 95'd0;                       // config_gpio
    #((ARM - APP)*1000); emio_o[31] = 1;              // ARM
    forever begin
      #(HB_PERIOD*1000);
      if (($realtime - t_final) < HB_STOP*1000) begin emio_o[32] = ~emio_o[32]; t_last_hb = $realtime; end
    end
  end

  wire [0:0] pfs_axi_aresetn_v, cfg_monitor_resetn_v, cfg_rf_resetn_v;
  design_1_rst_ps8_0_96M_0 rst0 (.slowest_sync_clk(pl_clk0), .ext_reset_in(pl_resetn0), .aux_reset_in(1'b1),
    .mb_debug_sys_rst(1'b0), .dcm_locked(1'b1), .mb_reset(), .bus_struct_reset(), .peripheral_reset(),
    .interconnect_aresetn(), .peripheral_aresetn(pfs_axi_aresetn_v));
  design_1_rst_ddr4_0_333M1_0 rst1 (.slowest_sync_clk(pl_clk1), .ext_reset_in(pl_resetn0), .aux_reset_in(1'b1),
    .mb_debug_sys_rst(1'b0), .dcm_locked(1'b1), .mb_reset(), .bus_struct_reset(), .peripheral_reset(),
    .interconnect_aresetn(), .peripheral_aresetn(cfg_monitor_resetn_v));
  design_1_rst_ps8_0_96M3_0 rst3 (.slowest_sync_clk(rf_clk), .ext_reset_in(pl_resetn0), .aux_reset_in(1'b1),
    .mb_debug_sys_rst(1'b0), .dcm_locked(1'b1), .mb_reset(), .bus_struct_reset(), .peripheral_reset(),
    .interconnect_aresetn(), .peripheral_aresetn(cfg_rf_resetn_v));
  wire pfs_axi_aresetn = pfs_axi_aresetn_v[0], cfg_monitor_resetn = cfg_monitor_resetn_v[0], cfg_rf_resetn = cfg_rf_resetn_v[0];

  reg [11:0] araddr = 0; reg arvalid = 0, rready = 0;
  wire arready, rvalid, awready, wready, bvalid; wire [31:0] rdata; wire [1:0] rresp, bresp;
  wire gpio_outputs_enabled, owner_permit, watchdog_emergency, provider_fault_seen;
  wire [31:0] watchdog_faults, first_causes, raw_reset_faults, pfs_local_faults, hpm1_causes;
  wire run_udp_resetn, run_rf_resetn, s02_fabric_ready_udp, raw_lifetime_valid, retained_lifetime_valid;
  wire snapshot_valid_ps, pfs_irq; wire [447:0] snapshot_ps; wire [4:0] startup_status_ps;
  design_1_helix_pfs1_0_1 dut (
    .ps_clk(pl_clk0), .pfs_axi_aresetn(pfs_axi_aresetn), .ps_resetn(pl_resetn0),
    .monitor_clk(pl_clk1), .cfg_monitor_resetn(cfg_monitor_resetn),
    .emio_gpio_o(emio_o), .emio_gpio_t(emio_t), .local_owner_fault(1'b0),
    .udp_clk(udp_clk), .rf_clk(rf_clk), .udp_resetn(udp_resetn), .mac_rx_resetn(mac_rx_resetn),
    .cfg_rf_resetn(cfg_rf_resetn), .udp_causes(32'd0), .rf_causes(32'd0), .ps_causes(hpm1_causes),
    .owner_enqueued(192'd0), .owner_completed(192'd0),
    .gpio_outputs_enabled(gpio_outputs_enabled), .owner_permit(owner_permit),
    .watchdog_emergency(watchdog_emergency), .provider_fault_seen(provider_fault_seen),
    .watchdog_faults(watchdog_faults), .run_udp_resetn(run_udp_resetn), .run_rf_resetn(run_rf_resetn),
    .first_causes(first_causes), .raw_reset_faults(raw_reset_faults), .pfs_local_faults(pfs_local_faults),
    .s02_fabric_ready_udp(s02_fabric_ready_udp), .raw_lifetime_valid(raw_lifetime_valid),
    .retained_lifetime_valid(retained_lifetime_valid), .snapshot_valid_ps(snapshot_valid_ps),
    .snapshot_ps(snapshot_ps), .startup_status_ps(startup_status_ps), .pfs_irq(pfs_irq),
    .pfs_awaddr(12'd0), .pfs_awprot(3'd0), .pfs_awvalid(1'b0), .pfs_awready(awready),
    .pfs_wdata(32'd0), .pfs_wstrb(4'd0), .pfs_wvalid(1'b0), .pfs_wready(wready),
    .pfs_bresp(bresp), .pfs_bvalid(bvalid), .pfs_bready(1'b1),
    .pfs_araddr(araddr), .pfs_arprot(3'd0), .pfs_arvalid(arvalid), .pfs_arready(arready),
    .pfs_rdata(rdata), .pfs_rresp(rresp), .pfs_rvalid(rvalid), .pfs_rready(rready));

  // HPM1 at its BD wrapper; ctrl AR is offered continuously from t_final, first ARREADY = startup_armed.
  reg h_arvalid = 0;
  wire h_arready;
  design_1_helix_hpm1_control_0_0 hpm1 (
    .ps_clk(pl_clk0), .ps_axi_aresetn(pfs_axi_aresetn), .ps_resetn(pl_resetn0),
    .ctrl_clk(udp_clk), .ctrl_resetn(run_udp_resetn), .target_resetn(), .event_irq_ctrl(1'b0), .irq_ps(),
    .external_ps_causes(32'd0), .combined_ps_causes(hpm1_causes),
    .ctrl_awaddr(14'd0), .ctrl_awprot(3'd0), .ctrl_awvalid(1'b0), .ctrl_awready(), .ctrl_wdata(32'd0),
    .ctrl_wstrb(4'd0), .ctrl_wvalid(1'b0), .ctrl_wready(), .ctrl_bresp(), .ctrl_bvalid(), .ctrl_bready(1'b1),
    .ctrl_araddr(14'h3ffc), .ctrl_arprot(3'd0), .ctrl_arvalid(h_arvalid), .ctrl_arready(h_arready),
    .ctrl_rdata(), .ctrl_rresp(), .ctrl_rvalid(), .ctrl_rready(1'b1),
    .axm_awready(1'b0), .axm_wready(1'b0), .axm_bresp(2'd0), .axm_bvalid(1'b0), .axm_arready(1'b0),
    .axm_rdata(32'd0), .axm_rresp(2'd0), .axm_rvalid(1'b0),
    .hwe_awready(1'b0), .hwe_wready(1'b0), .hwe_bresp(2'd0), .hwe_bvalid(1'b0), .hwe_arready(1'b0),
    .hwe_rdata(32'd0), .hwe_rresp(2'd0), .hwe_rvalid(1'b0),
    .lwe_awready(1'b0), .lwe_wready(1'b0), .lwe_bresp(2'd0), .lwe_bvalid(1'b0), .lwe_arready(1'b0),
    .lwe_rdata(32'd0), .lwe_rresp(2'd0), .lwe_rvalid(1'b0));

  realtime t_udp = -1, t_rf = -1, t_harm = -1, t_permit = -1, t_timeout = -1, t_other_fault = -1;
  always @(posedge run_udp_resetn) if (t_udp < 0) t_udp = $realtime;
  always @(posedge run_rf_resetn) if (t_rf < 0) t_rf = $realtime;
  always @(posedge owner_permit) if (t_permit < 0) t_permit = $realtime;
  always @(posedge watchdog_faults[5]) if (t_timeout < 0) t_timeout = $realtime;
  wire other_fault = (watchdog_faults & ~32'h20) != 0 || pfs_local_faults != 0 || raw_reset_faults != 0;
  always @(posedge other_fault) if (t_other_fault < 0) t_other_fault = $realtime;
  initial begin
    wait (t_final != 0);
    @(posedge udp_clk); h_arvalid <= 1;
    do @(posedge udp_clk); while (!h_arready);
    t_harm = $realtime; h_arvalid <= 0;
  end

  task automatic axi_read(input [11:0] a, output [31:0] d);
    @(posedge pl_clk0); araddr <= a; arvalid <= 1; rready <= 1;
    do @(posedge pl_clk0); while (!arready);
    arvalid <= 0;
    while (!rvalid) @(posedge pl_clk0);
    d = rdata; @(posedge pl_clk0); rready <= 0;
  endtask
  function automatic string rel(realtime t); return (t < 0) ? "-" : $sformatf("%0.3f", (t - t_final) / 1000.0); endfunction

  initial begin : run
    reg [31:0] su_pre, su_end, lf_end; integer fd;
    wait (t_final != 0);
    #((ARM - 100000.0)*1000); axi_read(12'h200, su_pre);         // after config_gpio, before ARM
    #((T_END - ARM + 100000.0)*1000); axi_read(12'h200, su_end); axi_read(12'h00C, lf_end);
    fd = $fopen(OUT, "a");
    $fdisplay(fd, "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t0x%08h\t0x%08h\t0x%08h\t0x%08h\t0x%08h\t%0d%0d%0d",
      CASE_ID, rel(t_udp), rel(t_rf), rel(t_harm), rel(t_permit), rel(t_last_hb), rel(t_timeout), rel(t_other_fault),
      su_pre, su_end, lf_end, watchdog_faults, raw_reset_faults, run_udp_resetn, run_rf_resetn, owner_permit);
    $fclose(fd);
    $display("NETCHECK %s udp=%s rf=%s hpm1_arready=%s permit=%s last_hb=%s timeout=%s other_fault=%s",
      CASE_ID, rel(t_udp), rel(t_rf), rel(t_harm), rel(t_permit), rel(t_last_hb), rel(t_timeout), rel(t_other_fault));
    $finish;
  end
endmodule
