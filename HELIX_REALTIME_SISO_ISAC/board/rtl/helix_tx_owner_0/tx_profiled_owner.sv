`timescale 1ns/1ps
// Reusable composition: actual TX readback/seal supplies the RF owner profile.
// f_* must connect to the pinned original OFDM and upsample AXI slaves.
module tx_profiled_owner #(
 parameter integer GRID_WORDS=12180,CP_WORDS=15472,DAC_WORDS=123776,COLLECT_TIMEOUT_CYCLES=1048576,
 parameter bit COMMIT_FROM_STREAM_LAST=1'b0,
 parameter bit MOUNTED_RETIRE_VETO=1'b0,
 parameter bit MOUNTED_FIRST_FAULT_SAMPLING=1'b0
)(
 input wire ctrl_clk,ctrl_resetn,rf_clk,rf_resetn,cfg_ctrl_resetn,cfg_rf_resetn,datapath_busy,
 input wire [11:0] c_awaddr,c_araddr,input wire c_awvalid,c_wvalid,c_arvalid,
 output wire c_awready,c_wready,c_arready,input wire [31:0] c_wdata,input wire [3:0] c_wstrb,
 output wire [1:0] c_bresp,c_rresp,output wire c_bvalid,c_rvalid,output wire [31:0] c_rdata,input wire c_bready,c_rready,
 output wire [3:0] f_awaddr,f_araddr,f_wstrb,output wire [31:0] f_wdata,
 output wire [1:0] f_awvalid,f_wvalid,f_bready,f_arvalid,f_rready,
 input wire [1:0] f_awready,f_wready,f_bvalid,f_arready,f_rvalid,
 input wire [3:0] f_bresp,f_rresp,input wire [63:0] f_rdata,
 output wire profile_ready,output wire [63:0] profile_version,output wire locked,sealed,output wire [31:0] faults,
 input wire command_valid,cancel_valid,input wire [7:0] command_op,input wire [31:0] command_key,
 input wire [63:0] command_cookie,command_nonce,command_epoch,command_sequence,command_profile,
 output wire command_ready,input wire release_valid,input wire [63:0] release_cookie,
 output wire bank_valid,command_fault,output wire [1407:0] bank_words,
 input wire [63:0] s_data,input wire [7:0] s_keep,input wire s_valid,s_last,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,output wire m_valid,m_last,input wire m_ready,
 input wire bank_write,bank_final_slot,bank_commit_receipt,seal_valid,seal_bank,
 output wire publish_valid,publish_bank,
 input wire grid_commit,grid_release,frame_fault,starvation,cp_valid,cp_ready,cp_last,out_valid,out_ready,
 output wire permit,busy,runtime_fault,output wire [1:0] credits,
 output wire core_fault_on_sample
);
 tx_profile_bridge profile(.tx_active(datapath_busy||busy||permit),.*);
 tx_continuous_control #(.GRID_WORDS(GRID_WORDS),.CP_WORDS(CP_WORDS),.DAC_WORDS(DAC_WORDS),.COLLECT_TIMEOUT_CYCLES(COLLECT_TIMEOUT_CYCLES),
  .COMMIT_FROM_STREAM_LAST(COMMIT_FROM_STREAM_LAST),
  .MOUNTED_RETIRE_VETO(MOUNTED_RETIRE_VETO),
  .MOUNTED_FIRST_FAULT_SAMPLING(MOUNTED_FIRST_FAULT_SAMPLING))owner(
  .profile_valid(profile_ready),.*);
endmodule
