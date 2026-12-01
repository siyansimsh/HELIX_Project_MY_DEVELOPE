`timescale 1ns/1ps
// P3 fixed-profile contract monitor. RF events remain in the DAC fabric clock.
// Status crosses as a coherent snapshot using the vendor handshake primitive.
module p3_event_bridge #(parameter integer CP_WORDS=15472, OUTPUT_BEATS=123776) (
 input wire rf_clk, rf_resetn, axi_clk,
 input wire [31:0] cfg_timer, cfg_bw, cfg_key,
 input wire [31:0] copies_rf,
 input wire collecting, grid_commit, grid_release, frame_fault,
 input wire [2:0] frame_fault_code,
 input wire starvation, cp_valid, cp_ready, cp_last, out_valid, out_ready,
 output wire permit, busy,
 output wire [31:0] done_axi, status_axi
);
 localparam [31:0] ARM_KEY=32'h50330001;

 // A key is written only after Host validates split, n_re, QPSK, grid and routing.
 wire cfg_ok_axi = cfg_key==ARM_KEY && cfg_bw==32'd1 && cfg_timer==0;
 wire cfg_ok_rf;
 xpm_cdc_single #(.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(1)) cfg_cdc (
 .src_clk(axi_clk),.src_in(cfg_ok_axi),.dest_clk(rf_clk),.dest_out(cfg_ok_rf));
 reg [31:0] goal=0, cp_frames=0;
 reg burst=0;
 reg [31:0] commits=0, releases=0, starts=0, completions=0;
 reg [13:0] cp_count=0;
 reg [16:0] output_count=0;
 reg cp_finished=0, streaming=0, expect_idle=0;
 reg need_next=0;
 reg protocol_fault=0, mode_fault=0;
 wire sticky_fault=frame_fault || starvation || protocol_fault || mode_fault;
 assign busy=collecting || goal!=completions || streaming;
 assign permit=rf_resetn && cfg_ok_rf && !sticky_fault;
 wire [31:0] status_rf={8'hD3,frame_fault_code,starvation,mode_fault,protocol_fault,busy,permit,
                        commits[3:0],releases[3:0],starts[3:0],completions[3:0]};
 always @(posedge rf_clk) begin
  if (!rf_resetn) begin
   need_next<=0;goal<=0;cp_frames<=0;burst<=0;commits<=0;releases<=0;starts<=0;completions<=0;cp_count<=0;output_count<=0;
   cp_finished<=0;streaming<=0;expect_idle<=0;protocol_fault<=0;mode_fault<=0;
  end else begin
   if (need_next && !out_valid) protocol_fault<=1;
   need_next<=0;
   if (!cfg_ok_rf && (busy || cp_valid || out_valid)) mode_fault<=1;
   if (grid_commit) begin
    commits<=commits+1'b1;
    goal <= goal + (copies_rf > 1 ? copies_rf : 32'd1);
    burst <= copies_rf > 1;
    if (goal!=completions || !permit) protocol_fault<=1;
   end
   if (grid_release) begin
    releases<=releases+1'b1;
    if (releases==goal || (!burst && (releases!=completions || streaming))) protocol_fault<=1;
    if (!burst) begin cp_count<=0;cp_finished<=0;end
   end
   if (cp_valid && cp_ready) begin
    if (cp_frames==releases || (!burst && cp_finished) || cp_count>=CP_WORDS) protocol_fault<=1;
    if (cp_last != (cp_count==CP_WORDS-1)) protocol_fault<=1;
    if (cp_count==CP_WORDS-1) begin cp_finished<=1;cp_frames<=cp_frames+1'b1;cp_count<=0;end
    else cp_count<=cp_count+1'b1;
   end
   if (expect_idle) begin
    // No extra valid beat can follow the last qualified DAC-bound word.
    if (out_valid || cp_frames!=goal || sticky_fault) protocol_fault<=1;
    else completions<=completions+1'b1;
    expect_idle<=0;
   end
   if (out_valid) begin
    if (!out_ready) protocol_fault<=1;
    if (!streaming) begin
     if (releases==starts || starts!=completions || expect_idle) protocol_fault<=1;
     starts<=starts+1'b1;streaming<=1;output_count<=1;
    end else if (output_count==OUTPUT_BEATS-1) begin
     streaming<=0;output_count<=0;
     if (burst && completions+32'd1!=goal) begin
       need_next<=1;
       if (cp_frames!=completions && !sticky_fault && out_ready && cfg_ok_rf)
         completions<=completions+1'b1;
     end
     else expect_idle<=1;
     if (cp_frames==completions || sticky_fault || !out_ready) protocol_fault<=1;

    end else output_count<=output_count+1'b1;
   end else if (streaming) begin
    // A valid hole is never treated as pause or successful completion.
    protocol_fault<=1;
   end
  end
 end
 // Do not reset an in-flight CDC handshake on TX soft reset. It will deliver
 // the old coherent snapshot followed by the reset snapshot; Host requires
 // permit=0 and all counters=0 before rearming. No read clears evidence.
 reg [63:0] snapshot=0;
 reg send=0;
 wire received, dest_req_unused;
 always @(posedge rf_clk) begin
  if (!send && !received) begin snapshot<={completions,status_rf};send<=1;end
  else if (send && received) send<=0;
 end
 xpm_cdc_handshake #(.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),
                    .INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.WIDTH(64)) status_cdc (
 .src_clk(rf_clk),.src_in(snapshot),.src_send(send),.src_rcv(received),
 .dest_clk(axi_clk),.dest_out({done_axi,status_axi}),.dest_req(dest_req_unused),.dest_ack(1'b0));
endmodule
