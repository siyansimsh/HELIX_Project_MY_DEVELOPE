`timescale 1ns/1ps
module axi_unit #(parameter integer ID=0)(output reg done=0);
 reg clk=0,clock_enable=1;always #5 if(clock_enable)clk=~clk;
 reg cfg_resetn=0,bind_valid=0,req_valid=0,release_valid=0;
 reg [63:0] bind_nonce=101,req_tag=1,release_tag=0;
 reg [31:0] req_op=2,req_window=3,req_offset=16,req_value=42,req_strobe=15,req_cycles=8;
 wire bind_ready,bound,req_ready,bank_valid,draining,exhausted,late_valid;
 wire [767:0] bank_words;wire [31:0] faults,late_data,m_window,m_wdata;wire [1:0] late_response;
 wire [4:0] live_mask;wire [11:0] m_awaddr,m_araddr;wire [3:0] m_wstrb;
 wire m_awvalid,m_wvalid,m_bready,m_arvalid,m_rready;
 reg m_awready=0,m_wready=0,m_bvalid=0,m_arready=0,m_rvalid=0;
 reg [1:0] m_bresp=0,m_rresp=0;reg [31:0] m_rdata=32'h5a5a1234;
 localparam [63:0] START_TAG=ID==18?64'hfffffffe:ID==19?64'hfffffffffffffffe:0;
 axi_transaction_engine #(.MAX_CYCLES(256),.INITIAL_LAST_TAG(START_TAG)) dut(.*);
 integer aw=0,w=0,ar=0,b=0,r=0,n,file,snap=0;reg [767:0] frozen;
 reg aw_held=0,w_held=0,ar_held=0;reg [11:0] old_aw,old_ar;reg [35:0] old_w;reg [31:0] old_window;
 always @(posedge clk)begin
  if(aw_held && (!m_awvalid || m_awaddr!==old_aw || m_window!==old_window))$fatal(1,"AW withdrawn/changed id%0d",ID);
  if(w_held && (!m_wvalid || {m_wstrb,m_wdata}!==old_w || m_window!==old_window))$fatal(1,"W withdrawn/changed id%0d",ID);
  if(ar_held && (!m_arvalid || m_araddr!==old_ar || m_window!==old_window))$fatal(1,"AR withdrawn/changed id%0d",ID);
  aw_held=m_awvalid&&!m_awready;w_held=m_wvalid&&!m_wready;ar_held=m_arvalid&&!m_arready;
  old_aw=m_awaddr;old_ar=m_araddr;old_w={m_wstrb,m_wdata};old_window=m_window;
  if(m_awvalid&&m_awready)aw=aw+1;if(m_wvalid&&m_wready)w=w+1;if(m_arvalid&&m_arready)ar=ar+1;
  if(m_bvalid&&m_bready)b=b+1;if(m_rvalid&&m_rready)r=r+1;
 end
 task issue;begin
  @(negedge clk);req_valid=1;n=0;
  do begin @(posedge clk);n=n+1;if(n>100)$fatal(1,"unit request bound id%0d",ID);end while(!req_ready);
  @(negedge clk);req_valid=0;
 end endtask
 task wait_bank;begin
  n=0;while(!bank_valid)begin @(negedge clk);n=n+1;if(n>100)$fatal(1,"missing bank id%0d",ID);end
 end endtask
 task dump;integer i,f;begin
  f=$fopen($sformatf("AXT_U%0d_%0d.hex",ID,snap),"w");for(i=0;i<24;i=i+1)$fdisplay(f,"%08h",bank_words[i*32+:32]);$fclose(f);
  f=$fopen($sformatf("AXT_U%0d_%0d.meta",ID,snap),"w");
  $fdisplay(f,"%016h %016h %08h %08h %08h %08h %08h %08h %08h %02h %1h %1h %1h %08h",bind_nonce,req_tag,req_op,req_window,req_offset,req_value,req_strobe,req_cycles,faults,live_mask,draining,late_valid,late_response,late_data);$fclose(f);snap=snap+1;
 end endtask
 task release_bank;begin
  @(negedge clk);release_tag=req_tag;release_valid=1;@(negedge clk);release_valid=0;
 end endtask
 task respond;begin
  if(req_op==2)begin
   while(!m_bready)@(negedge clk);m_bvalid=1;@(negedge clk);m_bvalid=0;
  end else begin
   while(!m_rready)@(negedge clk);m_rvalid=1;@(negedge clk);m_rvalid=0;
  end
 end endtask
 initial begin
  repeat(3)@(negedge clk);cfg_resetn=1;repeat(2)@(negedge clk);
  if(ID==17)bind_nonce=0;
  bind_valid=1;@(negedge clk);bind_valid=0;
  if(ID==17)begin
   repeat(3)@(negedge clk);if(bound || req_ready || faults!=128)$fatal(1,"zero nonce accepted");
  end else begin
   if(!bound)$fatal(1,"bind failed");
   if(ID==2 || ID==8 || ID==9 || ID==10 || ID==13 || ID==18 || ID==19 || ID==20)begin req_op=1;req_offset=0;req_value=0;req_strobe=0;end
   if(ID==14)req_tag=5;
   if(ID==15)req_offset=32'hb0007000;
   if(ID==16)req_cycles=0;
   if(ID==18)req_tag=64'hffffffff;
   if(ID==19)req_tag=64'hffffffffffffffff;
   if(ID==10)m_rresp=2;
   if(ID==20)m_rresp=1;
   if(ID==0)m_awready=1;
   else if(ID==1)m_wready=1;
   else if(ID==2 || ID==3 || ID==4 || ID==10 || ID==13 || ID==14 || ID==18 || ID==19 || ID==20)begin m_awready=1;m_wready=1;m_arready=1;end
   else if(ID==5 || ID==12)m_awready=1;
   else if(ID==6)m_wready=1;
   else if(ID==9)m_arready=1;
   issue();
   if(ID==0 || ID==1)begin
    repeat(3)@(negedge clk);m_awready=1;m_wready=1;respond();wait_bank();
   end else if(ID==2)begin repeat(2)@(negedge clk);respond();wait_bank();end
   else if(ID==3)begin
    while(dut.age!=req_cycles-1)@(negedge clk);respond();wait_bank();
    if(bank_words[14*32+:32]!=req_cycles || bank_words[2*32+:32]!=0)$fatal(1,"final allowed edge");
   end else if(ID>=4 && ID<=9)begin
    wait_bank();frozen=bank_words;
    if(bank_words[2*32+:32]!=1 || !draining || req_ready)$fatal(1,"timeout state id%0d",ID);
    if(req_op==2 && !bank_words[3*32+6])$fatal(1,"lost write uncertainty");
    repeat(5)@(negedge clk);m_awready=1;m_wready=1;m_arready=1;
    if(ID==5)m_bresp=2;if(ID==9)m_rresp=3;
    respond();repeat(2)@(negedge clk);
    if(bank_words!==frozen || !late_valid || draining || req_ready)$fatal(1,"late reply redeemed timeout id%0d",ID);
   end else if(ID==11)begin
    while(!draining)@(negedge clk);m_bvalid=1;wait_bank();frozen=bank_words;
    if(bank_words[2*32+:32]!=4)$fatal(1,"early B not rejected");
    m_awready=1;m_wready=1;while(!m_bready)@(negedge clk);@(negedge clk);m_bvalid=0;
    repeat(2)@(negedge clk);if(bank_words!==frozen || !late_valid)$fatal(1,"protocol quarantine");
   end else if(ID==12)begin
    while(live_mask!=1)@(negedge clk);
    clock_enable=0;#12;cfg_resetn=0;#2;
    if(!dut.reset_event || !m_wvalid)$fatal(1,"stopped-clock warm reset lost");
    #9;cfg_resetn=1;#11;clock_enable=1;wait_bank();frozen=bank_words;
    if(bank_words[2*32+:32]!=3)$fatal(1,"reset not captured");
    m_wready=1;respond();repeat(2)@(negedge clk);
    if(bank_words!==frozen || !late_valid)$fatal(1,"reset result changed");
   end else if(ID==15 || ID==16)begin
    wait_bank();if(aw||w||ar||bank_words[2*32+:32]!=2)$fatal(1,"bad args issued I/O");
   end else begin respond();wait_bank();end
   if(ID==13)begin
    frozen=bank_words;release_tag=999;release_valid=1;@(negedge clk);release_valid=0;@(negedge clk);
    if(bank_words!==frozen || faults!=2 || req_ready)$fatal(1,"wrong release");
   end
   dump();
   if(ID==14 || ID==18)begin
    release_bank();
    if(ID==18)req_tag=64'h100000000;
    issue();
    if(ID==18)respond();wait_bank();
    if(ID==14 && (bank_words[2*32+:32]!=2 || aw!=1 || w!=1 || b!=1))$fatal(1,"replayed tag issued");
    dump();
   end else if(ID==19)begin
    if(!exhausted)$fatal(1,"MAX64 not exhausted");release_bank();
    repeat(3)@(negedge clk);if(req_ready)$fatal(1,"tag wrapped");
   end else if(ID<3)begin
    frozen=bank_words;repeat(5)@(negedge clk);if(bank_words!==frozen)$fatal(1,"frozen bank changed");
    release_bank();if(!req_ready)$fatal(1,"normal release did not retire");
   end
  end
  file=$fopen($sformatf("AXT_UNIT_%0d.json",ID),"w");
  $fdisplay(file,"{\"aw\":%0d,\"w\":%0d,\"ar\":%0d,\"b\":%0d,\"r\":%0d,\"banks\":%0d,\"faults\":%0d}",aw,w,ar,b,r,snap,faults);$fclose(file);
  $display("PASS axi_unit_%0d",ID);done=1;
 end
endmodule

module axi_real_agent(output reg done=0);
 reg clk=0;always #5 clk=~clk;
 reg cfg_resetn=0,bind_valid=0,req_valid=0,release_valid=0;
 reg [63:0] bind_nonce=101,req_tag=0,release_tag=0;
 reg [31:0] req_op=1,req_window=1,req_offset=0,req_value=0,req_strobe=0,req_cycles=128;
 wire bind_ready,bound,req_ready,bank_valid,draining,exhausted,late_valid;
 wire [767:0] bank_words;wire [31:0] faults,late_data,m_window,m_wdata;wire [1:0] late_response;wire [4:0] live_mask;
 wire [11:0] m_awaddr,m_araddr;wire [3:0] m_wstrb;
 wire m_awvalid,m_awready,m_wvalid,m_wready,m_bvalid,m_bready,m_arvalid,m_arready,m_rvalid,m_rready;
 wire [1:0] m_bresp,m_rresp;wire [31:0] m_rdata;
 axi_transaction_engine #(.MAX_CYCLES(256)) dut(.*);
 wire sel1=m_window==1,sel2=m_window==2;
 wire a_awready,a_wready,a_bvalid,a_arready,a_rvalid;wire [1:0] a_bresp,a_rresp;wire [31:0] a_rdata;
 wire b_awready,b_wready,b_bvalid,b_arready,b_rvalid;wire [1:0] b_bresp,b_rresp;wire [31:0] b_rdata;
 assign m_awready=sel1?a_awready:sel2?b_awready:0;assign m_wready=sel1?a_wready:sel2?b_wready:0;
 assign m_bvalid=sel1?a_bvalid:sel2?b_bvalid:0;assign m_bresp=sel1?a_bresp:b_bresp;
 assign m_arready=sel1?a_arready:sel2?b_arready:0;assign m_rvalid=sel1?a_rvalid:sel2?b_rvalid:0;
 assign m_rdata=sel1?a_rdata:b_rdata;assign m_rresp=sel1?a_rresp:b_rresp;
 wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata,f_rdata,r1,r2,r3;
 wire f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;
 wire [1:0] f_bresp,f_rresp;wire profile_ready,locked,sealed;wire [31:0] config_faults;
 fft_config_guard guard(.rf_clk(clk),.ctrl_clk(clk),.cfg_rf_resetn(cfg_resetn),.cfg_ctrl_resetn(cfg_resetn),.data_release_request(1'b0),
  .s_awaddr(m_awaddr),.s_araddr(m_araddr),.s_awvalid(m_awvalid&&sel1),.s_awready(a_awready),.s_wdata(m_wdata),.s_wstrb(m_wstrb),.s_wvalid(m_wvalid&&sel1),.s_wready(a_wready),
  .s_bresp(a_bresp),.s_bvalid(a_bvalid),.s_bready(m_bready&&sel1),.s_arvalid(m_arvalid&&sel1),.s_arready(a_arready),.s_rdata(a_rdata),.s_rresp(a_rresp),.s_rvalid(a_rvalid),.s_rready(m_rready&&sel1),
  .m_awaddr(f_awaddr),.m_araddr(f_araddr),.m_awvalid(f_awvalid),.m_awready(f_awready),.m_wdata(f_wdata),.m_wstrb(f_wstrb),.m_wvalid(f_wvalid),.m_wready(f_wready),
  .m_bresp(f_bresp),.m_bvalid(f_bvalid),.m_bready(f_bready),.m_arvalid(f_arvalid),.m_arready(f_arready),.m_rdata(f_rdata),.m_rresp(f_rresp),.m_rvalid(f_rvalid),.m_rready(f_rready),
  .profile_ready(profile_ready),.locked(locked),.sealed(sealed),.faults(config_faults));
 OFDM_DEMOD_AXI_LITE target(.R1(r1),.R2(r2),.R3(r3),.S_AXI_ACLK(clk),.S_AXI_ARESETN(cfg_resetn),
  .S_AXI_AWADDR(f_awaddr),.S_AXI_AWPROT(3'd0),.S_AXI_AWVALID(f_awvalid),.S_AXI_AWREADY(f_awready),.S_AXI_WDATA(f_wdata),.S_AXI_WSTRB(f_wstrb),.S_AXI_WVALID(f_wvalid),.S_AXI_WREADY(f_wready),
  .S_AXI_BRESP(f_bresp),.S_AXI_BVALID(f_bvalid),.S_AXI_BREADY(f_bready),.S_AXI_ARADDR(f_araddr),.S_AXI_ARPROT(3'd0),.S_AXI_ARVALID(f_arvalid),.S_AXI_ARREADY(f_arready),
  .S_AXI_RDATA(f_rdata),.S_AXI_RRESP(f_rresp),.S_AXI_RVALID(f_rvalid),.S_AXI_RREADY(f_rready));
 rxs1_register_frontend receiver(.axi_clk(clk),.axi_resetn(cfg_resetn),
  .s_awaddr(m_awaddr),.s_araddr(m_araddr),.s_awvalid(m_awvalid&&sel2),.s_awready(b_awready),.s_wdata(m_wdata),.s_wstrb(m_wstrb),.s_wvalid(m_wvalid&&sel2),.s_wready(b_wready),
  .s_bresp(b_bresp),.s_bvalid(b_bvalid),.s_bready(m_bready&&sel2),.s_arvalid(m_arvalid&&sel2),.s_arready(b_arready),.s_rdata(b_rdata),.s_rresp(b_rresp),.s_rvalid(b_rvalid),.s_rready(m_rready&&sel2),
  .command_ready(1'b1),.bank_valid(1'b0),.command_fault(1'b0),.bank_words(1024'd0),
  .command_valid(),.cancel_valid(),.release_valid(),.command_op(),.command_cookie(),.command_nonce(),.ticket_cookie(),.release_cookie());
 integer writes=0,reads=0,n,file;
 always @(posedge clk)begin if(f_awvalid&&f_awready)writes=writes+1;if(f_rvalid&&f_rready)reads=reads+1;end
 task transaction(input [31:0] op,wid,off,val,input [31:0] expected,input [1:0] response);integer i,f;begin
  @(negedge clk);req_tag=req_tag+1;req_op=op;req_window=wid;req_offset=off;req_value=val;req_strobe=op==2?15:0;req_valid=1;
  do @(posedge clk);while(!req_ready);@(negedge clk);req_valid=0;n=0;
  while(!bank_valid)begin @(negedge clk);n=n+1;if(n>200)$fatal(1,"actual target deadline");end
  if(bank_words[2*32+:32]!=0 || bank_words[15*32+:32]!=response || bank_words[16*32+:32]!=expected)$fatal(1,"actual target response %0d",req_tag);
  f=$fopen($sformatf("AXT_REAL_%0d.hex",req_tag),"w");for(i=0;i<24;i=i+1)$fdisplay(f,"%08h",bank_words[i*32+:32]);$fclose(f);
  f=$fopen($sformatf("AXT_REAL_%0d.meta",req_tag),"w");
  $fdisplay(f,"%016h %016h %08h %08h %08h %08h %08h %08h %08h %02h %1h %1h %1h %08h",bind_nonce,req_tag,req_op,req_window,req_offset,req_value,req_strobe,req_cycles,faults,live_mask,draining,late_valid,late_response,late_data);$fclose(f);
  if(response==0)begin release_tag=req_tag;release_valid=1;@(negedge clk);release_valid=0;end
 end endtask
 initial begin
  repeat(5)@(negedge clk);cfg_resetn=1;repeat(3)@(negedge clk);bind_valid=1;@(negedge clk);bind_valid=0;
  transaction(1,1,20,0,32'h46434731,0);
  transaction(2,1,0,176|(144<<9)|(14<<18),0,0);
  transaction(2,1,4,153|(1894<<12),0,0);
  transaction(2,1,8,1,0,0);
  transaction(1,1,0,0,176|(144<<9)|(14<<18),0);
  transaction(1,1,4,0,153|(1894<<12),0);
  transaction(1,1,12,0,31,0);
  transaction(1,2,0,0,32'h31525852,0);
  transaction(1,2,4,0,32'h10000,0);
  transaction(1,2,64,0,0,2);
  if(!profile_ready || !sealed || config_faults || writes!=2 || reads!=4 || faults!=64)$fatal(1,"actual target counts");
  file=$fopen("AXT_REAL_COUNTS.json","w");$fdisplay(file,"{\"engine_banks\":10,\"original_vhdl_writes\":%0d,\"original_vhdl_reads\":%0d,\"profile_ready\":%0d,\"config_faults\":%0d,\"engine_faults\":%0d}",writes,reads,profile_ready,config_faults,faults);$fclose(file);
  $display("PASS axi_actual_guarded_vhdl_and_rxr1");done=1;
 end
endmodule

module axi_transaction_tb;
 wire [20:0] units;wire actual;
 generate for(genvar i=0;i<21;i=i+1)begin:cases axi_unit #(.ID(i)) unit_case(units[i]);end endgenerate
 axi_real_agent target_case(actual);
 initial begin wait((&units)&&actual);$display("RESULT PASS axi_transaction_tb");$finish;end
 initial begin #100000;$fatal(1,"AXI transaction simulation bound");end
endmodule
