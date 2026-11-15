`timescale 1ns/1ps
// TCC1 RF-domain owner. Raw grids remain ordered; identity is assigned only on
// the first actual downstream handshake. This is a new contract, not P3 D3.
// Control inputs must already belong to clk. CDC/register binding is separate.
module helix_tx_continuous_owner #(
 parameter integer GRID_WORDS=12180, CP_WORDS=15472, DAC_WORDS=123776,
 parameter integer COLLECT_TIMEOUT_CYCLES=1048576
)(
 input wire clk,resetn,
 input wire arm_valid,input wire [31:0] arm_key,
 input wire [63:0] arm_nonce,arm_epoch,
 input wire end_valid,input wire [63:0] end_sequence,input wire cancel,
 input wire [63:0] s_data,input wire [7:0] s_keep,
 input wire s_valid,s_last,output wire s_ready,
 output wire [63:0] m_data,output wire [7:0] m_keep,
 output wire m_valid,m_last,input wire m_ready,
 input wire grid_commit,grid_release,frame_fault,starvation,
 input wire cp_valid,cp_ready,cp_last,out_valid,out_ready,
 output wire permit,busy,output wire [1:0] credits,
 output reg armed=0,collecting=0,finished=0,
 output reg [63:0] nonce=0,epoch=0,
 output reg [63:0] begun=0,committed=0,released=0,cp_completed=0,started=0,completed=0,
 output reg [31:0] faults=0,first_fault=0,
 output reg [63:0] fault_epoch=0,fault_sequence=0,
 output reg [63:0] aborted_nonce=0,aborted_epoch=0,aborted_first=0,aborted_last=0,
 output reg aborted_partial=0,
 output reg begin_event=0,start_event=0,complete_event=0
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
 reg [1:0] in_flight=0,commit_wait=0,cp_wait=0,dac_wait=0,cp_ready_frames=0;
 reg dac_active=0;
 wire cp_take=cp_valid&&cp_ready;
 wire cp_end=cp_take&&cp_words==CP_WORDS-1&&cp_last;
 wire dac_end=out_valid&&out_ready&&dac_words==DAC_WORDS-1;
 wire done_ok=dac_end&&(cp_ready_frames!=0||cp_end)&&dac_wait!=0;
 // Returning a credit predicts only a genuinely healthy final edge. If a
 // different stage faults on that same edge, the old frame does not retire,
 // so a third first word must not have been accepted speculatively.
 wire cp_edge_ok=!cp_take || ((cp_wait!=0||grid_release)&&cp_last==(cp_words==CP_WORDS-1));
 wire release_edge_ok=!grid_release||commit_wait!=0;
 wire retire_candidate=resetn&&armed&&!faults&&!cancel&&!frame_fault&&!starvation&&!arm_valid&&
  done_ok&&!collecting&&!finished&&!need_idle&&!grid_commit&&release_edge_ok&&cp_edge_ok&&
  (!s_valid||(s_keep==8'hff&&!s_last))&&dac_active;
 wire can_begin=in_flight<2 || retire_candidate;
 assign permit=resetn&&armed&&!faults&&!cancel&&!frame_fault&&!starvation&&!arm_valid&&!finished&&!need_idle;
 wire flow=permit&&(collecting||(!end_seen&&!end_valid&&can_begin&&begun!=MAX64));
 assign m_data=s_data;assign m_keep=s_keep;assign m_last=s_last;
 assign m_valid=s_valid&&flow;assign s_ready=m_ready&&flow;
 wire take=s_valid&&s_ready;
 wire begin_take=take&&!collecting;
 assign credits=in_flight>=2 ? 0 : 2-in_flight;
 assign busy=in_flight!=0||collecting||(burst_started&&!finished);

 // Blocking temporaries describe all same-edge events before sticky faults
 // are latched. In particular, a completing DAC frame may return a credit on
 // the same edge that accepts the first word of the next grid.
 reg [31:0] f;
 reg [63:0] nb,nc,nr,np,ns,nd,which;
 reg good_commit,good_end;
 reg v_begin,v_commit,v_release,v_cp,v_start,v_done;
 reg [2:0] qb,qc,qp,qd,qr,qa;
 wire [2:0] known_frames={1'b0,in_flight}+{2'b0,begin_take};
 // Fault identity follows the first offending stage on this edge. Later
 // unrelated activity cannot rewrite it. Zero means no admitted frame can
 // be assigned (for example an invalid ARM or output after final END).
 task raise_fault(input [31:0] mask,input [63:0] sequence_number);begin
  if(f==0)which=sequence_number;
  f=f|mask;
 end endtask
 always @(posedge clk)begin
  begin_event<=0;start_event<=0;complete_event<=0;
  if(!resetn)begin
   if(!in_reset)begin
    if(epoch==MAX64)begin
     exhausted<=1;first_fault<=F_EXHAUST;fault_epoch<=epoch;fault_sequence<=0;
    end
    else epoch<=epoch+1'b1;
    if(in_flight!=0)begin
     aborted_nonce<=nonce;aborted_epoch<=epoch;aborted_first<=completed+1'b1;aborted_last<=begun;
     aborted_partial<=collecting;fault_epoch<=epoch;fault_sequence<=completed+1'b1;
     first_fault<=faults ? first_fault:(epoch==MAX64 ? F_EXHAUST:F_RESET);
    end
   end
   in_reset<=1;armed<=0;collecting<=0;finished<=0;end_seen<=0;
   burst_started<=0;need_idle<=0;final_sequence<=0;
   begun<=0;committed<=0;released<=0;cp_completed<=0;started<=0;completed<=0;
   collect_words<=0;collect_age<=0;cp_words<=0;dac_words<=0;
   in_flight<=0;commit_wait<=0;cp_wait<=0;dac_wait<=0;cp_ready_frames<=0;dac_active<=0;
   faults<=exhausted||(!in_reset&&epoch==MAX64) ? F_EXHAUST:0;
  end else begin
   in_reset<=0;
   f=0;which=0;v_begin=0;v_commit=0;v_release=0;v_cp=0;v_start=0;v_done=0;
   nb=begun;nc=committed;nr=released;np=cp_completed;ns=started;nd=completed;
   good_commit=take&&s_last&&collect_words==GRID_WORDS-1&&s_keep==8'hff;
   good_end=end_valid&&!end_seen&&end_sequence==begun&&(begun==0||in_flight!=0);
   if(arm_valid)begin
    if(armed||busy||faults||exhausted||epoch==0||arm_key!=ARM_KEY||arm_nonce==0||arm_epoch!=epoch)
     raise_fault(F_ARM,0);
    else begin armed<=1;nonce<=arm_nonce;end
   end
   if(armed&&!faults)begin
    if(cancel)raise_fault(F_CANCEL,in_flight!=0 ? completed+1'b1:0);
    if(frame_fault)raise_fault(F_BUFFER,0);
    if(starvation)raise_fault(F_STARVE,in_flight!=0 ? completed+1'b1:0);
    if(end_valid)begin
     if(!good_end)raise_fault(F_END,0);
     else begin end_seen<=1;final_sequence<=end_sequence;end
    end
    if(s_valid&&!collecting&&!end_seen&&!finished&&begun==MAX64)raise_fault(F_EXHAUST,0);
    if(collecting)begin
     if(collect_age>=COLLECT_TIMEOUT_CYCLES-1)raise_fault(F_TIMEOUT,begun);
     else collect_age<=collect_age+1'b1;
    end
    if(take)begin
     if(!collecting)begin nb=begun+1'b1;collect_age<=0;begin_event<=1;v_begin=1;end
     if(s_keep!=8'hff||s_last!=(collect_words==GRID_WORDS-1))raise_fault(F_GRID,nb);
     if(good_commit)begin
      if(committed==MAX64)raise_fault(F_EXHAUST,0);
      else if(grid_commit)begin nc=committed+1'b1;v_commit=1;end
      collecting<=0;collect_words<=0;collect_age<=0;
     end
     else begin collecting<=1;collect_words<=collect_words+1'b1;end
    end
    if(grid_commit!=good_commit)raise_fault(F_ORDER,good_commit ? nb:0);
    if(grid_release)begin
     if(commit_wait==0&&!v_commit)raise_fault(F_ORDER,{1'b0,dac_wait}<known_frames ? released+1'b1:0);
     else begin nr=released+1'b1;v_release=1;end
    end
    if(cp_take)begin
     if((cp_wait==0&&!v_release)||cp_last!=(cp_words==CP_WORDS-1))raise_fault(F_CP,{1'b0,cp_ready_frames}<known_frames ? cp_completed+1'b1:0);
     if(cp_words==CP_WORDS-1)begin
      if(cp_completed==MAX64)raise_fault(F_EXHAUST,0);
      else if(cp_last&&(cp_wait!=0||v_release))begin np=cp_completed+1'b1;v_cp=1;end
      cp_words<=0;
     end
     else cp_words<=cp_words+1'b1;
    end
    if(out_valid)begin
     if(!out_ready||finished||need_idle||(dac_wait==0&&!v_release))raise_fault(F_DAC,known_frames!=0 ? completed+1'b1:0);
     if(dac_words==0)begin
      if(dac_active)raise_fault(F_ORDER,0);
      if(started==MAX64)raise_fault(F_EXHAUST,0);
      else if(out_ready&&!finished&&!need_idle&&(dac_wait!=0||v_release)&&!dac_active)begin
       ns=started+1'b1;burst_started<=1;start_event<=1;v_start=1;
      end
     end
     if(dac_words==DAC_WORDS-1)begin
      if(cp_ready_frames==0&&!v_cp)raise_fault(F_DAC,known_frames!=0 ? completed+1'b1:0);
      if(completed==MAX64)raise_fault(F_EXHAUST,0);else begin nd=completed+1'b1;v_done=1;end
      dac_words<=0;
      if((end_seen&&nd==final_sequence)||(good_end&&nd==end_sequence))need_idle<=1;
     end else dac_words<=dac_words+1'b1;
    end else if(burst_started&&!finished&&!need_idle)raise_fault(F_HOLE,known_frames!=0 ? completed+1'b1:0);
    if(need_idle)begin
     if(out_valid)raise_fault(F_DAC,known_frames!=0 ? completed+1'b1:0);
     else if(in_flight!=0||commit_wait!=0||cp_wait!=0||dac_wait!=0||cp_ready_frames!=0||dac_active||collecting)raise_fault(F_ORDER,0);
     else begin finished<=1;need_idle<=0;end
    end
    if(good_end&&begun==0&&!out_valid)finished<=1;
    // Same transition invariants as the wide stage ordering, evaluated on
    // small stage differences so no sequence increment feeds another chain.
    qb={1'b0,in_flight}+v_begin-((f==0)&&v_done);
    qc={1'b0,commit_wait}+v_commit-v_release;
    qp={1'b0,cp_wait}+v_release-v_cp;
    qd={1'b0,dac_wait}+v_release-((f==0)&&v_done);
    qr={1'b0,cp_ready_frames}+v_cp-((f==0)&&v_done);
    qa={2'b0,dac_active}+v_start-((f==0)&&v_done);
    if(qb>2||qc>2||qp>2||qd>2||qr>2||qa>1||qc+qd>qb||qb-(qc+qd)>1||qp+qr!=qd||qa>qd)
     raise_fault(F_ORDER,0);
    in_flight<=in_flight+v_begin-((f==0)&&v_done);
    commit_wait<=commit_wait+v_commit-v_release;
    cp_wait<=cp_wait+v_release-v_cp;
    dac_wait<=dac_wait+v_release-((f==0)&&v_done);
    cp_ready_frames<=cp_ready_frames+v_cp-((f==0)&&v_done);
    dac_active<=dac_active+v_start-((f==0)&&v_done);
    begun<=nb;committed<=nc;released<=nr;cp_completed<=np;started<=ns;
    // Never retire a frame on the edge that discovers any fault.
    if(f==0)begin completed<=nd;if(v_done)complete_event<=1;end
   end else if(grid_commit||grid_release||cp_take||out_valid)raise_fault(F_ORDER,0);
   if(f!=0)begin
    if(faults==0)begin first_fault<=f;fault_epoch<=epoch;fault_sequence<=which;end
    faults<=faults|f;
    if((in_flight!=0||v_begin)&&faults==0)begin
     aborted_nonce<=nonce;aborted_epoch<=epoch;aborted_first<=completed+1'b1;aborted_last<=nb;
     aborted_partial<=!good_commit&&(collecting||begin_take);
    end
   end
  end
 end
 // synthesis translate_off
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
