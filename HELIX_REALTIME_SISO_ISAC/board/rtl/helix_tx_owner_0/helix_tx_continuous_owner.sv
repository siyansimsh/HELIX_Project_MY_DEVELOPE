`timescale 1ns/1ps
// TCC1 RF-domain owner. Raw grids remain ordered; identity is assigned only on
// the first actual downstream handshake. This is a new contract, not P3 D3.
// Control inputs must already belong to clk. CDC/register binding is separate.
module helix_tx_continuous_owner #(
 parameter integer GRID_WORDS=12180, CP_WORDS=15472, DAC_WORDS=123776,
 parameter integer COLLECT_TIMEOUT_CYCLES=1048576,
 parameter bit COMMIT_FROM_STREAM_LAST=1'b0,
 parameter bit MOUNTED_RETIRE_VETO=1'b0,
 parameter bit MOUNTED_FIRST_FAULT_SAMPLING=1'b0
)(
 input wire clk,resetn,
 input wire arm_valid,input wire [31:0] arm_key,
 input wire [63:0] arm_nonce,arm_epoch,
 input wire end_valid,input wire [63:0] end_sequence,input wire cancel,
 input wire [63:0] s_data,input wire [7:0] s_keep,
 input wire s_valid,s_last,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_valid,m_last,input wire m_ready,
 input wire bank_write,bank_final_slot,bank_commit_receipt,seal_valid,
 input wire grid_commit,grid_release,frame_fault,starvation,
 input wire cp_valid,cp_ready,cp_last,out_valid,out_ready,
 output wire permit,busy,output wire [1:0] credits,
 output reg armed=0,collecting=0,finished=0,
 output reg [63:0] nonce=0,epoch=0,
 output wire [63:0] committed,
 output reg [63:0] begun=0,released=0,cp_completed=0,started=0,completed=0,
 output reg [31:0] faults=0,
 output wire [31:0] first_fault,
 output wire [63:0] fault_epoch,
 output wire [63:0] fault_sequence,
 output wire [63:0] aborted_nonce,aborted_epoch,aborted_first,aborted_last,
 output reg aborted_partial=0,
 output reg begin_event=0,start_event=0,complete_event=0,
 output wire core_fault_on_sample
);
 localparam [63:0] MAX64=64'hffffffffffffffff;
 localparam [31:0] ARM_KEY=32'h54434331;
 localparam [31:0] F_ARM=1,F_ORDER=2,F_GRID=4,F_CP=8,F_DAC=16,
  F_HOLE=32,F_BUFFER=64,F_STARVE=128,F_CANCEL=256,F_END=512,
  F_EXHAUST=1024,F_RESET=2048,F_TIMEOUT=4096;
 localparam integer GW=$clog2(GRID_WORDS+1), CW=$clog2(CP_WORDS+1),
  DW=$clog2(DAC_WORDS+1), AW=$clog2(COLLECT_TIMEOUT_CYCLES+1);
 reg [GW-1:0] collect_words=0;
 reg [CW-1:0] cp_words=0;
 reg [DW-1:0] dac_words=0;
 reg [AW-1:0] collect_age=0;
 reg in_reset=0,end_seen=0,burst_started=0,need_idle=0,exhausted=0;
 reg [63:0] final_sequence=0;
 // These bounded ledgers are the stage differences, not truncated sequence
 // numbers. The full 64-bit counters remain the externally observed identity.
 reg [1:0] in_flight=0,cp_wait=0,dac_wait=0,cp_ready_frames=0;
 reg dac_active=0;
 // Count the previously registered, authorized publication. Expose it in the exact
 // publication cycle using the two consecutive full sequence values.
 reg [63:0] committed_base=0, committed_successor=1;
 reg [1:0] committed_wait_base=0;
 reg owner_allows_commit=0;
 reg [1:0] sealed_wait=0;
 always @(posedge clk)
  if(!resetn) sealed_wait<=0;
  else sealed_wait<=sealed_wait + seal_valid - grid_commit;
 wire confirmed_commit = bank_commit_receipt && owner_allows_commit;
 assign committed = confirmed_commit ? committed_successor : committed_base;
 wire [1:0] commit_wait = committed_wait_base + confirmed_commit;
 always @(posedge clk) begin
  owner_allows_commit <= grid_commit && resetn && armed && !faults && committed!=MAX64;
  if(!resetn) begin
   committed_base<=0;
   committed_successor<=1;
  end else if(confirmed_commit) begin
   committed_base<=committed_successor;
   committed_successor<=committed_successor+1'b1;
  end
 end
 // The first physical write allocates the record. The RAM bank may finish
 // draining long before its DAC frame retires, so only retirement frees it.
 reg [1:0] descriptor_valid=0;
 reg descriptor_write_slot=0,descriptor_retire_slot=0;
 reg [63:0] descriptor_nonce[0:1],descriptor_epoch[0:1],descriptor_sequence[0:1];
 wire head_valid=descriptor_valid[descriptor_retire_slot];
 wire [63:0] head_sequence=descriptor_sequence[descriptor_retire_slot];
 wire [63:0] head_epoch=descriptor_epoch[descriptor_retire_slot];
 wire [63:0] head_nonce=descriptor_nonce[descriptor_retire_slot];
 wire [63:0] newest_sequence=descriptor_sequence[!descriptor_write_slot];
 wire [63:0] assigned_sequence=begun+64'd1;
 wire allocate_descriptor=resetn && armed && faults==0 && bank_write && !collecting;


 reg cp_at_last=0,dac_at_last=0;
 wire cp_take=cp_valid&&cp_ready;
 wire cp_end=cp_take&&cp_at_last&&cp_last;
 wire dac_end=out_valid&&out_ready&&dac_at_last;
 wire done_ok=dac_end&&(cp_ready_frames!=0||cp_end)&&dac_wait!=0;
 // Returning a credit predicts only a genuinely healthy final edge. If a
 // different stage faults on that same edge, the old frame does not retire,
 // so a third first word must not have been accepted speculatively.
 wire cp_edge_ok=!cp_take || ((cp_wait!=0||grid_release)&&cp_last==cp_at_last);
 wire release_edge_ok=!grid_release||commit_wait!=0;
 // In the mounted buffer, grid_commit implies s_valid && s_last.
 // The first-word guard below already rejects this case.
 wire retire_candidate=resetn&&armed&&!faults&&!cancel&&!frame_fault&&!starvation&&!arm_valid&&
  done_ok&&!collecting&&!finished&&!need_idle&&(COMMIT_FROM_STREAM_LAST||!grid_commit)&&release_edge_ok&&cp_edge_ok&&
  (!s_valid||(s_keep==8'hff&&!s_last))&&dac_active;
 wire can_begin=!descriptor_valid[descriptor_write_slot] || (head_valid && retire_candidate);
 assign permit=resetn&&armed&&!faults&&!cancel&&!frame_fault&&!starvation&&!arm_valid&&!finished&&!need_idle;
 wire flow=permit&&(collecting||(!end_seen&&!end_valid&&can_begin&&begun!=MAX64));
 assign m_data=s_data;assign m_keep=s_keep;assign m_last=s_last;
 assign m_valid=s_valid&&flow;assign s_ready=m_ready&&flow;
 wire take=bank_write;
 wire begin_take=take&&!collecting;
 assign credits=in_flight>=2 ? 0 : 2-in_flight;
 assign busy=in_flight!=0||collecting||(burst_started&&!finished);

 localparam [2:0] SEQ_NONE=0,SEQ_BEGUN=1,SEQ_NEW_GRID=2,SEQ_RELEASE=3,SEQ_CP=4,SEQ_DAC=5;
 reg [2:0] fault_sequence_select=SEQ_NONE;
 reg fault_sequence_publish=0;
 reg [63:0] fault_sequence_held=0;
 reg [63:0] sampled_begun=0,sampled_new_grid=0,sampled_release=0,sampled_cp=0,sampled_dac=0;
 reg [63:0] selected_sequence;
 // The owner and its snapshot consumer share clk. Sample operands in
 // parallel with the narrow priority decision. On the publication edge
 // the selected sample is visible immediately, then transferred to the
 // retained register before the next snapshot can see it.
 always @(posedge clk)begin
  sampled_begun<=head_valid ? newest_sequence : begun;
  sampled_new_grid<=assigned_sequence;
  sampled_release<=released+64'd1;
  sampled_cp<=cp_completed+64'd1;
  sampled_dac<=head_valid ? head_sequence : completed+64'd1;
  if(fault_sequence_publish)fault_sequence_held<=selected_sequence;
 end
 always @* begin
  case(fault_sequence_select)
   SEQ_BEGUN: selected_sequence=sampled_begun;
   SEQ_NEW_GRID: selected_sequence=sampled_new_grid;
   SEQ_RELEASE: selected_sequence=sampled_release;
   SEQ_CP: selected_sequence=sampled_cp;
   SEQ_DAC: selected_sequence=sampled_dac;
   default: selected_sequence=0;
  endcase
 end
 assign fault_sequence=fault_sequence_publish ? selected_sequence : fault_sequence_held;
 // Capture the abort identity on the existing fault/reset edge. At the
 // next edge the published identity is retained, including back-to-back
 // publications. The wide hold enables depend only on the registered event.
 reg abort_publish=0,abort_new_grid=0;
 reg [63:0] sampled_abort_nonce=0,sampled_abort_epoch=0;
 // The sequence pulse identifies precisely the old fault-epoch update edge.
 // Use the same pre-edge epoch sample as the abort bank and retain it
 // after publication so the full word is visible during the original cycle.
 reg [63:0] fault_epoch_held=0;
 always @(posedge clk)
  if(fault_sequence_publish)fault_epoch_held<=sampled_abort_epoch;
 assign fault_epoch=fault_sequence_publish ? sampled_abort_epoch : fault_epoch_held;
 reg [63:0] aborted_nonce_held=0,aborted_epoch_held=0,aborted_first_held=0,aborted_last_held=0;
 wire [63:0] abort_last_sample=abort_new_grid ? sampled_new_grid : sampled_begun;
 always @(posedge clk)begin
  sampled_abort_nonce<=head_valid ? head_nonce : nonce;
  sampled_abort_epoch<=head_valid ? head_epoch : epoch;
  if(abort_publish)begin
   aborted_nonce_held<=sampled_abort_nonce;aborted_epoch_held<=sampled_abort_epoch;
   aborted_first_held<=sampled_dac;aborted_last_held<=abort_last_sample;
  end
 end
 assign aborted_nonce=abort_publish ? sampled_abort_nonce : aborted_nonce_held;
 assign aborted_epoch=abort_publish ? sampled_abort_epoch : aborted_epoch_held;
 assign aborted_first=abort_publish ? sampled_dac : aborted_first_held;
 assign aborted_last=abort_publish ? abort_last_sample : aborted_last_held;
 // Bound x+admit-retire without propagating a carry from either event.
 function automatic within_two(input [1:0] count, input admit, input retire);
  case (count)
   2'd0: within_two = !retire || admit;
   2'd1: within_two = 1'b1;
   2'd2: within_two = !admit || retire;
   default: within_two = retire && !admit;
  endcase
 endfunction

 function automatic ledger_fits(
  input [1:0] inflight, waiting_commit, waiting_sealed, waiting_cp, waiting_dac, ready_cp,
  input active, begins, commits, releases, cp_ends, starts, retires);
  reg [3:0] gap;
  reg whole_or_partial, balanced_cp, active_in_queue, active_in_range;
  begin
   // The two possible populations differ by at most one partially written grid.
   // Four-bit subtraction covers all pre-edge gaps -6..3 without aliasing.
   gap = {2'b00,inflight} - {2'b00,waiting_commit} - {2'b00,waiting_sealed} - {2'b00,waiting_dac};
   case ({begins,commits})
    2'b10: whole_or_partial = gap==4'hf || gap==4'd0;
    2'b01: whole_or_partial = gap==4'd1 || gap==4'd2;
    default: whole_or_partial = gap==4'd0 || gap==4'd1;
   endcase
   // A release, CP completion, or retirement cancels on both sides.
   balanced_cp = {1'b0,waiting_cp}+{1'b0,ready_cp}=={1'b0,waiting_dac};
   active_in_queue = {1'b0,active}<waiting_dac ||
    ({1'b0,active}==waiting_dac && (!starts || releases)) ||
    (active && waiting_dac==0 && !starts && releases);
   active_in_range = active ? (!starts || retires) : (!retires || starts);
   ledger_fits = whole_or_partial && balanced_cp && active_in_queue && active_in_range &&
    within_two(inflight,begins,retires) && within_two(waiting_commit+waiting_sealed,commits,releases) &&
    within_two(waiting_cp,releases,cp_ends) && within_two(waiting_dac,releases,retires) &&
    within_two(ready_cp,cp_ends,retires);
  end
 endfunction

 // Evaluate both outcomes before the bank's actual acceptance decision arrives.
 // Each row contains the terminal-edge grant, first cause and sticky mask.
 typedef struct packed {
  logic [31:0] mask;
  logic [2:0] cause;
  logic begin_grid, commit_grid, release_grid, finish_cp, start_dac, retire_dac;
  logic abort_grid, partial_grid;
 } decision_t;

 function automatic [34:0] add_fault(input [34:0] previous,
                                    input [31:0] mask, input [2:0] cause);
  add_fault = {previous[34:3] | mask, previous[34:3]!=0 ? previous[2:0] : cause};
 endfunction

 wire cp_final = cp_at_last;
 wire dac_final = dac_at_last;
 wire at_grid_last = collect_words==GRID_WORDS-1;
 wire valid_tail = s_last && at_grid_last && s_keep==8'hff;
 wire good_end = end_valid && !end_seen && end_sequence==begun && (begun==0 || in_flight!=0);
 wire invalid_arm = armed || busy || faults!=0 || exhausted || epoch==0 ||
                    arm_key!=ARM_KEY || arm_nonce==0 || arm_epoch!=epoch;

 decision_t outcomes[0:1];
 for(genvar row=0;row<2;row=row+1)begin: decision_for_bank_outcome
  localparam logic writes=(row==1);
  always_comb begin : evaluate
  decision_t e;
  logic [34:0] fault;
  logic [2:0] frames;
  logic final_word, proposed_retirement;
  begin
   e='0;
   fault='0;
   final_word=writes && valid_tail;
   proposed_retirement=0;
   if(arm_valid && invalid_arm)fault=add_fault(fault,F_ARM,SEQ_NONE);
   if(armed && faults==0)begin
    e.begin_grid=writes && !collecting;
    frames={1'b0,in_flight}+{2'b00,e.begin_grid};
    if(cancel)fault=add_fault(fault,F_CANCEL,in_flight!=0 ? SEQ_DAC : SEQ_NONE);
    if(frame_fault)fault=add_fault(fault,F_BUFFER,SEQ_NONE);
    if(starvation)fault=add_fault(fault,F_STARVE,in_flight!=0 ? SEQ_DAC : SEQ_NONE);
    if(end_valid && !good_end)fault=add_fault(fault,F_END,SEQ_NONE);
    if(s_valid && !collecting && !end_seen && !finished && begun==MAX64)
     fault=add_fault(fault,F_EXHAUST,SEQ_NONE);
    if(collecting && collect_age>=COLLECT_TIMEOUT_CYCLES-1)fault=add_fault(fault,F_TIMEOUT,SEQ_BEGUN);
    if(writes && (s_keep!=8'hff || s_last!=at_grid_last))
     fault=add_fault(fault,F_GRID,e.begin_grid ? SEQ_NEW_GRID : SEQ_BEGUN);
    if(final_word && committed==MAX64)fault=add_fault(fault,F_EXHAUST,SEQ_NONE);
    e.commit_grid=final_word && committed!=MAX64 && bank_final_slot;
    if(writes && s_keep==8'hff && s_last && bank_final_slot!=at_grid_last)
     fault=add_fault(fault,F_ORDER,final_word ? (e.begin_grid ? SEQ_NEW_GRID : SEQ_BEGUN) : SEQ_NONE);
    if(grid_release)begin
     if(commit_wait==0)
      fault=add_fault(fault,F_ORDER,{1'b0,dac_wait}<frames ? SEQ_RELEASE : SEQ_NONE);
     else e.release_grid=1;
    end
    if(cp_take)begin
     if((cp_wait==0 && !e.release_grid) || cp_last!=cp_final)
      fault=add_fault(fault,F_CP,{1'b0,cp_ready_frames}<frames ? SEQ_CP : SEQ_NONE);
     if(cp_final && cp_completed==MAX64)fault=add_fault(fault,F_EXHAUST,SEQ_NONE);
     e.finish_cp=cp_final && cp_completed!=MAX64 && cp_last && (cp_wait!=0 || e.release_grid);
    end
    if(out_valid)begin
     if(!out_ready || finished || need_idle || (dac_wait==0 && !e.release_grid))
      fault=add_fault(fault,F_DAC,frames!=0 ? SEQ_DAC : SEQ_NONE);
     if(dac_words==0)begin
      if(dac_active)fault=add_fault(fault,F_ORDER,SEQ_NONE);
      if(started==MAX64)fault=add_fault(fault,F_EXHAUST,SEQ_NONE);
      e.start_dac=started!=MAX64 && out_ready && !finished && !need_idle &&
                  (dac_wait!=0 || e.release_grid) && !dac_active;
     end
     if(dac_final)begin
      if(cp_ready_frames==0 && !e.finish_cp)fault=add_fault(fault,F_DAC,frames!=0 ? SEQ_DAC : SEQ_NONE);
      if(completed==MAX64)fault=add_fault(fault,F_EXHAUST,SEQ_NONE);
      else proposed_retirement=1;
     end
    end else if(burst_started && !finished && !need_idle)
     fault=add_fault(fault,F_HOLE,frames!=0 ? SEQ_DAC : SEQ_NONE);
    if(need_idle)begin
     if(out_valid)fault=add_fault(fault,F_DAC,frames!=0 ? SEQ_DAC : SEQ_NONE);
     else if(in_flight!=0 || commit_wait!=0 || cp_wait!=0 || dac_wait!=0 ||
             cp_ready_frames!=0 || dac_active || collecting)fault=add_fault(fault,F_ORDER,SEQ_NONE);
    end
    if(!ledger_fits(in_flight,commit_wait,sealed_wait,cp_wait,dac_wait,cp_ready_frames,dac_active,
        e.begin_grid,e.commit_grid,e.release_grid,e.finish_cp,e.start_dac,
        proposed_retirement && fault[34:3]==0))
     fault=add_fault(fault,F_ORDER,SEQ_NONE);
    if(proposed_retirement && fault[34:3]==0 && !head_valid)
     fault=add_fault(fault,F_ORDER,SEQ_NONE);
    e.retire_dac=proposed_retirement && fault[34:3]==0;
   end else if(grid_release || cp_take || out_valid)
    fault=add_fault(fault,F_ORDER,SEQ_NONE);
   e.mask=fault[34:3];
   e.cause=fault[2:0];
   e.abort_grid=e.mask!=0 && faults==0 && (in_flight!=0 || e.begin_grid);
   e.partial_grid=!final_word && (collecting || e.begin_grid);
   outcomes[row]=e;
  end
  end
 end
 wire decision_t stalled_write=outcomes[0];
 wire decision_t accepted_write=outcomes[1];
 // On this mount, a physical write can only veto an otherwise
 // eligible old DAC frame. Keep the independent-input owner behavior.
 wire ingress_retire_veto=s_keep!=8'hff || s_last!=at_grid_last ||
    (valid_tail && committed==MAX64) ||
    (s_keep==8'hff && s_last && bank_final_slot!=at_grid_last);
 wire retire_frame=MOUNTED_RETIRE_VETO ?
    (stalled_write.retire_dac && !(take && ingress_retire_veto)) :
    (take ? accepted_write.retire_dac : stalled_write.retire_dac);
 wire [31:0] current_mask=take ? accepted_write.mask : stalled_write.mask;
 wire report_fault=take ? (accepted_write.mask!=0) : (stalled_write.mask!=0);
 // This qualifies the existing mount RF sticky flip-flop on the same clock
 // that records the cause. Asynchronous stop consumers see only its Q.
 assign core_fault_on_sample=resetn && report_fault;

 // Compute both source payloads before bank_write arrives. Publish the
 // corresponding registered value after the same edge that sets faults.
 generate if(MOUNTED_FIRST_FAULT_SAMPLING) begin: first_fault_capture
  reg [31:0] saved_first=0;
  reg [31:0] stalled_fault_sample=0, accepted_fault_sample=0;
  reg stalled_fault_present=0, accepted_fault_present=0;
  reg sampled_take=0, first_fault_eligible=0;
  wire [31:0] published_fault=sampled_take ? accepted_fault_sample : stalled_fault_sample;
  wire publish_first=first_fault_eligible &&
      (sampled_take ? accepted_fault_present : stalled_fault_present);
  reg [31:0] visible_first;
  always_comb begin
   visible_first=saved_first;
   if(publish_first) visible_first=published_fault;
  end
  assign first_fault=visible_first;
  always @(posedge clk) begin
   stalled_fault_sample<=stalled_write.mask;
   accepted_fault_sample<=accepted_write.mask;
   stalled_fault_present<=stalled_write.mask!=0;
   accepted_fault_present<=accepted_write.mask!=0;
   sampled_take<=take;
   if(!resetn) first_fault_eligible<=0;
   else first_fault_eligible<=faults==0;
   if(publish_first) saved_first<=published_fault;
   if(!resetn && !in_reset) begin
    if(in_flight!=0) saved_first<=faults ? first_fault : (epoch==MAX64 ? F_EXHAUST:F_RESET);
    else if(epoch==MAX64) saved_first<=F_EXHAUST;
   end
  end
 end else begin: first_fault_legacy
  reg [31:0] saved_first=0;
  assign first_fault=saved_first;
  always @(posedge clk) begin
   if(!resetn) begin
    if(!in_reset)begin
     if(epoch==MAX64) saved_first<=F_EXHAUST;
     if(in_flight!=0) saved_first<=faults ? first_fault : (epoch==MAX64 ? F_EXHAUST:F_RESET);
    end
   end else if(report_fault && faults==0) saved_first<=current_mask;
  end
 end endgenerate

 wire report_abort=take ? accepted_write.abort_grid : stalled_write.abort_grid;
 wire [2:0] first_cause=take ? accepted_write.cause : stalled_write.cause;
 wire v_release=take ? accepted_write.release_grid : stalled_write.release_grid;
 wire v_cp=take ? accepted_write.finish_cp : stalled_write.finish_cp;
 wire v_start=take ? accepted_write.start_dac : stalled_write.start_dac;


 for(genvar slot=0;slot<2;slot++)begin: outstanding_grid
  wire allocate=allocate_descriptor && (descriptor_write_slot==(slot!=0));
  wire retire=retire_frame && (descriptor_retire_slot==(slot!=0));
  always @(posedge clk)begin
   if(!resetn)descriptor_valid[slot]<=0;
   else if(allocate)descriptor_valid[slot]<=1;
   else if(retire)descriptor_valid[slot]<=0;
   if(allocate)begin
    descriptor_nonce[slot]<=nonce;
    descriptor_epoch[slot]<=epoch;
    descriptor_sequence[slot]<=assigned_sequence;
   end
  end
 end
 always @(posedge clk)begin
  if(!resetn)begin descriptor_write_slot<=0;descriptor_retire_slot<=0;end
  else begin
   if(allocate_descriptor)descriptor_write_slot<=!descriptor_write_slot;
   if(retire_frame)descriptor_retire_slot<=!descriptor_retire_slot;
  end
 end


 wire [63:0] prospective_completion = completed==MAX64 ? completed :
                                       (head_valid ? head_sequence : completed+64'd1);
 always @(posedge clk)begin
  begin_event<=0;start_event<=0;complete_event<=0;fault_sequence_publish<=0;abort_publish<=0;
  if(!resetn)begin
   if(!in_reset)begin
    if(epoch==MAX64)begin
     exhausted<=1;fault_sequence_select<=SEQ_NONE;fault_sequence_publish<=1;
    end
    else epoch<=epoch+1'b1;
    if(in_flight!=0)begin
     abort_publish<=1;abort_new_grid<=0;
     aborted_partial<=collecting;fault_sequence_select<=SEQ_DAC;fault_sequence_publish<=1;
    end
   end
   in_reset<=1;armed<=0;collecting<=0;finished<=0;end_seen<=0;
   burst_started<=0;need_idle<=0;final_sequence<=0;
   begun<=0;released<=0;cp_completed<=0;started<=0;completed<=0;
   collect_words<=0;collect_age<=0;cp_words<=0;dac_words<=0;cp_at_last<=0;dac_at_last<=0;
   in_flight<=0;committed_wait_base<=0;cp_wait<=0;dac_wait<=0;cp_ready_frames<=0;dac_active<=0;
   faults<=exhausted||(!in_reset&&epoch==MAX64) ? F_EXHAUST:0;
  end else begin
   in_reset<=0;
   committed_wait_base<=commit_wait;
   if(arm_valid && !invalid_arm)begin armed<=1;nonce<=arm_nonce;end
   if(armed && !faults)begin
    if(good_end)begin end_seen<=1;final_sequence<=end_sequence;end
    if(collecting && collect_age<COLLECT_TIMEOUT_CYCLES-1)collect_age<=collect_age+1'b1;
    if(take)begin
     if(!collecting)begin begun<=assigned_sequence;collect_age<=0;begin_event<=1;end
     if(valid_tail)begin collecting<=0;collect_words<=0;collect_age<=0;end
     else begin collecting<=1;collect_words<=collect_words+1'b1;end
    end
    if(v_release)released<=released+1'b1;
    if(cp_take)begin
     cp_at_last<=cp_words==CP_WORDS-2;
     if(cp_final)cp_words<=0;
     else cp_words<=cp_words+1'b1;
     if(v_cp)cp_completed<=cp_completed+1'b1;
    end
    if(out_valid)begin
     dac_at_last<=dac_words==DAC_WORDS-2;
     if(v_start)begin started<=started+1'b1;burst_started<=1;start_event<=1;end
     if(dac_final)begin
      dac_words<=0;
      if((end_seen && prospective_completion==final_sequence) ||
         (good_end && prospective_completion==end_sequence))need_idle<=1;
     end else dac_words<=dac_words+1'b1;
    end
    if(need_idle && !out_valid && in_flight==0 && commit_wait==0 && cp_wait==0 &&
       dac_wait==0 && cp_ready_frames==0 && !dac_active && !collecting)begin
     finished<=1;need_idle<=0;
    end
    if(good_end && begun==0 && !out_valid)finished<=1;
    in_flight<=in_flight+begin_take-retire_frame;
    committed_wait_base<=commit_wait-v_release;
    cp_wait<=cp_wait+v_release-v_cp;
    dac_wait<=dac_wait+v_release-retire_frame;
    cp_ready_frames<=cp_ready_frames+v_cp-retire_frame;
    dac_active<=dac_active+v_start-retire_frame;
    // Nonblocking assignments consume the old slot even if the same RAM
    // bank accepts the first word of its replacement on this rising edge.
    if(retire_frame)begin completed<=head_sequence;complete_event<=1;end
   end
   if(report_fault)begin
    if(faults==0)begin fault_sequence_select<=first_cause;fault_sequence_publish<=1;end
    faults<=faults|current_mask;
    if(report_abort)begin
     abort_publish<=1;abort_new_grid<=begin_take;
     aborted_partial<=take ? accepted_write.partial_grid : stalled_write.partial_grid;
    end
   end

  end
 end
 // synthesis translate_off
 reg [31:0] first_fault_reference=0;
 always @(posedge clk) begin
  if(!resetn) begin
   if(!in_reset)begin
    if(epoch==MAX64) first_fault_reference<=F_EXHAUST;
    if(in_flight!=0)
     first_fault_reference<=faults ? first_fault_reference : (epoch==MAX64 ? F_EXHAUST:F_RESET);
   end
  end else if(report_fault && faults==0) first_fault_reference<=current_mask;
 end
 // Check the settled value again before the next transaction can sample it.
 always @(negedge clk) if(first_fault!==first_fault_reference)
  $fatal(1,"Published first fault disagrees with the original clock-edge update");
 always @(posedge clk) if(MOUNTED_RETIRE_VETO && resetn && armed && !faults) begin
  if(({2'b00,in_flight} != {2'b00,commit_wait}+{2'b00,dac_wait}+{2'b00,sealed_wait}+{3'b000,collecting}) ||
     (grid_release && commit_wait==0) || (valid_tail && !collecting) ||
     (head_valid !== (in_flight!=0)))
   $fatal(1,"Mounted retirement pre-edge ledger invariant broken");
  if(retire_frame !== (take ? accepted_write.retire_dac : stalled_write.retire_dac))
   $fatal(1,"Physical write veto disagrees with original retirement selection");
 end
 always @(posedge clk) if(resetn) begin
  if(bank_write !== (s_valid && s_ready)) $fatal(1,"Owner and RAM write disagree");
  if(seal_valid !== (bank_write && s_keep==8'hff && s_last && bank_final_slot))
   $fatal(1,"Private seal differs from its qualified write");
  if(grid_commit && (sealed_wait==0 || core_fault_on_sample || !permit))
   $fatal(1,"Publication lacks a private seal or current owner permission");
 end
 always @(negedge clk)if(resetn && armed && !faults)begin
  if((cp_words==CP_WORDS-1)!==cp_at_last || (dac_words==DAC_WORDS-1)!==dac_at_last)
   $fatal(1,"Terminal position diverged from actual CP or DAC accepted count");
  if(({1'b0,descriptor_valid[0]}+{1'b0,descriptor_valid[1]})!==in_flight)
   $fatal(1,"Recorded descriptor occupancy differs from ownership");
  if(in_flight!=0 && (!head_valid || head_sequence!==completed+64'd1 ||
      head_nonce!==nonce || head_epoch!==epoch || newest_sequence!==begun))
   $fatal(1,"Descriptors do not correspond to live full-width transaction identity");
 end
 // Independently check the inductive relation against full, untruncated
 // sequences. This checker is not a replacement for the production guards.
 always @(negedge clk)if(resetn&&armed&&!faults)begin
  if(begun-completed!=in_flight||committed-released!=commit_wait||
     released-cp_completed!=cp_wait||released-completed!=dac_wait||
     cp_completed-completed!=cp_ready_frames||started-completed!=dac_active)
   $fatal(1,"TCC1 bounded stage ledger differs from full sequence state");
 end
 initial if(GRID_WORDS<2||CP_WORDS<2||DAC_WORDS<2||COLLECT_TIMEOUT_CYCLES<2)
  $fatal(1,"TCC1 invalid dimensions");
 // synthesis translate_on
endmodule
