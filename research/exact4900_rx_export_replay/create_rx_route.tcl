# Simulation-only recreation of the RX routing/export join from fpga/HELIX.tcl.
# This helper is sourced in an already-created, isolated Vivado project.
# It does not launch synthesis, implementation, bitstream, or hardware commands.
#
# Canonical evidence:
#   fpga/HELIX.tcl:1128-1140 -- combiner 1.1; interconnect 2.1, 12 SI / 10 MI,
#                              software control routing (ROUTING_MODE=1).
#   fpga/HELIX.tcl:1191-1192 -- OFDM lanes enter S02_AXIS / S03_AXIS.
#   fpga/HELIX.tcl:1210-1211 -- M08_AXIS / M09_AXIS feed combiner S00 / S01.
#   arm_baremetal_app/rx_driver.c:63-74 -- RX7.2x runtime route programming.
#   fpga/HELIX.tcl:1685-1714,1770-1771 -- ADC/DAC same nominal freq/phase.
#
# Testbench programs the actual AXI-Lite switch registers. The unselected
# receiver blocks are quiescent source tie-offs, not ideal replacement routes.
# The two retained lanes keep actual vendor arbitration/handshake and combiner.
#
# Returned generated wrapper scalar port names:
#   rf_aclk, aresetn, ctrl_aclk, ctrl_aresetn
#   s0_tdata[31:0], s0_tlast, s0_tvalid, s0_tready
#   s1_tdata[31:0], s1_tlast, s1_tvalid, s1_tready
#   m0_tdata[63:0], m0_tlast, m0_tvalid, m0_tready
#   s_axi_ctrl_{awaddr[31:0],awprot[2:0],awvalid,awready,
#               wdata[31:0],wstrb[3:0],wvalid,wready,bresp[1:0],bvalid,bready,
#               araddr[31:0],arprot[2:0],arvalid,arready,
#               rdata[31:0],rresp[1:0],rvalid,rready}

