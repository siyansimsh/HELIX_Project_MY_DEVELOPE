# CDC-7 waiver: HPM1 ctrl_reset_event asynchronous capture (decided 2026-11-24, user-approved).
# Source: PFS udp_release/release_pipe_reg[1] (CTRL domain, txoutclk_out[0]) = HPM1 ctrl_resetn.
# Destination: HPM1 bridge ctrl_reset_event_reg/PRE (ps_clk FDPE, PRE = !ctrl_resetn, D = armed ? Q : 0).
# Rationale (docs/RX_BOARD_TIMING_REVIEW.md, "RTL 完整重建（rtl_rebuild_004）" CDC-7 analysis):
#  - assertion is asynchronous and immediate; no metastability on assertion, no missed event;
#  - once startup_armed, D = Q = 1, so release cannot change the flop;
#  - at cold start the flop is masked: warm_reset = startup_armed && ..., startup_armed needs the
#    two-stage ctrl_startup_release, and target_resetn keeps all target AXI valids low;
#  - worst case is the warm-reset indication releasing one ps_clk cycle later.
#    (2026-11-25: probabilistic, not guaranteed; the synchronizer lowers the chance that metastability
#    propagates. Not quantified: report_synchronizer_mtbf does not cover this PRE capture FF.)
# Applied together with closure section E (set_false_path -setup -to .../ctrl_reset_event_reg/PRE).
create_waiver -type CDC -id {CDC-7} -user "helix_isac" -tags "HPM1_CTRL_RESET_EVENT" \
  -description "HPM1 ctrl_reset_event async capture: assertion async; armed D=Q=1; cold start masked by startup_armed and target_resetn; worst case warm-reset indication one ps_clk late (decided 2026-11-24)" \
  -from [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/fabric_fence/udp_release/release_pipe_reg[1]/C}] \
  -to [get_pins {design_1_i/helix_hpm1_control_0/inst/bridge/ctrl_reset_event_reg/PRE}]
