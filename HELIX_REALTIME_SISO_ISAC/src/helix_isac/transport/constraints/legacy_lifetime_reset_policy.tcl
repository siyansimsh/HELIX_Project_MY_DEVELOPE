# Appended to derived, source-pinned SM policy before its report/close sequence.
# Six scalar entrances in total; every receiving stage remains timed.
set source [lf_exact_cell {udp_release/release_pipe_reg[1]}]
if {[get_property REF_NAME $source] ne "FDCE" || [get_property INIT $source] ne "1'b0"} {error "UDP reset release source must be INIT0 FDCE"}
set receiver [lf_exact_cell {core/sm/vt_single_sync_rx_rst/dff_reg[0]}]
set receiver_second [lf_exact_cell {core/sm/vt_single_sync_rx_rst/dff_reg[1]}]
foreach c [list $receiver $receiver_second] {
 # Reference vt_single_sync initializes this active-low reset chain to 1.
 # Preserve and report that behavior; this is not cold-reset qualification.
 if {[get_property REF_NAME $c] ne "FDRE" || [get_property INIT $c] ne "1'b1" || [string tolower [get_property ASYNC_REG $c]] ni {1 true} || [sm_clock $c] ne "rf_model"} {error "SM reset receiver must match reference INIT1 ASYNC_REG FDRE"}
}
sm_direct $source $receiver
if {[sm_clock $source] ne "udp_model" || [sm_clock $receiver] ne "rf_model"} {error "SM reset source/receiver clock mismatch"}
sm_direct $receiver $receiver_second
set receiver_path [get_timing_paths -from [get_pins $receiver/C] -to [get_pins $receiver_second/D] -max_paths 1]
if {[llength $receiver_path]!=1 || [get_property REQUIREMENT $receiver_path]<=0 || [get_property SLACK $receiver_path]<0} {error "SM INIT1 reset receiving stage was cut or violates timing"}
set p [lindex $receiver_path 0]
sm_write_row $sm_stage_paths [list SM_RX_RESET $receiver $receiver_second rf_model [get_property REQUIREMENT $p] [get_property SLACK $p]]
set_false_path -from [get_pins $source/C] -to [get_pins $receiver/D]
sm_write_row $sm_log {single_bit SM_RX_RESET 1 NA NA}

set launch [lf_exact_cell reset_launch_reg_inv]
if {[get_property REF_NAME $launch] ne "FDCE" || [get_property INIT $launch] ne "1'b0" || [sm_clock $launch] ne "udp_model"} {error "actual inverted launch must be INIT0 FDCE on UDP"}
set reset_log [open [file join $root RESET_EXCEPTIONS.tsv] w]
lf_write $reset_log {group source dest source_clock dest_clock actual_clr_driver}
set udp_reset_log [open [file join $root UDP_RESET_PATHS_LEFT_TIMED.tsv] w]
lf_write $udp_reset_log {source dest slack_ns requirement_ns}
foreach domain {udp rx rf} clock {udp_model rx_model rf_model} {
 set first [lf_exact_cell [format {%s_release/release_pipe_reg[0]} $domain]]
 set second [lf_exact_cell [format {%s_release/release_pipe_reg[1]} $domain]]
 foreach c [list $first $second] {
  if {[get_property REF_NAME $c] ne "FDCE" || [get_property INIT $c] ne "1'b0" || [string tolower [get_property ASYNC_REG $c]] ni {1 true} || [sm_clock $c] ne $clock} {error "invalid destination reset stage: $c"}
 }
 # Destination stage 0 shifts a constant one; stage 1 directly samples Q0.
 set first_d [get_nets -segments -of_objects [get_pins $first/D]]
 set first_drivers [get_pins -quiet -leaf -of_objects $first_d -filter {DIRECTION == OUT}]
 if {[llength $first_drivers]!=1 || [get_property REF_NAME [get_cells -of_objects $first_drivers]] ne "VCC"} {error "reset stage0 D must be constant one"}
 sm_direct $first $second
 set paths [get_timing_paths -from [get_pins $first/C] -to [get_pins $second/D] -max_paths 1]
 if {[llength $paths]!=1 || [get_property REQUIREMENT $paths]<=0 || [get_property SLACK $paths]<0} {error "reset receiving stage was cut or violates timing"}
 set p [lindex $paths 0]
 sm_write_row $sm_stage_paths [list ${domain}_RESET_RELEASE $first $second $clock [get_property REQUIREMENT $p] [get_property SLACK $p]]
 foreach c [list $first $second] {
  set clr [get_pins $c/CLR]
  set start [all_fanin -flat -startpoints_only -to $clr]
  if {$start ne [get_pins $launch/C]} {error "reset CLR cone must have only the registered launch clock startpoint"}
  set drivers [get_pins -quiet -leaf -of_objects [get_nets -segments -of_objects $clr] -filter {DIRECTION == OUT}]
  if {[llength $drivers]!=1} {error "one CLR driver required"}
  set inv [get_cells -of_objects $drivers]
  if {[get_property REF_NAME $inv] ne "LUT1" || [get_property INIT $inv] ne "2'h1"} {error "only a polarity inverter may precede reset CLR"}
  set launch_nets [get_nets -segments -of_objects [get_pins $launch/Q]]
  set inv_inputs [get_nets -segments -of_objects [get_pins $inv/I0]]
  set shared 0;foreach n $launch_nets {if {[lsearch -exact $inv_inputs $n]>=0} {set shared 1}}
  if {!$shared} {error "reset polarity inverter is not directly driven by launch Q"}
  if {$domain ne "udp"} {
   # Installed xpm_cdc_async_rst policy also cuts the async reset input.
   # Here constrain only the four checked CLR pins in the two async domains.
   set_false_path -from [get_pins $launch/C] -to $clr
   lf_write $reset_log [list ${domain}_RESET_RELEASE $launch/C $clr udp_model $clock $drivers]
  } else {
   set paths [get_timing_paths -from [get_pins $launch/C] -to $clr -max_paths 1]
   if {[llength $paths]!=1 || [get_property REQUIREMENT $paths]<=0 || [get_property SLACK $paths]<0} {error "same-clock UDP reset path must remain finite and passing"}
   set p [lindex $paths 0];lf_write $udp_reset_log [list $launch/C $clr [get_property SLACK $p] [get_property REQUIREMENT $p]]
  }
 }
 if {$domain ne "udp"} {sm_write_row $sm_log [list async_reset ${domain}_RESET_RELEASE 2 NA NA]}
}
close $reset_log;close $udp_reset_log
