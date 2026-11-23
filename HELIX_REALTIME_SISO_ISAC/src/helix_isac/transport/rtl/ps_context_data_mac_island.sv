`timescale 1ns/1ps
// PS39 control + original FFT + one RXR1 + HRT/legacy/RXR owner + one MAC.
// Independent PS/control/RF/UDP/MAC-RX/TX-observer model clocks.
// External legacy Ethernet ports preserve the future ARP/SM insertion seam.
// No deployed SoC/base/firmware/PHY or RF-time qualification is implied.
module ps_context_data_mac_island #(
 parameter BASE_VALID=0,parameter [39:0] BASE_ADDR=0,parameter ALLOW_USER_DROP=0,
 parameter OWNER_BITS=3
)(
 input wire ps_clk,ctrl_clk,ps_resetn,ctrl_resetn,
 input wire [15:0] s_axi_awid,
 input wire [39:0] s_axi_awaddr,
 input wire [7:0] s_axi_awlen,
 input wire [2:0] s_axi_awsize,
 input wire [1:0] s_axi_awburst,
 input wire [0:0] s_axi_awlock,
 input wire [3:0] s_axi_awcache,
 input wire [2:0] s_axi_awprot,
 input wire [15:0] s_axi_awuser,
 input wire [3:0] s_axi_awqos,
 input wire s_axi_awvalid,
 output wire s_axi_awready,
 input wire [127:0] s_axi_wdata,
 input wire [15:0] s_axi_wstrb,
 input wire s_axi_wlast,
 input wire s_axi_wvalid,
 output wire s_axi_wready,
 output wire [15:0] s_axi_bid,
 output wire [1:0] s_axi_bresp,
 output wire s_axi_bvalid,
 input wire s_axi_bready,
 input wire [15:0] s_axi_arid,
 input wire [39:0] s_axi_araddr,
 input wire [7:0] s_axi_arlen,
 input wire [2:0] s_axi_arsize,
 input wire [1:0] s_axi_arburst,
 input wire [0:0] s_axi_arlock,
 input wire [3:0] s_axi_arcache,
 input wire [2:0] s_axi_arprot,
 input wire [15:0] s_axi_aruser,
 input wire [3:0] s_axi_arqos,
 input wire s_axi_arvalid,
 output wire s_axi_arready,
 output wire [15:0] s_axi_rid,
 output wire [127:0] s_axi_rdata,
 output wire [1:0] s_axi_rresp,
 output wire s_axi_rlast,
 output wire s_axi_rvalid,
 input wire s_axi_rready,
 output wire target_resetn,
 input wire cfg_ctrl_resetn,rf_clk,cfg_rf_resetn,axis_resetn,udp_clk,udp_resetn,
 input wire mac_rx_clk,mac_rx_resetn,seq_clk,seq_resetn,data_release_request,global_start,
 input wire rx_bind_valid,input wire [63:0] rx_bind_nonce,
 input wire commit_event,release_event,start_event,complete_event,input wire [31:0] p3_status_rf,
 input wire [31:0] din_re,din_im,input wire din_valid,din_qvalid,din_last,output wire in_re_ready,in_im_ready,
 input wire [511:0] source_context,
 output wire [31:0] context_faults,
 output wire context_pending,context_enqueue,context_retire,core_input_fault,window_source,core_input_active,
 output wire [63:0] context_windows,context_source_starts,context_token_ordinal,
 output wire [31:0] mac_rx_status_faults,output wire mac_rx_status_fault,
 output wire [63:0] mac_rx_bad_frame_count,mac_rx_bad_fcs_count,mac_rx_overflow_count,mac_rx_fifo_bad_count,mac_rx_good_count,
 input wire [63:0] hrt_dma_data,input wire hrt_dma_valid,hrt_dma_last,output wire hrt_dma_ready,
 input wire [63:0] legacy_data,input wire [7:0] legacy_keep,input wire legacy_valid,legacy_last,legacy_user,output wire legacy_ready,
 input wire [63:0] xgmii_rx_data,input wire [7:0] xgmii_rx_ctrl,
 output wire [63:0] xgmii_data,output wire [7:0] xgmii_ctrl,
 input wire session_cancel,e_ready,legacy_rx_ready,
 output wire [63:0] e_data,legacy_rx_data,output wire [7:0] e_keep,legacy_rx_keep,
 output wire e_valid,e_last,legacy_rx_valid,legacy_rx_last,legacy_rx_user,
 output wire [63:0] validated,rejected,envelopes,output wire ingress_fault,
 output wire profile_ready,data_resetn,config_locked,config_sealed,
 output wire capture_running,capture_in_grid,tap_active,
 output wire [63:0] tap_starts,tap_complete,serialized_packets,
 output wire [31:0] bridge_faults,config_faults,session_faults,tap_faults,serializer_faults,owner_faults,event_fatal,
 output wire [191:0] owner_enqueued,owner_completed,output wire [2:0] owner_idle,
 output wire [63:0] hrt_accepted,hrt_submitted,hrt_serialized,
 output wire event_attach_ready,event_irq_udp,irq_ps,lifetime_valid,
 output wire [31:0] lifetime_faults
);
 wire [3:0] f_awaddr,f_araddr,f_wstrb;wire [31:0] f_wdata,f_rdata;
 wire f_awvalid,f_awready,f_wvalid,f_wready,f_bvalid,f_bready,f_arvalid,f_arready,f_rvalid,f_rready;
 wire [1:0] f_bresp,f_rresp;
 wire [11:0] hwe_awaddr,hwe_araddr,u_awaddr,u_araddr;
 wire [31:0] hwe_wdata,hwe_rdata,u_wdata,u_rdata;wire [3:0] hwe_wstrb,u_wstrb;
 wire hwe_awvalid,hwe_awready,hwe_wvalid,hwe_wready,hwe_bvalid,hwe_bready,hwe_arvalid,hwe_arready,hwe_rvalid,hwe_rready;
 wire u_awvalid,u_awready,u_wvalid,u_wready,u_bvalid,u_bready,u_arvalid,u_arready,u_rvalid,u_rready;
 wire [1:0] hwe_bresp,hwe_rresp,u_bresp,u_rresp;
 wire event_irq_ctrl,event_resetn,control_lifetime_resetn;
 wire lifetime_armed,lifetime_fatal;
 legacy_reset_lifetime lifetime(.clk(udp_clk),.udp_resetn(udp_resetn),.rx_resetn(mac_rx_resetn),.rf_resetn(cfg_rf_resetn),
  .armed(lifetime_armed),.faults(lifetime_faults),.fatal(lifetime_fatal),.valid(lifetime_valid));
 legacy_domain_reset_release ctrl_release(.clk(ctrl_clk),.permitn(lifetime_valid && cfg_ctrl_resetn),.resetn(control_lifetime_resetn));
 legacy_domain_reset_release event_release(.clk(udp_clk),.permitn(lifetime_valid && cfg_ctrl_resetn && target_resetn),.resetn(event_resetn));
 xpm_cdc_single #(.DEST_SYNC_FF(3),.SRC_INPUT_REG(0)) irq_cdc(.src_clk(udp_clk),.src_in(event_irq_udp),.dest_clk(ctrl_clk),.dest_out(event_irq_ctrl));
 wire [63:0] rx_payload_data;wire [7:0] rx_payload_keep;wire rx_payload_valid,rx_payload_last,rx_payload_user,rx_payload_ready;
 wire [31:0] source_faults,udp_path_faults;
 wire egress_idle;wire [63:0] egress_completed=owner_completed[128+:64];
 wire source_admission_fault;wire [511:0] frozen_context;
 wire context_event_admission_fault;
 ps_context_control_island #(.BASE_VALID(BASE_VALID),.BASE_ADDR(BASE_ADDR),.ALLOW_USER_DROP(ALLOW_USER_DROP)) control(
  .cfg_ctrl_resetn(control_lifetime_resetn),.rx_resetn(data_resetn),
  .meta_flags(frozen_context[31:0]),.meta_tick(frozen_context[95:32]),.meta_sync_epoch(frozen_context[159:96]),
  .meta_cfo_epoch(frozen_context[223:160]),.meta_cpe_epoch(frozen_context[287:224]),.meta_nco_epoch(frozen_context[351:288]),
  .meta_clock_epoch(frozen_context[415:352]),.meta_tick_num(frozen_context[447:416]),
  .meta_tick_den(frozen_context[479:448]),.meta_tick_domain(frozen_context[511:480]),.*);
 // Same retained asynchronous AXI-Lite converter shape as FCG1, now between
 // ctrl and UDP for HWE. HWE CSR/IRQ/stream no longer assume ctrl==UDP.
 helix_fft_cfg_cc event_bridge(.s_axi_aclk(ctrl_clk),.s_axi_aresetn(target_resetn),
  .s_axi_awaddr(hwe_awaddr),.s_axi_awprot(3'd0),.s_axi_awvalid(hwe_awvalid),.s_axi_awready(hwe_awready),
  .s_axi_wdata(hwe_wdata),.s_axi_wstrb(hwe_wstrb),.s_axi_wvalid(hwe_wvalid),.s_axi_wready(hwe_wready),
  .s_axi_bresp(hwe_bresp),.s_axi_bvalid(hwe_bvalid),.s_axi_bready(hwe_bready),
  .s_axi_araddr(hwe_araddr),.s_axi_arprot(3'd0),.s_axi_arvalid(hwe_arvalid),.s_axi_arready(hwe_arready),
  .s_axi_rdata(hwe_rdata),.s_axi_rresp(hwe_rresp),.s_axi_rvalid(hwe_rvalid),.s_axi_rready(hwe_rready),
  .m_axi_aclk(udp_clk),.m_axi_aresetn(event_resetn),
  .m_axi_awaddr(u_awaddr),.m_axi_awvalid(u_awvalid),.m_axi_awready(u_awready),
  .m_axi_wdata(u_wdata),.m_axi_wstrb(u_wstrb),.m_axi_wvalid(u_wvalid),.m_axi_wready(u_wready),
  .m_axi_bresp(u_bresp),.m_axi_bvalid(u_bvalid),.m_axi_bready(u_bready),
  .m_axi_araddr(u_araddr),.m_axi_arvalid(u_arvalid),.m_axi_arready(u_arready),
  .m_axi_rdata(u_rdata),.m_axi_rresp(u_rresp),.m_axi_rvalid(u_rvalid),.m_axi_rready(u_rready));
 wire rf_resetn=data_resetn,fft_axi_resetn=cfg_rf_resetn,profile_ok=profile_ready;
 wire clk=rf_clk;
 wire [11:0] awaddr={8'd0,f_awaddr},araddr={8'd0,f_araddr};
 wire awvalid=f_awvalid,wvalid=f_wvalid,bready=f_bready,arvalid=f_arvalid,rready=f_rready;
 wire awready,wready,bvalid,arready,rvalid;wire [31:0] wdata=f_wdata;wire [31:0] rdata;wire [3:0] wstrb=f_wstrb;wire [1:0] bresp,rresp;
 // Explicit aliases keep the pinned VHDL instance's port wiring reviewable.
 wire reference_axi_resetn=fft_axi_resetn;
 assign f_awready=awready;assign f_wready=wready;assign f_bvalid=bvalid;assign f_bresp=bresp;
 assign f_arready=arready;assign f_rvalid=rvalid;assign f_rresp=rresp;assign f_rdata=rdata;
 wire [11:0] count_sc;wire [4:0] count_symbol;
 wire fifo_error,marker,rv,iv,rl,il;wire [31:0] re_data,im_data;wire [3:0] rk,ik;
 rx72_guarded_core_wrp reference (
  .observed_trigger_accept(),.observed_first_input(),.observed_window_source(window_source),
  .observed_input_active(core_input_active),.observed_input_fault(core_input_fault),.observed_core_resetn(),
  .observed_fft_input_present(),.observed_fft_input_reset(),.observed_fft_fifo_select(),.observed_fft_direct_valid(),
  .observed_fft_input_re(),.observed_fft_input_im(),
  .GlobalStart(global_start),.countSCOut(count_sc),.countOFDMOut(count_symbol),.fifoErrorOut(fifo_error),.triggerOut(marker),
  .s00_axi_aclk(clk),.s00_axi_aresetn(reference_axi_resetn),.s00_axi_awaddr(awaddr[3:0]),.s00_axi_awprot(3'd0),.s00_axi_awvalid(awvalid),.s00_axi_awready(awready),
  .s00_axi_wdata(wdata),.s00_axi_wstrb(wstrb),.s00_axi_wvalid(wvalid),.s00_axi_wready(wready),.s00_axi_bresp(bresp),.s00_axi_bvalid(bvalid),.s00_axi_bready(bready),
  .s00_axi_araddr(araddr[3:0]),.s00_axi_arprot(3'd0),.s00_axi_arvalid(arvalid),.s00_axi_arready(arready),.s00_axi_rdata(rdata),.s00_axi_rresp(rresp),.s00_axi_rvalid(rvalid),.s00_axi_rready(rready),
  .s00_axis_aclk(clk),.s00_axis_aresetn(rf_resetn),.s00_axis_tready(in_re_ready),.s00_axis_tdata(din_re),.s00_axis_tkeep(4'hf),.s00_axis_tlast(din_last),.s00_axis_tvalid(din_valid),
  .s01_axis_aclk(clk),.s01_axis_aresetn(rf_resetn),.s01_axis_tready(in_im_ready),.s01_axis_tdata(din_im),.s01_axis_tkeep(4'hf),.s01_axis_tlast(din_last),.s01_axis_tvalid(din_qvalid),
  .m00_axis_aclk(clk),.m00_axis_aresetn(rf_resetn),.m00_axis_tvalid(rv),.m00_axis_tdata(re_data),.m00_axis_tkeep(rk),.m00_axis_tlast(rl),.m00_axis_tready(1'b1),
  .m01_axis_aclk(clk),.m01_axis_aresetn(rf_resetn),.m01_axis_tvalid(iv),.m01_axis_tdata(im_data),.m01_axis_tkeep(ik),.m01_axis_tlast(il),.m01_axis_tready(1'b1));
 wire event_fire,event_sof,event_last;wire [63:0] event_data;wire [7:0] event_keep;wire [31:0] tap_source_faults;
 rx72_grid_tap tap(.clk(rf_clk),.resetn(rf_resetn),.enable(1'b1),.profile_ok(profile_ok),
  .re_data(re_data),.im_data(im_data),.re_valid(rv),.im_valid(iv),.re_ready(1'b1),.im_ready(1'b1),
  .re_last(rl),.im_last(il),.re_keep(rk),.im_keep(ik),.count_sc(count_sc),.count_symbol(count_symbol),.marker(marker),.fifo_error(fifo_error),
  .event_fire(event_fire),.event_data(event_data),.event_keep(event_keep),.event_sof(event_sof),.event_last(event_last),
  .source_faults(tap_source_faults),.faults(tap_faults),.observed_starts(tap_starts),.observed_complete(tap_complete),.active(tap_active));
 reg final_fault_level=0;
 wire serializer_fatal,owner_fatal;
 always @(posedge udp_clk)final_fault_level<=final_fault_level || serializer_fatal || owner_fatal || mac_rx_status_fault;
 wire final_fault_rf;
 xpm_cdc_single #(.DEST_SYNC_FF(3),.SRC_INPUT_REG(0),.INIT_SYNC_FF(1)) final_cdc(.src_clk(udp_clk),.src_in(final_fault_level),.dest_clk(rf_clk),.dest_out(final_fault_rf));
 wire [31:0] base_source_faults=tap_source_faults | (core_input_fault ? 32'h08000000:0) |
  (config_faults!=0 ? 32'h20000000:0) | (final_fault_rf ? 32'h40000000:0);
 assign source_faults=base_source_faults | (context_faults!=0 ? 32'h10000000:0);
 assign source_admission_fault=context_event_admission_fault || config_faults!=0 || final_fault_rf;
 wire [31:0] context_latched_faults,context_upstream_faults,context_pending_cycles;
 rx_window_context_admission association(
  .clk(rf_clk),.resetn(axis_resetn),.rf_resetn(rf_resetn),.global_start(global_start),
  .source_window(window_source),.source_active(core_input_active),.output_active(tap_active),
  .all_source_sof(event_fire && event_sof),.event_sof(event_sof),.event_admission_fault(context_event_admission_fault),
  .input_context(source_context),.upstream_faults(base_source_faults),
  .enqueue_accepted(context_enqueue),.retire_accepted(context_retire),.held_context(frozen_context),
  .source_token_ordinal(context_token_ordinal),.source_faults(context_faults),
  .faults(context_latched_faults),.upstream_faults_latched(context_upstream_faults),
  .observed_windows(context_windows),.observed_source_starts(context_source_starts),
  .pending(context_pending),.pending_cycles(context_pending_cycles));
 assign udp_path_faults={owner_faults[15:0],serializer_faults[15:0]} | (mac_rx_status_fault ? 32'h80000000:0);
 wire [63:0] rx_data,c_data,p_data,m_data;wire [7:0] rx_keep,c_keep,p_keep,m_keep;
 wire rx_valid,rx_last,rx_user,rx_ready,c_valid,c_last,c_user,c_ready,p_valid,p_last,p_user,p_ready,m_valid,m_last,m_user,m_ready;
 wire serializer_idle;wire [63:0] serializer_accepted;
 assign egress_idle=serializer_idle && owner_idle[2];
 rxm1_eth_egress #(.DEST_MAC(48'h020000000002),.SOURCE_MAC(48'h020000000001),.SOURCE_IP(32'hc6336402),.DEST_IP(32'hc0000201),.UDP_PORT(10011)) serializer(
  .udp_clk(udp_clk),.udp_resetn(udp_resetn),.s_data(rx_payload_data),.s_keep(rx_payload_keep),.s_valid(rx_payload_valid),.s_last(rx_payload_last),.s_user(rx_payload_user),.s_ready(rx_payload_ready),
  .m_data(rx_data),.m_keep(rx_keep),.m_valid(rx_valid),.m_last(rx_last),.m_user(rx_user),.m_ready(rx_ready),
  .accepted_packets(serializer_accepted),.completed_packets(serialized_packets),.idle(serializer_idle),.faults(serializer_faults),.fatal_level(serializer_fatal));
 wire [31:0] peer_ip,hrt_stream_faults,hrt_protocol_faults;wire [15:0] peer_port,local_port;
 wire hrt_core_ready,permit,control_ser_idle,control_ser_fatal,exhausted;
 wire [63:0] control_ser_accepted;wire mac_bad,mac_over,mac_under;
 assign hrt_dma_ready=hrt_core_ready && permit;
 control_reply_stream #(.PEER_IP(32'hc0000201),.PEER_PORT(42000),.LOCAL_PORT(10000)) unpack(
  .clk(udp_clk),.resetn(event_resetn),.s_data(hrt_dma_data),.s_keep(8'hff),.s_valid(hrt_dma_valid && permit),.s_last(hrt_dma_last),.s_user(1'b0),.s_ready(hrt_core_ready),
  .m_data(p_data),.m_keep(p_keep),.m_valid(p_valid),.m_last(p_last),.m_user(p_user),.m_ready(p_ready),
  .peer_ip(peer_ip),.peer_port(peer_port),.local_port(local_port),.accepted(hrt_accepted),.submitted(hrt_submitted),.faults(hrt_stream_faults),.exhausted(exhausted));
 control_reply_eth_egress #(.DEST_MAC(48'h020000000002),.SOURCE_MAC(48'h020000000001),.SOURCE_IP(32'hc6336402),.DEST_IP(32'hc0000201),.SOURCE_PORT(10000),.DEST_PORT(42000)) control_protocol(
  .udp_clk(udp_clk),.udp_resetn(event_resetn),.s_data(p_data),.s_keep(p_keep),.s_valid(p_valid),.s_last(p_last),.s_user(p_user),.s_ready(p_ready),
  .m_data(c_data),.m_keep(c_keep),.m_valid(c_valid),.m_last(c_last),.m_user(c_user),.m_ready(c_ready),
  .accepted_packets(control_ser_accepted),.completed_packets(hrt_serialized),.idle(control_ser_idle),.faults(hrt_protocol_faults),.fatal_level(control_ser_fatal));
 assign event_attach_ready=owner_idle[0] && lifetime_valid && !mac_rx_status_fault && event_resetn && event_fatal==0 && owner_faults==0 && hrt_stream_faults==0 && hrt_protocol_faults==0;
 hrt_wire_event_csr event_source(.clk(udp_clk),.resetn(event_resetn),.hrt_data(hrt_dma_data),.hrt_keep(8'hff),.hrt_offer(hrt_dma_valid),.hrt_valid(hrt_dma_valid && permit),.hrt_ready(hrt_core_ready),.hrt_last(hrt_dma_last),.hrt_user(1'b0),
  .accepted(hrt_accepted),.submitted(hrt_submitted),.serialized(hrt_serialized),.enqueued(owner_enqueued[0+:64]),.completed(owner_completed[0+:64]),
  .hrt_idle(owner_idle[0]),.source_faults(hrt_stream_faults|hrt_protocol_faults|owner_faults|lifetime_faults|mac_rx_status_faults|{29'd0,mac_bad,mac_over,mac_under}),
  .permit(permit),.irq(event_irq_udp),.fatal(event_fatal),
  .s_awaddr(u_awaddr),.s_awvalid(u_awvalid),.s_awready(u_awready),.s_wdata(u_wdata),.s_wstrb(u_wstrb),.s_wvalid(u_wvalid),.s_wready(u_wready),
  .s_bresp(u_bresp),.s_bvalid(u_bvalid),.s_bready(u_bready),.s_araddr(u_araddr),.s_arvalid(u_arvalid),.s_arready(u_arready),
  .s_rdata(u_rdata),.s_rresp(u_rresp),.s_rvalid(u_rvalid),.s_rready(u_rready));
 wire [2:0] ready;assign c_ready=ready[0];assign legacy_ready=ready[1];assign rx_ready=ready[2];
 wire [1:0] selected_owner;wire [OWNER_BITS:0] pending_frames;
 three_stream_mac_owner #(.OWNER_BITS(OWNER_BITS)) owner(.clk(udp_clk),.resetn(udp_resetn && lifetime_valid),
  .s_data({rx_data,legacy_data,c_data}),.s_keep({rx_keep,legacy_keep,c_keep}),.s_valid({rx_valid,legacy_valid,c_valid}),
  .s_last({rx_last,legacy_last,c_last}),.s_user({rx_user,legacy_user,c_user}),.s_ready(ready),
  .m_data(m_data),.m_keep(m_keep),.m_valid(m_valid),.m_last(m_last),.m_user(m_user),.m_ready(m_ready),
  .xgmii_data(xgmii_data),.xgmii_ctrl(xgmii_ctrl),.mac_bad_frame(mac_bad),.mac_overflow(mac_over),.mac_underflow(mac_under),
  .enqueued(owner_enqueued),.completed(owner_completed),.idle(owner_idle),.faults(owner_faults),.fatal_level(owner_fatal),.selected_owner(selected_owner),.pending_frames(pending_frames));
 wire rx_bad_frame,rx_bad_fcs,rx_overflow,rx_fifo_bad,rx_fifo_good;
 wire [63:0] raw_data;wire [7:0] raw_keep;wire raw_valid,raw_last,raw_user,raw_ready;
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) mac(
  .rx_clk(mac_rx_clk),.rx_rst(!mac_rx_resetn),.tx_clk(udp_clk),.tx_rst(!udp_resetn),.logic_clk(udp_clk),.logic_rst(!udp_resetn),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(m_data),.tx_axis_tkeep(m_keep),.tx_axis_tvalid(m_valid),.tx_axis_tready(m_ready),.tx_axis_tlast(m_last),.tx_axis_tuser(m_user),
  .rx_axis_tdata(raw_data),.rx_axis_tkeep(raw_keep),.rx_axis_tvalid(raw_valid),.rx_axis_tready(raw_ready),.rx_axis_tlast(raw_last),.rx_axis_tuser(raw_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.xgmii_rxd(xgmii_rx_data),.xgmii_rxc(xgmii_rx_ctrl),.xgmii_txd(xgmii_data),.xgmii_txc(xgmii_ctrl),
  .tx_error_underflow(mac_under),.tx_fifo_overflow(mac_over),.tx_fifo_bad_frame(mac_bad),
  .rx_error_bad_frame(rx_bad_frame),.rx_error_bad_fcs(rx_bad_fcs),.rx_fifo_overflow(rx_overflow),
  .rx_fifo_bad_frame(rx_fifo_bad),.rx_fifo_good_frame(rx_fifo_good),
  .ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 // All status ports already belong to the MAC logic (udp_clk) domain.
 // Counters are event-port counts, not unique failed frames or RF CRC counts.
 mac_rx_status_guard rx_status(.clk(udp_clk),.resetn(udp_resetn),.valid_lifetime(lifetime_valid),
  .bad_frame(rx_bad_frame),.bad_fcs(rx_bad_fcs),.overflow(rx_overflow),.fifo_bad(rx_fifo_bad),.fifo_good(rx_fifo_good),
  .bad_frame_count(mac_rx_bad_frame_count),.bad_fcs_count(mac_rx_bad_fcs_count),.overflow_count(mac_rx_overflow_count),
  .fifo_bad_count(mac_rx_fifo_bad_count),.good_count(mac_rx_good_count),.faults(mac_rx_status_faults),.source_fault(mac_rx_status_fault));
 shared_control_rx #(.LOCAL_MAC(48'h020000000001),.LOCAL_IP(32'hc6336402),.PEER_IP(32'hc0000201),.LOCAL_PORT(10000),.PEER_PORT(42000)) ingress(
  .clk(udp_clk),.resetn(udp_resetn),.session_cancel(session_cancel || mac_rx_status_fault),.s_data(raw_data),.s_keep(raw_keep),.s_valid(raw_valid),.s_ready(raw_ready),.s_last(raw_last),.s_user(raw_user),
  .legacy_data(legacy_rx_data),.legacy_keep(legacy_rx_keep),.legacy_valid(legacy_rx_valid),.legacy_last(legacy_rx_last),.legacy_user(legacy_rx_user),.legacy_ready(legacy_rx_ready),
  .m_data(e_data),.m_keep(e_keep),.m_valid(e_valid),.m_last(e_last),.m_ready(e_ready),.validated(validated),.rejected(rejected),.envelopes(envelopes),.fault(ingress_fault));
endmodule
