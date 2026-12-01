// Explicit e81 BD boundary; preserve U0 hierarchy and all original pins.
module design_1_TxUpsampleIFS_5G_IP_0_0(s00_axi_aclk,s00_axi_aresetn,s00_axi_awaddr,s00_axi_awvalid,s00_axi_awready,s00_axi_wdata,s00_axi_wstrb,s00_axi_wvalid,s00_axi_wready,s00_axi_bresp,s00_axi_bvalid,s00_axi_bready,s00_axi_araddr,s00_axi_arvalid,s00_axi_arready,s00_axi_rdata,s00_axi_rresp,s00_axi_rvalid,s00_axi_rready,triggerIn,aclk,aresetn,s00_axis_tready,s00_axis_tdata,s00_axis_tkeep,s00_axis_tlast,s00_axis_tvalid,triggerOut,busyOut,m00_axis_tvalid,m00_axis_tdata,m00_axis_tkeep,m00_axis_tlast,m00_axis_tready,p3_permit,p3_collecting,p3_commit,p3_release,p3_frame_fault,p3_fault_code,replay_to_buffer,awaddr_hi,araddr_hi);
input s00_axi_aclk;
input s00_axi_aresetn;
input [3:0]s00_axi_awaddr;
input s00_axi_awvalid;
output s00_axi_awready;
input [31:0]s00_axi_wdata;
input [3:0]s00_axi_wstrb;
input s00_axi_wvalid;
output s00_axi_wready;
output [1:0]s00_axi_bresp;
output s00_axi_bvalid;
input s00_axi_bready;
input [3:0]s00_axi_araddr;
input s00_axi_arvalid;
output s00_axi_arready;
output [31:0]s00_axi_rdata;
output [1:0]s00_axi_rresp;
output s00_axi_rvalid;
input s00_axi_rready;
input triggerIn;
input aclk;
input aresetn;
output s00_axis_tready;
input [63:0]s00_axis_tdata;
input [7:0]s00_axis_tkeep;
input s00_axis_tlast;
input s00_axis_tvalid;
output triggerOut;
output busyOut;
output m00_axis_tvalid;
output [63:0]m00_axis_tdata;
output [7:0]m00_axis_tkeep;
output m00_axis_tlast;
input m00_axis_tready;
output p3_permit;
input p3_collecting;
input p3_commit;
input p3_release;
input p3_frame_fault;
input [2:0] p3_fault_code;
output [31:0] replay_to_buffer;
input [7:0] awaddr_hi, araddr_hi;
(* KEEP_HIERARCHY="yes" *) TxUpsampleIFS_top_wrp U0 (
.replay_to_buffer(replay_to_buffer),
.s00_axi_aclk(s00_axi_aclk),
.s00_axi_aresetn(s00_axi_aresetn),
.s00_axi_awaddr({awaddr_hi,s00_axi_awaddr}),
.s00_axi_awvalid(s00_axi_awvalid),
.s00_axi_awready(s00_axi_awready),
.s00_axi_wdata(s00_axi_wdata),
.s00_axi_wstrb(s00_axi_wstrb),
.s00_axi_wvalid(s00_axi_wvalid),
.s00_axi_wready(s00_axi_wready),
.s00_axi_bresp(s00_axi_bresp),
.s00_axi_bvalid(s00_axi_bvalid),
.s00_axi_bready(s00_axi_bready),
.s00_axi_araddr({araddr_hi,s00_axi_araddr}),
.s00_axi_arvalid(s00_axi_arvalid),
.s00_axi_arready(s00_axi_arready),
.s00_axi_rdata(s00_axi_rdata),
.s00_axi_rresp(s00_axi_rresp),
.s00_axi_rvalid(s00_axi_rvalid),
.s00_axi_rready(s00_axi_rready),
.triggerIn(triggerIn),
.aclk(aclk),
.aresetn(aresetn),
.s00_axis_tready(s00_axis_tready),
.s00_axis_tdata(s00_axis_tdata),
.s00_axis_tkeep(s00_axis_tkeep),
.s00_axis_tlast(s00_axis_tlast),
.s00_axis_tvalid(s00_axis_tvalid),
.triggerOut(triggerOut),
.busyOut(busyOut),
.m00_axis_tvalid(m00_axis_tvalid),
.m00_axis_tdata(m00_axis_tdata),
.m00_axis_tkeep(m00_axis_tkeep),
.m00_axis_tlast(m00_axis_tlast),
.m00_axis_tready(m00_axis_tready),
.p3_permit(p3_permit),
.p3_collecting(p3_collecting),
.p3_commit(p3_commit),
.p3_release(p3_release),
.p3_frame_fault(p3_frame_fault),
.p3_fault_code(p3_fault_code));
endmodule
