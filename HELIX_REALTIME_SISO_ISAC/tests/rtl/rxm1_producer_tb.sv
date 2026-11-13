`timescale 1ns/1ps
module rxm1_producer_tb;
 localparam N=19;
 reg clk=0;always #5 clk=~clk;
 reg [N-1:0] rf_resetn=0,axis_resetn=0,bind_valid=0;
 reg [N-1:0][63:0] bind_nonce;
 reg [N-1:0] input_fire=0,input_sof=0,input_last=0,input_lost=0;
 reg [N-1:0][63:0] input_data=0;
 reg [N-1:0][7:0] input_keep;
 reg [N-1:0][31:0] source_faults=0,meta_flags=0,meta_tick_num=0,meta_tick_den=0,meta_tick_domain=0;
 reg [N-1:0][63:0] meta_tick=0,meta_sync_epoch=0,meta_cfo_epoch=0,meta_cpe_epoch=0,meta_nco_epoch=0,meta_clock_epoch=0;
 wire [N-1:0] capture_ready,m_valid,m_last,bound,sent_valid;
 wire [N-1:0][63:0] m_data,bound_nonce,epoch,issued_sequence,last_fault_epoch,last_aborted_epoch,last_aborted_sequence,last_rejected_epoch,last_rejected_sequence,sent_epoch,sent_sequence;
 wire [N-1:0][31:0] faults,last_source_faults;
 wire [N-1:0][7:0] m_keep;
 reg [N-1:0] m_ready=0,auto_ready=0;
 reg [N-1:0] held=0;reg [N-1:0][63:0] held_data;reg [N-1:0] held_last;
 integer ofile[0:N-1],ifile[0:N-1],sfile[0:N-1];
 integer out_beats[0:N-1],out_packets[0:N-1],sent_count[0:N-1],stalls[0:N-1],in_beats[0:N-1];
 integer source_length[0:N-1],source_committed[0:N-1];reg [N-1:0] source_open=0,source_healthy=0;
 integer cycles=0,i,j,f;reg done=0,first_export_done=0;
 reg [63:0] saved [0:12179];
 genvar g;
 generate for(g=0;g<N;g=g+1)begin:units
  rxm1_producer dut(.clk(clk),.rf_resetn(rf_resetn[g]),.axis_resetn(axis_resetn[g]),.bind_valid(bind_valid[g]),.bind_nonce(bind_nonce[g]),
   .input_fire(input_fire[g]),.input_data(input_data[g]),.input_keep(input_keep[g]),.input_sof(input_sof[g]),.input_last(input_last[g]),
   .input_lost(input_lost[g]),.source_faults(source_faults[g]),.meta_flags(meta_flags[g]),.meta_tick(meta_tick[g]),
   .meta_sync_epoch(meta_sync_epoch[g]),.meta_cfo_epoch(meta_cfo_epoch[g]),.meta_cpe_epoch(meta_cpe_epoch[g]),.meta_nco_epoch(meta_nco_epoch[g]),
   .meta_clock_epoch(meta_clock_epoch[g]),.meta_tick_num(meta_tick_num[g]),.meta_tick_den(meta_tick_den[g]),.meta_tick_domain(meta_tick_domain[g]),
   .capture_ready(capture_ready[g]),.m_data(m_data[g]),.m_valid(m_valid[g]),.m_last(m_last[g]),.m_keep(m_keep[g]),.m_ready(m_ready[g]),
   .bound(bound[g]),.bound_nonce(bound_nonce[g]),.epoch(epoch[g]),.issued_sequence(issued_sequence[g]),.faults(faults[g]),.last_source_faults(last_source_faults[g]),
   .last_fault_epoch(last_fault_epoch[g]),.last_aborted_epoch(last_aborted_epoch[g]),.last_aborted_sequence(last_aborted_sequence[g]),
   .last_rejected_epoch(last_rejected_epoch[g]),.last_rejected_sequence(last_rejected_sequence[g]),
   .sent_valid(sent_valid[g]),.sent_epoch(sent_epoch[g]),.sent_sequence(sent_sequence[g]));
 end endgenerate
 function automatic [63:0] sample(input integer label,input integer word_number);
  sample=64'hcafe012345678900 ^ (64'h100000001*label) ^ (64'h9e3779b9*word_number);
 endfunction
 task push(input integer u,input [63:0] data,input sof,input last,input [7:0] keep);
  begin @(negedge clk);input_fire[u]=1;input_data[u]=data;input_sof[u]=sof;input_last[u]=last;input_keep[u]=keep;end
 endtask
 task idle_input(input integer u);begin @(negedge clk);input_fire[u]=0;input_sof[u]=0;input_last[u]=0;end endtask
 task grid(input integer u,input integer label,input integer gap,input use_saved,input missing_last,input mutate_meta);
  integer k;
  begin
   for(k=0;k<12180;k=k+1)begin
    if(gap>0 && k%97==31)begin idle_input(u);repeat(gap)@(negedge clk);end
    push(u,use_saved ? saved[k]:sample(label,k),k==0,k==12179 && !missing_last,8'hff);
    if(mutate_meta && k==1)begin meta_flags[u]=0;meta_tick[u]=999;meta_sync_epoch[u]=999;end
   end
   idle_input(u);
  end
 endtask
 task pair_grids(input integer u,input integer label);
  integer k;
  begin
   for(k=0;k<24360;k=k+1)push(u,sample(label+k/12180,k%12180),k%12180==0,k%12180==12179,8'hff);
   idle_input(u);
  end
 endtask
 task wait_sent(input integer u,input integer target);
  integer n;
  begin n=0;while(sent_count[u]<target)begin @(negedge clk);n=n+1;if(n>300000)$fatal(1,"send timeout unit=%0d count=%0d fault=%h",u,sent_count[u],faults[u]);end end
 endtask
 always @(negedge clk)begin
  for(integer u=0;u<N;u=u+1)if(auto_ready[u])m_ready[u]=(cycles%17>3 && cycles%61!=30);
 end
 always @(posedge clk)begin
  cycles=cycles+1;
  for(integer u=0;u<N;u=u+1)begin
   if(held[u] && axis_resetn[u] && (!m_valid[u] || m_data[u]!==held_data[u] || m_last[u]!==held_last[u] || m_keep[u]!==8'hff))$fatal(1,"AXIS stalled response changed unit %0d",u);
   held[u]=axis_resetn[u] && m_valid[u] && !m_ready[u];held_data[u]=m_data[u];held_last[u]=m_last[u];
   if(held[u])stalls[u]=stalls[u]+1;
   if(input_fire[u])begin $fdisplay(ifile[u],"%016x %1x %1x %02x",input_data[u],input_sof[u],input_last[u],input_keep[u]);in_beats[u]=in_beats[u]+1;end
   if(!rf_resetn[u] || !axis_resetn[u] || input_lost[u] || source_faults[u]!=0)begin source_open[u]=0;source_healthy[u]=0;end
   else if(input_fire[u])begin
    if(input_sof[u])begin source_open[u]=1;source_length[u]=1;source_healthy[u]=input_keep[u]==255;end
    else if(source_open[u])begin source_length[u]=source_length[u]+1;source_healthy[u]=source_healthy[u] && input_keep[u]==255;end
    if(input_last[u])begin
     if(source_open[u] && source_length[u]==12180 && source_healthy[u])source_committed[u]=source_committed[u]+1;
     source_open[u]=0;
    end
   end
   if(m_valid[u] && axis_resetn[u] && source_committed[u]<=sent_count[u])$fatal(1,"output before complete accepted grid unit %0d",u);
   if(m_valid[u] && m_ready[u])begin
    $fdisplay(ofile[u],"%016x %1x",m_data[u],m_last[u]);out_beats[u]=out_beats[u]+1;
    if(m_last[u])out_packets[u]=out_packets[u]+1;
   end
   if(sent_valid[u])begin $fdisplay(sfile[u],"%016x %016x",sent_epoch[u],sent_sequence[u]);sent_count[u]=sent_count[u]+1;end
  end
  if(sent_count[0]>=1 && !first_export_done)begin
   first_export_done=1;$fflush(ofile[0]);$fflush(ifile[0]);$fflush(sfile[0]);
  end
 end
 initial begin
  for(i=0;i<N;i=i+1)begin
   bind_nonce[i]=64'h123456789abcdef0;input_keep[i]=8'hff;
   ofile[i]=$fopen($sformatf("output_%02d.hex",i),"w");ifile[i]=$fopen($sformatf("input_%02d.hex",i),"w");sfile[i]=$fopen($sformatf("sent_%02d.hex",i),"w");
   out_beats[i]=0;out_packets[i]=0;sent_count[i]=0;stalls[i]=0;in_beats[i]=0;
   source_length[i]=0;source_committed[i]=0;
  end
  $readmemh("saved_raw.hex",saved);
  repeat(8)@(negedge clk);bind_valid={N{1'b1}};bind_valid[6]=0;
  repeat(3)@(negedge clk);bind_valid=0;axis_resetn={N{1'b1}};
  repeat(3)@(negedge clk);rf_resetn={N{1'b1}};m_ready={N{1'b1}};auto_ready[0]=1;
  if(epoch[0]!=1 || !bound[0] || bound_nonce[0]!=64'h123456789abcdef0)$fatal(1,"cold binding/epoch");
  $display("PASS cold_bound_epoch_and_unknown_metadata");
  grid(0,1,3,0,0,0);wait_sent(0,1);
  $display("PASS sparse_accepted_tokens_and_exact_grid_before_export");
  auto_ready[0]=0;m_ready[0]=0;
  meta_flags[0]=31;meta_tick[0]=64'h100000009;meta_sync_epoch[0]=5;meta_cfo_epoch[0]=6;meta_cpe_epoch[0]=7;meta_nco_epoch[0]=8;meta_clock_epoch[0]=9;
  meta_tick_num[0]=61440000;meta_tick_den[0]=1;meta_tick_domain[0]=1;
  grid(0,2,0,0,0,1);
  meta_flags[0]=0;meta_tick[0]=0;meta_sync_epoch[0]=0;meta_cfo_epoch[0]=0;meta_cpe_epoch[0]=0;meta_nco_epoch[0]=0;meta_clock_epoch[0]=0;meta_tick_num[0]=0;meta_tick_den[0]=0;meta_tick_domain[0]=0;
  grid(0,3,1,0,0,0);if(faults[0]!=0 || capture_ready[0])$fatal(1,"double bank ownership");
  $display("PASS frozen_metadata_and_two_banks_under_output_stall");
  rf_resetn[0]=0;repeat(4)@(negedge clk);rf_resetn[0]=1;
  if(epoch[0]!=2 || faults[0]!=0 || issued_sequence[0]!=0)$fatal(1,"quiet reset lost old bank");
  auto_ready[0]=1;wait_sent(0,3);
  grid(0,4,1,0,0,0);wait_sent(0,4);
  $display("PASS quiet_reset_retains_old_epoch_and_new_sequence_starts_at_one");
  grid(0,5,0,1,0,0);wait_sent(0,5);
  $display("PASS saved_raw_bytes_captured_before_packetization");
  auto_ready[0]=0;m_ready[0]=1;pair_grids(0,6);wait_sent(0,7);
  if(faults[0]!=0 || issued_sequence[0]!=4)$fatal(1,"back to back healthy sequence");
  $display("PASS back_to_back_grid_capture_and_ordered_export");
  m_ready[1]=0;grid(1,20,0,0,0,0);grid(1,21,0,0,0,0);push(1,99,1,0,255);idle_input(1);
  if(faults[1]!=1 || issued_sequence[1]!=3 || last_rejected_sequence[1]!=3)$fatal(1,"overflow invisible");m_ready[1]=1;wait_sent(1,2);
  $display("PASS overflow_rejects_new_grid_and_drains_committed_prefix");
  push(2,1,1,1,255);idle_input(2);if(faults[2]!=2)$fatal(1,"early last accepted");
  $display("PASS early_grid_last_never_exports_a_bank");
  grid(3,30,0,0,1,0);if(faults[3]!=2 || last_aborted_sequence[3]!=1)$fatal(1,"missing last accepted");
  $display("PASS missing_grid_last_aborts_full_length_capture");
  push(4,1,1,0,255);push(4,2,0,0,15);idle_input(4);if(faults[4]!=2)$fatal(1,"partial keep accepted");
  $display("PASS partial_keep_is_not_padded_into_valid_payload");
  meta_flags[5]=1;push(5,1,1,0,255);idle_input(5);if(faults[5]!=4)$fatal(1,"missing tick source accepted");
  $display("PASS invalid_tick_assertion_rejected_at_start");
  bind_valid[6]=1;@(negedge clk);bind_valid[6]=0;if(faults[6]!=8 || bound[6])$fatal(1,"active binding accepted");
  $display("PASS active_binding_rejected_without_nonce_mutation");
  for(j=0;j<17;j=j+1)push(7,j,j==0,0,255);idle_input(7);rf_resetn[7]=0;repeat(3)@(negedge clk);rf_resetn[7]=1;
  if(faults[7]!=256 || epoch[7]!=2 || last_aborted_epoch[7]!=1 || last_aborted_sequence[7]!=1)$fatal(1,"partial reset silently reused");
  $display("PASS reset_during_capture_keeps_aborted_identity");
  for(j=0;j<12179;j=j+1)push(8,j,j==0,0,255);
  @(negedge clk);input_data[8]=12179;input_last[8]=1;input_sof[8]=0;source_faults[8]=32'h12;input_lost[8]=1;
  idle_input(8);source_faults[8]=0;input_lost[8]=0;
  if(faults[8]!=129 || last_source_faults[8]!=18 || last_aborted_sequence[8]!=1)$fatal(1,"last-word source fault hidden by completion");
  $display("PASS source_fault_and_loss_outrank_last_capture_word");
  m_ready[9]=0;grid(9,90,0,0,0,0);repeat(4)@(negedge clk);if(!m_valid[9])$fatal(1,"reset test has no held output");
  axis_resetn[9]=0;repeat(3)@(negedge clk);axis_resetn[9]=1;repeat(3)@(negedge clk);
  if(faults[9]!=64 || m_valid[9])$fatal(1,"axis reset lost sticky fault");
  $display("PASS axis_reset_cancels_stream_and_is_lifetime_fatal");
  push(10,1,0,0,255);idle_input(10);if(faults[10]!=2)$fatal(1,"orphan token adopted");
  $display("PASS input_without_grid_start_is_not_adopted");
  push(11,1,1,0,255);push(11,2,1,0,255);idle_input(11);
  if(faults[11]!=2 || issued_sequence[11]!=2 || last_aborted_sequence[11]!=1 || last_rejected_sequence[11]!=2)$fatal(1,"nested start identity lost");
  $display("PASS repeated_start_preserves_aborted_and_rejected_sequences");
  @(negedge clk);units[12].dut.issued_sequence=64'hfffffffffffffffe;
  grid(12,120,0,0,0,0);wait_sent(12,1);push(12,1,1,0,255);idle_input(12);
  if(faults[12]!=16 || issued_sequence[12]!=64'hffffffffffffffff)$fatal(1,"sequence wrapped");
  $display("PASS constructed_sequence_exhaustion_never_wraps");
  @(negedge clk);units[13].dut.epoch=64'hffffffffffffffff;rf_resetn[13]=0;repeat(3)@(negedge clk);rf_resetn[13]=1;
  if(faults[13]!=32 || epoch[13]!=64'hffffffffffffffff)$fatal(1,"epoch wrapped");
  $display("PASS constructed_epoch_exhaustion_is_fatal");
  push(14,1,1,0,255);idle_input(14);input_lost[14]=1;@(negedge clk);input_lost[14]=0;
  if(faults[14]!=1 || last_aborted_sequence[14]!=1)$fatal(1,"loss without token hidden");
  $display("PASS input_loss_event_aborts_capture_without_fabricated_data");
  grid(15,150,0,0,0,0);push(15,1,0,0,255);idle_input(15);wait_sent(15,1);
  if(faults[15]!=2)$fatal(1,"committed prefix fault absent");
  $display("PASS later_orphan_fault_does_not_relabel_completed_capture");
  @(negedge clk);units[16].dut.issued_sequence=64'hfffffffe;
  pair_grids(16,160);wait_sent(16,2);if(issued_sequence[16]!=64'h100000000 || faults[16]!=0)$fatal(1,"32 bit carry lost");
  $display("PASS constructed_32bit_carry_preserves_full_identity");
  meta_flags[17]=1;meta_tick_num[17]=10;meta_tick_den[17]=1;meta_clock_epoch[17]=1;meta_tick_domain[17]=2;
  push(17,1,1,0,255);idle_input(17);if(faults[17]!=4)$fatal(1,"wrong tick domain accepted");
  $display("PASS wrong_tick_domain_is_not_sample_time");
  bind_nonce[18]=1;bind_valid[18]=1;@(negedge clk);bind_valid[18]=0;
  if(faults[18]!=8 || bound_nonce[18]!=64'h123456789abcdef0)$fatal(1,"nonce rebound");
  $display("PASS instance_nonce_is_retained_and_cannot_rebind");
  repeat(10)@(negedge clk);
  for(i=0;i<N;i=i+1)if(i!=0 && i!=1 && i!=12 && i!=15 && i!=16 && out_beats[i]!=0)$fatal(1,"invalid capture exported unit %0d",i);
  if(stalls[0]==0 || out_packets[0]!=84 || out_packets[1]!=24 || out_packets[12]!=12 || out_packets[15]!=12 || out_packets[16]!=24)$fatal(1,"packet/stall denominator");
  f=$fopen("COUNTS.tsv","w");$fdisplay(f,"unit in_beats out_beats packets sent stalls epoch issued faults aborted_epoch aborted_sequence rejected_epoch rejected_sequence");
  for(i=0;i<N;i=i+1)begin
   $fdisplay(f,"%0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",i,in_beats[i],out_beats[i],out_packets[i],sent_count[i],stalls[i],epoch[i],issued_sequence[i],faults[i],last_aborted_epoch[i],last_aborted_sequence[i],last_rejected_epoch[i],last_rejected_sequence[i]);
   $fclose(ofile[i]);$fclose(ifile[i]);$fclose(sfile[i]);
  end
  $fclose(f);done=1;$display("RESULT PASS rxm1_producer_tb");$finish;
 end
 initial begin #30000000;$fatal(1,"RXM1 test deadline");end
endmodule
