// Explicit e81 BD boundary; preserve U0 hierarchy and all original pins.
module design_1_tx_buffer_top_0_0(aclk,aresetn,prog_empty,s00_axis_tready,s00_axis_tdata,s00_axis_tlast,s00_axis_tvalid,m00_axis_tvalid,m00_axis_tdata,m00_axis_tlast,m00_axis_tready,p3_permit,p3_collecting,p3_commit,p3_release,p3_frame_fault,p3_fault_code,copies_rf);
input aclk;
input aresetn;
output prog_empty;
output s00_axis_tready;
input [63:0]s00_axis_tdata;
input s00_axis_tlast;
input s00_axis_tvalid;
output m00_axis_tvalid;
output [63:0]m00_axis_tdata;
output m00_axis_tlast;
input m00_axis_tready;
input p3_permit;
output p3_collecting;
output p3_commit;
output p3_release;
output p3_frame_fault;
output [2:0] p3_fault_code;
input [31:0] copies_rf;
(* KEEP_HIERARCHY="yes" *) tx_buffer_top U0 (
.copies_rf(copies_rf),
.aclk(aclk),
.aresetn(aresetn),
.prog_empty(prog_empty),
.s00_axis_tready(s00_axis_tready),
.s00_axis_tdata(s00_axis_tdata),
.s00_axis_tlast(s00_axis_tlast),
.s00_axis_tvalid(s00_axis_tvalid),
.m00_axis_tvalid(m00_axis_tvalid),
.m00_axis_tdata(m00_axis_tdata),
.m00_axis_tlast(m00_axis_tlast),
.m00_axis_tready(m00_axis_tready),
.p3_permit(p3_permit),
.p3_collecting(p3_collecting),
.p3_commit(p3_commit),
.p3_release(p3_release),
.p3_frame_fault(p3_frame_fault),
.p3_fault_code(p3_fault_code));
endmodule
