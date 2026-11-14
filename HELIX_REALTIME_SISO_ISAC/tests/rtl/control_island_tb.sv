`timescale 1ns/1ps
// Actual AXM -> FCG1 converter/original VHDL, full RXS1, and full ISQ1.
// RX stimulus is a constructed grid; the payload sink is a counted model.
module control_island_case #(parameter ID=0)(output reg done=0);
 localparam [63:0] AXM_NONCE=64'h1122334400000101,RX_NONCE=64'h5566778800000202,SEQ_NONCE=64'h99aabbcc00000404;
 reg ctrl_clk=0,rf_clk=0,udp_clk=0,seq_clk=0,rf_on=1;
 always #5 ctrl_clk=~ctrl_clk;
 always #2.1 if(rf_on)rf_clk=~rf_clk;
 always #3.2 udp_clk=~udp_clk;
 always #3.7 seq_clk=~seq_clk;
 reg cfg_ctrl_resetn=0,axi_resetn=0,cfg_rf_resetn=0,rx_resetn=0,axis_resetn=0,udp_resetn=0,seq_resetn=0,data_release_request=0;
 reg rx_bind_valid=1;wire [63:0] rx_bind_nonce=RX_NONCE;
 reg event_fire=0,event_sof=0,event_last=0;reg [63:0] event_data=0;wire [7:0] event_keep=255;
 wire [31:0] source_faults=0,meta_flags=0,meta_tick_num=0,meta_tick_den=0,meta_tick_domain=0;
 wire [63:0] meta_tick=0,meta_sync_epoch=0,meta_cfo_epoch=0,meta_cpe_epoch=0,meta_nco_epoch=0,meta_clock_epoch=0;
 reg commit_event=0,release_event=0,start_event=0,complete_event=0;wire [31:0] p3_status_rf=0;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata,f_rdata,r1,r2,r3;
 wire f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;wire [1:0] f_bresp,f_rresp;
 wire profile_ready,data_resetn,config_locked,config_sealed,capture_running,capture_in_grid;wire [31:0] config_faults,session_faults;
 wire [63:0] rx_payload_data;wire [7:0] rx_payload_keep;wire rx_payload_valid,rx_payload_last,rx_payload_user;
 integer udp_cycles=0;wire rx_payload_ready=udp_cycles%13>3;
 reg [63:0] egress_completed=0;wire egress_idle=!rx_payload_valid;wire [31:0] udp_path_faults=0;
 axi_control_island #(.MAX_CYCLES(2048)) dut(.*);
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bus(.axi_clk(ctrl_clk),.*);
 OFDM_DEMOD_AXI_LITE original(.R1(r1),.R2(r2),.R3(r3),.S_AXI_ACLK(rf_clk),.S_AXI_ARESETN(cfg_rf_resetn),
  .S_AXI_AWADDR(f_awaddr),.S_AXI_AWPROT(3'd0),.S_AXI_AWVALID(f_awvalid),.S_AXI_AWREADY(f_awready),
  .S_AXI_WDATA(f_wdata),.S_AXI_WSTRB(f_wstrb),.S_AXI_WVALID(f_wvalid),.S_AXI_WREADY(f_wready),.S_AXI_BRESP(f_bresp),.S_AXI_BVALID(f_bvalid),.S_AXI_BREADY(f_bready),
  .S_AXI_ARADDR(f_araddr),.S_AXI_ARPROT(3'd0),.S_AXI_ARVALID(f_arvalid),.S_AXI_ARREADY(f_arready),.S_AXI_RDATA(f_rdata),.S_AXI_RRESP(f_rresp),.S_AXI_RVALID(f_rvalid),.S_AXI_RREADY(f_rready));
 integer trace,payload,plan,original_writes=0,original_reads=0,selected_words=0,tag=0,transactions=0;
 integer aws[0:2],ws[0:2],bs[0:2],ars[0:2],rs[0:2];
 integer n,i,j,file;reg [31:0] value,result;reg [1:0] response;reg [767:0] completion;
 initial begin
  trace=$fopen($sformatf("TARGET_%0d.tsv",ID),"w");payload=$fopen($sformatf("PAYLOAD_%0d.tsv",ID),"w");plan=$fopen($sformatf("PLAN_%0d.tsv",ID),"w");
  for(integer k=0;k<3;k=k+1)begin aws[k]=0;ws[k]=0;bs[k]=0;ars[k]=0;rs[k]=0;end
 end
 always @(posedge rf_clk)begin
  if(f_awvalid&&f_awready)original_writes=original_writes+1;
  if(f_rvalid&&f_rready)original_reads=original_reads+1;
  if(dut.receiver.session.selected_fire)selected_words=selected_words+1;
 end
 reg held=0;reg [73:0] held_payload=0;
 always @(posedge udp_clk)begin
  udp_cycles=udp_cycles+1;
  if(held&&(!rx_payload_valid||{rx_payload_user,rx_payload_last,rx_payload_keep,rx_payload_data}!==held_payload))$fatal(1,"payload changed under sink stall");
  held=rx_payload_valid&&!rx_payload_ready;held_payload={rx_payload_user,rx_payload_last,rx_payload_keep,rx_payload_data};
  if(rx_payload_valid&&rx_payload_ready)begin
   if(rx_payload_keep!=255||rx_payload_user)$fatal(1,"invalid payload lane");
   $fdisplay(payload,"%016h %0d",rx_payload_data,rx_payload_last);
   if(rx_payload_last)egress_completed<=egress_completed+1'b1;
  end
 end
 for(genvar k=0;k<3;k=k+1)begin:monitor
  always @(posedge ctrl_clk)begin
   if(dut.selected[k]&&dut.m_awvalid&&dut.t_awready[k])begin aws[k]=aws[k]+1;$fdisplay(trace,"%0d %0d AW %03h 0 0",dut.mailbox.engine.tag,k+1,dut.m_awaddr);end
   if(dut.selected[k]&&dut.m_wvalid&&dut.t_wready[k])begin ws[k]=ws[k]+1;$fdisplay(trace,"%0d %0d W 0 %08h %h",dut.mailbox.engine.tag,k+1,dut.m_wdata,dut.m_wstrb);end
   if(dut.selected[k]&&dut.m_bready&&dut.t_bvalid[k])begin bs[k]=bs[k]+1;$fdisplay(trace,"%0d %0d B 0 0 %h",dut.mailbox.engine.tag,k+1,dut.t_bresp[k*2+:2]);end
   if(dut.selected[k]&&dut.m_arvalid&&dut.t_arready[k])begin ars[k]=ars[k]+1;$fdisplay(trace,"%0d %0d AR %03h 0 0",dut.mailbox.engine.tag,k+1,dut.m_araddr);end
   if(dut.selected[k]&&dut.m_rready&&dut.t_rvalid[k])begin rs[k]=rs[k]+1;$fdisplay(trace,"%0d %0d R 0 %08h %h",dut.mailbox.engine.tag,k+1,dut.t_rdata[k*32+:32],dut.t_rresp[k*2+:2]);end
  end
 end
 task csr_write(input [11:0] a,input [31:0] d);begin
  bus.write_reg(a,d,15,tag%3,tag%4,response);if(response!=0)$fatal(1,"case%0d CSR write%h %h response%0d",ID,a,d,response);
 end endtask
 task csr_read(input [11:0] a);begin
  bus.read_reg(a,tag%5,value,response);if(response!=0)$fatal(1,"case%0d CSR read%h response%0d",ID,a,response);
 end endtask
 task submit(input [31:0] op,window_id,offset,data);begin
  tag=tag+1;transactions=transactions+1;
  $fdisplay(plan,"%0d %0d %0d %03h %08h",tag,op,window_id,offset,data);
  csr_write('h40,AXM_NONCE[31:0]);csr_write('h44,AXM_NONCE[63:32]);csr_write('h48,tag);csr_write('h4c,0);
  csr_write('h50,op);csr_write('h54,window_id);csr_write('h58,offset);csr_write('h5c,data);csr_write('h60,op==2?15:0);csr_write('h64,2048);csr_write('h20,2);
 end endtask
 task finish_transaction(input [31:0] outcome,input [1:0] expected_response,input retire=1);integer bank_file;begin
  n=0;csr_read(8);
  while(!value[2])begin csr_read(8);n=n+1;if(n>200)$fatal(1,"completion missing case%0d tag%0d",ID,tag);end
  csr_write('h20,3);completion=0;
  for(j=0;j<24;j=j+1)begin csr_read('h100+j*4);completion[j*32+:32]=value;end
  if(completion[2*32+:32]!=outcome||completion[15*32+:32]!=expected_response||completion[6*32+:64]!=tag)$fatal(1,"completion mismatch case%0d tag%0d",ID,tag);
  result=completion[16*32+:32];
  bank_file=$fopen($sformatf("BANK_%0d_%0d.hex",ID,tag),"w");for(j=0;j<24;j=j+1)$fdisplay(bank_file,"%08h",completion[j*32+:32]);$fclose(bank_file);
  if(retire)begin csr_write('h48,tag);csr_write('h4c,0);csr_write('h20,4);end
 end endtask
 task tx(input [31:0] op,window_id,offset,data);begin submit(op,window_id,offset,data);finish_transaction(0,0);end endtask
 task target_read(input [31:0] window_id,offset,expected);begin tx(1,window_id,offset,0);if(result!==expected)$fatal(1,"case%0d window%0d offset%h read%h expected%h",ID,window_id,offset,result,expected);end endtask
 task receiver_command(input [31:0] cookie,operation,ticket);integer polls,k,rx_file;begin
  tx(2,2,'h10,cookie);tx(2,2,'h14,0);tx(2,2,'h18,RX_NONCE[31:0]);tx(2,2,'h1c,RX_NONCE[63:32]);tx(2,2,'h20,ticket);tx(2,2,'h24,0);tx(2,2,'h28,operation);
  polls=0;tx(1,2,8,0);while(!result[1])begin tx(1,2,8,0);polls=polls+1;if(polls>100)$fatal(1,"receiver bank missing");end
  rx_file=$fopen($sformatf("RX_BANK_%0d.hex",cookie),"w");
  for(k=0;k<32;k=k+1)begin tx(1,2,'h100+k*4,0);$fdisplay(rx_file,"%08h",result);end
  $fclose(rx_file);tx(2,2,'h10,cookie);tx(2,2,'h14,0);tx(2,2,'h28,5);
 end endtask
 initial begin
  repeat(16)@(negedge ctrl_clk);cfg_ctrl_resetn=1;axi_resetn=1;cfg_rf_resetn=1;axis_resetn=1;udp_resetn=1;
  repeat(32)@(negedge rf_clk);rx_bind_valid=0;rx_resetn=1;
  repeat(32)@(negedge ctrl_clk);
  csr_write('h40,AXM_NONCE[31:0]);csr_write('h44,AXM_NONCE[63:32]);csr_write('h20,1);
  case(ID)
   0:begin
    target_read(1,20,32'h46434731);target_read(2,0,32'h31525852);target_read(3,0,32'h49535152);
    tx(2,1,0,176|(144<<9)|(14<<18));tx(2,1,4,153|(1894<<12));tx(2,1,8,1);
    if(!profile_ready||!config_locked||!config_sealed||config_faults)$fatal(1,"FCG profile not qualified");
    // Bind the independent TX observer while its own reset is asserted.
    tx(2,3,'h18,SEQ_NONCE[31:0]);tx(2,3,'h1c,SEQ_NONCE[63:32]);tx(2,3,'h20,3);
    repeat(32)@(negedge seq_clk);if(!dut.observer.bound_axi)$fatal(1,"ISQ binding not completed");
    @(negedge seq_clk);seq_resetn=1;
    @(negedge seq_clk);commit_event=1;@(negedge seq_clk);commit_event=0;release_event=1;
    @(negedge seq_clk);release_event=0;start_event=1;@(negedge seq_clk);start_event=0;complete_event=1;
    @(negedge seq_clk);complete_event=0;
    tx(2,3,'h10,77);tx(2,3,'h14,0);tx(2,3,'h20,4);
    repeat(32)@(negedge ctrl_clk);file=$fopen("SEQ_BANK.hex","w");
    for(i=0;i<32;i=i+1)begin tx(1,3,'h100+i*4,0);$fdisplay(file,"%08h",result);end
    $fclose(file);tx(2,3,'h10,77);tx(2,3,'h14,0);tx(2,3,'h20,5);
    receiver_command(1,1,0);receiver_command(2,2,1);
    if(!capture_running)$fatal(1,"actual RF START missing");
    for(i=0;i<12180;i=i+1)begin
     @(negedge rf_clk);event_fire=1;event_sof=i==0;event_last=i==12179;event_data={32'h90000000+i,32'h10000000+i};
     @(negedge rf_clk);event_fire=0;event_sof=0;event_last=0;
    end
    n=0;while(egress_completed!=12)begin @(negedge udp_clk);n=n+1;if(n>200000)$fatal(1,"payload drain missing");end
    receiver_command(3,3,0);
    if(capture_running||capture_in_grid||selected_words!=12180||session_faults||dut.mailbox.engine.faults||dut.mailbox.faults)$fatal(1,"normal island fault");
   end
   1:begin submit(1,2,'h40,0);finish_transaction(0,2);if(dut.mailbox.engine.faults!=64)$fatal(1,"actual RXR SLVERR not retained");end
   2:begin
    fork
     begin submit(2,1,0,176|(144<<9)|(14<<18));finish_transaction(0,0,0);end
     begin
      wait(dut.m_awvalid);@(negedge rf_clk);rf_on=0;
      repeat(8)@(negedge ctrl_clk);axi_resetn=0;#1;axi_resetn=1;
      repeat(20)@(negedge ctrl_clk);rf_on=1;
     end
    join
    if(original_writes!=1||dut.mailbox.front_faults!=16||dut.mailbox.engine.faults!=0)$fatal(1,"warm bus reset lost or repeated target write");
   end
   3:begin submit(1,4,0,0);finish_transaction(2,0);if(dut.mailbox.engine.faults!=16)$fatal(1,"invalid target not rejected");end
  endcase
  file=$fopen($sformatf("COUNTS_%0d.json",ID),"w");
  $fdisplay(file,"{\"case\":%0d,\"transactions\":%0d,\"original_writes\":%0d,\"original_reads\":%0d,\"selected_words\":%0d,\"payload_packets\":%0d,\"engine_faults\":%0d,\"front_faults\":%0d,\"session_faults\":%0d,\"lanes\":[",ID,transactions,original_writes,original_reads,selected_words,egress_completed,dut.mailbox.engine.faults,dut.mailbox.front_faults,session_faults);
  for(i=0;i<3;i=i+1)$fdisplay(file,"{\"aw\":%0d,\"w\":%0d,\"b\":%0d,\"ar\":%0d,\"r\":%0d}%s",aws[i],ws[i],bs[i],ars[i],rs[i],i==2?"":",");
  $fdisplay(file,"]}");$fclose(file);$fclose(trace);$fclose(payload);$fclose(plan);$display("PASS control_island_%0d",ID);done=1;
 end
endmodule
module control_island_tb;
 wire [3:0] done;
 for(genvar k=0;k<4;k=k+1)begin:cases control_island_case #(.ID(k)) f(.done(done[k]));end
 initial begin wait(&done);$display("RESULT PASS control_island_tb");$finish;end
 initial begin #10000000;$fatal(1,"island fixture simulation bound");end
endmodule
