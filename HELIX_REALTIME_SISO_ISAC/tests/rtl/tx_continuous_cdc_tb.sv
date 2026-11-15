`timescale 1ps/1ps
module tx_continuous_cdc_tb;
 localparam N=26;localparam [63:0] PROFILE=64'h3344556600000001;
 reg ctrl_clk=0,ctrl_running=1;reg [N-1:0] rf_clk=0,rf_running={N{1'b1}};
 initial begin #830;forever begin #5000;if(ctrl_running)ctrl_clk=~ctrl_clk;end end
 integer ri;
 always begin #2034;for(ri=0;ri<N;ri=ri+1)if(rf_running[ri])rf_clk[ri]=1;
  #2035;for(ri=0;ri<N;ri=ri+1)if(rf_running[ri])rf_clk[ri]=0;end
 reg [N-1:0] rf_resetn=0,ctrl_resetn=0,profile_valid={N{1'b1}};
 reg [N-1:0][63:0] profile_version=0;
 reg [N-1:0] command_valid=0,cancel_valid=0,release_valid=0;
 reg [N-1:0][7:0] command_op=0;reg [N-1:0][31:0] command_key=0;
 reg [N-1:0][63:0] command_cookie=0,command_nonce=0,command_epoch=0,command_sequence=0,command_profile=0,release_cookie=0;
 wire [N-1:0] command_ready,bank_valid,command_fault,permit,busy,s_ready,m_valid,m_last;
 wire [N-1:0][1407:0] bank_words;wire [N-1:0][63:0] m_data;wire [N-1:0][7:0] m_keep;wire [N-1:0][1:0] credits;
 reg [N-1:0] s_valid=0,s_last=0,grid_commit=0,grid_release=0,cp_valid=0,cp_last=0,out_valid=0;
 reg [N-1:0][63:0] s_data=0;
 reg [N-1:0][63:0] expected_cookie=0,expected_nonce=0,expected_epoch=0,expected_sequence=0,expected_profile=0;
 reg [N-1:0][7:0] expected_op=0;
 wire [N-1:0] seen_up,reset_pending,mailbox_busy;wire [N-1:0][63:0] retained_cookie;
 wire [N-1:0][1:0] retained_lanes;
 genvar g;generate for(g=0;g<N;g=g+1)begin:ports
  assign seen_up[g]=dut.mailbox.ever_up;assign reset_pending[g]=dut.mailbox.reset_event;
  assign mailbox_busy[g]=dut.mailbox.busy;assign retained_cookie[g]=dut.mailbox.last_cookie;
  assign retained_lanes[g]=dut.mailbox.lanes;
  tx_continuous_control #(.GRID_WORDS(4),.CP_WORDS(3),.DAC_WORDS(g==17?1024:6),.COLLECT_TIMEOUT_CYCLES(2000))dut(
   .rf_clk(rf_clk[g]),.rf_resetn(rf_resetn[g]),.ctrl_clk(ctrl_clk),.ctrl_resetn(ctrl_resetn[g]),
   .profile_valid(profile_valid[g]),.profile_version(profile_version[g]),
   .command_valid(command_valid[g]),.cancel_valid(cancel_valid[g]),.command_op(command_op[g]),.command_key(command_key[g]),
   .command_cookie(command_cookie[g]),.command_nonce(command_nonce[g]),.command_epoch(command_epoch[g]),
   .command_sequence(command_sequence[g]),.command_profile(command_profile[g]),.command_ready(command_ready[g]),
   .release_valid(release_valid[g]),.release_cookie(release_cookie[g]),.bank_valid(bank_valid[g]),.command_fault(command_fault[g]),.bank_words(bank_words[g]),
   .s_data(s_data[g]),.s_keep(8'hff),.s_valid(s_valid[g]),.s_last(s_last[g]),.s_ready(s_ready[g]),
   .m_data(m_data[g]),.m_keep(m_keep[g]),.m_valid(m_valid[g]),.m_last(m_last[g]),.m_ready(1'b1),
   .grid_commit(grid_commit[g]),.grid_release(grid_release[g]),.frame_fault(1'b0),.starvation(1'b0),
   .cp_valid(cp_valid[g]),.cp_ready(1'b1),.cp_last(cp_last[g]),.out_valid(out_valid[g]),.out_ready(1'b1),
   .permit(permit[g]),.busy(busy[g]),.credits(credits[g]));
 end endgenerate
 integer trace_rf;
 reg previous_response_send=0;
 initial trace_rf=$fopen("CDC_RF_SOURCE.tsv","w");
 always @(posedge rf_clk[0])begin
  $fdisplay(trace_rf,"%0t %0d %0d %02b %02b %0d %0d %08h %016h",$time,ports[0].dut.phase,
   ports[0].dut.rf_response_send,ports[0].dut.mailbox.rf_received,ports[0].dut.mailbox.ctrl_response,
   ports[0].dut.mailbox.response_lo.src_send,ports[0].dut.mailbox.response_hi.src_send,
   ports[0].dut.bridge_faults,ports[0].dut.held[0+:64]);
  if(ports[0].dut.rf_response_send&&!previous_response_send)
   check(ports[0].dut.mailbox.rf_received==0,"independent source send requires both ACK low");
  if(!ports[0].dut.rf_response_send&&previous_response_send)
   check(ports[0].dut.mailbox.rf_received==3,"independent source completion requires both ACK high");
  previous_response_send=ports[0].dut.rf_response_send;
 end
 integer log_file,probe_file,probe_count=0,fd,i,j;reg [1407:0] held;reg [63:0] epoch0;
 task check(input bit ok,input string why);begin if(!ok)$fatal(1,"TCC1 CDC %s",why);end endtask
 task rf_tick(input integer n);begin @(posedge rf_clk[n]);@(negedge rf_clk[n]);end endtask
 task ready(input integer n);integer t;begin
  t=0;while(!command_ready[n])begin @(negedge ctrl_clk);t=t+1;if(t>1000)$fatal(1,"ready deadline instance%0d",n);end
 end endtask
 task reset_probe(input integer n,input string label);begin
  $fdisplay(probe_file,"{\"label\":\"%s\",\"instance\":%0d,\"ever_up\":%0d,\"reset_pending\":%0d,\"command_fault\":%0d,\"command_ready\":%0d,\"bank_valid\":%0d,\"last_cookie\":%0d,\"mailbox_busy\":%0d,\"lanes\":%0d}",
   label,n,seen_up[n],reset_pending[n],command_fault[n],command_ready[n],bank_valid[n],retained_cookie[n],mailbox_busy[n],retained_lanes[n]);
  probe_count=probe_count+1;
 end endtask
 task send(input integer n,input [7:0] op,input [63:0] cookie,ep,seq,input [31:0] key,input [63:0] prof);begin
  ready(n);@(negedge ctrl_clk);
  command_op[n]=op;command_cookie[n]=cookie;command_epoch[n]=ep;command_sequence[n]=seq;command_key[n]=key;command_profile[n]=prof;
  expected_op[n]=op;expected_cookie[n]=cookie;expected_nonce[n]=command_nonce[n];expected_epoch[n]=ep;expected_sequence[n]=seq;expected_profile[n]=prof;
  command_valid[n]=1;@(negedge ctrl_clk);command_valid[n]=0;
 end endtask
 task response(input integer n);integer t;begin
  t=0;while(!bank_valid[n])begin @(negedge ctrl_clk);t=t+1;if(t>1000)$fatal(1,"bank deadline instance%0d",n);end
  check(bank_words[n][8*32+:64]==expected_cookie[n]&&bank_words[n][38*32+:64]==expected_nonce[n]&&
   bank_words[n][42*32+:64]==expected_epoch[n],"same actual request identity");
 end endtask
 task release_bank(input integer n,input [63:0] cookie);begin
  @(negedge ctrl_clk);release_cookie[n]=cookie;release_valid[n]=1;@(negedge ctrl_clk);release_valid[n]=0;
 end endtask
 task save_bank(input integer n,input string label,input [63:0] known_context);integer w,f;begin
  check(bank_valid[n],"only save a complete published bank");f=$fopen($sformatf("BANK_%s.hex",label),"w");
  for(w=0;w<44;w=w+1)$fdisplay(f,"%08h",bank_words[n][w*32+:32]);$fclose(f);
  $fdisplay(log_file,"{\"label\":\"%s\",\"instance\":%0d,\"cookie\":%0d,\"nonce\":%0d,\"epoch\":%0d,\"op\":%0d,\"sequence\":%0d,\"profile\":%0d,\"transport_fault\":%0d,\"context_epoch\":%0d}",label,n,expected_cookie[n],expected_nonce[n],expected_epoch[n],expected_op[n],expected_sequence[n],expected_profile[n],command_fault[n],known_context);
 end endtask
 task grid(input integer n);integer w;begin
  for(w=0;w<4;w=w+1)begin
   @(negedge rf_clk[n]);s_valid[n]=1;s_last[n]=w==3;grid_commit[n]=w==3;s_data[n]=64'habc00000+w;
   #1;check(s_ready[n]&&m_valid[n]&&m_data[n]==s_data[n]&&m_last[n]==s_last[n],"actual core grid handshake unchanged");
   @(posedge rf_clk[n]);
  end
  @(negedge rf_clk[n]);s_valid[n]=0;s_last[n]=0;grid_commit[n]=0;
 end endtask
 task release_cp(input integer n);integer w;begin
  @(negedge rf_clk[n]);grid_release[n]=1;rf_tick(n);grid_release[n]=0;
  for(w=0;w<3;w=w+1)begin cp_valid[n]=1;cp_last[n]=w==2;rf_tick(n);end
  cp_valid[n]=0;cp_last[n]=0;
 end endtask
 task stop_rf(input integer n);begin @(negedge rf_clk[n]);rf_running[n]=0;end endtask
 initial begin
  log_file=$fopen("TCC1_CDC_BANKS.jsonl","w");
  probe_file=$fopen("TCC1_RESET_PROBES.jsonl","w");
  for(i=0;i<N;i=i+1)begin command_nonce[i]=64'h1122334400000000+i;profile_version[i]=PROFILE;end
  #200000;check(bank_valid==0&&command_fault==0,"known cold control state");
  rf_resetn={N{1'b1}};ctrl_resetn={N{1'b1}};
  ctrl_resetn[24]=0;ctrl_resetn[25]=0;
  send(0,4,64'h100000001,0,0,0,0);response(0);epoch0=bank_words[0][6*32+:64];check(epoch0==1,"actual core bootstrap epoch");
  save_bank(0,"bootstrap",0);release_bank(0,64'h100000001);
  send(0,1,64'h100000002,epoch0,0,32'h54434331,PROFILE);response(0);
  check(bank_words[0][3*32+1]&&bank_words[0][4*32+:64]==command_nonce[0]&&!bank_words[0][3*32+7],"ARM ACK after actual core mutation");
  save_bank(0,"arm",0);release_bank(0,64'h100000002);
  grid(0);release_cp(0);grid(0);release_cp(0);
  send(0,2,64'h100000003,epoch0,2,0,PROFILE);response(0);save_bank(0,"end",0);release_bank(0,64'h100000003);
  @(negedge rf_clk[0]);out_valid[0]=1;repeat(12)rf_tick(0);out_valid[0]=0;rf_tick(0);
  send(0,4,64'h100000004,epoch0,0,0,0);response(0);
  check(bank_words[0][20*32+:64]==2&&bank_words[0][3*32+3]&&!bank_words[0][3*32+7],"two adjacent actual core frames complete");
  save_bank(0,"normal_final",0);held=bank_words[0];
  @(negedge rf_clk[0]);rf_resetn[0]=0;repeat(4)rf_tick(0);rf_resetn[0]=1;
  repeat(20)@(negedge ctrl_clk);check(bank_words[0]===held,"frozen bank survives RF reset");
  save_bank(0,"held_old_epoch",epoch0+1);release_bank(0,64'h100000004);
  send(0,4,64'h100000005,epoch0,0,0,0);response(0);save_bank(0,"stale_epoch",0);release_bank(0,64'h100000005);
  send(0,1,64'h100000006,epoch0+1,0,32'h54434331,PROFILE);response(0);save_bank(0,"rearm_new_epoch",0);release_bank(0,64'h100000006);
  @(negedge rf_clk[0]);profile_version[0]=PROFILE+1;repeat(4)rf_tick(0);
  send(0,4,64'h100000007,epoch0+1,0,0,0);response(0);check((bank_words[0][36*32+:32]&4)!=0,"live profile change retained");save_bank(0,"profile_changed",0);
  stop_rf(1);send(1,4,10,0,0,0,0);repeat(50)@(negedge ctrl_clk);
  check(!bank_valid[1]&&!command_fault[1],"stopped RF clock invents no ACK");rf_running[1]=1;response(1);save_bank(1,"clock_resume",0);release_bank(1,10);
  stop_rf(2);send(2,1,20,1,0,32'h54434331,PROFILE);cancel_valid[2]=1;@(negedge ctrl_clk);cancel_valid[2]=0;
  repeat(20)@(negedge ctrl_clk);check(command_fault[2]&&!bank_valid[2],"cancel recorded while RF stopped");
  rf_running[2]=1;response(2);check(!bank_words[2][3*32+1]&&!bank_words[2][3*32+8],"cancel precedes queued ARM");save_bank(2,"cancel_before_arm",0);
  send(3,4,30,0,0,0,0);response(3);held=bank_words[3];save_bank(3,"wrong_release_initial",0);release_bank(3,31);
  check(bank_valid[3]&&command_fault[3]&&bank_words[3]===held,"wrong release preserves bank");save_bank(3,"wrong_release_preserved",0);
  send(4,4,40,0,0,0,0);response(4);release_bank(4,40);send(4,4,40,0,0,0,0);repeat(10)@(negedge ctrl_clk);
  check(command_fault[4]&&!bank_valid[4],"replayed cookie rejected");
  send(5,4,50,0,0,0,0);response(5);held=bank_words[5];
  @(negedge ctrl_clk);command_cookie[5]=51;command_valid[5]=1;@(negedge ctrl_clk);command_valid[5]=0;
  check(command_fault[5]&&bank_words[5]===held,"busy command cannot overwrite bank");save_bank(5,"busy_preserved",0);
  stop_rf(6);send(6,4,60,0,0,0,0);command_cookie[6]=999;command_nonce[6]=999;command_epoch[6]=999;
  rf_running[6]=1;response(6);save_bank(6,"staged_input_immutable",0);
  stop_rf(7);send(7,1,70,1,0,32'h54434331,PROFILE);rf_resetn[7]=0;rf_running[7]=1;repeat(4)rf_tick(7);rf_resetn[7]=1;
  response(7);check(bank_words[7][6*32+:64]==2&&!bank_words[7][3*32+1],"reset rejects queued stale ARM");save_bank(7,"reset_during_arm",0);
  send(8,1,80,1,0,32'h54434331,PROFILE);response(8);release_bank(8,80);
  @(negedge rf_clk[8]);s_valid[8]=1;repeat(2)rf_tick(8);s_valid[8]=0;
  send(8,3,81,1,0,0,0);response(8);
  check(!permit[8]&&bank_words[8][22*32+:32]==256&&bank_words[8][30*32+:64]==1&&
   bank_words[8][32*32+:64]==1&&bank_words[8][34*32+:64]==1&&bank_words[8][3*32+6],"cancel retains actual partial context");
  save_bank(8,"ordered_cancel",0);release_bank(8,81);
  @(negedge rf_clk[8]);rf_resetn[8]=0;repeat(4)rf_tick(8);rf_resetn[8]=1;
  send(8,1,82,2,0,32'h54434331,PROFILE);response(8);check(bank_words[8][3*32+1],"explicit new epoch after ordered cancel");save_bank(8,"after_cancel_new_epoch",0);
  send(9,1,90,1,0,32'h50330001,PROFILE);response(9);check(!bank_words[9][3*32+1]&&bank_words[9][36*32+:32]!=0,"old P3 ARM rejected");save_bank(9,"wrong_arm_key",0);
  send(10,1,100,0,0,32'h54434331,PROFILE);response(10);check(!bank_words[10][3*32+1],"zero/stale ARM epoch rejected");save_bank(10,"wrong_arm_epoch",0);
  send(11,1,110,1,0,32'h54434331,PROFILE+1);response(11);check(!bank_words[11][3*32+1],"unmatched frozen profile rejected");save_bank(11,"wrong_profile",0);
  stop_rf(12);send(12,4,120,0,0,0,0);ctrl_resetn[12]=0;repeat(5)@(negedge ctrl_clk);ctrl_resetn[12]=1;
  rf_running[12]=1;response(12);check(command_fault[12],"CTRL reset poisons lifetime but preserves response identity");save_bank(12,"channel_reset",0);
  force ports[13].dut.mailbox.response_hi.src_sendd_ff=0;
  send(13,4,130,0,0,0,0);repeat(100)@(negedge ctrl_clk);
  check(!bank_valid[13]&&!command_fault[13]&&ports[13].dut.mailbox.lanes==1,"one lane cannot publish partial bank");
  release ports[13].dut.mailbox.response_hi.src_sendd_ff;response(13);save_bank(13,"delayed_lane",0);
  send(14,4,140,1,0,0,0);@(negedge ctrl_clk);ctrl_running=0;
  wait(ports[14].dut.rf_response_send);@(negedge rf_clk[14]);rf_resetn[14]=0;repeat(4)rf_tick(14);rf_resetn[14]=1;
  repeat(30)rf_tick(14);check(!bank_valid[14],"stopped CTRL cannot publish an ACK");ctrl_running=1;
  response(14);check(bank_words[14][6*32+:64]==1,"same frozen observation after CTRL stop and RF reset");save_bank(14,"ctrl_resume_old_snapshot",2);
  send(15,1,150,1,0,32'h54434331,PROFILE);s_valid[15]=1;wait(ports[15].dut.phase==2);
  @(negedge rf_clk[15]);profile_version[15]=PROFILE+1;response(15);
  check(!permit[15]&&!bank_words[15][3*32+8]&&bank_words[15][10*32+:64]==0,"rejected profile cannot activate data admission");save_bank(15,"profile_before_apply",0);
  send(16,1,160,1,0,32'h54434331,PROFILE);response(16);release_bank(16,160);
  @(negedge rf_clk[16]);s_valid[16]=1;s_last[16]=1;rf_tick(16);s_valid[16]=0;s_last[16]=0;
  send(16,4,161,1,0,0,0);response(16);
  check(bank_words[16][22*32+:32]==4&&bank_words[16][23*32+:32]==4&&bank_words[16][26*32+:64]==1,"actual core first fault identity crosses coherently");save_bank(16,"core_grid_fault",0);
  release_bank(16,161);send(16,3,162,1,0,0,0);response(16);
  check(bank_words[16][22*32+:32]==4&&!permit[16],"cancel preserves earlier core first error");save_bank(16,"cancel_after_core_fault",0);
  send(17,1,170,1,0,32'h54434331,PROFILE);response(17);release_bank(17,170);grid(17);release_cp(17);
  @(negedge rf_clk[17]);out_valid[17]=1;
  send(17,3,171,1,0,0,0);response(17);
  check(out_valid[17]&&!permit[17]&&bank_words[17][20*32+:64]==0&&bank_words[17][23*32+:32]==256,
   "cancel ACK fences ingress while output is still active, no fabricated completion");
  save_bank(17,"cancel_during_live_output",0);held=bank_words[17];repeat(20)rf_tick(17);
  check(bank_words[17]===held&&out_valid[17],"held cancel bank cannot be treated as RF_STOP");out_valid[17]=0;
  send(18,1,180,1,0,32'h54434331,PROFILE);wait(ports[18].dut.phase==2);
  @(negedge rf_clk[18]);profile_valid[18]=0;profile_version[18]=PROFILE+1;response(18);
  check(!bank_words[18][3*32+1]&&!permit[18]&&!bank_words[18][3*32+8],"proper profile withdrawal suppresses raw ARM");
  save_bank(18,"profile_withdraw_before_apply",0);
  send(19,1,190,1,0,32'h54434331,PROFILE);s_valid[19]=1;s_data[19]=64'hfeedface;
  wait(ports[19].dut.phase==3);@(negedge rf_clk[19]);
  check(ports[19].dut.armed&&!s_ready[19]&&ports[19].dut.begun==0,"raw ARM cannot admit preposted input before validation");
  rf_tick(19);check(s_ready[19],"validated RF effect opens input");rf_tick(19);s_valid[19]=0;
  response(19);check(ports[19].dut.begun==1,"exactly one preposted word admitted after validation");save_bank(19,"activation_preposted_input",0);
  @(negedge ctrl_clk);#500;ctrl_resetn[20]=0;#100;ctrl_resetn[20]=1;#1;
  check(reset_pending[20]&&!command_fault[20]&&!command_ready[20],"short warm pulse captured before next CTRL edge");reset_probe(20,"warm_short_captured");
  repeat(20)@(negedge ctrl_clk);check(command_fault[20]&&!bank_valid[20],"warm event poisons an idle lifetime");reset_probe(20,"warm_short_poisoned");
  ctrl_resetn[20]=0;#100;ctrl_resetn[20]=1;command_cookie[20]=200;command_epoch[20]=1;command_op[20]=1;command_key[20]=32'h54434331;command_profile[20]=PROFILE;
  command_valid[20]=1;@(negedge ctrl_clk);command_valid[20]=0;
  check(retained_cookie[20]==0&&!bank_valid[20]&&command_fault[20],"poisoned lifetime rejects a fresh command");reset_probe(20,"poison_rejects_new_command");
  send(21,4,210,0,0,0,0);response(21);save_bank(21,"reset_held_initial",0);held=bank_words[21];
  @(negedge ctrl_clk);ctrl_running=0;#500;ctrl_resetn[21]=0;#100;ctrl_resetn[21]=1;#1;
  check(reset_pending[21]&&!command_fault[21]&&bank_words[21]===held,"stopped CTRL captures warm pulse without dropping held bank");reset_probe(21,"held_bank_captured");
  ctrl_running=1;repeat(20)@(negedge ctrl_clk);check(command_fault[21]&&bank_words[21]===held,"warm reset retains frozen bank after CTRL resumes");reset_probe(21,"held_bank_poisoned");save_bank(21,"warm_reset_held_bank",0);
  release_bank(21,210);check(!bank_valid[21]&&command_fault[21]&&!command_ready[21],"matching release cannot clear lifetime poison");reset_probe(21,"release_keeps_poison");
  stop_rf(22);send(22,1,220,1,0,32'h54434331,PROFILE);
  @(negedge ctrl_clk);ctrl_running=0;#500;ctrl_resetn[22]=0;#100;ctrl_resetn[22]=1;#1;
  check(reset_pending[22]&&!command_fault[22]&&!bank_valid[22],"queued ARM reset captured while both clocks stopped");reset_probe(22,"queued_arm_captured");
  ctrl_running=1;repeat(20)@(negedge ctrl_clk);check(command_fault[22]&&!bank_valid[22],"queued ARM reset poison before RF resume");reset_probe(22,"queued_arm_poisoned");
  rf_running[22]=1;response(22);check(!bank_words[22][3*32+1]&&!bank_words[22][3*32+8],"retained reset poison precedes queued ARM");save_bank(22,"short_reset_queued_arm",0);
  force ports[23].dut.mailbox.response_hi.src_sendd_ff=0;
  send(23,4,230,0,0,0,0);repeat(100)@(negedge ctrl_clk);
  check(retained_lanes[23]==1&&!bank_valid[23],"partial response pending before reset");reset_probe(23,"partial_lane_held");
  @(negedge ctrl_clk);ctrl_running=0;#500;ctrl_resetn[23]=0;#100;ctrl_resetn[23]=1;#1;
  check(reset_pending[23]&&!command_fault[23]&&retained_lanes[23]==1,"reset cannot discard first response lane");reset_probe(23,"partial_lane_reset_captured");
  ctrl_running=1;repeat(20)@(negedge ctrl_clk);check(command_fault[23]&&retained_lanes[23]==1&&!bank_valid[23],"poison is independent of partial response assembly");reset_probe(23,"partial_lane_poisoned");
  release ports[23].dut.mailbox.response_hi.src_sendd_ff;response(23);save_bank(23,"reset_partial_lane",0);
  check(!seen_up[24]&&!command_fault[24]&&reset_pending[24],"initial reset is not a warm reset");reset_probe(24,"cold_held");
  @(negedge ctrl_clk);ctrl_running=0;#500;ctrl_resetn[24]=1;#100;ctrl_resetn[24]=0;#100;ctrl_resetn[24]=1;#1;
  check(!seen_up[24]&&reset_pending[24]&&!command_fault[24],"cold pulse while CTRL stopped is pending without poison");reset_probe(24,"cold_event_before_first_clock");
  ctrl_running=1;@(negedge ctrl_clk);check(seen_up[24]&&!reset_pending[24]&&!command_fault[24]&&command_ready[24],"first released CTRL edge clears only cold event");reset_probe(24,"cold_start_cleared");
  send(24,4,240,0,0,0,0);response(24);save_bank(24,"cold_clock_resume",0);release_bank(24,240);
  send(24,1,241,1,0,32'h54434331,PROFILE);response(24);check(bank_words[24][3*32+8]&&!command_fault[24],"cold resumed control can ARM actual core");save_bank(24,"cold_resume_arm",0);
  @(negedge ctrl_clk);ctrl_resetn[25]=1;@(posedge ctrl_clk);#1;check(seen_up[25]&&!reset_pending[25],"first cold startup edge completed");
  #100;ctrl_resetn[25]=0;#100;ctrl_resetn[25]=1;#1;
  check(reset_pending[25]&&!command_fault[25],"pulse immediately after first CTRL edge is warm");reset_probe(25,"first_edge_then_warm");
  repeat(20)@(negedge ctrl_clk);check(command_fault[25]&&!command_ready[25]&&!bank_valid[25],"first-edge warm pulse cannot be ignored as cold reset");reset_probe(25,"first_edge_warm_poisoned");
  check(probe_count==16,"all reset observations were exported");
  fd=$fopen("TCC1_CDC_FINAL.json","w");$fdisplay(fd,"{\"instances\":26,\"normal_frames\":2,\"cookie_replay_rejected\":1,\"partial_lane_not_published\":1,\"stopped_rf_no_fake_ack\":1,\"stopped_ctrl_no_fake_ack\":1,\"reset_probes\":16}");$fclose(fd);$fclose(log_file);$fclose(probe_file);
  $display("RESULT PASS tx_continuous_cdc_tb");$finish;
 end
 initial begin #(64'd2000000000);$fatal(1,"TCC1 CDC bounded timeout");end
endmodule
