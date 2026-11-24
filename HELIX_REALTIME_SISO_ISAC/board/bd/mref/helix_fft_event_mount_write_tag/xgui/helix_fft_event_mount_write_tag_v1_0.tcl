# Definitional proc to organize widgets for parameters.
proc init_gui { IPINST } {
  ipgui::add_param $IPINST -name "Component_Name"
  #Adding Page
  set Page_0 [ipgui::add_page $IPINST -name "Page 0"]
  ipgui::add_param $IPINST -name "TICK_RATE_DEN" -parent ${Page_0}
  ipgui::add_param $IPINST -name "TICK_RATE_NUM" -parent ${Page_0}


}

proc update_PARAM_VALUE.TICK_RATE_DEN { PARAM_VALUE.TICK_RATE_DEN } {
	# Procedure called to update TICK_RATE_DEN when any of the dependent parameters in the arguments change
}

proc validate_PARAM_VALUE.TICK_RATE_DEN { PARAM_VALUE.TICK_RATE_DEN } {
	# Procedure called to validate TICK_RATE_DEN
	return true
}

proc update_PARAM_VALUE.TICK_RATE_NUM { PARAM_VALUE.TICK_RATE_NUM } {
	# Procedure called to update TICK_RATE_NUM when any of the dependent parameters in the arguments change
}

proc validate_PARAM_VALUE.TICK_RATE_NUM { PARAM_VALUE.TICK_RATE_NUM } {
	# Procedure called to validate TICK_RATE_NUM
	return true
}


proc update_MODELPARAM_VALUE.TICK_RATE_NUM { MODELPARAM_VALUE.TICK_RATE_NUM PARAM_VALUE.TICK_RATE_NUM } {
	# Procedure called to set VHDL generic/Verilog parameter value(s) based on TCL parameter value
	set_property value [get_property value ${PARAM_VALUE.TICK_RATE_NUM}] ${MODELPARAM_VALUE.TICK_RATE_NUM}
}

proc update_MODELPARAM_VALUE.TICK_RATE_DEN { MODELPARAM_VALUE.TICK_RATE_DEN PARAM_VALUE.TICK_RATE_DEN } {
	# Procedure called to set VHDL generic/Verilog parameter value(s) based on TCL parameter value
	set_property value [get_property value ${PARAM_VALUE.TICK_RATE_DEN}] ${MODELPARAM_VALUE.TICK_RATE_DEN}
}

