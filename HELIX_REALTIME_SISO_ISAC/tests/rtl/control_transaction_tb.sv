`timescale 1ns/1ps
`include "TRANSACTION_LIMITS.vh"
// Starts at the decoded UDP boundary; MAC TX is original reference RTL.
// Model clocks are gated while file IPC is idle. No physical timing claim.
module transaction_agent #(parameter integer ID=0)(output reg done);
 initial done=0;
 reg clk=0,clock_on=1,cfg_resetn=0,s_resetn=0,stall_w=0;
 always #5 if(clock_on)clk=~clk;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 wire [31:0] aw_count,w_count,ar_count,b_count,r_count,original_writes,original_reads;
 axm_fixture #(.ID(ID==2?1:(ID==4 || ID==5?10:0))) f(.*);
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bus(.axi_clk(clk),.*);

 reg hdr_valid=0,q_valid=0,q_last=0;reg [63:0] q_data=0;
 reg [31:0] source_ip=0;reg [15:0] source_port=0,dest_port=0,udp_length=0;
 wire hdr_ready,q_ready,e_valid,e_last,e_fault,e_exhausted;wire [63:0] e_data,e_accepted,e_emitted,e_rejected;wire [7:0] e_keep;wire [31:0] e_reason;
 integer cycle=0,envelope_file,envelope_beats=0;
 wire e_ready=cycle%4!=0;
 control_udp_envelope #(.PEER_IP(32'hc0000201),.PEER_PORT(42000),.LOCAL_PORT(10000),.FRAME_CYCLES(128)) ingress(
  .clk(clk),.resetn(cfg_resetn),.hdr_valid(hdr_valid),.hdr_ready(hdr_ready),.source_ip(source_ip),.source_port(source_port),.dest_port(dest_port),.udp_length(udp_length),
  .s_data(q_data),.s_keep(8'hff),.s_valid(q_valid),.s_ready(q_ready),.s_last(q_last),.s_user(1'b0),
  .m_data(e_data),.m_keep(e_keep),.m_valid(e_valid),.m_ready(e_ready),.m_last(e_last),
  .accepted(e_accepted),.emitted(e_emitted),.rejected(e_rejected),.last_rejection(e_reason),.fault(e_fault),.exhausted(e_exhausted));

 reg [63:0] dma_data=0,l_data=0,rx_data=0;reg [7:0] dma_keep=255,l_keep=255,rx_keep=255;
 reg dma_valid=0,dma_last=0,l_valid=0,l_last=0,rx_valid=0,rx_last=0,allow=1;
 wire dma_ready,l_ready,rx_ready,selected_control,selected_rx,payload_last_fire,tx_exhausted;
 wire [63:0] m_data,x_data,tx_accepted,tx_submitted,serialized,le,re,lc,rc;wire [7:0] m_keep,x_ctrl;
 wire m_valid,m_last,m_user,m_ready,mac_ready,mac_bad,mac_over,mac_under,non_idle,rx_idle;
 wire [31:0] control_faults,mac_faults;
 control_reply_mac_candidate #(.PEER_IP(32'hc0000201),.LOCAL_IP(32'hc6336402),.PEER_PORT(42000),.LOCAL_PORT(10000),.FRAME_CYCLES(128)) candidate(
  .clk(clk),.resetn(cfg_resetn),.dma_data(dma_data),.dma_keep(dma_keep),.dma_valid(dma_valid),.dma_last(dma_last),.dma_ready(dma_ready),
  .legacy_data(l_data),.legacy_keep(l_keep),.legacy_valid(l_valid),.legacy_last(l_last),.legacy_user(1'b0),.legacy_ready(l_ready),
  .rx_data(rx_data),.rx_keep(rx_keep),.rx_valid(rx_valid),.rx_last(rx_last),.rx_user(1'b0),.rx_ready(rx_ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .xgmii_data(x_data),.xgmii_ctrl(x_ctrl),.mac_bad_frame(mac_bad),.mac_overflow(mac_over),.mac_underflow(mac_under),
  .control_accepted(tx_accepted),.control_submitted(tx_submitted),.serialized(serialized),.non_rx_enqueued(le),.rx_enqueued(re),
  .non_rx_completed(lc),.rx_completed(rc),.non_rx_idle(non_idle),.rx_idle(rx_idle),.control_faults(control_faults),.mac_faults(mac_faults),
  .selected_control(selected_control),.selected_rx(selected_rx),.payload_last_fire(payload_last_fire),.exhausted(tx_exhausted));
 assign m_ready=mac_ready && allow;
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) mac(
  .rx_clk(clk),.rx_rst(!cfg_resetn),.tx_clk(clk),.tx_rst(!cfg_resetn),.logic_clk(clk),.logic_rst(!cfg_resetn),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(m_data),.tx_axis_tkeep(m_keep),.tx_axis_tvalid(m_valid && allow),.tx_axis_tready(mac_ready),.tx_axis_tlast(m_last),.tx_axis_tuser(m_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.rx_axis_tready(1'b1),.xgmii_rxd(64'h0707070707070707),.xgmii_rxc(8'hff),.xgmii_txd(x_data),.xgmii_txc(x_ctrl),
  .tx_error_underflow(mac_under),.tx_fifo_overflow(mac_over),.tx_fifo_bad_frame(mac_bad),.ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 integer wire_file,mac_file,dma_file,wire_control=0,wire_legacy=0,wire_rx=0,wr=0,rd=0,lane,kind;
 integer tags[0:63],last_payload_cycle=0,last_control_term_cycle=0;
 reg hold=0;reg [73:0] held;reg held_owner;
 always @(posedge clk)begin
  cycle=cycle+1;
  if(cfg_resetn)begin
   if($isunknown({x_data,x_ctrl,e_fault,control_faults,mac_faults}))$fatal(1,"unknown control transaction state");
   if(e_fault || control_faults || mac_faults || mac_bad || mac_over || mac_under)$fatal(1,"transaction datapath fault id%0d",ID);
   if(e_valid && e_ready)begin
    if(e_keep!==255 || e_last!==(envelope_beats%12==11))$fatal(1,"envelope geometry");
    $fdisplay(envelope_file,"%016h",e_data);envelope_beats=envelope_beats+1;
   end
   $fdisplay(wire_file,"%0d %016h %02h",cycle,x_data,x_ctrl);
   if(dma_valid && dma_ready)$fdisplay(dma_file,"%016h %02h %1h 0",dma_data,dma_keep,dma_last);
   if(payload_last_fire)last_payload_cycle=cycle;
   if(hold && (!candidate.a_valid || {candidate.a_user,candidate.a_last,candidate.a_keep,candidate.a_data}!==held || selected_control!==held_owner))$fatal(1,"arbiter changed held frame");
   hold=candidate.a_valid && !candidate.a_ready;held={candidate.a_user,candidate.a_last,candidate.a_keep,candidate.a_data};held_owner=selected_control;
   if(m_valid && m_ready)begin
    kind=selected_rx?2:(selected_control?1:0);$fdisplay(mac_file,"%0d %0d %016h %02h %1h %1h",cycle,kind,m_data,m_keep,m_last,m_user);
    if(m_last)begin if(wr>=64)$fatal(1,"tag queue bound");tags[wr]=kind;wr=wr+1;end
   end
   for(lane=0;lane<8;lane=lane+1)if(x_ctrl[lane] && x_data[lane*8+:8]==8'hfd)begin
    if(rd>=wr)$fatal(1,"TERM without frame");
    if(tags[rd]==1)begin wire_control=wire_control+1;last_control_term_cycle=cycle;end
    else if(tags[rd]==0)wire_legacy=wire_legacy+1;else wire_rx=wire_rx+1;
    rd=rd+1;
   end
  end
 end
 reg [63:0] words[0:11];reg [79:0] legacy_words[0:`TX_LEGACY_WORDS-1],rx_words[0:`TX_RX_WORDS-1];
 task receive_request(input integer job);integer i,n;reg [63:0] old_emitted,old_rejected;begin
  old_emitted=e_emitted;old_rejected=e_rejected;envelope_beats=0;
  envelope_file=$fopen($sformatf("HRE_%0d_%0d.hex",ID,job),"w");$readmemh($sformatf("HRC_%0d_%0d.hex",ID,job),words,0,7);
  @(negedge clk);source_ip=ID==4?32'hc0000202:32'hc0000201;source_port=42000;dest_port=10000;udp_length=72;hdr_valid=1;
  do @(posedge clk);while(!hdr_ready);@(negedge clk);hdr_valid=0;source_ip=32'hdeadbeef;source_port=7;dest_port=8;udp_length=9;
  for(i=0;i<8;i=i+1)begin
   @(negedge clk);q_data=words[i];q_last=i==7;q_valid=1;n=0;
   do begin @(posedge clk);n=n+1;if(n>256)$fatal(1,"ingress ready bound");end while(!q_ready);
   @(negedge clk);q_valid=0;q_last=0;
  end
  n=0;while(e_emitted==old_emitted && e_rejected==old_rejected)begin @(negedge clk);n=n+1;if(n>256)$fatal(1,"envelope drain bound");end
  $fclose(envelope_file);
 end endtask
 task send_dma;integer i,n;begin
  for(i=0;i<12;i=i+1)begin
   @(negedge clk);dma_data=words[i];dma_last=i==11;dma_valid=1;n=0;
   do begin @(posedge clk);n=n+1;if(n>10000)$fatal(1,"reply DMA bound");end while(!dma_ready);
   @(negedge clk);dma_valid=0;dma_last=0;
  end
 end endtask
 task send_background;integer i,n;begin
  for(i=0;i<`TX_LEGACY_WORDS;i=i+1)begin
   @(negedge clk);l_data=legacy_words[i][63:0];l_keep=legacy_words[i][71:64];l_last=legacy_words[i][72];l_valid=1;n=0;
   do begin @(posedge clk);n=n+1;if(n>10000)$fatal(1,"legacy bound");end while(!l_ready);
   @(negedge clk);l_valid=0;l_last=0;
  end
 end endtask
 task send_rx;integer i,n;begin
  for(i=0;i<`TX_RX_WORDS;i=i+1)begin
   @(negedge clk);rx_data=rx_words[i][63:0];rx_keep=rx_words[i][71:64];rx_last=rx_words[i][72];rx_valid=1;n=0;
   do begin @(posedge clk);n=n+1;if(n>10000)$fatal(1,"saved RXM1 bound");end while(!rx_ready);
   @(negedge clk);rx_valid=0;rx_last=0;
  end
 end endtask
 task transmit_reply(input integer job);integer n,expected;begin
  expected=wire_control+1;$readmemh($sformatf("HRT_%0d_%0d.hex",ID,job),words);
  if(ID==0 && job==1)begin
   allow=0;fork send_dma();send_background();send_rx();begin repeat(80)@(negedge clk);allow=1;end join
  end else send_dma();
  n=0;while(wire_control<expected || !non_idle || !rx_idle || !candidate.ser_idle)begin
   @(negedge clk);n=n+1;if(n>100000)$fatal(1,"full wire completion bound");
  end
  if(last_control_term_cycle<=last_payload_cycle)$fatal(1,"payload LAST used as TX completion");
  $fflush(wire_file);$fflush(mac_file);$fflush(dma_file);
 end endtask
 integer request=1,rid,operation,offset,value,strobe,mode,stalls,file,scan,n;
 reg [31:0] data;reg [1:0] resp;
 task counts;integer out;begin
  out=$fopen($sformatf("TXN_%0d_COUNTS.json",ID),"w");
  $fdisplay(out,"{\"aw\":%0d,\"w\":%0d,\"ar\":%0d,\"b\":%0d,\"r\":%0d,\"accepted\":%0d,\"front_faults\":%0d,\"engine_faults\":%0d,\"late_valid\":%0d,\"original_writes\":%0d,\"original_reads\":%0d,\"envelopes\":%0d,\"rejected\":%0d,\"control_wire\":%0d,\"legacy_wire\":%0d,\"rx_wire\":%0d,\"last_payload_cycle\":%0d,\"last_control_term_cycle\":%0d}",
   aw_count,w_count,ar_count,b_count,r_count,f.dut.accepted,f.dut.front_faults,f.dut.engine_faults,f.dut.late_valid,original_writes,original_reads,e_emitted,e_rejected,wire_control,wire_legacy,wire_rx,last_payload_cycle,last_control_term_cycle);$fclose(out);
  out=$fopen($sformatf("TXN_%0d_FINAL_BANK.hex",ID),"w");for(n=0;n<24;n=n+1)$fdisplay(out,"%08h",f.dut.bank_words[n*32+:32]);$fclose(out);
 end endtask
 initial begin
  $readmemh("BG_LEGACY.hex",legacy_words);$readmemh("BG_RX.hex",rx_words);
  wire_file=$fopen($sformatf("TXN_XGMII_%0d.hex",ID),"w");mac_file=$fopen($sformatf("TXN_MAC_%0d.hex",ID),"w");dma_file=$fopen($sformatf("TXN_DMA_%0d.hex",ID),"w");
  repeat(32)@(negedge clk);cfg_resetn=1;s_resetn=1;repeat(64)@(negedge clk);clock_on=0;
  file=$fopen($sformatf("MB_%0d_READY",ID),"w");$fclose(file);
  forever begin
   file=$fopen("BRIDGE_EXIT","r");if(file)begin $fclose(file);counts();$fclose(wire_file);$fclose(mac_file);$fclose(dma_file);done=1;wait(0);end
   file=$fopen($sformatf("MB_%0d_REQUEST_%06d.hex",ID,request),"r");
   if(file)begin
    scan=$fscanf(file,"%h %h %h %h %h %h %h",rid,operation,offset,value,strobe,mode,stalls);$fclose(file);
    if(scan!=7 || rid!=request)$fatal(1,"bad transaction fixture request");
    clock_on=1;repeat(2)@(negedge clk);data=0;resp=0;
    case(operation)
     1:bus.read_reg(offset[11:0],stalls,data,resp);
     2:bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,resp);
     3:repeat(value)@(negedge clk);
     4:begin receive_request(offset);data=envelope_beats/12;end
     5:transmit_reply(offset);
     default:$fatal(1,"unknown transaction fixture operation");
    endcase
    repeat(3)@(negedge clk);clock_on=0;
    file=$fopen($sformatf("MB_%0d_REPLY_%06d.hex",ID,request),"w");$fdisplay(file,"%08h %08h %08h %08h %08h",request,offset,resp,data,cycle);$fclose(file);
    file=$fopen($sformatf("MB_%0d_REPLY_%06d.ready",ID,request),"w");$fclose(file);request=request+1;
   end
   #1000;
  end
 end
endmodule
module control_transaction_tb;
 wire [6:0] done;
 for(genvar i=0;i<7;i=i+1)begin:agents transaction_agent #(.ID(i)) agent(done[i]);end
 initial begin wait(&done);$display("RESULT PASS control_transaction_tb");$finish;end
endmodule
