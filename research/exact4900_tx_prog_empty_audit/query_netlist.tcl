set audit_dir [file normalize [file dirname [info script]]]
set dcp [file normalize [file join $audit_dir ../../results/host_validation_20260901/rx6_atomic_fork_build_v1/license_project5/HELIX_atomic_fork_v1_license5/HELIX_atomic_fork_v1_license5.runs/synth_1/design_1_wrapper.dcp]]

puts "AUDIT_DCP=$dcp"
puts "VIVADO_VERSION=[version -short]"
open_checkpoint $dcp
puts "DESIGN=[current_design]"
puts "PART=[get_property PART [current_design]]"

puts "BEGIN_PROG_EMPTY_NETS"
foreach obj [lsort [get_nets -hier -quiet -filter {NAME =~ *prog_empty*}]] {
    puts "NET=$obj"
    foreach pin [lsort [get_pins -quiet -of_objects $obj]] {
        puts "  PIN=$pin DIR=[get_property DIRECTION $pin] REF=[get_property REF_PIN_NAME $pin]"
    }
}
puts "END_PROG_EMPTY_NETS"

puts "BEGIN_EMIO_GPIO_I_PINS"
foreach pin [lsort [get_pins -hier -quiet -regexp {.*[Ee][Mm][Ii][Oo].*[Gg][Pp][Ii][Oo].*[Ii].*}]] {
    set nets [get_nets -quiet -of_objects $pin]
    puts "PIN=$pin DIR=[get_property DIRECTION $pin] REF=[get_property REF_PIN_NAME $pin] NETS=$nets"
}
puts "END_EMIO_GPIO_I_PINS"

puts "BEGIN_TX_BUFFER_PINS"
foreach pin [lsort [get_pins -hier -quiet -regexp {.*tx_buffer_top.*}]] {
    if {[regexp -nocase {prog_empty|tvalid|tready|tlast} $pin]} {
        set nets [get_nets -quiet -of_objects $pin]
        puts "PIN=$pin DIR=[get_property DIRECTION $pin] REF=[get_property REF_PIN_NAME $pin] NETS=$nets"
    }
}
puts "END_TX_BUFFER_PINS"

puts "BEGIN_PROG_EMPTY_FANOUT"
set pe_nets [get_nets -hier -quiet -filter {NAME =~ *prog_empty*}]
foreach net [lsort $pe_nets] {
    puts "NET=$net LEAF_LOADS=[llength [get_pins -quiet -leaf -of_objects $net -filter {DIRECTION == IN}]]"
    foreach pin [lsort [get_pins -quiet -leaf -of_objects $net -filter {DIRECTION == IN}]] {
        puts "  LOAD=$pin REF=[get_property REF_PIN_NAME $pin]"
    }
}
puts "END_PROG_EMPTY_FANOUT"

close_design
exit
