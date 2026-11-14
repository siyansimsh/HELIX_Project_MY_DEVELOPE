`timescale 1ns/1ps
// Vendor AXI128 entry in the same execution: original RX -> HRE -> C/HDS -> AXM real targets -> HWE/MAC.
// DMA/cache/PS bus transactors are explicit model seams, not target firmware.
module ps_island_integrated_agent #(parameter ID=0)(output reg done=0);
 reg clk=0,rx_clk=0,rf_clk=0,ps_clk=0,seq_clk=0,seq_resetn=0,clock_on=1,resetn=0,rx_resetn=0,rf_resetn=0;
 always #3.7 if(clock_on)seq_clk=~seq_clk;
 reg commit_event=0,release_event=0,start_event=0,complete_event=0;
 always #3.2 if(clock_on)clk=~clk;
 always #5.0 if(clock_on)ps_clk=~ps_clk;
 always #4.1 if(clock_on)rx_clk=~rx_clk;
 always #5.0 if(clock_on)rf_clk=~rf_clk;
 integer cycle=0,trace,input_trace,target_trace,ps_trace,file,scan,seq=0,reqseq,kind,offset,value,strobe,mode,stalls,index,edges;
 integer job=0,hre_words=0,dma_beats=0;
 localparam [39:0] TEST_BASE=40'h00b0020000;
 wire [15:0] callback_id=16'hfff0+seq[15:0];
 wire [31:0] ready_serial;wire probe_stopping;
 request_file_probe #(.ID(ID)) probe(.serial(seq),.ready_serial(ready_serial),.stopping(probe_stopping));
 reg [63:0] hrt_data=0,x_rxd=64'h0707070707070707;reg [7:0] x_rxc=255;
 reg hrt_valid=0,hrt_last=0,rx_admit=0;wire hrt_ready;
 wire [63:0] x_txd,e_data,hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed;
 wire [63:0] validated,rejected,envelopes;wire [7:0] x_txc,e_keep;wire e_valid,e_last;
 wire lifetime_valid,lifetime_core_resetn,event_irq,event_attach_ready,target_resetn;wire [31:0] lifetime_faults,event_fatal;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 legacy_lifetime_observed_assembly dut(
  .clk(clk),.rx_clk(rx_clk),.rf_clk(rf_clk),.resetn(resetn),.rx_resetn(rx_resetn),.rf_resetn(rf_resetn),
  .session_cancel(1'b0),.side_info_completed(1'b0),.x_rxd(x_rxd),.x_rxc(x_rxc),.x_txd(x_txd),.x_txc(x_txc),
  .hrt_dma_data(hrt_data),.hrt_dma_valid(hrt_valid),.hrt_dma_last(hrt_last),.hrt_dma_ready(hrt_ready),
  .ps_reply_data(32'd0),.ps_reply_valid(1'b0),.return_input_data(64'd0),.return_input_valid(1'b0),.return_input_last(1'b0),
  .e_ready(rx_admit),.e_data(e_data),.e_keep(e_keep),.e_valid(e_valid),.e_last(e_last),.ps_ready(1'b1),.rf_ready(1'b1),
  .wdata(32'd0),.awaddr(5'd0),.araddr(5'd0),.wstrb(4'd0),.awvalid(1'b0),.wvalid(1'b0),.bready(1'b1),.arvalid(1'b0),.rready(1'b1),
  .hrt_accepted(hrt_accepted),.hrt_submitted(hrt_submitted),.hrt_serialized(hrt_serialized),.hrt_enqueued(hrt_enqueued),.hrt_completed(hrt_completed),
  .validated(validated),.rejected(rejected),.envelopes(envelopes),.lifetime_valid(lifetime_valid),.lifetime_faults(lifetime_faults),.lifetime_core_resetn(lifetime_core_resetn),
  .event_awaddr(s_awaddr),.event_awvalid(s_awvalid),.event_awready(s_awready),.event_wdata(s_wdata),.event_wstrb(s_wstrb),.event_wvalid(s_wvalid),.event_wready(s_wready),
  .event_bresp(s_bresp),.event_bvalid(s_bvalid),.event_bready(s_bready),.event_araddr(s_araddr),.event_arvalid(s_arvalid),.event_arready(s_arready),
  .event_rdata(s_rdata),.event_rresp(s_rresp),.event_rvalid(s_rvalid),.event_rready(s_rready),.event_irq(event_irq),.event_fatal(event_fatal),.event_attach_ready(event_attach_ready));
 wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata,f_rdata,r1,r2,r3;
 wire f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;wire [1:0] f_bresp,f_rresp;
 wire profile_ready,data_resetn,config_locked,config_sealed,capture_running,capture_in_grid;wire [31:0] config_faults,session_faults;
 wire [63:0] rx_payload_data;wire [7:0] rx_payload_keep;wire rx_payload_valid,rx_payload_last,rx_payload_user;
 integer aw_count=0,w_count=0,ar_count=0,b_count=0,r_count=0,original_writes=0,original_reads=0;
 OFDM_DEMOD_AXI_LITE original(.R1(r1),.R2(r2),.R3(r3),.S_AXI_ACLK(rf_clk),.S_AXI_ARESETN(rf_resetn),
  .S_AXI_AWADDR(f_awaddr),.S_AXI_AWPROT(3'd0),.S_AXI_AWVALID(f_awvalid),.S_AXI_AWREADY(f_awready),.S_AXI_WDATA(f_wdata),.S_AXI_WSTRB(f_wstrb),.S_AXI_WVALID(f_wvalid),.S_AXI_WREADY(f_wready),
  .S_AXI_BRESP(f_bresp),.S_AXI_BVALID(f_bvalid),.S_AXI_BREADY(f_bready),.S_AXI_ARADDR(f_araddr),.S_AXI_ARPROT(3'd0),.S_AXI_ARVALID(f_arvalid),.S_AXI_ARREADY(f_arready),
  .S_AXI_RDATA(f_rdata),.S_AXI_RRESP(f_rresp),.S_AXI_RVALID(f_rvalid),.S_AXI_RREADY(f_rready));
 always @(posedge rf_clk)begin
  if(f_awvalid&&f_awready)original_writes=original_writes+1;
  if(f_rvalid&&f_rready)original_reads=original_reads+1;
 end
 wire [15:0] s_axi_awuser=seq[15:0]^16'ha55a,s_axi_aruser=seq[15:0]^16'h5aa5;
 integer user_trace,snapshot_file;reg snapshot_saved=0;
 // Every C bus callback is a DWORD narrow AXI4 access through vendor IP.
 wire [15:0] s_axi_awid;
 wire [39:0] s_axi_awaddr;
 wire [7:0] s_axi_awlen;
 wire [2:0] s_axi_awsize;
 wire [1:0] s_axi_awburst;
 wire [0:0] s_axi_awlock;
 wire [3:0] s_axi_awcache;
 wire [2:0] s_axi_awprot;
 wire [3:0] s_axi_awregion;
 wire [3:0] s_axi_awqos;
 wire s_axi_awvalid;
 wire s_axi_awready;
 wire [127:0] s_axi_wdata;
 wire [15:0] s_axi_wstrb;
 wire s_axi_wlast;
 wire s_axi_wvalid;
 wire s_axi_wready;
 wire [15:0] s_axi_bid;
 wire [1:0] s_axi_bresp;
 wire s_axi_bvalid;
 wire s_axi_bready;
 wire [15:0] s_axi_arid;
 wire [39:0] s_axi_araddr;
 wire [7:0] s_axi_arlen;
 wire [2:0] s_axi_arsize;
 wire [1:0] s_axi_arburst;
 wire [0:0] s_axi_arlock;
 wire [3:0] s_axi_arcache;
 wire [2:0] s_axi_arprot;
 wire [3:0] s_axi_arregion;
 wire [3:0] s_axi_arqos;
 wire s_axi_arvalid;
 wire s_axi_arready;
 wire [15:0] s_axi_rid;
 wire [127:0] s_axi_rdata;
 wire [1:0] s_axi_rresp;
 wire s_axi_rlast;
 wire s_axi_rvalid;
 wire s_axi_rready;
 wire [23:0] m_awaddr,m_araddr;wire [63:0] m_wdata,m_rdata;wire [7:0] m_wstrb;
 wire [1:0] m_awvalid,m_awready,m_wvalid,m_wready,m_bvalid,m_bready,m_arvalid,m_arready,m_rvalid,m_rready;
 wire [3:0] m_bresp,m_rresp;wire ps_irq;wire [31:0] bridge_faults;
 ps_control_island #(.BASE_VALID(1),.BASE_ADDR(TEST_BASE),.ALLOW_USER_DROP(1)) mount(
  .s_axi_araddr(s_axi_araddr),
  .s_axi_arburst(s_axi_arburst),
  .s_axi_arcache(s_axi_arcache),
  .s_axi_arid(s_axi_arid),
  .s_axi_arlen(s_axi_arlen),
  .s_axi_arlock(s_axi_arlock),
  .s_axi_arprot(s_axi_arprot),
  .s_axi_arqos(s_axi_arqos),
  .s_axi_arready(s_axi_arready),
  .s_axi_arsize(s_axi_arsize),
  .s_axi_aruser(s_axi_aruser),
  .s_axi_arvalid(s_axi_arvalid),
  .s_axi_awaddr(s_axi_awaddr),
  .s_axi_awburst(s_axi_awburst),
  .s_axi_awcache(s_axi_awcache),
  .s_axi_awid(s_axi_awid),
  .s_axi_awlen(s_axi_awlen),
  .s_axi_awlock(s_axi_awlock),
  .s_axi_awprot(s_axi_awprot),
  .s_axi_awqos(s_axi_awqos),
  .s_axi_awready(s_axi_awready),
  .s_axi_awsize(s_axi_awsize),
  .s_axi_awuser(s_axi_awuser),
  .s_axi_awvalid(s_axi_awvalid),
  .s_axi_bid(s_axi_bid),
  .s_axi_bready(s_axi_bready),
  .s_axi_bresp(s_axi_bresp),
  .s_axi_bvalid(s_axi_bvalid),
  .s_axi_rdata(s_axi_rdata),
  .s_axi_rid(s_axi_rid),
  .s_axi_rlast(s_axi_rlast),
  .s_axi_rready(s_axi_rready),
  .s_axi_rresp(s_axi_rresp),
  .s_axi_rvalid(s_axi_rvalid),
  .s_axi_wdata(s_axi_wdata),
  .s_axi_wlast(s_axi_wlast),
  .s_axi_wready(s_axi_wready),
  .s_axi_wstrb(s_axi_wstrb),
  .s_axi_wvalid(s_axi_wvalid),
  .ps_clk(ps_clk),.ctrl_clk(clk),.ps_resetn(resetn),.ctrl_resetn(resetn&&rx_resetn&&rf_resetn),.cfg_ctrl_resetn(lifetime_core_resetn),
  .rf_clk(rf_clk),.cfg_rf_resetn(rf_resetn),.rx_resetn(rf_resetn),.axis_resetn(rf_resetn),.udp_clk(clk),.udp_resetn(resetn),.seq_clk(seq_clk),.seq_resetn(seq_resetn),.data_release_request(1'b0),
  .hwe_awaddr(s_awaddr),.hwe_araddr(s_araddr),.hwe_wdata(s_wdata),.hwe_wstrb(s_wstrb),.hwe_awvalid(s_awvalid),.hwe_awready(s_awready),.hwe_wvalid(s_wvalid),.hwe_wready(s_wready),
  .hwe_bresp(s_bresp),.hwe_bvalid(s_bvalid),.hwe_bready(s_bready),.hwe_arvalid(s_arvalid),.hwe_arready(s_arready),.hwe_rdata(s_rdata),.hwe_rresp(s_rresp),.hwe_rvalid(s_rvalid),.hwe_rready(s_rready),
  .event_irq_ctrl(event_irq),.irq_ps(ps_irq),.bridge_faults(bridge_faults),.target_resetn(target_resetn),
  .rx_bind_valid(!rf_resetn),.rx_bind_nonce(64'h5566778800000202),.event_fire(1'b0),.event_data(64'd0),.event_keep(8'hff),.event_sof(1'b0),.event_last(1'b0),.source_faults(32'd0),
  .meta_flags(32'd0),.meta_tick(64'd0),.meta_sync_epoch(64'd0),.meta_cfo_epoch(64'd0),.meta_cpe_epoch(64'd0),.meta_nco_epoch(64'd0),.meta_clock_epoch(64'd0),.meta_tick_num(32'd0),.meta_tick_den(32'd0),.meta_tick_domain(32'd0),
  .rx_payload_data(rx_payload_data),.rx_payload_keep(rx_payload_keep),.rx_payload_valid(rx_payload_valid),.rx_payload_last(rx_payload_last),.rx_payload_user(rx_payload_user),.rx_payload_ready(1'b1),
  .egress_completed(64'd0),.egress_idle(1'b1),.udp_path_faults(32'd0),.capture_running(capture_running),.capture_in_grid(capture_in_grid),.session_faults(session_faults),
  .commit_event(commit_event),.release_event(release_event),.start_event(start_event),.complete_event(complete_event),.p3_status_rf(32'd0),
  .f_awaddr(f_awaddr),.f_araddr(f_araddr),.f_wdata(f_wdata),.f_wstrb(f_wstrb),.f_awvalid(f_awvalid),.f_awready(f_awready),.f_wvalid(f_wvalid),.f_wready(f_wready),
  .f_bresp(f_bresp),.f_bvalid(f_bvalid),.f_bready(f_bready),.f_arvalid(f_arvalid),.f_arready(f_arready),.f_rdata(f_rdata),.f_rresp(f_rresp),.f_rvalid(f_rvalid),.f_rready(f_rready),
  .profile_ready(profile_ready),.data_resetn(data_resetn),.config_locked(config_locked),.config_sealed(config_sealed),.config_faults(config_faults));
 ps_axi128_bfm pbus(.ps_clk(ps_clk),.*);
 assign m_awaddr=mount.m_awaddr;
 assign m_araddr=mount.m_araddr;
 assign m_wdata=mount.m_wdata;
 assign m_wstrb=mount.m_wstrb;
 assign m_awvalid=mount.m_awvalid;
 assign m_awready=mount.m_awready;
 assign m_wvalid=mount.m_wvalid;
 assign m_wready=mount.m_wready;
 assign m_bresp=mount.m_bresp;
 assign m_bvalid=mount.m_bvalid;
 assign m_bready=mount.m_bready;
 assign m_arvalid=mount.m_arvalid;
 assign m_arready=mount.m_arready;
 assign m_rdata=mount.m_rdata;
 assign m_rresp=mount.m_rresp;
 assign m_rvalid=mount.m_rvalid;
 assign m_rready=mount.m_rready;
 // Source128, post-conversion Lite40 and final target12 handshakes.
 always @(posedge ps_clk)begin
  if(s_axi_awvalid&&s_axi_awready)begin
   if(mount.entry.core.s_axi_awregion!=0)$fatal(1,"PS absent AWREGION not tied zero");
   $fdisplay(user_trace,"%0d AW %04h",seq,s_axi_awuser);
  end
  if(s_axi_arvalid&&s_axi_arready)begin
   if(mount.entry.core.s_axi_arregion!=0)$fatal(1,"PS absent ARREGION not tied zero");
   $fdisplay(user_trace,"%0d AR %04h",seq,s_axi_aruser);
  end
  if(s_axi_awvalid&&s_axi_awready)$fdisplay(ps_trace,"P %0d AW %010h 0 %h %04h",seq,s_axi_awaddr,{s_axi_awlen,s_axi_awsize},s_axi_awid);
  if(s_axi_wvalid&&s_axi_wready)$fdisplay(ps_trace,"P %0d W 0 %032h %04h 0",seq,s_axi_wdata,s_axi_wstrb);
  if(s_axi_bvalid&&s_axi_bready)$fdisplay(ps_trace,"P %0d B 0 0 %h %04h",seq,s_axi_bresp,s_axi_bid);
  if(s_axi_arvalid&&s_axi_arready)$fdisplay(ps_trace,"P %0d AR %010h 0 %h %04h",seq,s_axi_araddr,{s_axi_arlen,s_axi_arsize},s_axi_arid);
  if(s_axi_rvalid&&s_axi_rready)$fdisplay(ps_trace,"P %0d R 0 %032h %h %04h",seq,s_axi_rdata,{s_axi_rlast,s_axi_rresp},s_axi_rid);
  if(mount.entry.core.l_awvalid&&mount.entry.core.l_awready)$fdisplay(ps_trace,"L %0d AW %010h 0 0 0",seq,mount.entry.core.l_awaddr);
  if(mount.entry.core.l_wvalid&&mount.entry.core.l_wready)$fdisplay(ps_trace,"L %0d W 0 %032h %h 0",seq,mount.entry.core.l_wdata,mount.entry.core.l_wstrb);
  if(mount.entry.core.l_bvalid&&mount.entry.core.l_bready)$fdisplay(ps_trace,"L %0d B 0 0 %h 0",seq,mount.entry.core.l_bresp);
  if(mount.entry.core.l_arvalid&&mount.entry.core.l_arready)$fdisplay(ps_trace,"L %0d AR %010h 0 0 0",seq,mount.entry.core.l_araddr);
  if(mount.entry.core.l_rvalid&&mount.entry.core.l_rready)$fdisplay(ps_trace,"L %0d R 0 %032h %h 0",seq,mount.entry.core.l_rdata,mount.entry.core.l_rresp);
 end
 for(genvar k=0;k<2;k=k+1)begin:lane_trace
  always @(posedge clk)begin
   if(m_awvalid[k]&&m_awready[k])$fdisplay(ps_trace,"T%0d %0d AW %010h 0 0 0",k,seq,m_awaddr[k*12+:12]);
   if(m_wvalid[k]&&m_wready[k])$fdisplay(ps_trace,"T%0d %0d W 0 %032h %h 0",k,seq,m_wdata[k*32+:32],m_wstrb[k*4+:4]);
   if(m_bvalid[k]&&m_bready[k])$fdisplay(ps_trace,"T%0d %0d B 0 0 %h 0",k,seq,m_bresp[k*2+:2]);
   if(m_arvalid[k]&&m_arready[k])$fdisplay(ps_trace,"T%0d %0d AR %010h 0 0 0",k,seq,m_araddr[k*12+:12]);
   if(m_rvalid[k]&&m_rready[k])$fdisplay(ps_trace,"T%0d %0d R 0 %032h %h 0",k,seq,m_rdata[k*32+:32],m_rresp[k*2+:2]);
  end
 end
 reg [63:0] packet[0:11],hre[0:11];reg [71:0] stimulus[0:63];reg [31:0] reply_data;reg [1:0] response;
 always @(posedge clk)begin
  cycle=cycle+1;
  if(mount.island.m_awvalid&&mount.island.m_awready)aw_count=aw_count+1;
  if(mount.island.m_wvalid&&mount.island.m_wready)w_count=w_count+1;
  if(mount.island.m_bvalid&&mount.island.m_bready)b_count=b_count+1;
  if(mount.island.m_arvalid&&mount.island.m_arready)ar_count=ar_count+1;
  if(mount.island.m_rvalid&&mount.island.m_rready)r_count=r_count+1;
  if(mount.island.observer.bank_valid&&!snapshot_saved)begin
   snapshot_saved=1;snapshot_file=$fopen($sformatf("ISQ_FROZEN_%0d.hex",ID),"w");
   for(integer k=0;k<32;k=k+1)$fdisplay(snapshot_file,"%08h",mount.island.observer.bank_words[k*32+:32]);$fclose(snapshot_file);
  end
  if(resetn)$fdisplay(trace,"%0d %016h %02h",cycle,x_txd,x_txc);
  if(mount.island.m_bvalid && mount.island.m_bready)$fdisplay(target_trace,"B %0d %0d %0d %08h %0d",mount.island.mailbox.committed_tag,mount.island.m_window,mount.island.m_awaddr,mount.island.m_wdata,mount.island.m_bresp);
  if(mount.island.m_rvalid && mount.island.m_rready)$fdisplay(target_trace,"R %0d %0d %0d %08h %0d",mount.island.mailbox.committed_tag,mount.island.m_window,mount.island.m_araddr,mount.island.m_rdata,mount.island.m_rresp);
  if(hrt_valid && hrt_ready)begin dma_beats=dma_beats+1;$fdisplay(input_trace,"%0d %016h ff %1h",cycle,hrt_data,hrt_last);end
  if(e_valid && rx_admit)begin
   if(hre_words>=12 || e_keep!=255 || e_last!=(hre_words==11))$fatal(1,"invalid actual HRE geometry");
   hre[hre_words]=e_data;hre_words=hre_words+1;
  end
 end
 task wait_request(input string path);begin
  if(path!=$sformatf("WE_REQ_%0d_%06d.hex",ID,seq))$fatal(1,"probe path contract mismatch");
  wait(ready_serial==seq || probe_stopping);
  if(probe_stopping)$fatal(1,"joint bridge interrupted");
 end endtask
 initial begin
  user_trace=$fopen($sformatf("PS_USER_%0d.tsv",ID),"w");ps_trace=$fopen($sformatf("PS_BUS_%0d.tsv",ID),"w");trace=$fopen($sformatf("JOINT_MAC_%0d.hex",ID),"w");target_trace=$fopen($sformatf("JOINT_TARGET_%0d.tsv",ID),"w");input_trace=0;
  repeat(24)@(negedge clk);rx_resetn=1;repeat(9)@(negedge clk);rf_resetn=1;repeat(7)@(negedge clk);resetn=1;
  repeat(256)@(negedge clk);if(!event_attach_ready || event_fatal || !lifetime_valid)$fatal(1,"joint cold start");
  clock_on=0;file=$fopen($sformatf("WE_READY_%0d",ID),"w");$fclose(file);
  while(!done)begin
   seq=seq+1;wait_request($sformatf("WE_REQ_%0d_%06d.hex",ID,seq));
   file=$fopen($sformatf("WE_REQ_%0d_%06d.hex",ID,seq),"r");scan=$fscanf(file,"%h %h %h %h %h %h %h",reqseq,kind,offset,value,strobe,mode,stalls);$fclose(file);
   if(scan!=7 || reqseq!=seq || ((kind==1 || kind==2 || kind==8 || kind==9) && (offset<0 || offset>4095)))$fatal(1,"joint request identity");clock_on=1;reply_data=0;response=0;
   case(kind)
    1:pbus.read32(TEST_BASE+40'h1000+offset,callback_id,stalls,reply_data,response);
    2:pbus.write32(TEST_BASE+40'h1000+offset,value,callback_id,strobe[3:0],mode,stalls,response);
    8:pbus.read32(TEST_BASE+offset,callback_id,stalls,reply_data,response);
    9:pbus.write32(TEST_BASE+offset,value,callback_id,strobe[3:0],mode,stalls,response);
    6:begin
     if(offset!=job+1 || value<1 || value>64)$fatal(1,"joint input frame identity");job=offset;
     if(input_trace)$fclose(input_trace);input_trace=$fopen($sformatf("JOINT_ACCEPT_%0d_%0d.hex",ID,job),"w");
     file=$fopen($sformatf("JOINT_ATTEMPT_%0d_%0d.hex",ID,job),"w");$fclose(file);
     hre_words=0;rx_admit=1;$readmemh($sformatf("JOINT_RX_%0d_%0d.hex",ID,job),stimulus,0,value-1);
     for(index=0;index<value;index=index+1)begin @(negedge rx_clk);x_rxd=stimulus[index][63:0];x_rxc=stimulus[index][71:64];end
     @(negedge rx_clk);x_rxd=64'h0707070707070707;x_rxc=255;repeat(256)@(negedge clk);rx_admit=0;
     file=$fopen($sformatf("JOINT_HRE_%0d_%0d.hex",ID,job),"w");for(index=0;index<hre_words;index=index+1)$fdisplay(file,"%016h",hre[index]);$fclose(file);
     if(hre_words!=0 && hre_words!=12)$fatal(1,"partial HRE output");reply_data=hre_words;
    end
    3:begin
     if(offset!=job || ID==1 || ID==3)$fatal(1,"joint HRT for wrong job");
     $readmemh($sformatf("JOINT_HRT_%0d_%0d.hex",ID,job),packet);
     if(ID==4)packet[11]=packet[11]^1;
     file=$fopen($sformatf("JOINT_ATTEMPT_%0d_%0d.hex",ID,job),"w");for(index=0;index<12;index=index+1)$fdisplay(file,"%016h",packet[index]);$fclose(file);
     for(index=0;index<12;index=index+1)begin
      @(negedge clk);hrt_data=packet[index];hrt_valid=1;hrt_last=index==11;edges=0;
      do begin @(posedge clk);edges=edges+1;if(ID==4 && event_fatal)break;if(edges>512)$fatal(1,"joint HRT stalled");end while(!hrt_ready);
      @(negedge clk);hrt_valid=0;hrt_last=0;if(ID==4 && event_fatal)break;
     end
     repeat(8)@(negedge clk);reply_data=dma_beats;
    end
    12:begin
     if(ID!=0 || !mount.island.observer.bound_axi || seq_resetn)$fatal(1,"invalid TX event stimulus");
     @(negedge seq_clk);seq_resetn=1;
     @(negedge seq_clk);commit_event=1;@(negedge seq_clk);commit_event=0;release_event=1;
     @(negedge seq_clk);release_event=0;start_event=1;@(negedge seq_clk);start_event=0;complete_event=1;
     @(negedge seq_clk);complete_event=0;repeat(16)@(negedge clk);
    end
    5:begin
     file=$fopen($sformatf("JOINT_COUNTS_%0d.json",ID),"w");
     $fdisplay(file,"{\"case\":%0d,\"jobs\":%0d,\"validated\":%0d,\"rejected\":%0d,\"envelopes\":%0d,\"accepted\":%0d,\"submitted\":%0d,\"serialized\":%0d,\"enqueued\":%0d,\"completed\":%0d,\"dma_beats\":%0d,\"retired\":%0d,\"fatal\":%0d,\"axm_accepted\":%0d,\"axm_aw\":%0d,\"axm_w\":%0d,\"axm_b\":%0d,\"axm_ar\":%0d,\"axm_r\":%0d,\"original_writes\":%0d,\"original_reads\":%0d,\"cp\":%0d,\"bins\":%0d,\"sealed\":%0d}",ID,job,validated,rejected,envelopes,hrt_accepted,hrt_submitted,hrt_serialized,hrt_enqueued,hrt_completed,dma_beats,dut.event_source.retired,event_fatal,mount.island.mailbox.accepted,aw_count,w_count,b_count,ar_count,r_count,original_writes,original_reads,r1,r2,config_sealed);$fclose(file);
     file=$fopen($sformatf("PS_META_%0d.json",ID),"w");$fdisplay(file,"{\"bridge_faults\":%0d,\"ps_irq\":%0d,\"target_resetn\":%0d}",bridge_faults,ps_irq,target_resetn);$fclose(file);done=1;
    end
    default:$fatal(1,"unknown joint operation");
   endcase
   @(negedge clk);clock_on=0;
   file=$fopen($sformatf("WE_REPLY_%0d_%06d.hex",ID,seq),"w");$fdisplay(file,"%08h %08h %08h %08h %08h",seq,offset,response,reply_data,cycle);$fclose(file);
   file=$fopen($sformatf("WE_REPLY_%0d_%06d.ready",ID,seq),"w");$fclose(file);
  end
  if(input_trace)$fclose(input_trace);$fclose(trace);$fclose(target_trace);$fclose(ps_trace);$fclose(user_trace);
 end
endmodule
module ps_island_integrated_tb;
 wire [4:0] done;
 for(genvar j=0;j<5;j=j+1)ps_island_integrated_agent #(.ID(j)) agent_j(.done(done[j]));
 initial begin wait(&done);#100;$display("RESULT PASS ps_island_integrated_tb");$finish;end
endmodule
