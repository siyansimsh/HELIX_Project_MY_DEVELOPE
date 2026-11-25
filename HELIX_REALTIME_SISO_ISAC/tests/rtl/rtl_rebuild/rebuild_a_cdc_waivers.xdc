# Rebuild A CDC waivers (user-approved 2026-11-25), applied after cdc7_waiver.xdc and cdc_critical_waivers.xdc.
# Row 2 of CDC_CRITICAL_REVIEW_001 (clk_pl_1 -> clk_out1, PFS permit stop conditions into the DAC release
# xpm_cdc_async_rst CLR) is re-reported with a different representative source register after F2:
#  - 5f290515: report_cdc named watchdog/armed_reg/C (row 2 waivers pin that source); rebuild A names
#    watchdog/sticky_faults_reg[4]/C. sticky_faults_reg[4] was already in the same CLR fan-in cone on
#    5f290515 (freeze_check_001 ROW23_CHECK.tsv lists it as a startpoint); F2 restructured the watchdog
#    cone (qualification gating of monitor_ever_up / ps_ever_up), so the tool picks another representative.
#    Waived counts confirm it: CDC-12 2 -> 1 and CDC-10 13 -> 12, i.e. exactly the row-2 waivers no longer match.
#  - sticky_faults[4] (F_ARM_DROP) is monotonic: sticky_faults <= sticky_faults | errors, initial 0, no clear
#    or reset term; only GSR clears it. F2 does not touch this update (F2 diff hunks end before it).
# Same reasoning as rows 2/3: either side asserts the DAC block asynchronously; release only when all stop
# conditions allow, through the two-stage synchronizer sharing the CLR; a set-only source can only add a
# block (stop direction). Worst case: one extra DAC block.
create_waiver -type CDC -id {CDC-12} -user "helix_isac" -tags "REBUILD_A_ROW2_STICKY4" \
  -description "row 2 re-reported after F2 with source watchdog/sticky_faults_reg[4] (set-only F_ARM_DROP, already in the 5f290515 fan-in cone); multi-clock stop conditions into one xpm_cdc_async_rst; worst case one extra DAC block (stop direction) (decided 2026-11-25)" \
  -from [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/watchdog/sticky_faults_reg[4]/C}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/boundary/pfs_release_to_dac/arststages_ff_reg[0]/CLR}]
create_waiver -type CDC -id {CDC-10} -user "helix_isac" -tags "REBUILD_A_ROW2_STICKY4_CDC10" \
  -description "row 2 (CDC-10 after CDC-12 waiver) re-reported after F2 with source watchdog/sticky_faults_reg[4]; same basis as CDC_CRITICAL_REVIEW_001_ROW2_CDC10: a LUT glitch can only momentarily release the CLR of a two-stage synchronizer that shares it, shorter than one cycle cannot propagate (decided 2026-11-25)" \
  -from [get_pins {design_1_i/helix_pfs1_0/inst/stop_boundary/watchdog/sticky_faults_reg[4]/C}] \
  -to [get_pins {design_1_i/tx_blocks/helix_tx_owner_0/inst/boundary/pfs_release_to_dac/arststages_ff_reg[0]/CLR}]
