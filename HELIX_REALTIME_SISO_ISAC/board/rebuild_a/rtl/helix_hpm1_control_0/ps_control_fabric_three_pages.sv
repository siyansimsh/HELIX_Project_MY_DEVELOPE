`timescale 1ns/1ps
// Post protocol/width-conversion AXI4-Lite aperture. No physical base address.
// One outstanding transaction across both directions; AW and W are independent.
// Pages 0, 1 and 2 are AXM, HWE and LWE. All other pages return DECERR.
module ps_control_fabric_three_pages #(
 parameter [31:0] MAX_PS_CYCLES=4096,
 // F2: both releases must hold for STARTUP_QUAL_CYCLES consecutive ps_clk edges before arming,
 // so a standard FSBL PL reset pulse is a cold start. 2^18 pl_clk0 cycles ~= 2.62 ms.
 parameter integer STARTUP_QUAL_CYCLES=262144
)(
 input wire ps_clk,ctrl_clk,ps_resetn,ctrl_resetn,
 input wire [15:0] s_awaddr,input wire s_awvalid,output wire s_awready,
 input wire [31:0] s_wdata,input wire [3:0] s_wstrb,input wire s_wvalid,output wire s_wready,
 output reg [1:0] s_bresp,output wire s_bvalid,input wire s_bready,
 input wire [15:0] s_araddr,input wire s_arvalid,output wire s_arready,
 output reg [31:0] s_rdata,output reg [1:0] s_rresp,output wire s_rvalid,input wire s_rready,
 output wire target_resetn,
 output wire [35:0] m_awaddr,m_araddr,output wire [95:0] m_wdata,output wire [11:0] m_wstrb,
 output wire [2:0] m_awvalid,input wire [2:0] m_awready,
 output wire [2:0] m_wvalid,input wire [2:0] m_wready,
 input wire [5:0] m_bresp,input wire [2:0] m_bvalid,output wire [2:0] m_bready,
 output wire [2:0] m_arvalid,input wire [2:0] m_arready,
 input wire [95:0] m_rdata,input wire [5:0] m_rresp,input wire [2:0] m_rvalid,output wire [2:0] m_rready,
 input wire event_irq_ctrl,output wire irq_ps,output wire [31:0] bridge_faults
);
 // Configuration INIT owns the CDC handshakes and lifetime. Neither reset
 // rearms them. Paired channel reset must also reach all attached slaves.
 wire pair_resetn=ps_resetn && ctrl_resetn;
 wire ps_bus_resetn;reg bvalid=0,rvalid=0;
 initial begin s_bresp=0;s_rresp=0;s_rdata=0;end
 legacy_domain_reset_release ps_channel_reset(.clk(ps_clk),.permitn(ps_resetn),.resetn(ps_bus_resetn));
 assign s_bvalid=ps_bus_resetn && bvalid;assign s_rvalid=ps_bus_resetn && rvalid;
 // Raw reset pins alone drive asynchronous capture. A PS register must not
 // drive a control-domain asynchronous PRE/recovery path.
 reg startup_armed=0,ps_reset_event=0,ctrl_reset_event=0,timeout_fault=0,response_fault=0;
 always @(posedge ps_clk or negedge ps_resetn)
  if(!ps_resetn)ps_reset_event<=1;else if(!startup_armed)ps_reset_event<=0;
 always @(posedge ps_clk or negedge ctrl_resetn)
  if(!ctrl_resetn)ctrl_reset_event<=1;else if(!startup_armed)ctrl_reset_event<=0;
 // Qualify control-domain reset release in the PS clock domain.
 wire ctrl_startup_ready;
 legacy_domain_reset_release ctrl_startup_release(.clk(ps_clk),.permitn(ctrl_resetn),.resetn(ctrl_startup_ready));
 // F2: count consecutive edges with both synchronized releases present. Only the two
 // release-cell outputs feed the counter (no new sampling of the raw-PRE event registers);
 // any raw reset also clears its release cell, so the count restarts.
 localparam integer SQW=$clog2(STARTUP_QUAL_CYCLES+1);
 reg [SQW-1:0] startup_qual=0;
 wire startup_inputs_up=ps_bus_resetn && ctrl_startup_ready;
 always @(posedge ps_clk)
  if(!startup_armed)begin
   if(!startup_inputs_up)startup_qual<=0;
   else if(startup_qual!=STARTUP_QUAL_CYCLES)startup_qual<=startup_qual+1'b1;
  end
 // Clear cold-start events before arming, even if PS starts after control.
 always @(posedge ps_clk)
  if(!startup_armed && ps_resetn && ctrl_startup_ready && !ps_reset_event && !ctrl_reset_event &&
     startup_qual==STARTUP_QUAL_CYCLES)startup_armed<=1;
 wire warm_reset=startup_armed && (ps_reset_event || ctrl_reset_event);
 wire [1:0] ctrl_reset_events;
 xpm_cdc_array_single #(.WIDTH(2),.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(0)) reset_events_cdc(
  .src_clk(ps_clk),.src_in({ctrl_reset_event,ps_reset_event}),.dest_clk(ctrl_clk),.dest_out(ctrl_reset_events));
 wire ctrl_warm_reset=|ctrl_reset_events;
 // Four reset-release edges cover the three reset-event synchronization
 // stages before a queued full-handshake request may reach a target.
 (* ASYNC_REG="TRUE", SHREG_EXTRACT="NO" *) reg [3:0] target_release=0;
 always @(posedge ctrl_clk or negedge pair_resetn)
  if(!pair_resetn)target_release<=0;else target_release<={target_release[2:0],1'b1};
 assign target_resetn=target_release[3];
 assign bridge_faults={29'd0,response_fault,timeout_fault,warm_reset};
 wire event_irq_ps,timeout_ctrl;
 xpm_cdc_single #(.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(1)) irq_cdc(
  .src_clk(ctrl_clk),.src_in(event_irq_ctrl),.dest_clk(ps_clk),.dest_out(event_irq_ps));
 xpm_cdc_single #(.DEST_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1),.SRC_INPUT_REG(1)) timeout_cdc(
  .src_clk(ps_clk),.src_in(timeout_fault || response_fault),.dest_clk(ctrl_clk),.dest_out(timeout_ctrl));
 assign irq_ps=event_irq_ps || bridge_faults!=0;

 reg request_send=0;reg [52:0] request_words=0;
 wire request_received,ctrl_request;wire [52:0] ctrl_words;
 xpm_cdc_handshake #(.WIDTH(53),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) request_cdc(
  .src_clk(ps_clk),.src_in(request_words),.src_send(request_send),.src_rcv(request_received),
  .dest_clk(ctrl_clk),.dest_out(ctrl_words),.dest_req(ctrl_request),.dest_ack(1'b0));
 reg response_send=0;reg [34:0] response_words=0;
 wire response_received,ps_response;wire [34:0] ps_words;
 xpm_cdc_handshake #(.WIDTH(35),.DEST_EXT_HSK(0),.DEST_SYNC_FF(3),.SRC_SYNC_FF(3),.INIT_SYNC_FF(1),.SIM_ASSERT_CHK(1)) response_cdc(
  .src_clk(ctrl_clk),.src_in(response_words),.src_send(response_send),.src_rcv(response_received),
  .dest_clk(ps_clk),.dest_out(ps_words),.dest_req(ps_response),.dest_ack(1'b0));

 reg aw_have=0,w_have=0,busy=0,waiting=0,is_read=0,request_pending=0;
 reg [15:0] aw_hold=0;reg [31:0] w_hold=0,age=0;reg [3:0] strb_hold=0;
 reg [52:0] pending_request=0;
 assign s_awready=ps_bus_resetn && startup_armed && !busy && !aw_have && !s_bvalid && !s_rvalid;
 assign s_wready=ps_bus_resetn && startup_armed && !busy && !w_have && !s_bvalid && !s_rvalid;
 // A partial write owns the actor. Concurrent write offers take priority.
 assign s_arready=ps_bus_resetn && startup_armed && !busy && !aw_have && !w_have && !s_bvalid && !s_rvalid && !s_awvalid && !s_wvalid;
 initial if(MAX_PS_CYCLES<32)$fatal(1,"PS cycle bound must be at least 32");
 always @(posedge ps_clk)begin
  // Once launched, full-handshake payload and SEND survive bus reset/timeout.
  if(request_send && request_received)request_send<=0;
  if(!ps_bus_resetn)begin
   aw_have<=0;w_have<=0;busy<=0;waiting<=0;request_pending<=0;bvalid<=0;rvalid<=0;
  end else begin
   if(s_bvalid && s_bready)begin bvalid<=0;busy<=0;end
   if(s_rvalid && s_rready)begin rvalid<=0;busy<=0;end
   if(s_awvalid && s_awready)begin aw_hold<=s_awaddr;aw_have<=1;end
   if(s_wvalid && s_wready)begin w_hold<=s_wdata;strb_hold<=s_wstrb;w_have<=1;end
   if(aw_have && w_have && !busy)begin
    aw_have<=0;w_have<=0;busy<=1;waiting<=1;is_read<=0;age<=0;
    pending_request<={1'b0,aw_hold,w_hold,strb_hold};request_pending<=1;
   end
   if(s_arvalid && s_arready)begin
    busy<=1;waiting<=1;is_read<=1;age<=0;
    pending_request<={1'b1,s_araddr,32'd0,4'd0};request_pending<=1;
   end
   if(request_pending && !request_send && !request_received && bridge_faults==0 && age<MAX_PS_CYCLES-1)begin
    request_words<=pending_request;request_send<=1;request_pending<=0;
   end
   if(busy && waiting)begin
    if(bridge_faults!=0 || ps_response || age==MAX_PS_CYCLES-1)begin
     waiting<=0;request_pending<=0;
     if(is_read)begin
      rvalid<=1;s_rdata<=ps_response && bridge_faults==0 && ps_words[34]==is_read ? ps_words[31:0]:0;
      s_rresp<=ps_response && bridge_faults==0 && ps_words[34]==is_read ? ps_words[33:32]:2;
     end else begin
      bvalid<=1;s_bresp<=ps_response && bridge_faults==0 && ps_words[34]==is_read ? ps_words[33:32]:2;
     end
     if(bridge_faults==0 && !ps_response)timeout_fault<=1;
     if(bridge_faults==0 && ps_response && ps_words[34]!=is_read)response_fault<=1;
    end else age<=age+1'b1;
   end
  end
 end

 reg active=0,ctrl_read=0,aw_pending=0,w_pending=0,ar_pending=0,response_pending=0;
 reg [1:0] selected=0;
 reg [11:0] ctrl_addr=0;reg [31:0] ctrl_data=0;reg [3:0] ctrl_strobe=0;
 reg [34:0] pending_response=0;
 wire [2:0] lane=3'b001 << selected;
 wire invalid_page=ctrl_words[51:50]!=0 || ctrl_words[49:48]==2'd3;
 assign m_awaddr={3{ctrl_addr}};assign m_araddr={3{ctrl_addr}};
 assign m_wdata={3{ctrl_data}};assign m_wstrb={3{ctrl_strobe}};
 assign m_awvalid=target_resetn && active && !ctrl_read && aw_pending ? lane:0;
 assign m_wvalid=target_resetn && active && !ctrl_read && w_pending ? lane:0;
 assign m_bready=target_resetn && active && !ctrl_read && !aw_pending && !w_pending ? lane:0;
 assign m_arvalid=target_resetn && active && ctrl_read && ar_pending ? lane:0;
 assign m_rready=target_resetn && active && ctrl_read && !ar_pending ? lane:0;
 always @(posedge ctrl_clk)begin
  if(response_send && response_received)response_send<=0;
  if(!response_send && !response_received && response_pending)begin
   response_words<=pending_response;response_send<=1;response_pending<=0;
  end
  if(!target_resetn)begin active<=0;aw_pending<=0;w_pending<=0;ar_pending<=0;response_pending<=0;end
  else begin
   if(ctrl_request)begin
    ctrl_read<=ctrl_words[52];ctrl_addr<=ctrl_words[47:36];
    ctrl_data<=ctrl_words[35:4];ctrl_strobe<=ctrl_words[3:0];
    if(ctrl_warm_reset || timeout_ctrl || ctrl_words[37:36]!=0 || invalid_page)begin
     pending_response<={ctrl_words[52],(invalid_page?2'b11:2'b10),32'd0};response_pending<=1;
    end else begin
     selected<=ctrl_words[49:48];active<=1;aw_pending<=!ctrl_words[52];w_pending<=!ctrl_words[52];ar_pending<=ctrl_words[52];
    end
   end
   // A PS timeout fences future work, but never withdraws an active VALID.
   // Late B/R are drained once; they cannot replace the PS's held error reply.
   if(active)begin
    if(m_awvalid[selected] && m_awready[selected])aw_pending<=0;
    if(m_wvalid[selected] && m_wready[selected])w_pending<=0;
    if(m_arvalid[selected] && m_arready[selected])ar_pending<=0;
    if((m_bready[selected] && m_bvalid[selected]) || (m_rready[selected] && m_rvalid[selected]))begin
     pending_response<=ctrl_read ? {1'b1,m_rresp[selected*2+:2],m_rdata[selected*32+:32]}:
                                          {1'b0,m_bresp[selected*2+:2],32'd0};
     response_pending<=1;active<=0;
    end
   end
  end
 end
endmodule
