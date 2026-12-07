# Read the existing core object on the existing connection.
proc p3ila::status {} {
    variable context
    if {![get_property IS_OPENED [dict get $context target_handle]]} {error "private target closed"}
    return [get_property STATUS.CORE_STATUS [dict get $context core]]
}
