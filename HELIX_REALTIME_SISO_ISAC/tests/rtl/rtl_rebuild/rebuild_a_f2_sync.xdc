# Rebuild A: constraints for the synchronizers F2 adds (appended to closure.xdc by rebuild_a.py only;
# these cells do not exist in the reference 5f290515). Decided 2026-11-25 after rtl_rebuild_a_002
# (WNS -0.679 ns on pre_qual_sync0_reg[1]/D, timed as related clocks with a 0.400 ns requirement).
# Inventory of everything F2 adds that crosses a clock (rtl_rebuild_a_002_f2sync_001/work/F2_SYNC.tsv):
#   stop_boundary/pre_qual_sync0..2_reg[1:0]  3-stage ASYNC_REG into clk_pl_0 (all six ASYNC_REG=1)
#     [0] from watchdog/pre_qual_seen_reg               (clk_pl_1, 8.000 ns)
#     [1] from fabric_fence/raw_lifetime/pre_qual_seen_reg (txoutclk_out[0], 6.400 ns)
#   stop_boundary/watchdog/ps_qual_release/release_pipe_reg[1:0]  legacy_domain_reset_release, ASYNC_REG=1:
#     async assert from PS ps_resetn (pl_resetn0, no launching clock), two-edge release in clk_pl_1;
#     stage-0 D is constant, stage-1 D is same-domain (8.000 ns, +7.612 ns).
# CSR / fence / HPM1 qualification counters read only existing synchronizer outputs (same domain).
#
# Stage-1 data budgets: the shorter of the two clock periods (user rule 2026-11-25). Sticky one-bit
# levels; the 3-stage chain bounds metastability; datapath-only keeps the routed delay bounded.
set_max_delay -datapath_only -from [get_cells {design_1_i/helix_pfs1_0/inst/stop_boundary/watchdog/pre_qual_seen_reg}] -to [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/pre_qual_sync0_reg[0]/D}] 8.000
set_max_delay -datapath_only -from [get_cells {design_1_i/helix_pfs1_0/inst/stop_boundary/fabric_fence/raw_lifetime/pre_qual_seen_reg}] -to [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/pre_qual_sync0_reg[1]/D}] 6.400
# ps_qual_release: async assert, clk_pl_1 release -- same basis as closure section E2 (ctrl_startup_release).
set_false_path -to [get_pins -of_objects [get_cells {design_1_i/helix_pfs1_0/inst/stop_boundary/watchdog/ps_qual_release/release_pipe_reg[*]}] -filter {REF_PIN_NAME == CLR || REF_PIN_NAME == PRE}]
