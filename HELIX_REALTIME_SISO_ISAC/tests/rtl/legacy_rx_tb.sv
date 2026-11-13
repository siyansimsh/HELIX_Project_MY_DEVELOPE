`timescale 1ns/1ps
`include "LEGACY_FIXTURE.vh"
module legacy_rx_agent #(parameter integer ID=0)(output reg done=0);
 reg clk=0,rx_clk=0,rf_clk=0,resetn=0;
 always #3.2 clk=~clk;
 initial begin #1.1;forever #3.2 rx_clk=~rx_clk;end
 always #2.0345 rf_clk=~rf_clk;
 reg [63:0] x_rxd=64'h0707070707070707;reg [7:0] x_rxc=255;
 wire [63:0] x_txd,raw_data,legacy_data,tx_data,e_data,udp_rf_data,ps_data,rf_data;
 wire [7:0] x_txc,raw_keep,legacy_keep,tx_keep,e_keep,udp_rf_keep,ps_keep;
 wire raw_valid,raw_ready,raw_last,raw_user,legacy_valid,legacy_ready,legacy_last,legacy_user;
 wire tx_valid,tx_ready,tx_last,tx_user,e_valid,e_ready,e_last,endpoint_fault;
 wire udp_rf_valid,udp_rf_ready,udp_rf_last,udp_rf_user,ps_valid,ps_ready,ps_last,ps_user;
 wire rf_valid,rf_ready,rf_last,tx_init,rx_init;
 wire rx_bad,rx_bad_fcs,rx_over,rx_fifo_bad,rx_good,mac_bad,mac_over,mac_under;
 wire [63:0] validated,rejected,envelopes,route_enqueued,route_completed,route_dropped,route_legacy;
 wire [31:0] rejection;wire route_fault,ingress_fault,counter_fault;wire [1:0] queued;
 wire [6:0] errors;wire observed_header;wire [15:0] observed_port,observed_length;
 integer cycle=0,rf_cycle=0,good=0,rf_inputs=0,rf_outputs=0,hidden_captures=0,headers=0,ps_frames=0;
 integer source_file,raw_file,legacy_file,rf_in_file,rf_out_file,ps_file,tx_file,envelope_file,event_file,header_file;
 integer held_rf=0,held_ps=0,held_e=0;reg [64:0] rf_word;reg [73:0] ps_word;reg [72:0] e_word;
 reg rf_allow=0,rf_ready_reg=0;wire stress=ID==1;
 assign e_ready=!stress && cycle%4!=0;
 assign ps_ready=cycle%7!=0;
 assign rf_ready=rf_ready_reg;
 always @(negedge rf_clk)rf_ready_reg=rf_allow && rf_cycle%11!=0;
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) mac(
  .rx_clk(rx_clk),.rx_rst(!resetn),.tx_clk(clk),.tx_rst(!resetn),.logic_clk(clk),.logic_rst(!resetn),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(tx_data),.tx_axis_tkeep(tx_keep),.tx_axis_tvalid(tx_valid),.tx_axis_tready(tx_ready),.tx_axis_tlast(tx_last),.tx_axis_tuser(tx_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.rx_axis_tdata(raw_data),.rx_axis_tkeep(raw_keep),.rx_axis_tvalid(raw_valid),.rx_axis_tready(raw_ready),.rx_axis_tlast(raw_last),.rx_axis_tuser(raw_user),
  .xgmii_rxd(x_rxd),.xgmii_rxc(x_rxc),.xgmii_txd(x_txd),.xgmii_txc(x_txc),
  .rx_error_bad_frame(rx_bad),.rx_error_bad_fcs(rx_bad_fcs),.rx_fifo_overflow(rx_over),.rx_fifo_bad_frame(rx_fifo_bad),.rx_fifo_good_frame(rx_good),
  .tx_error_underflow(mac_under),.tx_fifo_overflow(mac_over),.tx_fifo_bad_frame(mac_bad),.ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 shared_control_rx #(.LOCAL_MAC(48'h020000000001),.LOCAL_IP(32'hc6336402),.PEER_IP(32'hc0000201),.LOCAL_PORT(16'd10000),.PEER_PORT(16'd42000)) shared_rx(
  .clk(clk),.resetn(resetn),.session_cancel(1'b0),.s_data(raw_data),.s_keep(raw_keep),.s_valid(raw_valid),.s_ready(raw_ready),.s_last(raw_last),.s_user(raw_user),
  .legacy_data(legacy_data),.legacy_keep(legacy_keep),.legacy_valid(legacy_valid),.legacy_last(legacy_last),.legacy_user(legacy_user),.legacy_ready(legacy_ready),
  .m_data(e_data),.m_keep(e_keep),.m_valid(e_valid),.m_last(e_last),.m_ready(e_ready),
  .validated(validated),.rejected(rejected),.envelopes(envelopes),.last_rejection(rejection),.fault(endpoint_fault),.parser_errors(errors),
  .route_control_fault(route_fault),.route_ingress_fault(ingress_fault),.route_counter_exhausted(counter_fault),
  .route_enqueued(route_enqueued),.route_completed(route_completed),.route_dropped(route_dropped),.route_legacy_completed(route_legacy),.route_queued(queued));
 legacy_udp_candidate legacy(
  .clk(clk),.rst(!resetn),.mac_rx_axis_tdata(legacy_data),.mac_rx_axis_tkeep(legacy_keep),.mac_rx_axis_tvalid(legacy_valid),.mac_rx_axis_tready(legacy_ready),.mac_rx_axis_tlast(legacy_last),.mac_rx_axis_tuser(legacy_user),
  .mac_tx_axis_tdata(tx_data),.mac_tx_axis_tkeep(tx_keep),.mac_tx_axis_tvalid(tx_valid),.mac_tx_axis_tready(tx_ready),.mac_tx_axis_tlast(tx_last),.mac_tx_axis_tuser(tx_user),
  .rf_data(udp_rf_data),.rf_keep(udp_rf_keep),.rf_valid(udp_rf_valid),.rf_last(udp_rf_last),.rf_user(udp_rf_user),.rf_ready(udp_rf_ready),
  .ps_data(ps_data),.ps_keep(ps_keep),.ps_valid(ps_valid),.ps_last(ps_last),.ps_user(ps_user),.ps_ready(ps_ready),
  .observed_header(observed_header),.observed_port(observed_port),.observed_length(observed_length));
 wire [11:0] awaddr,araddr;wire awvalid,awready,wvalid,wready,bvalid,bready,arvalid,arready,rvalid,rready;
 wire [31:0] wdata,rdata;wire [3:0] wstrb;wire [1:0] bresp,rresp;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bus(
  .axi_clk(clk),.s_awaddr(awaddr),.s_awvalid(awvalid),.s_awready(awready),.s_wdata(wdata),.s_wstrb(wstrb),.s_wvalid(wvalid),.s_wready(wready),
  .s_bresp(bresp),.s_bvalid(bvalid),.s_bready(bready),.s_araddr(araddr),.s_arvalid(arvalid),.s_arready(arready),.s_rdata(rdata),.s_rresp(rresp),.s_rvalid(rvalid),.s_rready(rready));
 `LEGACY_SM_MODULE sm(
  .udp_aclk(clk),.udp_aresetn(resetn),.rf_aclk(rf_clk),.rf_aresetn(resetn),
  .s00_axi_awaddr(awaddr[4:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(awvalid),.s00_axi_awready(awready),
  .s00_axi_wdata(wdata),.s00_axi_wstrb(wstrb),.s00_axi_wvalid(wvalid),.s00_axi_wready(wready),.s00_axi_bresp(bresp),.s00_axi_bvalid(bvalid),.s00_axi_bready(bready),
  .s00_axi_araddr(araddr[4:0]),.s00_axi_arprot(3'd0),.s00_axi_arvalid(arvalid),.s00_axi_arready(arready),.s00_axi_rdata(rdata),.s00_axi_rresp(rresp),.s00_axi_rvalid(rvalid),.s00_axi_rready(rready),
  .s00_udp_axis_tdata(udp_rf_data),.s00_udp_axis_tvalid(udp_rf_valid),.s00_udp_axis_tlast(udp_rf_last),.s00_udp_axis_tready(udp_rf_ready),
  .s01_rf_axis_tdata(64'd0),.s01_rf_axis_tlast(1'b0),.s01_rf_axis_tvalid(1'b0),
  .m00_udp_axis_tready(1'b1),.m01_rf_axis_tvalid(rf_valid),.m01_rf_axis_tdata(rf_data),.m01_rf_axis_tlast(rf_last),.m01_rf_axis_tready(rf_ready),
  .tx_init(tx_init),.rx_init(rx_init),.tx_arst_in(resetn),.rx_arst_in(resetn),.side_info_completed(1'b0));
 reg old_fault=0;integer i;
 always @(posedge clk)begin
  cycle=cycle+1;
  if(resetn)begin
   if(rx_over || rx_bad || rx_bad_fcs || rx_fifo_bad || mac_bad || mac_over || mac_under || ingress_fault || counter_fault || |errors)$fatal(1,"legacy unexpected datapath fault %0d cycle%0d",ID,cycle);
   if(rx_good)good=good+1;
   if(raw_valid&&raw_ready)$fdisplay(raw_file,"%016h %02h %1h %1h",raw_data,raw_keep,raw_last,raw_user);
   if(legacy_valid&&legacy_ready)$fdisplay(legacy_file,"%016h %02h %1h %1h",legacy_data,legacy_keep,legacy_last,legacy_user);
   if(udp_rf_valid&&udp_rf_ready)begin
    if(udp_rf_keep!==255 || udp_rf_user)$fatal(1,"RF payload geometry");
    $fdisplay(rf_in_file,"%016h %02h %1h %1h",udp_rf_data,udp_rf_keep,udp_rf_last,udp_rf_user);rf_inputs=rf_inputs+1;
   end
   if(sm.packet_fragmentation_TX.axis_register_slice_0.s_axis_tvalid && sm.packet_fragmentation_TX.axis_register_slice_0.s_axis_tready && !udp_rf_ready)hidden_captures=hidden_captures+1;
   if(ps_valid&&ps_ready)begin $fdisplay(ps_file,"%016h %02h %1h %1h",ps_data,ps_keep,ps_last,ps_user);if(ps_last)ps_frames=ps_frames+1;end
   if(e_valid&&e_ready)$fdisplay(envelope_file,"%016h %02h %1h",e_data,e_keep,e_last);
   if(observed_header)begin $fdisplay(header_file,"%0d %04h %04h",cycle,observed_port,observed_length);headers=headers+1;end
   if(endpoint_fault && !old_fault)$fdisplay(event_file,"%0d %1h %1h %1h %0d %0d %0d",cycle,route_fault,ingress_fault,counter_fault,route_enqueued,route_completed,route_dropped);
   old_fault=endpoint_fault;
   if(held_ps && (!ps_valid || {ps_user,ps_last,ps_keep,ps_data}!==ps_word))$fatal(1,"PS held word changed");
   held_ps=ps_valid&&!ps_ready;ps_word={ps_user,ps_last,ps_keep,ps_data};
   if(held_e && (!e_valid || {e_last,e_keep,e_data}!==e_word))$fatal(1,"HRE held word changed");
   held_e=e_valid&&!e_ready;e_word={e_last,e_keep,e_data};
  end
 end
 always @(posedge rf_clk)begin
  rf_cycle=rf_cycle+1;
  if(resetn)begin
   if(held_rf && (!rf_valid || {rf_last,rf_data}!==rf_word))$fatal(1,"RF held word changed old%017h now%017h valid%b ready%b",rf_word,{rf_last,rf_data},rf_valid,rf_ready);
   held_rf=rf_valid&&!rf_ready;rf_word={rf_last,rf_data};
   if(rf_valid&&rf_ready)begin $fdisplay(rf_out_file,"%016h %1h",rf_data,rf_last);rf_outputs=rf_outputs+1;end
  end
 end
 reg [71:0] stimulus[0:8191];integer beats,out;reg [1:0] response;
 initial begin
  raw_file=$fopen($sformatf("RAW_%0d.hex",ID),"w");legacy_file=$fopen($sformatf("LEGACY_%0d.hex",ID),"w");
  rf_in_file=$fopen($sformatf("RF_IN_%0d.hex",ID),"w");rf_out_file=$fopen($sformatf("RF_OUT_%0d.hex",ID),"w");ps_file=$fopen($sformatf("PS_%0d.hex",ID),"w");
  envelope_file=$fopen($sformatf("HRE_%0d.hex",ID),"w");event_file=$fopen($sformatf("FAULT_%0d.hex",ID),"w");header_file=$fopen($sformatf("HEADERS_%0d.hex",ID),"w");
  repeat(64)@(negedge clk);resetn=1;repeat(32)@(negedge clk);
  bus.write_reg(0,0,15,0,2,response);if(response)$fatal(1,"SM control AXI response");
  bus.write_reg(16,16,15,0,2,response);if(response)$fatal(1,"SM MSS AXI response");
  bus.write_reg(20,8,15,0,2,response);if(response)$fatal(1,"SM IFG AXI response");
  bus.write_reg(24,1536,15,0,2,response);if(response)$fatal(1,"SM TS AXI response");
  repeat(1024)@(negedge clk);
  beats=ID==0?`LEGACY_WORDS_0:`LEGACY_WORDS_1;$readmemh($sformatf("BURST_%0d.hex",ID),stimulus,0,beats-1);
  fork
   begin
    for(i=0;i<beats;i=i+1)begin @(negedge rx_clk);x_rxd=stimulus[i][63:0];x_rxc=stimulus[i][71:64];end
    @(negedge rx_clk);x_rxd=64'h0707070707070707;x_rxc=255;
   end
   begin
    wait(udp_rf_valid);repeat(40)@(negedge clk);
    bus.write_reg(0,32'h40000000,15,0,2,response);if(response)$fatal(1,"SM trigger AXI response");
    if(`LEGACY_FOLLOWUP)begin
     // Active config writes must not change this transfer's owned geometry.
     bus.write_reg(16,7,15,0,2,response);if(response)$fatal(1,"active MSS response");
     bus.write_reg(20,4,15,0,2,response);if(response)$fatal(1,"active IFG response");
     bus.write_reg(24,19,15,0,2,response);if(response)$fatal(1,"active TS response");
    end
    repeat(150)@(negedge clk);rf_allow=1;
    if(`LEGACY_FOLLOWUP)begin
     wait(rf_outputs>=1536);repeat(64)@(negedge clk);if(rf_outputs!=1536)$fatal(1,"first credit boundary consumed future transfer");
     bus.write_reg(0,0,15,0,2,response);if(response)$fatal(1,"rearm low response");
     bus.write_reg(16,1,15,0,2,response);if(response)$fatal(1,"single-word MSS response");
     bus.write_reg(20,2,15,0,2,response);if(response)$fatal(1,"second IFG response");
     bus.write_reg(24,16,15,0,2,response);if(response)$fatal(1,"second TS response");
     bus.write_reg(0,32'h40000000,15,0,2,response);if(response)$fatal(1,"second trigger response");
     wait(rf_outputs>=1552);repeat(64)@(negedge clk);if(rf_outputs!=1552)$fatal(1,"second credit boundary consumed future transfer");
     bus.write_reg(0,0,15,0,2,response);if(response)$fatal(1,"third rearm response");
     bus.write_reg(24,1,15,0,2,response);if(response)$fatal(1,"one-word TS response");
     bus.write_reg(0,32'h40000000,15,0,2,response);if(response)$fatal(1,"third trigger response");
    end
   end
  join
  repeat(30000)@(negedge clk);
  out=$fopen($sformatf("COUNTS_%0d.json",ID),"w");
  $fdisplay(out,"{\"good\":%0d,\"headers\":%0d,\"ps_frames\":%0d,\"rf_inputs\":%0d,\"rf_outputs\":%0d,\"hidden_captures\":%0d,\"envelopes\":%0d,\"route_enqueued\":%0d,\"route_completed\":%0d,\"route_dropped\":%0d,\"route_legacy\":%0d,\"queued\":%0d,\"fault\":%0d,\"route_fault\":%0d,\"rejected\":%0d}",good,headers,ps_frames,rf_inputs,rf_outputs,hidden_captures,envelopes,route_enqueued,route_completed,route_dropped,route_legacy,queued,endpoint_fault,route_fault,rejected);$fclose(out);
  $fclose(raw_file);$fclose(legacy_file);$fclose(rf_in_file);$fclose(rf_out_file);$fclose(ps_file);$fclose(envelope_file);$fclose(event_file);$fclose(header_file);done=1;
 end
 initial begin tx_file=$fopen($sformatf("TX_XGMII_%0d.hex",ID),"w");forever begin @(posedge clk);if(resetn)$fdisplay(tx_file,"%0d %016h %02h",cycle,x_txd,x_txc);if(done)begin $fclose(tx_file);wait(0);end end end
 initial begin #2000000;if(!done)$fatal(1,"legacy model bound");end
endmodule
module legacy_rx_tb;
 wire [`LEGACY_CASES-1:0] done;
 for(genvar i=0;i<`LEGACY_CASES;i=i+1)begin:agents legacy_rx_agent #(.ID(i)) agent(done[i]);end
 initial begin wait(&done);$display("RESULT PASS legacy_rx_tb");$finish;end
endmodule
