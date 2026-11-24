`timescale 1ns/1ps
// Abstract coherent control boundary around the actual TCC1 RF owner.
// profile_valid/version must describe a frozen, already verified RF profile;
// this component does not invent an actual PHY/SoC profile register binding.
module tx_continuous_control #(
 parameter integer GRID_WORDS=12180,CP_WORDS=15472,DAC_WORDS=123776,COLLECT_TIMEOUT_CYCLES=1048576,
 parameter bit COMMIT_FROM_STREAM_LAST=1'b0,
 parameter bit MOUNTED_RETIRE_VETO=1'b0,
 parameter bit MOUNTED_FIRST_FAULT_SAMPLING=1'b0
)(
 input wire rf_clk,rf_resetn,ctrl_clk,ctrl_resetn,
 input wire profile_valid,input wire [63:0] profile_version,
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
 wire rf_request,rf_response_received,rf_response_busy,rf_peer_fault;
 wire [359:0] rf_request_words;
 reg rf_response_send=0;reg [1407:0] rf_response_words=0;
 reg rf_command_ready=0;
 tx_continuous_command_port mailbox(.*);
 reg arm_pulse=0,end_pulse=0,cancel_pulse=0;
 reg [359:0] held=0;
 wire [63:0] requested_cookie=held[0+:64],requested_nonce=held[64+:64],requested_epoch=held[128+:64],
  requested_sequence=held[192+:64],requested_profile=held[256+:64];
 wire [31:0] requested_key=held[320+:32];wire [7:0] operation=held[352+:8];
 wire armed,collecting,finished,aborted_partial,begin_event,start_event,complete_event;
 wire [63:0] nonce,epoch,begun,committed,released,cp_completed,started,completed;
 wire [31:0] faults,first_fault;
 wire [63:0] fault_epoch,fault_sequence,aborted_nonce,aborted_epoch,aborted_first,aborted_last;
 reg [31:0] bridge_faults=0;
 wire rf_publication_fault;
 assign runtime_fault=(faults!=0)||(bridge_faults!=0)||rf_peer_fault||rf_publication_fault;
 reg [63:0] bound_profile=0,seen_epoch=0;
 reg end_issued=0,cancelled=0,applied=0,data_active=0;
 wire cancel_core=cancel_pulse||cancelled||rf_peer_fault||bridge_faults!=0||rf_publication_fault;
 wire ctrl_accept=ctrl_resetn&&command_valid&&command_ready&&!release_valid;
 wire bind_arm=ctrl_accept&&command_op==1&&command_key==32'h54434331&&command_sequence==0&&
               command_nonce!=0&&command_epoch!=0&&command_profile!=0;
 tx_grid_publication_bridge #(.WAIT_LIMIT(COLLECT_TIMEOUT_CYCLES)) publication(
  .rf_clk(rf_clk),.rf_resetn(rf_resetn),.rf_live(permit),
  .rf_publish_eligible(!core_fault_on_sample),.seal_valid(seal_valid),.seal_bank(seal_bank),
  .rf_nonce(nonce),.rf_epoch(epoch),.rf_sequence(begun),.publish_valid(publish_valid),.publish_bank(publish_bank),
  .published(grid_commit),.rf_publication_fault(rf_publication_fault),
  .ctrl_clk(ctrl_clk),.ctrl_resetn(ctrl_resetn),.ctrl_cancel(cancel_valid||command_fault||(ctrl_accept&&command_op==3)),
  .ctrl_bind(bind_arm),.ctrl_nonce(command_nonce),.ctrl_epoch(command_epoch));
 // Profile version is checked in the RF command FSM, outside the core's
 // single-cycle admission path. No data enters until the effect is verified.
 wire arm_to_core=arm_pulse&&profile_valid&&!cancel_core;
 wire core_s_ready,core_permit;
 wire core_s_valid=s_valid&&data_active&&profile_valid;
 assign s_ready=core_s_ready&&data_active&&profile_valid;
 assign permit=core_permit&&data_active&&profile_valid;
 helix_tx_continuous_owner #(.GRID_WORDS(GRID_WORDS),.CP_WORDS(CP_WORDS),.DAC_WORDS(DAC_WORDS),.COLLECT_TIMEOUT_CYCLES(COLLECT_TIMEOUT_CYCLES),
  .COMMIT_FROM_STREAM_LAST(COMMIT_FROM_STREAM_LAST),
  .MOUNTED_RETIRE_VETO(MOUNTED_RETIRE_VETO),
  .MOUNTED_FIRST_FAULT_SAMPLING(MOUNTED_FIRST_FAULT_SAMPLING))core(
  .clk(rf_clk),.resetn(rf_resetn),.arm_valid(arm_to_core),.arm_key(requested_key),.arm_nonce(requested_nonce),.arm_epoch(requested_epoch),
  .end_valid(end_pulse),.end_sequence(requested_sequence),.cancel(cancel_core),
  .s_valid(core_s_valid),.s_ready(core_s_ready),.permit(core_permit),.*);
 localparam [31:0] F_REQUEST=1,F_EPOCH=2,F_PROFILE=4,F_CORE=8,F_PEER=16;
 reg [2:0] phase=0;
 reg [31:0] error;
 function automatic [1407:0] snapshot(input [31:0] current_bridge_faults);
  reg [1407:0] v;reg [31:0] flags;
  begin
   flags=(rf_resetn?1:0)|(armed?2:0)|(collecting?4:0)|(finished?8:0)|(busy?16:0)|(permit?32:0)|
    (aborted_partial?64:0)|((faults!=0||current_bridge_faults!=0||rf_peer_fault)?128:0)|(applied?256:0)|
    (end_issued?512:0)|(profile_valid&&profile_version!=0?1024:0);
   v=0;v[0+:32]=32'h31434354;v[32+:32]=32'h00010000;v[64+:32]=44;v[96+:32]=flags;
   v[4*32+:64]=nonce;v[6*32+:64]=epoch;v[8*32+:64]=requested_cookie;
   v[10*32+:64]=begun;v[12*32+:64]=committed;v[14*32+:64]=released;
   v[16*32+:64]=cp_completed;v[18*32+:64]=started;v[20*32+:64]=completed;
   v[22*32+:32]=faults;v[23*32+:32]=first_fault;v[24*32+:64]=fault_epoch;v[26*32+:64]=fault_sequence;
   v[28*32+:64]=aborted_nonce;v[30*32+:64]=aborted_epoch;v[32*32+:64]=aborted_first;v[34*32+:64]=aborted_last;
   v[36*32+:32]=current_bridge_faults;v[37*32+:32]={24'd0,operation};v[38*32+:64]=requested_nonce;
   v[40*32+:64]=profile_version;v[42*32+:64]=requested_epoch;snapshot=v;
  end
 endfunction
 // synthesis translate_off
 reg snapshot_due=0;
 reg [31:0] expected_first_fault=0;
 always @(posedge rf_clk) begin
  snapshot_due<=MOUNTED_FIRST_FAULT_SAMPLING && phase==4 && !rf_response_send && !rf_response_busy;
  if(MOUNTED_FIRST_FAULT_SAMPLING && phase==4 && !rf_response_send && !rf_response_busy)
   expected_first_fault<=core.first_fault_reference;
 end
 always @(negedge rf_clk) if(snapshot_due) begin
  if(rf_response_words[23*32+:32] !== expected_first_fault)
   $fatal(1,"Captured command snapshot word 23 differs from the original first fault");
  $display("FIRSTFAULT_SNAPSHOT word23=%08h expected=%08h",rf_response_words[23*32+:32],expected_first_fault);
 end
 // synthesis translate_on
 always @(posedge rf_clk)begin
  rf_command_ready<=phase==0&&!rf_response_send&&!rf_response_busy;
  arm_pulse<=0;end_pulse<=0;cancel_pulse<=0;
  error=0;
  if(epoch!=seen_epoch)begin seen_epoch<=epoch;bound_profile<=0;end_issued<=0;cancelled<=0;data_active<=0;end
  if(armed&&rf_resetn&&(!profile_valid||profile_version!=bound_profile))error=error|F_PROFILE;
  if(rf_peer_fault)error=error|F_PEER;
  if(rf_response_send&&rf_response_received)rf_response_send<=0;
  case(phase)
   0:if(rf_request)begin held<=rf_request_words;applied<=0;phase<=1;end
   1:begin
    if(operation==4)begin
     if(requested_key!=0||requested_sequence!=0||requested_profile!=0)error=error|F_REQUEST;
    end else if(bridge_faults!=0||rf_peer_fault||!rf_resetn||requested_epoch==0||requested_epoch!=epoch)error=error|F_EPOCH;
    else if(operation==1)begin
     if(requested_key!=32'h54434331||requested_nonce==0||armed||busy||faults!=0||requested_sequence!=0)error=error|F_REQUEST;
     else if(!profile_valid||profile_version==0||requested_profile!=profile_version)error=error|F_PROFILE;
     else begin arm_pulse<=1;bound_profile<=profile_version;applied<=1;end
    end else if(operation==2)begin
     if(!armed||nonce!=requested_nonce||requested_key!=0||end_issued||requested_sequence!=begun||
        (begun!=0&&completed>=begun)||requested_profile!=bound_profile||faults!=0)error=error|F_REQUEST;
     else begin end_pulse<=1;end_issued<=1;applied<=1;end
    end else if(operation==3)begin
     if(nonce!=requested_nonce||requested_key!=0||requested_sequence!=0||requested_profile!=0)error=error|F_REQUEST;
     else begin cancel_pulse<=1;cancelled<=1;applied<=1;data_active<=0;end
    end else error=error|F_REQUEST;
    phase<=2;
   end
   2:phase<=3; // The core samples the registered command pulse on this edge.
   3:begin
    if(operation!=4&&requested_epoch!=epoch)begin error=error|F_EPOCH;applied<=0;end
    if(applied&&operation==1&&(!armed||nonce!=requested_nonce||faults!=0||rf_peer_fault||
       !profile_valid||profile_version!=bound_profile))begin error=error|F_CORE;applied<=0;end
    else if(applied&&operation==1&&requested_epoch==epoch&&error==0) data_active<=1;
    if(applied&&operation==2&&faults!=0)begin error=error|F_CORE;applied<=0;end
    phase<=4;
   end
   4:if(!rf_response_send&&!rf_response_busy)begin
    rf_response_words<=snapshot(bridge_faults|error);rf_response_send<=1;phase<=5;
   end
   5:if(!rf_response_send&&!rf_response_busy)phase<=0;
  endcase
  if(rf_request&&phase!=0)error=error|F_REQUEST;
  if(!rf_resetn||rf_peer_fault||bridge_faults!=0||error!=0)data_active<=0;
  bridge_faults<=bridge_faults|error;
 end
endmodule
