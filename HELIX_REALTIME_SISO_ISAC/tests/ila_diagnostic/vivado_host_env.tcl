# Standalone Vivado batch regression. No target, device, session configuration or RF inputs.
set sub [file normalize [file join [file dirname [info script]] ../..]]
source [file join $sub runbooks p3_p0 ila field.tcl]
if {[version -short] ne "2022.2"} {error "Vivado 2022.2 required"}
set native [file join $sub results ila_diagnostic_host_001 native_release p3_continuous_session]
set vendor_lib /home/lab609/Xilinx/Vivado/2022.2/lib/lnx64.o/Ubuntu
# Reproduce the field loader error in an isolated child. No CONFIG is passed, even in the negative control.
set rc [catch {exec {*}[p3ila::host_program /usr/bin/env LD_LIBRARY_PATH=$vendor_lib $native] 2>@1} loader]
foreach symbol {GLIBCXX_3.4.29 CXXABI_1.3.13 GLIBCXX_3.4.26} {
    if {!$rc || [string first $symbol $loader] < 0} {error "missing field loader negative control: $symbol"}
}
puts "PASS negative control: pinned native rejected by Vivado libstdc++ (three field ABI versions)"
set ::env(ILA_VALUE_INJECTED_AFTER_SNAPSHOT) only_in_vivado
# A valid preload in the interpreter must not be inherited by any Host application.
set ::env(LD_PRELOAD) /usr/lib/x86_64-linux-gnu/libm.so.6
set before [array get ::env LD_LIBRARY_PATH]
set direct [p3ila::host_selfcheck]
set pipe [open [list | {*}[p3ila::host_command env-check [pid]] 2>@1] r]
set via_pipe [string trim [read $pipe]]
close $pipe
if {$direct ne $via_pipe} {error "runner pipe and synchronous selfcheck differ"}
set inspect [p3ila::host_program $p3ila::python -B -c {
import os, sys
assert 'ILA_VALUE_INJECTED_AFTER_SNAPSHOT' not in os.environ
assert os.environb[b'P3_ILA_ROUNDTRIP'] == b'a=b c\n$[test];"'
assert os.getppid() == int(sys.argv[1])
print("PASS exact pre-Vivado value and direct parent")
} [pid]]
puts [exec {*}$inspect]
if {$before ne [array get ::env LD_LIBRARY_PATH] || $::env(ILA_VALUE_INJECTED_AFTER_SNAPSHOT) ne "only_in_vivado" ||
    $::env(LD_PRELOAD) ne "/usr/lib/x86_64-linux-gnu/libm.so.6"} {
    error "Vivado environment changed"
}
set original $::env(P3_ILA_HOST_ENV)
unset ::env(P3_ILA_HOST_ENV)
if {![catch {p3ila::host_selfcheck} why] ||
    [string first "Missing private Host environment" $why] < 0} {
    error "missing snapshot accepted"
}
set ::env(P3_ILA_HOST_ENV) $original
puts "PASS VIVADO_2022_2_OFFLINE_HOST_ENV synchronous/pipe, missing snapshot stopped, no hardware manager opened"
