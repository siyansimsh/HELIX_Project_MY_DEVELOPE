`timescale 1ns/1ps
`include "TRANSACTION_LIMITS.vh"
// Starts at the decoded UDP boundary; MAC TX is original reference RTL.
// Model clocks are gated while file IPC is idle. No physical timing claim.
module control_ingress_agent #(parameter integer ID=0)(output reg done);
 initial done=0;
 reg clk=0,clock_on=1,cfg_resetn=0,s_resetn=0,stall_w=0;
 always #5 if(clock_on)clk=~clk;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 wire [31:0] aw_count,w_count,ar_count,b_count,r_count,original_writes,original_reads;
 axm_fixture #(.ID(0)) f(.*);
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bus(.axi_clk(clk),.*);

 reg [63:0] x_rx_data=64'h0707070707070707;reg [7:0] x_rx_ctrl=255;
 wire [63:0] raw_rx_data;wire [7:0] raw_rx_keep;wire raw_rx_valid,raw_rx_ready,raw_rx_last,raw_rx_user;
 wire rx_bad,rx_bad_fcs,rx_over,rx_fifo_bad,rx_good;
 wire e_valid,e_last,e_fault;wire [63:0] e_data,e_validated,e_emitted,e_rejected;wire [7:0] e_keep;wire [31:0] e_reason;
 wire [6:0] parser_errors;wire observed_header;wire [31:0] observed_source_ip,observed_dest_ip;
 wire [15:0] observed_source_port,observed_dest_port,observed_udp_length,observed_checksum,observed_ip_id;
 wire [2:0] observed_flags;wire [12:0] observed_fragment_offset;
 integer cycle=0,envelope_file,envelope_beats=0,header_file,rx_mac_file;
 integer rx_good_count=0,rx_bad_fcs_count=0,rx_bad_count=0,parser_counts[0:6],pi;
 reg manual_hold=0;wire e_ready=!manual_hold && cycle%4!=0;
 control_rx_ingress #(.LOCAL_MAC(48'h020000000001),.LOCAL_IP(32'hc6336402),.PEER_IP(32'hc0000201),.LOCAL_PORT(10000),.PEER_PORT(42000)) ingress(
  .clk(clk),.resetn(cfg_resetn),.s_data(raw_rx_data),.s_keep(raw_rx_keep),.s_valid(raw_rx_valid),.s_ready(raw_rx_ready),.s_last(raw_rx_last),.s_user(raw_rx_user),
  .m_data(e_data),.m_keep(e_keep),.m_valid(e_valid),.m_last(e_last),.m_ready(e_ready),
  .validated(e_validated),.rejected(e_rejected),.envelopes(e_emitted),.last_rejection(e_reason),.fault(e_fault),.parser_errors(parser_errors),
  .observed_header(observed_header),.observed_source_ip(observed_source_ip),.observed_dest_ip(observed_dest_ip),
  .observed_source_port(observed_source_port),.observed_dest_port(observed_dest_port),.observed_udp_length(observed_udp_length),
  .observed_checksum(observed_checksum),.observed_ip_id(observed_ip_id),.observed_flags(observed_flags),.observed_fragment_offset(observed_fragment_offset));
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
  .m_axis_tx_ptp_ts_ready(1'b1),.rx_axis_tdata(raw_rx_data),.rx_axis_tkeep(raw_rx_keep),.rx_axis_tvalid(raw_rx_valid),.rx_axis_tready(raw_rx_ready),.rx_axis_tlast(raw_rx_last),.rx_axis_tuser(raw_rx_user),.xgmii_rxd(x_rx_data),.xgmii_rxc(x_rx_ctrl),.xgmii_txd(x_data),.xgmii_txc(x_ctrl),
  .rx_error_bad_frame(rx_bad),.rx_error_bad_fcs(rx_bad_fcs),.rx_fifo_overflow(rx_over),.rx_fifo_bad_frame(rx_fifo_bad),.rx_fifo_good_frame(rx_good),.tx_error_underflow(mac_under),.tx_fifo_overflow(mac_over),.tx_fifo_bad_frame(mac_bad),.ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 integer wire_file,mac_file,dma_file,wire_control=0,wire_legacy=0,wire_rx=0,wr=0,rd=0,lane,kind;
 integer tags[0:63],last_payload_cycle=0,last_control_term_cycle=0;
 reg hold=0;reg [73:0] held;reg held_owner;
 always @(posedge clk)begin
  cycle=cycle+1;
  if(cfg_resetn)begin
   if(rx_over)$fatal(1,"unexpected RX frame FIFO overflow");
   if(rx_good)rx_good_count=rx_good_count+1;if(rx_bad_fcs)rx_bad_fcs_count=rx_bad_fcs_count+1;if(rx_bad)rx_bad_count=rx_bad_count+1;
   for(pi=0;pi<7;pi=pi+1)if(parser_errors[pi])parser_counts[pi]=parser_counts[pi]+1;
   if(observed_header)$fdisplay(header_file,"%0d %08h %08h %04h %04h %04h %04h %04h %1h %04h",cycle,observed_source_ip,observed_dest_ip,observed_source_port,observed_dest_port,observed_udp_length,observed_checksum,observed_ip_id,observed_flags,observed_fragment_offset);
   if(raw_rx_valid && raw_rx_ready)$fdisplay(rx_mac_file,"%016h %02h %1h %1h",raw_rx_data,raw_rx_keep,raw_rx_last,raw_rx_user);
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
 reg [71:0] incoming_words[0:63];reg [63:0] held_envelope;
 task receive_request(input integer job,input integer beats,input bit two_frame_stall=0);integer i,n;begin
  envelope_beats=0;manual_hold=two_frame_stall;
  envelope_file=$fopen($sformatf("HRE_%0d_%0d.hex",ID,job),"w");
  header_file=$fopen($sformatf("PARSED_%0d_%0d.hex",ID,job),"w");
  rx_mac_file=$fopen($sformatf("RX_MAC_%0d_%0d.hex",ID,job),"w");
  if(beats>64)$fatal(1,"RX stimulus bound");$readmemh($sformatf("RX_FRAME_%0d_%0d.hex",ID,job),incoming_words,0,beats-1);
  for(i=0;i<beats;i=i+1)begin @(negedge clk);x_rx_data=incoming_words[i][63:0];x_rx_ctrl=incoming_words[i][71:64];end
  @(negedge clk);x_rx_data=64'h0707070707070707;x_rx_ctrl=255;
  if(two_frame_stall)begin
   repeat(128)@(negedge clk);if(!e_valid || envelope_beats!=0)$fatal(1,"two-frame blocked HRE");held_envelope=e_data;
   repeat(20)begin @(negedge clk);if(!e_valid || e_data!==held_envelope)$fatal(1,"held HRE changed");end
   manual_hold=0;
  end
  repeat(512)@(negedge clk);
  if(two_frame_stall && (e_validated!=2 || e_emitted!=2 || e_rejected!=0 || envelope_beats!=24))$fatal(1,"two-frame admission/identity");
  $fclose(envelope_file);$fclose(header_file);$fclose(rx_mac_file);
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
  $fdisplay(out,"{\"aw\":%0d,\"w\":%0d,\"ar\":%0d,\"b\":%0d,\"r\":%0d,\"accepted\":%0d,\"front_faults\":%0d,\"engine_faults\":%0d,\"late_valid\":%0d,\"original_writes\":%0d,\"original_reads\":%0d,\"envelopes\":%0d,\"rejected\":%0d,\"control_wire\":%0d,\"legacy_wire\":%0d,\"rx_wire\":%0d,\"last_payload_cycle\":%0d,\"last_control_term_cycle\":%0d,\"validated\":%0d,\"rx_good\":%0d,\"rx_bad_fcs\":%0d,\"rx_bad\":%0d,\"ip_bad_checksum\":%0d,\"ip_early_payload\":%0d,\"udp_early_payload\":%0d}",
   aw_count,w_count,ar_count,b_count,r_count,f.dut.accepted,f.dut.front_faults,f.dut.engine_faults,f.dut.late_valid,original_writes,original_reads,e_emitted,e_rejected,wire_control,wire_legacy,wire_rx,last_payload_cycle,last_control_term_cycle,e_validated,rx_good_count,rx_bad_fcs_count,rx_bad_count,parser_counts[4],parser_counts[2],parser_counts[6]);$fclose(out);
  out=$fopen($sformatf("TXN_%0d_FINAL_BANK.hex",ID),"w");for(n=0;n<24;n=n+1)$fdisplay(out,"%08h",f.dut.bank_words[n*32+:32]);$fclose(out);
 end endtask
 initial begin
  for(pi=0;pi<7;pi=pi+1)parser_counts[pi]=0;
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
     4:begin receive_request(offset,value);data=envelope_beats/12;end
     6:begin receive_request(offset,value,1);data=envelope_beats/12;end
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
module control_rx_ingress_tb;
 wire [2:0] done;
 for(genvar i=0;i<3;i=i+1)begin:agents control_ingress_agent #(.ID(i)) agent(done[i]);end
 initial begin wait(&done);$display("RESULT PASS control_rx_ingress_tb");$finish;end
endmodule
