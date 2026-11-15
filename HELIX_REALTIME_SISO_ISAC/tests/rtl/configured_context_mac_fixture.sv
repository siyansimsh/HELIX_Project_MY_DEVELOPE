`timescale 1ns/1fs
module configured_context_mac_fixture #(parameter ID=0);
 localparam [63:0] NONCE=64'h123456789abcdef0;
 localparam [31:0] CFG_CP=176|(144<<9)|(14<<18),CFG_BINS=153|(1894<<12);
 reg rf_clk=0,udp_clk=0,ctrl_clk=0;
 always #2.034505208 rf_clk=~rf_clk;always #3.2 udp_clk=~udp_clk;always #5 ctrl_clk=~ctrl_clk;
 reg data_release_request=0,axis_resetn=0,udp_resetn=0,axi_resetn=0,cfg_ctrl_resetn=0,cfg_rf_resetn=0,bind_valid=1,global_start=1;
 wire profile_ready,data_resetn,config_locked,config_sealed;wire [31:0] config_faults;
 reg [63:0] bind_nonce=NONCE;reg [31:0] din_re=0,din_im=0;reg din_valid=0,din_last=0;
 wire in_re_ready,in_im_ready;
 wire din_qvalid=din_valid;
 reg [511:0] source_context;
 wire [31:0] context_faults;
 wire context_pending,context_enqueue,context_retire,core_input_fault,window_source,core_input_active;
 wire [63:0] context_windows,context_source_starts,context_token_ordinal;
 wire [11:0] c_awaddr,c_araddr;wire [31:0] c_wdata,c_rdata;wire [3:0] c_wstrb;
 wire c_awvalid,c_awready,c_wvalid,c_wready,c_bvalid,c_bready,c_arvalid,c_arready,c_rvalid,c_rready;wire [1:0] c_bresp,c_rresp;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) cfg(.axi_clk(ctrl_clk),.s_awaddr(c_awaddr),.s_awvalid(c_awvalid),.s_awready(c_awready),.s_wdata(c_wdata),.s_wstrb(c_wstrb),
  .s_wvalid(c_wvalid),.s_wready(c_wready),.s_bresp(c_bresp),.s_bvalid(c_bvalid),.s_bready(c_bready),.s_araddr(c_araddr),.s_arvalid(c_arvalid),
  .s_arready(c_arready),.s_rdata(c_rdata),.s_rresp(c_rresp),.s_rvalid(c_rvalid),.s_rready(c_rready));
 isq_register_bfm bus(.axi_clk(ctrl_clk),.*);
 // Nondefault TEST-NET tuple proves endpoint propagation; no actual NIC selected.
 wire [63:0] m_data,tap_starts,tap_complete,xgmii_data,serialized_packets,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed;
 wire [7:0] m_keep,xgmii_ctrl;wire m_valid,m_last,m_user,mac_rx_idle;
 wire capture_running,capture_in_grid,tap_active;wire [31:0] tap_faults,session_faults,egress_faults,mac_faults;
 reg [63:0] legacy_data=0;reg [7:0] legacy_keep=255;reg legacy_valid=0,legacy_last=0,legacy_user=0;wire legacy_ready;
 wire mac_bad_frame,mac_overflow,mac_underflow,mac_good_frame,mac_axis_ready;
 integer phase=0,cycles=0,udp_cycles=0,ref_phase=0,ref_count=0,input_count=0,selected_words=0,wire_packets=0,wire_stalls=0;
 integer legacy_packets=0,wire_frames=0,good_frames=0,bad_frames=0,overflow_frames=0,j;
 // Deliberately schema-valid TB assertions, including a tick above 2^53.
 // They do not represent an ADC sample clock or coherent RF phase.
 always @* begin
  source_context=0;
  source_context[31:0]=1;
  source_context[95:32]=64'h0020000000000000+cycles;
  source_context[415:352]=1;
  source_context[447:416]=1000000;
  source_context[479:448]=1;
  source_context[511:480]=1;
 end
 integer context_file,context_counts_file;
 initial context_file=$fopen("CONTEXT_EVENTS.hex","w");
 always @(posedge rf_clk)begin
  if(context_enqueue)$fdisplay(context_file,"W %0d %0d %0d %0128h",phase,cycles,context_windows+1,source_context);
  if(context_retire)$fdisplay(context_file,"S %0d %0d %0d %0128h",phase,cycles,context_token_ordinal,dut.path.frozen_context);
 end
 reg hold_final=0;integer final_target=0;
 wire final_blocked=hold_final && m_valid && m_last && dut.path.network.boundary.selected_owner && mac_rx_enqueued+1==final_target;
 wire m_ready=mac_axis_ready && !final_blocked;
 rx72_configured_context_mac_candidate #(.DEST_MAC(48'h02aabbccdd02),.SOURCE_MAC(48'h02aabbccdd01),
  .SOURCE_IP(32'hc000020a),.DEST_IP(32'hc6336414),.UDP_PORT(16'd10011),.OWNER_BITS(2)) dut(.*);
 // A constructed final-beat gate delays LAST admission, without forcing any
 // original MAC/FIFO internal state. TERM is observed on the actual MAC output.
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) mac(
  .rx_clk(udp_clk),.rx_rst(!udp_resetn),.tx_clk(udp_clk),.tx_rst(!udp_resetn),.logic_clk(udp_clk),.logic_rst(!udp_resetn),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(m_data),.tx_axis_tkeep(m_keep),.tx_axis_tvalid(m_valid && !final_blocked),.tx_axis_tready(mac_axis_ready),.tx_axis_tlast(m_last),.tx_axis_tuser(m_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.rx_axis_tready(1'b1),.xgmii_rxd(64'h0707070707070707),.xgmii_rxc(8'hff),.xgmii_txd(xgmii_data),.xgmii_txc(xgmii_ctrl),
  .tx_error_underflow(mac_underflow),.tx_fifo_overflow(mac_overflow),.tx_fifo_bad_frame(mac_bad_frame),.tx_fifo_good_frame(mac_good_frame),
  .ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 integer ref_file,input_file,eth_file,rxm_file,accept_file,wire_file,bank_file,event_file,legacy_file;reg failed=0;
 reg held=0;reg [73:0] held_word;reg held_owner;
 initial begin
  ref_file=$fopen($sformatf("FULL_REF_%0d.hex",ID),"w");input_file=$fopen($sformatf("FULL_INPUT_%0d.hex",ID),"w");
  eth_file=$fopen($sformatf("FULL_ETH_%0d.hex",ID),"w");rxm_file=$fopen($sformatf("FULL_RXM_%0d.hex",ID),"w");
  accept_file=$fopen("OWNER_ACCEPT.hex","w");wire_file=$fopen("OWNER_XGMII.hex","w");bank_file=$fopen("OWNER_BANK_EVENTS.txt","w");
  event_file=$fopen("OWNER_COMPLETIONS.txt","w");legacy_file=$fopen("OWNER_LEGACY_ETH.hex","w");
 end
 task check(input ok,input string reason);begin if(ok!==1'b1)begin failed=1;$fatal(1,"configured MAC phase=%0d: %s",phase,reason);end end endtask
 always @(posedge rf_clk)begin
  cycles=cycles+1;
  if(data_resetn && din_valid)begin
   check(in_re_ready && in_im_ready,"reference input ready");input_count=input_count+1;
   $fdisplay(input_file,"%0d %0d %08h %08h %1h",phase,cycles,din_re,din_im,din_last);
  end
  if(data_resetn && dut.path.event_fire)begin
   check(dut.path.count_sc==ref_phase%870+1 && dut.path.count_symbol==(ref_phase/870)%14+1,"source coordinates");
   $fdisplay(ref_file,"%0d %0d %0d %0d %016h %1h %1h %1h",phase,cycles,dut.path.count_sc,dut.path.count_symbol,dut.path.event_data,dut.path.event_last,dut.path.event_sof,dut.path.network.receiver.session.selected_fire);
   ref_phase=ref_phase+1;ref_count=ref_count+1;
  end
  if(dut.path.network.receiver.session.selected_fire)selected_words=selected_words+1;
 end
 always @(posedge dut.path.network.receiver.session.bank_valid)
  $fdisplay(bank_file,"%0t %0d %0d %0d %0d",$time,dut.path.network.receiver.session.bank_words[8*32+:64],dut.path.network.receiver.session.bank_words[22*32+:64],mac_rx_completed,udp_cycles);
 always @(posedge udp_clk)begin
  udp_cycles=udp_cycles+1;
  if(udp_resetn)begin
   check(!$isunknown({xgmii_data,xgmii_ctrl}),"unknown XGMII");
   $fdisplay(wire_file,"%0d %016h %02h",udp_cycles,xgmii_data,xgmii_ctrl);
   $fdisplay(event_file,"%0d %0d %0d %0d %0d %08h",udp_cycles,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed,dut.path.network.boundary.pending_frames,mac_faults);
   if(held && mac_faults==0)check(m_valid && {m_user,m_last,m_keep,m_data}===held_word && dut.path.network.boundary.selected_owner==held_owner,"unstable Ethernet grant under backpressure");
   held=m_valid && !m_ready;held_word={m_user,m_last,m_keep,m_data};held_owner=dut.path.network.boundary.selected_owner;
   if(held)wire_stalls=wire_stalls+1;
   if(mac_good_frame)good_frames=good_frames+1;if(mac_bad_frame)bad_frames=bad_frames+1;if(mac_overflow)overflow_frames=overflow_frames+1;
   if(dut.path.network.payload_valid && dut.path.network.payload_ready)
    $fdisplay(rxm_file,"%0d %016h %1h",phase,dut.path.network.payload_data,dut.path.network.payload_last);
   if(dut.path.network.rx_valid && dut.path.network.rx_ready)
    $fdisplay(eth_file,"%0d %016h %02h %1h %1h",phase,dut.path.network.rx_data,dut.path.network.rx_keep,dut.path.network.rx_last,dut.path.network.rx_user);
   if(legacy_valid && legacy_ready)$fdisplay(legacy_file,"%016h %02h %1h %1h",legacy_data,legacy_keep,legacy_last,legacy_user);
   if(m_valid && m_ready)begin
    $fdisplay(accept_file,"%0d %0d %016h %02h %1h %1h",udp_cycles,dut.path.network.boundary.selected_owner,m_data,m_keep,m_last,m_user);
    if(m_last)begin if(dut.path.network.boundary.selected_owner)wire_packets=wire_packets+1;else legacy_packets=legacy_packets+1;end
   end
   for(j=0;j<8;j=j+1)if(xgmii_ctrl[j] && xgmii_data[j*8+:8]==8'hfd)wire_frames=wire_frames+1;
  end
 end
 task automatic legacy_frame(input integer index,input bad=0);
  integer i,k;begin for(i=0;i<8;i=i+1)begin
   @(negedge udp_clk);legacy_valid=1;legacy_data=64'h1111000000000000+(index<<8)+i;legacy_last=i==7;legacy_user=bad && i==7;
   k=0;@(posedge udp_clk);while(!legacy_ready)begin @(posedge udp_clk);k=k+1;check(k<100000,"legacy ready deadline");end
  end
   @(negedge udp_clk);legacy_valid=0;legacy_last=0;legacy_user=0;
  end
 endtask
 task boot;
  reg [31:0] value;reg [1:0] resp;
  begin
   repeat(16)@(negedge rf_clk);bind_valid=0;axis_resetn=1;udp_resetn=1;axi_resetn=1;cfg_ctrl_resetn=1;cfg_rf_resetn=1;
   repeat(16)@(negedge rf_clk);
   cfg.write_reg(0,CFG_CP,15,1,2,resp);check(resp==0,"FFT config0 B");
   cfg.write_reg(4,CFG_BINS,15,2,2,resp);check(resp==0,"FFT config1 B");
   cfg.read_reg(0,3,value,resp);check(resp==0 && value==CFG_CP,"FFT config0 readback");
   cfg.read_reg(4,3,value,resp);check(resp==0 && value==CFG_BINS,"FFT config1 readback");
   check(!profile_ready && !data_resetn,"data released before SEAL");
   cfg.write_reg(8,1,15,0,8,resp);check(resp==0 && profile_ready && config_sealed && config_locked,"SEAL actual readback");
   check(!data_resetn,"data released without external request");data_release_request=1;
   repeat(16)@(negedge rf_clk);check(data_resetn && config_faults==0,"configured reset release");
  end
 endtask
 task automatic write(input [11:0] address,input [31:0] value);
  reg [1:0] response;begin bus.write_reg(address,value,15,cycles%3,2,response);check(response==0,"control write response");end
 endtask
 task automatic read(input [11:0] address,output [31:0] value);
  reg [1:0] response;begin bus.read_reg(address,2,value,response);check(response==0,"control read response");end
 endtask
 task automatic cookie(input [63:0] value);begin write('h10,value[31:0]);write('h14,value[63:32]);end endtask
 task automatic issue(input [31:0] op,input [63:0] command_cookie,ticket=0);
  reg [31:0] state;integer n;
  begin n=0;read(8,state);while(!(state&1))begin read(8,state);n=n+1;check(n<10000 && !(state&4),"command ready deadline/fault");end
   cookie(command_cookie);write('h18,NONCE[31:0]);write('h1c,NONCE[63:32]);write('h20,ticket[31:0]);write('h24,ticket[63:32]);write('h28,op);
  end
 endtask
 task automatic bank(input string name,input [63:0] expected_cookie,input healthy=1);
  reg [31:0] state,value;reg [1023:0] raw;integer n,file,j;
  begin n=0;read(8,state);while(!(state&2))begin read(8,state);n=n+1;check(n<200000 && !(state&4),"bank deadline/control fault");end
   raw=0;file=$fopen(name,"w");for(j=0;j<32;j=j+1)begin read('h100+4*j,value);raw[j*32+:32]=value;$fdisplay(file,"%08h",value);end $fclose(file);
   check(raw[8*32+:64]==expected_cookie && raw[4*32+:64]==NONCE,"bank identity");
   if(healthy)check(!raw[3*32+6] && raw[24*32+:160]==0,"healthy bank contains fault");
  end
 endtask
 task automatic release_bank(input [63:0] value);begin cookie(value);write('h28,5);end endtask
 function automatic [31:0] sample_re(input integer index,p,input first);
  reg [15:0] a,b;begin a=(index*13+p*5000)&16'hfffe;b=(index*7+p*7777+100)&16'hfffe;sample_re={b[15:1],first,a[15:1],first};end
 endfunction
 function automatic [31:0] sample_im(input integer index,p);
  reg [15:0] a,b;begin a=index*19+p*10000+9;b=index*23+p*1234+88;sample_im={b,a};end
 endfunction
 task automatic input_slots(input integer p,slots);
  integer sent,k;
  begin sent=0;k=0;
   while(sent<slots*15360)begin
    @(negedge rf_clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;
    if((k+p)%8==0)begin din_valid=1;din_re=sample_re(sent,p,sent%15360==0);din_im=sample_im(sent,p);din_last=sent%15360==15359;sent=sent+1;end
    k=k+1;
   end
   @(negedge rf_clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;
  end
 endtask
 task finish;
  begin
   context_counts_file=$fopen("CONTEXT_COUNTS.json","w");
   $fdisplay(context_counts_file,"{\"windows\":%0d,\"retired\":%0d,\"pending\":%0d,\"faults\":%0d,\"input_fault\":%0d}",context_windows,context_source_starts,context_pending,context_faults,core_input_fault);
   $fclose(context_counts_file);$fclose(context_file);
   $fclose(ref_file);$fclose(input_file);$fclose(eth_file);$fclose(rxm_file);$fclose(accept_file);$fclose(wire_file);$fclose(bank_file);$fclose(event_file);$fclose(legacy_file);end
 endtask
endmodule
