`timescale 1ns/1ps
module sequence_register_tb;
 reg rf_clk=0,axi_clk=0,rf_running=1;
 always #2.17 if(rf_running)rf_clk=~rf_clk;
 initial begin #0.73;forever #5.31 axi_clk=~axi_clk;end
 reg [7:0] rf_resetn=0,axi_resetn=0,armed=0;
 reg [7:0][3:0] events=0;
 wire [7:0][11:0] awaddr,araddr;
 wire [7:0][31:0] wdata,rdata;
 wire [7:0][3:0] wstrb;
 wire [7:0][1:0] bresp,rresp;
 wire [7:0] awvalid,awready,wvalid,wready,bvalid,bready,arvalid,arready,rvalid,rready;
 reg done=0;integer f,k,j;reg [31:0] value;reg [1:0] response;
 reg [511:0] page;reg [1023:0] bank,held;
 genvar g;
 generate for(g=0;g<8;g=g+1)begin:units
  wire [31:0] p3={8'hd3,6'd0,(dut.core.commits!=dut.core.completions),armed[g],dut.core.commits[3:0],dut.core.releases[3:0],dut.core.starts[3:0],dut.core.completions[3:0]};
  isac_register_candidate dut(.rf_clk(rf_clk),.rf_resetn(rf_resetn[g]),.axi_clk(axi_clk),.axi_resetn(axi_resetn[g]),
   .commit_event(events[g][0]),.release_event(events[g][1]),.start_event(events[g][2]),.complete_event(events[g][3]),.p3_status_rf(p3),
   .s_awaddr(awaddr[g]),.s_awvalid(awvalid[g]),.s_awready(awready[g]),.s_wdata(wdata[g]),.s_wstrb(wstrb[g]),.s_wvalid(wvalid[g]),.s_wready(wready[g]),
   .s_bresp(bresp[g]),.s_bvalid(bvalid[g]),.s_bready(bready[g]),.s_araddr(araddr[g]),.s_arvalid(arvalid[g]),.s_arready(arready[g]),.s_rdata(rdata[g]),.s_rresp(rresp[g]),.s_rvalid(rvalid[g]),.s_rready(rready[g]));
  isq_register_bfm master(.axi_clk(axi_clk),.s_awaddr(awaddr[g]),.s_awvalid(awvalid[g]),.s_awready(awready[g]),.s_wdata(wdata[g]),.s_wstrb(wstrb[g]),.s_wvalid(wvalid[g]),.s_wready(wready[g]),
   .s_bresp(bresp[g]),.s_bvalid(bvalid[g]),.s_bready(bready[g]),.s_araddr(araddr[g]),.s_arvalid(arvalid[g]),.s_arready(arready[g]),.s_rdata(rdata[g]),.s_rresp(rresp[g]),.s_rvalid(rvalid[g]),.s_rready(rready[g]));
 end endgenerate
 task write0(input [11:0] a,input [31:0] d,input integer mode);begin units[0].master.write_reg(a,d,15,mode,2,response);if(response!=0)$fatal(1,"positive write rejected %h %h",a,d);end endtask
 task read0(input [11:0] a);begin units[0].master.read_reg(a,2,value,response);if(response!=0)$fatal(1,"positive read rejected %h",a);end endtask
 task cookie0(input [63:0] c);begin write0(12'h010,c[31:0],1);write0(12'h014,c[63:32],2);end endtask
 task context0;begin write0(12'h020,1,0);for(k=0;k<16;k=k+1)begin read0(12'h040+4*k);page[k*32+:32]=value;end end endtask
 task context_release0;begin cookie0(page[4*32+:64]);write0(12'h020,2,0);end endtask
 task request0(input [63:0] c);integer n;begin cookie0(c);write0(12'h020,4,0);n=0;read0(12'h008);while(!value[1])begin n=n+1;if(n>128)$fatal(1,"snapshot not received");read0(12'h008);end end endtask
 task bank0;begin for(k=0;k<32;k=k+1)begin read0(12'h100+4*k);bank[k*32+:32]=value;end end endtask
 task save(input string name,input [1023:0] words);begin f=$fopen(name,"w");for(j=0;j<32;j=j+1)$fdisplay(f,"%08x",words[j*32+:32]);$fclose(f);end endtask
 task save_context(input string name);begin f=$fopen(name,"w");for(j=0;j<16;j=j+1)$fdisplay(f,"%08x",page[j*32+:32]);$fclose(f);end endtask
 task event0(input [3:0] mask);begin @(negedge rf_clk);events[0]=mask;@(negedge rf_clk);events[0]=0;end endtask
 initial begin
  repeat(40)@(negedge axi_clk);axi_resetn=255;
  read0(0);if(value!=32'h49535152)$fatal(1,"map ID");read0(4);if(value!=32'h00010000)$fatal(1,"map version");
  context0();if(page[8*32+:64]!=0 || page[6*32+:64]!=0 || page[10*32+:64]!=1 || page[12*32+:32]!=7)$fatal(1,"cold context");
  context_release0();$display("PASS frozen_cold_context_and_symbolic_map");
  write0(12'h018,32'h9abcdef0,1);write0(12'h01c,32'h12345678,2);write0(12'h020,3,0);
  read0(8);k=0;while(!value[3] || value[4])begin read0(8);k=k+1;if(k>128)$fatal(1,"bind ACK timeout");end
  if(!units[0].dut.core.bound || units[0].dut.core.bound_nonce!=64'h123456789abcdef0)$fatal(1,"ACK before RF core binding");
  $display("PASS independent_aw_w_and_b_r_stalls");$display("PASS instance_cdc_ack_after_core_binding");
  @(negedge rf_clk);rf_resetn[0]=1;request0(64'h100000001);bank0();
  if(bank[4*32+:64]!=64'h123456789abcdef0 || bank[6*32+:64]!=1 || bank[8*32+:64]!=64'h100000001)$fatal(1,"snapshot identity");
  save("register_baseline.hex",bank);held=bank;
  context0();if(page[6*32+:64]!=64'h100000001 || page[8*32+:64]!=64'h123456789abcdef0)$fatal(1,"last-cookie/nonce torn");save_context("register_held_context.hex");
  repeat(20)@(negedge axi_clk);for(k=0;k<16;k=k+1)begin read0(12'h040+4*k);if(value!==page[k*32+:32])$fatal(1,"context mutated");end
  context_release0();$display("PASS coherent_last_cookie_and_acknowledged_nonce");
  @(negedge rf_clk);rf_resetn[0]=0;repeat(5)@(negedge rf_clk);rf_resetn[0]=1;bank0();if(bank!==held)$fatal(1,"TX reset relabelled frozen bank");
  cookie0(64'h100000001);write0(12'h020,5,0);context0();if(page[6*32+:64]!=64'h100000001)$fatal(1,"last cookie reset by TX reset");save_context("register_context_after_reset.hex");context_release0();
  request0(64'h100000002);bank0();if(bank[6*32+:64]!=2)$fatal(1,"new epoch unavailable");save("register_new_epoch.hex",bank);
  cookie0(64'h100000002);write0(12'h020,5,0);$display("PASS tx_reset_retains_cookie_nonce_and_old_bank");
  armed[0]=1;request0(64'h100000003);bank0();save("register_armed.hex",bank);cookie0(64'h100000003);write0(12'h020,5,0);
  event0(1);event0(2);event0(4);event0(8);
  @(negedge rf_clk);rf_running=0;cookie0(64'h100000004);write0(12'h020,4,0);
  repeat(10)begin read0(8);if(value[1])$fatal(1,"stopped RF clock invented response");end
  rf_running=1;read0(8);while(!value[1])read0(8);bank0();if(bank[18*32+:64]!=1)$fatal(1,"event count lost");save("register_frame.hex",bank);
  cookie0(64'h100000004);write0(12'h020,5,0);$display("PASS stopped_rf_clock_resumes_same_cookie_request");
  // Negative units never share sticky fault state with the positive unit.
  units[1].master.write_reg(12'h018,1,15,1,0,response);units[1].master.write_reg(12'h020,1,15,2,0,response);
  if(response!=2 || units[1].dut.registers.info_held)$fatal(1,"orphan staging adopted into context");
  $display("PASS dirty_staging_cannot_be_hidden_by_context_latch");
  units[1].master.write_reg(12'h020,3,15,2,0,response);
  if(response!=2 || units[1].dut.core.bound)$fatal(1,"partial nonce bound");$display("PASS incomplete_nonce_stage_rejected_without_core_mutation");
  units[2].master.write_reg(12'h010,1,3,0,0,response);if(response!=2 || units[2].dut.registers.cookie_mask!=0)$fatal(1,"partial byte write staged");
  units[2].master.read_reg(12'h00c,1,value,response);if(!(value&2))$fatal(1,"strobe error lost");$display("PASS partial_strobe_has_no_stage_side_effect");
  units[3].master.write_reg(12'h020,32'hffffffff,0,0,0,response);if(response!=0 || units[3].dut.registers.faults!=0)$fatal(1,"zero strobe was command");
  units[3].master.write_reg(12'h010,1,15,0,0,response);units[3].master.write_reg(12'h014,0,15,0,0,response);units[3].master.write_reg(12'h020,5,15,0,0,response);
  if(response!=2 || units[3].dut.bank_valid)$fatal(1,"unowned release accepted");$display("PASS zero_strobe_noop_and_unowned_release_rejected");
  rf_resetn[4]=1;units[4].master.write_reg(12'h018,1,15,0,0,response);units[4].master.write_reg(12'h01c,0,15,0,0,response);units[4].master.write_reg(12'h020,3,15,0,0,response);
  repeat(30)@(negedge axi_clk);units[4].master.read_reg(8,0,value,response);if(!value[2] || units[4].dut.core.bound || units[4].dut.core.lifetime_faults!=0)$fatal(1,"RF-active binding mutated core");
  $display("PASS binding_outside_tx_reset_is_rejected_before_core_mutation");
  units[5].master.write_reg(12'h010,9,15,0,0,response);axi_resetn[5]=0;repeat(4)@(negedge axi_clk);axi_resetn[5]=1;
  units[5].master.read_reg(12'h00c,0,value,response);if(!(value&64) || units[5].dut.registers.cookie_mask!=0 || units[5].dut.registers.bus_epoch!=2)$fatal(1,"AXI reset lost session evidence");
  $display("PASS axi_reset_epoch_and_sticky_qualification_failure");
  units[6].master.read_reg(12'h100,0,value,response);if(response!=2 || value!=0)$fatal(1,"invalid bank read returned data");
  units[6].master.read_reg(12'h003,0,value,response);if(response!=2)$fatal(1,"unaligned read accepted");
  $display("PASS unavailable_bank_and_unaligned_reads_return_slverr");
  fork
   units[7].master.write_reg(12'h010,1,3,0,0,response);
   begin wait(units[7].dut.registers.fire);units[7].master.read_reg(12'h003,0,value,response);end
  join
  units[7].master.read_reg(12'h00c,0,value,response);if((value&3)!=3)$fatal(1,"concurrent fault bits overwritten");
  $display("PASS read_write_faults_accumulate_without_clear");
  done=1;$display("RESULT PASS sequence_register_tb");$finish;
 end
 initial begin #2000000;$fatal(1,"register test deadline");end
endmodule