proc create_rx_route {root} {
    create_bd_design rx_route_bd
    current_bd_design rx_route_bd

    set rf_clk [create_bd_port -dir I -type clk rf_aclk]
    set_property -dict [list CONFIG.FREQ_HZ 245760000 \
        CONFIG.ASSOCIATED_BUSIF {s0:s1:m0} CONFIG.ASSOCIATED_RESET aresetn] $rf_clk
    set rf_rst [create_bd_port -dir I -type rst aresetn]
    set_property CONFIG.POLARITY ACTIVE_LOW $rf_rst
    set ctrl_clk [create_bd_port -dir I -type clk ctrl_aclk]
    set_property -dict [list CONFIG.FREQ_HZ 100000000 \
        CONFIG.ASSOCIATED_BUSIF s_axi_ctrl CONFIG.ASSOCIATED_RESET ctrl_aresetn] $ctrl_clk
    set ctrl_rst [create_bd_port -dir I -type rst ctrl_aresetn]
    set_property CONFIG.POLARITY ACTIVE_LOW $ctrl_rst

    foreach name {s0 s1} {
        set p [create_bd_intf_port -mode Slave -vlnv xilinx.com:interface:axis_rtl:1.0 $name]
        set_property -dict [list CONFIG.TDATA_NUM_BYTES 4 CONFIG.HAS_TREADY 1 \
            CONFIG.HAS_TLAST 1 CONFIG.HAS_TKEEP 0 CONFIG.HAS_TSTRB 0 \
            CONFIG.TID_WIDTH 0 CONFIG.TDEST_WIDTH 0 CONFIG.TUSER_WIDTH 0 \
            CONFIG.FREQ_HZ 245760000] $p
    }
    set p [create_bd_intf_port -mode Master -vlnv xilinx.com:interface:axis_rtl:1.0 m0]
    set_property -dict [list CONFIG.TDATA_NUM_BYTES 8 CONFIG.HAS_TREADY 1 \
        CONFIG.HAS_TLAST 1 CONFIG.HAS_TKEEP 0 CONFIG.HAS_TSTRB 0 \
        CONFIG.TID_WIDTH 0 CONFIG.TDEST_WIDTH 0 CONFIG.TUSER_WIDTH 0 \
        CONFIG.FREQ_HZ 245760000] $p
    set ctrl [create_bd_intf_port -mode Slave -vlnv xilinx.com:interface:aximm_rtl:1.0 s_axi_ctrl]
    set_property -dict [list CONFIG.PROTOCOL AXI4LITE CONFIG.DATA_WIDTH 32 \
        CONFIG.ADDR_WIDTH 32 CONFIG.FREQ_HZ 100000000 \
        CONFIG.HAS_BURST 0 CONFIG.HAS_LOCK 0 CONFIG.HAS_CACHE 0 \
        CONFIG.HAS_REGION 0 CONFIG.SUPPORTS_NARROW_BURST 0 \
        CONFIG.NUM_READ_OUTSTANDING 1 CONFIG.NUM_WRITE_OUTSTANDING 1] $ctrl

    set route [create_bd_cell -type ip -vlnv xilinx.com:ip:axis_interconnect:2.1 axis_interconnect_0]
    # Exactly the explicit settings in the canonical HELIX reconstruction Tcl.
    set_property -dict [list CONFIG.NUM_MI 10 CONFIG.NUM_SI 12 CONFIG.ROUTING_MODE 1] $route
    set join [create_bd_cell -type ip -vlnv xilinx.com:ip:axis_combiner:1.1 axis_combiner_0]
    # Canonical combiner has no overrides; 2 x 32-bit -> 64-bit is propagated
    # through these external lane and joined interfaces, as in the parent BD.

    connect_bd_intf_net [get_bd_intf_ports s0] [get_bd_intf_pins $route/S02_AXIS]
    connect_bd_intf_net [get_bd_intf_ports s1] [get_bd_intf_pins $route/S03_AXIS]
    connect_bd_intf_net [get_bd_intf_pins $route/M08_AXIS] [get_bd_intf_pins $join/S00_AXIS]
    connect_bd_intf_net [get_bd_intf_pins $route/M09_AXIS] [get_bd_intf_pins $join/S01_AXIS]
    connect_bd_intf_net [get_bd_intf_pins $join/M_AXIS] [get_bd_intf_ports m0]
    connect_bd_intf_net $ctrl [get_bd_intf_pins $route/S_AXI_CTRL]
    connect_bd_net $ctrl_clk [get_bd_pins $route/S_AXI_CTRL_ACLK]
    connect_bd_net $ctrl_rst [get_bd_pins $route/S_AXI_CTRL_ARESETN]
    connect_bd_net $rf_clk [get_bd_pins $route/ACLK] [get_bd_pins $join/aclk]
    connect_bd_net $rf_rst [get_bd_pins $route/ARESETN] [get_bd_pins $join/aresetn]

    set zero32 [create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 zero32]
    set_property -dict [list CONFIG.CONST_WIDTH 32 CONFIG.CONST_VAL 0] $zero32
    set zero1 [create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 zero1]
    set_property -dict [list CONFIG.CONST_WIDTH 1 CONFIG.CONST_VAL 0] $zero1
    set one1 [create_bd_cell -type ip -vlnv xilinx.com:ip:xlconstant:1.1 one1]
    set_property -dict [list CONFIG.CONST_WIDTH 1 CONFIG.CONST_VAL 1] $one1
    for {set n 0} {$n < 12} {incr n} {
        set tag [format S%02d_AXIS $n]
        connect_bd_net $rf_clk [get_bd_pins $route/${tag}_ACLK]
        connect_bd_net $rf_rst [get_bd_pins $route/${tag}_ARESETN]
        if {$n != 2 && $n != 3} {
            # Scalar ties retain the original switch SI indices and topology.
            # The original receiver lanes are all 32-bit AXI streams here.
            set_property -dict [list CONFIG.TDATA_NUM_BYTES 4 CONFIG.HAS_TLAST 1 \
                CONFIG.HAS_TREADY 1 CONFIG.HAS_TKEEP 0 CONFIG.HAS_TSTRB 0 \
                CONFIG.TID_WIDTH 0 CONFIG.TDEST_WIDTH 0 CONFIG.TUSER_WIDTH 0] \
                [get_bd_intf_pins $route/$tag]
            connect_bd_net [get_bd_pins $zero32/dout] [get_bd_pins $route/${tag}_tdata]
            connect_bd_net [get_bd_pins $zero1/dout] [get_bd_pins $route/${tag}_tvalid] \
                [get_bd_pins $route/${tag}_tlast]
        }
    }
    for {set n 0} {$n < 10} {incr n} {
        set tag [format M%02d_AXIS $n]
        connect_bd_net $rf_clk [get_bd_pins $route/${tag}_ACLK]
        connect_bd_net $rf_rst [get_bd_pins $route/${tag}_ARESETN]
        if {$n < 8} {
            set_property -dict [list CONFIG.TDATA_NUM_BYTES 4 CONFIG.HAS_TLAST 1 \
                CONFIG.HAS_TREADY 1 CONFIG.HAS_TKEEP 0 CONFIG.HAS_TSTRB 0 \
                CONFIG.TID_WIDTH 0 CONFIG.TDEST_WIDTH 0 CONFIG.TUSER_WIDTH 0] \
                [get_bd_intf_pins $route/$tag]
            connect_bd_net [get_bd_pins $one1/dout] [get_bd_pins $route/${tag}_tready]
        }
    }

    assign_bd_address -offset 0x00000000 -range 0x00010000 \
        -target_address_space [get_bd_addr_spaces s_axi_ctrl] \
        [get_bd_addr_segs $route/xbar/S_AXI_CTRL/Reg] -force
    validate_bd_design
    save_bd_design
    set bd [get_files -quiet */rx_route_bd.bd]
    if {[llength $bd] != 1} { error "Expected exactly one rx_route_bd.bd, got: $bd" }
    generate_target simulation $bd
    set wrappers [make_wrapper -files $bd -top]
    add_files -norecurse $wrappers
    update_compile_order -fileset sim_1
    return $wrappers
}
