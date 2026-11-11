# Derived from the sealed dual-observer build; see source_diff.
# Export only after route/timing/resource qualification passes.
set task [file normalize [file dirname [info script]]]
set routed [file join $task build candidate_routed.dcp]
set gate [file join $task receipts BUILD_QUALIFICATION_PASS]
set out [file join $task artifacts]
if {![file isfile $gate]} {error "build qualification gate missing"}
if {![file isfile [file join $task receipts UNCHANGED_RX_FUNCTION_GATE_PASS]]} {error "routed PSS functional gate missing"}
if {![file isfile [file join $task receipts P3_INTEGRATION_REGRESSION_PASS]]} {error "routed functional gate missing"}
if {![file isfile [file join $task receipts CONSTRAINT_COMPARISON.json]]} {error "additional constraint verification missing"}
file mkdir $out
foreach pattern {*.bit *.ltx *.xsa} {if {[llength [glob -nocomplain -directory $out $pattern]]} {error "refuse existing exported artifact"}}
proc hash {path} {if {![file isfile $path]} {error "missing $path"}; return [lindex [exec /usr/bin/sha256sum -- $path] 0]}
proc one {objects label} {if {[llength $objects] != 1} {error "$label count [llength $objects]"}; return [lindex $objects 0]}
proc eq {actual expected label} {if {$actual ne $expected} {error "$label mismatch: $actual != $expected"}}
if {[version -short] ne "2022.2"} {error "Vivado version mismatch"}
set bit [file join $out HELIX_P3_GRID_PRELOAD_E81_001.bit]
set ltx [file join $out HELIX_P3_GRID_PRELOAD_E81_001.ltx]
set xsa [file join $out HELIX_P3_GRID_PRELOAD_E81_001_include_bit.xsa]
open_checkpoint $routed
eq [get_property PART [current_design]] xczu48dr-fsvg1517-2-e PART
set down [one [get_debug_cores -quiet u_ila_ofdm_input] DOWNSTREAM_ILA]
set up [one [get_debug_cores -quiet u_ila_rx72_s02s03] UPSTREAM_ILA]
eq [get_property C_DATA_DEPTH $down] 131072 DOWNSTREAM_DEPTH
eq [string tolower [get_property C_EN_STRG_QUAL $down]] false DOWNSTREAM_STRG_QUAL
eq [get_property C_DATA_DEPTH $up] 16384 UPSTREAM_DEPTH
eq [string tolower [get_property C_EN_STRG_QUAL $up]] true UPSTREAM_STRG_QUAL
eq [get_property ALL_PROBE_SAME_MU_CNT $up] 2 UPSTREAM_MATCH_UNITS
set setup [get_property SLACK [one [get_timing_paths -quiet -delay_type max -max_paths 1 -nworst 1] SETUP]]
set hold [get_property SLACK [one [get_timing_paths -quiet -delay_type min -max_paths 1 -nworst 1] HOLD]]
if {$setup < 0 || $hold < 0} {error "timing regressed before export"}
set adc_clock [one [get_clocks -of_objects [get_nets -hier -filter {NAME == design_1_i/MTS_Block_adc_clk}]] ADC_CLOCK]
set adc_period [get_property PERIOD $adc_clock]
if {abs(1000.0/$adc_period-245.76) > 0.01} {error "ADC observation clock mismatch: $adc_period"}
set cf [open [file join $task receipts DEBUG_CLOCK_VALIDATION.tsv] {WRONLY CREAT EXCL}]
puts $cf "core\tclock\tperiod_ns\tfrequency_mhz"
foreach name {dbg_hub u_ila_ofdm_input u_ila_rx72_s02s03} {
 set clkpin [one [get_pins -quiet -hier -filter "NAME == ${name}/clk"] "$name clock pin"]
 set clk [one [get_clocks -of_objects $clkpin] "$name clock"]
 eq $clk $adc_clock "$name synchronous ADC clock"
 puts $cf "$name\t$clk\t$adc_period\t[expr {1000.0/$adc_period}]"
}
close $cf
write_bitstream $bit
write_debug_probes -force $ltx
write_hw_platform -fixed -include_bit -file $xsa
set f [open [file join $out ARTIFACT_RECEIPT.tsv] w]
puts $f "key\tvalue"
foreach {key value} [list \
    VIVADO_VERSION [version -short] \
    ROUTED_DCP_SHA256 [hash $routed] \
    BIT_PATH $bit BIT_BYTES [file size $bit] BIT_SHA256 [hash $bit] \
    LTX_PATH $ltx LTX_BYTES [file size $ltx] LTX_SHA256 [hash $ltx] \
    XSA_PATH $xsa XSA_BYTES [file size $xsa] XSA_SHA256 [hash $xsa] \
    DOWNSTREAM_ILA u_ila_ofdm_input DOWNSTREAM_DEPTH 131072 \
    UPSTREAM_ILA u_ila_rx72_s02s03 UPSTREAM_DEPTH 16384 \
    UPSTREAM_STORAGE_QUALIFICATION true UPSTREAM_MATCH_UNITS 2 \
    WORST_SETUP_SLACK $setup WORST_HOLD_SLACK $hold] {
    puts $f "$key\t$value"
}
close $f
close_design
exit 0
