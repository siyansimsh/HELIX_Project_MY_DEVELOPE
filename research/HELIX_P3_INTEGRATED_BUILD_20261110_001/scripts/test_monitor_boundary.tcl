set task [file normalize [file join [file dirname [info script]] ..]]
create_project monitor_boundary [file join $task tests monitor_boundary_project] -part xczu48dr-fsvg1517-2-e
set_property XPM_LIBRARIES {XPM_CDC} [current_project]
add_files [file join $task src p3_event_bridge.sv]
add_files -fileset sim_1 [file join $task tests monitor_boundary_tb.sv]
set_property top monitor_boundary_tb [get_filesets sim_1]
set_property xsim.simulate.runtime all [get_filesets sim_1]
launch_simulation
close_sim
close_project
exit 0
