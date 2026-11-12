`timescale 1ns/1ps
module sequence_core_tb;
 reg rf_clk=0;always #2.17 rf_clk=~rf_clk;
 reg [3:0] rf_resetn=0;reg [3:0][3:0] events=0;
 reg [3:0][63:0] nonce='{default:64'h123456789abcdef0};
 wire [3:0][1023:0] words;
 reg done=0;
 genvar g;
 generate for(g=0;g<4;g=g+1) begin:cores
  wire [31:0] status={8'hd3,6'd0,(dut.commits!=dut.completions),rf_resetn[g],dut.commits[3:0],dut.releases[3:0],dut.starts[3:0],dut.completions[3:0]};
  isac_sequence_core dut(.rf_clk(rf_clk),.rf_resetn(rf_resetn[g]),.instance_valid(1'b1),.instance_nonce(nonce[g]),
   .commit_event(events[g][0]),.release_event(events[g][1]),.start_event(events[g][2]),.complete_event(events[g][3]),.p3_status_rf(status),.state_words(words[g]));
 end endgenerate
 task tick;begin @(posedge rf_clk);#0.1;end endtask
 task pulse(input integer index,input [3:0] value);begin @(negedge rf_clk);events[index]=value;tick();@(negedge rf_clk);events[index]=0;end endtask
 task save(input string name,input [1023:0] source);integer f,k;reg [1023:0] content;begin
  content=source;content[8*32+:64]=1;f=$fopen(name,"w");
  for(k=0;k<32;k=k+1)$fdisplay(f,"%08x",content[k*32+:32]);$fclose(f);
 end endtask
 initial begin
  repeat(5)tick();rf_resetn=15;repeat(5)tick();
  // Constructed boundary seeds are test fixtures, not billions of observed TXs.
  @(negedge rf_clk);cores[0].dut.commits=64'hffffffff;cores[0].dut.releases=64'hffffffff;
  cores[0].dut.starts=64'hffffffff;cores[0].dut.completions=64'hffffffff;
  pulse(0,1);pulse(0,2);pulse(0,4);pulse(0,8);tick();
  if(words[0][12*32+:64]!=64'h100000000 || words[0][18*32+:64]!=64'h100000000 || words[0][3*32+:32]!=0)$fatal(1,"32-bit carry failed");
  save("carry32_fixture.hex",words[0]);$display("PASS constructed_32_bit_carry_without_modulo");
  pulse(0,2);tick();if(!(words[0][3*32+:32]&2))$fatal(1,"release without commit accepted");
  @(negedge rf_clk);rf_resetn[0]=0;repeat(5)tick();
  if(words[0][6*32+:64]!=2 || words[0][24*32+:64]!=1 || !(words[0][26*32+:32]&2))$fatal(1,"reset history lost");
  rf_resetn[0]=1;tick();@(negedge rf_clk);rf_resetn[0]=0;tick();
  if(words[0][6*32+:64]!=3)$fatal(1,"second reset edge missing");
  rf_resetn[0]=1;tick();$display("PASS illegal_order_and_reset_epoch_history");
  @(negedge rf_clk);cores[0].dut.commits=64'hffffffffffffffff;cores[0].dut.releases=64'hffffffffffffffff;
  cores[0].dut.starts=64'hffffffffffffffff;cores[0].dut.completions=64'hffffffffffffffff;
  pulse(0,1);tick();
  if(words[0][12*32+:64]!=64'hffffffffffffffff || !(words[0][3*32+:32]&4))$fatal(1,"64-bit overflow wrapped");
  save("counter_exhausted_fixture.hex",words[0]);$display("PASS constructed_64_bit_counter_saturates_with_fault");
  @(negedge rf_clk);cores[1].dut.epoch=64'hffffffffffffffff;rf_resetn[1]=0;tick();
  if(words[1][6*32+:64]!=64'hffffffffffffffff || !(words[1][27*32+:32]&32))$fatal(1,"epoch wrapped");
  save("epoch_exhausted_fixture.hex",words[1]);$display("PASS constructed_epoch_exhaustion_is_sticky");
  @(negedge rf_clk);cores[2].dut.fabric_cycles=64'hffffffffffffffff;tick();
  if(words[2][10*32+:64]!=64'hffffffffffffffff || !(words[2][27*32+:32]&16))$fatal(1,"fabric clock wrapped");
  save("clock_exhausted_fixture.hex",words[2]);$display("PASS constructed_fabric_clock_exhaustion_is_sticky");
  @(negedge rf_clk);nonce[3]=64'hdeadbeef;tick();rf_resetn[3]=0;repeat(5)tick();rf_resetn[3]=1;tick();
  if(!(words[3][27*32+:32]&8) || words[3][4*32+:64]!=64'h123456789abcdef0)$fatal(1,"instance changed/reset erased fault");
  save("nonce_changed_fixture.hex",words[3]);$display("PASS instance_change_fault_survives_tx_reset");
  done=1;$display("RESULT PASS sequence_core_tb");$finish;
 end
 initial begin #100000;$fatal(1,"core test deadline");end
endmodule
