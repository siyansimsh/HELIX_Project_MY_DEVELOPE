`timescale 1ns/1fs
// Fresh RXR1/RXS1/serializer/owner/original-MAC simulation on saved synthetic
// FFT output words. No FFT rerun or RF. Legacy frames are constructed traffic.
module rxr1_mac_tb;
 localparam [63:0] NONCE=64'h123456789abcdef0;
 reg rf_clk=0,udp_clk=0,ctrl_clk=0;
 always #2.034505208 rf_clk=~rf_clk;always #3.2 udp_clk=~udp_clk;always #5.3 ctrl_clk=~ctrl_clk;
 reg rf_resetn=0,axis_resetn=0,udp_resetn=0,axi_resetn=0,bind_valid=1;
 wire [63:0] bind_nonce=NONCE;reg event_fire=0,event_sof=0,event_last=0;
 reg [63:0] event_data=0;wire [7:0] event_keep=255;wire [31:0] source_faults=0;
 wire [11:0] s_awaddr,s_araddr;wire [31:0] s_wdata,s_rdata;wire [3:0] s_wstrb;
 wire s_awvalid,s_awready,s_wvalid,s_wready,s_bvalid,s_bready,s_arvalid,s_arready,s_rvalid,s_rready;wire [1:0] s_bresp,s_rresp;
 isq_register_bfm bus(.axi_clk(ctrl_clk),.*);
 reg [63:0] legacy_data=0;reg [7:0] legacy_keep=255;reg legacy_valid=0,legacy_last=0,legacy_user=0;
 wire legacy_ready;
 wire [63:0] m_data,xgmii_data,serialized_packets,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed;
 wire [7:0] m_keep,xgmii_ctrl;wire m_valid,m_last,m_user,m_ready,mac_rx_idle;
 wire capture_running,capture_in_grid;wire [31:0] session_faults,serializer_faults,mac_faults;
 wire mac_bad_frame,mac_overflow,mac_underflow,mac_good_frame;
 rxr1_mac_path_candidate #(.OWNER_BITS(2)) dut(.*);
 eth_mac_10g_fifo #(.ENABLE_PADDING(1),.ENABLE_DIC(1),.MIN_FRAME_LENGTH(64),.TX_FIFO_DEPTH(9000),.TX_FRAME_FIFO(1),.RX_FIFO_DEPTH(9000),.RX_FRAME_FIFO(1)) mac(
  .rx_clk(udp_clk),.rx_rst(!udp_resetn),.tx_clk(udp_clk),.tx_rst(!udp_resetn),.logic_clk(udp_clk),.logic_rst(!udp_resetn),.ptp_sample_clk(1'b0),
  .tx_axis_tdata(m_data),.tx_axis_tkeep(m_keep),.tx_axis_tvalid(m_valid),.tx_axis_tready(m_ready),.tx_axis_tlast(m_last),.tx_axis_tuser(m_user),
  .m_axis_tx_ptp_ts_ready(1'b1),.rx_axis_tready(1'b1),.xgmii_rxd(64'h0707070707070707),.xgmii_rxc(8'hff),.xgmii_txd(xgmii_data),.xgmii_txc(xgmii_ctrl),
  .tx_error_underflow(mac_underflow),.tx_fifo_overflow(mac_overflow),.tx_fifo_bad_frame(mac_bad_frame),.tx_fifo_good_frame(mac_good_frame),
  .ptp_ts_96(96'd0),.ptp_ts_step(1'b0),.ifg_delay(8'd12));
 reg [63:0] source_words[0:12179];reg done=0,failed=0;
 integer cycle=0,accept_file,wire_file,bank_file,event_file,source_file,legacy_file,n,j;
 integer rx_axis_frames=0,legacy_axis_frames=0,good_frames=0,bad_frames=0,overflow_frames=0,selected_words=0,wire_frames=0;
 integer last_rx_axis_cycle=0,last_rx_term_cycle=0,early_cycle=0,early_complete=0,early_bank=0;
 reg held=0;reg [73:0] held_word;reg held_owner;
 reg [1023:0] raw_bank;
 task check(input ok,input string why);begin if(ok!==1'b1)begin failed=1;$fatal(1,"RXR1 MAC: %s",why);end end endtask
 initial begin
  $readmemh("GRID_INPUT.hex",source_words);
  accept_file=$fopen("OWNER_ACCEPT.hex","w");wire_file=$fopen("OWNER_XGMII.hex","w");bank_file=$fopen("OWNER_BANK_EVENTS.txt","w");
  event_file=$fopen("OWNER_COMPLETIONS.txt","w");source_file=$fopen("OWNER_RX_ETH.hex","w");legacy_file=$fopen("OWNER_LEGACY_ETH.hex","w");
 end
 always @(posedge rf_clk)if(dut.receiver.session.selected_fire)selected_words=selected_words+1;
 always @(posedge dut.receiver.session.bank_valid)
  $fdisplay(bank_file,"%0t %0d %0d %0d %0d",$time,dut.receiver.session.bank_words[8*32+:64],dut.receiver.session.bank_words[22*32+:64],mac_rx_completed,cycle);
 always @(posedge udp_clk)begin
  cycle=cycle+1;
  if(udp_resetn)begin
   check(!$isunknown({xgmii_data,xgmii_ctrl}),"unknown XGMII");
   $fdisplay(wire_file,"%0d %016h %02h",cycle,xgmii_data,xgmii_ctrl);
   $fdisplay(event_file,"%0d %0d %0d %0d %0d %08h",cycle,mac_rx_enqueued,mac_rx_completed,mac_legacy_completed,dut.boundary.pending_frames,mac_faults);
   if(held && mac_faults==0)check(m_valid && {m_user,m_last,m_keep,m_data}===held_word && dut.boundary.selected_owner==held_owner,"unstable whole-frame grant under stall");
   held=m_valid && !m_ready;held_word={m_user,m_last,m_keep,m_data};held_owner=dut.boundary.selected_owner;
   if(mac_good_frame)good_frames=good_frames+1;if(mac_bad_frame)bad_frames=bad_frames+1;if(mac_overflow)overflow_frames=overflow_frames+1;
   if(m_valid && m_ready)begin
    $fdisplay(accept_file,"%0d %0d %016h %02h %1h %1h",cycle,dut.boundary.selected_owner,m_data,m_keep,m_last,m_user);
    if(m_last)begin
     if(dut.boundary.selected_owner)begin rx_axis_frames=rx_axis_frames+1;last_rx_axis_cycle=cycle;end
     else legacy_axis_frames=legacy_axis_frames+1;
    end
   end
   if(dut.rx_valid && dut.rx_ready)$fdisplay(source_file,"%016h %02h %1h %1h",dut.rx_data,dut.rx_keep,dut.rx_last,dut.rx_user);
   if(legacy_valid && legacy_ready)$fdisplay(legacy_file,"%016h %02h %1h %1h",legacy_data,legacy_keep,legacy_last,legacy_user);
   for(j=0;j<8;j=j+1)if(xgmii_ctrl[j] && xgmii_data[j*8+:8]==8'hfd)begin
    wire_frames=wire_frames+1;if(dut.boundary.owners[dut.boundary.rd])last_rx_term_cycle=cycle;
   end
  end
 end
 task automatic write(input [11:0] address,input [31:0] value);
  reg [1:0] resp;begin bus.write_reg(address,value,15,cycle%3,2,resp);check(resp==0,"control write");end
 endtask
 task automatic read(input [11:0] address,output [31:0] value);
  reg [1:0] resp;begin bus.read_reg(address,2,value,resp);check(resp==0,"control read");end
 endtask
 task automatic issue(input [31:0] op,input [63:0] cookie,ticket=0);
  reg [31:0] state;integer k;
  begin
   k=0;read(8,state);while(!(state&1))begin read(8,state);k=k+1;check(k<10000 && !(state&4),"command ready");end
   write('h10,cookie[31:0]);write('h14,cookie[63:32]);write('h18,NONCE[31:0]);write('h1c,NONCE[63:32]);
   write('h20,ticket[31:0]);write('h24,ticket[63:32]);write('h28,op);
  end
 endtask
 task automatic bank(input string filename,input [63:0] cookie,input healthy=1);
  reg [31:0] state,value;integer k,file,i;
  begin
   k=0;read(8,state);while(!(state&2))begin read(8,state);k=k+1;check(k<200000 && !(state&4),"bank ready");end
   raw_bank=0;file=$fopen(filename,"w");for(i=0;i<32;i=i+1)begin read('h100+4*i,value);raw_bank[i*32+:32]=value;$fdisplay(file,"%08h",value);end $fclose(file);
   check(raw_bank[8*32+:64]==cookie && raw_bank[4*32+:64]==NONCE,"bank identity");
   if(healthy)check(!raw_bank[3*32+6] && raw_bank[24*32+:160]==0,"healthy bank has fault");
  end
 endtask
 task automatic release_bank(input [63:0] cookie);
  begin write('h10,cookie[31:0]);write('h14,cookie[63:32]);write('h28,5);end
 endtask
 task automatic grid;
  integer i;begin for(i=0;i<12180;i=i+1)begin
   @(negedge rf_clk);event_fire=1;event_data=source_words[i];event_sof=i==0;event_last=i==12179;
   @(negedge rf_clk);event_fire=0;event_sof=0;event_last=0;repeat(6)@(negedge rf_clk);
  end end
 endtask
 task automatic legacy_frame(input integer index,input bad=0);
  integer i,k;begin for(i=0;i<8;i=i+1)begin
   @(negedge udp_clk);legacy_valid=1;legacy_data=64'h1111000000000000+(index<<8)+i;legacy_last=i==7;legacy_user=bad && i==7;
   k=0;@(posedge udp_clk);while(!legacy_ready)begin @(posedge udp_clk);k=k+1;check(k<100000,"legacy ready deadline");end
  end
   @(negedge udp_clk);legacy_valid=0;legacy_last=0;legacy_user=0;
  end
 endtask
 initial begin
  repeat(32)@(negedge udp_clk);bind_valid=0;axis_resetn=1;udp_resetn=1;axi_resetn=1;rf_resetn=1;repeat(32)@(negedge udp_clk);
  issue(1,1);bank("OWNER_PREPARE_01.hex",1);check(raw_bank[3*32+:32]==32'h33,"prepare flags");release_bank(1);
  issue(2,2,1);bank("OWNER_START_02.hex",2);release_bank(2);
  fork
   grid();
   begin repeat(1000)@(negedge rf_clk);issue(3,3);bank("OWNER_STOP_03.hex",3);
    check(raw_bank[3*32+:32]==32'h131 && raw_bank[22*32+:64]==12 && mac_rx_completed==12,"STOP did not include MAC completion");release_bank(3);end
   begin wait(serialized_packets==12);@(negedge udp_clk);
    early_cycle=cycle;early_complete=mac_rx_completed;early_bank=dut.receiver.session.bank_valid;
    check(mac_rx_completed<12 && !dut.receiver.session.bank_valid && !mac_rx_idle,"serializer LAST falsely completed RXR1 STOP");
   end
   begin wait(dut.rx_valid);for(n=0;n<24;n=n+1)begin legacy_frame(n);repeat(2000)@(negedge udp_clk);end end
  join
  check(selected_words==12180 && mac_legacy_completed==24 && mac_faults==0,"first window ownership denominator");
  $display("PASS rxr1_stop_waits_actual_mac_term_with_legacy_frames");
  issue(1,4);bank("OWNER_PREPARE_04.hex",4);check(raw_bank[10*32+:64]==2,"resume sequence");release_bank(4);
  issue(2,5,4);bank("OWNER_START_05.hex",5);release_bank(5);
  fork
   grid();
   begin repeat(1000)@(negedge rf_clk);issue(3,6);bank("OWNER_STOP_06.hex",6);
    check(raw_bank[22*32+:64]==24 && raw_bank[3*32+:32]==32'h131,"second MAC drain");release_bank(6);end
  join
  check(selected_words==24360 && mac_rx_completed==24 && mac_legacy_completed==24 && mac_rx_idle && !session_faults && !serializer_faults && !mac_faults,"second window counters");
  $display("PASS rxr1_same_instance_resume_retains_wire_owner_counts");
  legacy_frame(24,1);repeat(100)@(negedge udp_clk);
  check(mac_faults!=0 && bad_frames==1 && overflow_frames==0 && !mac_underflow,"actual MAC bad frame did not fence ownership");
  check(mac_rx_completed==24 && mac_legacy_completed==24 && !mac_rx_idle && !legacy_ready && !dut.rx_ready && wire_frames==48,"bad frame changed healthy prefix");
  issue(4,7);bank("OWNER_FATAL_07.hex",7,0);check(raw_bank[3*32+6] && !raw_bank[3*32+5] && raw_bank[27*32+:32]!=0,"MAC fatal did not reach RXR1 frozen bank");
  n=$fopen("OWNER_COUNTS.json","w");
  $fdisplay(n,"{\"rx_axis_frames\":%0d,\"legacy_axis_frames\":%0d,\"wire_frames\":%0d,\"rx_completed\":%0d,\"legacy_completed\":%0d,\"selected_words\":%0d,\"good_frames\":%0d,\"bad_frames\":%0d,\"overflow_frames\":%0d,\"early_cycle\":%0d,\"early_completed\":%0d,\"early_bank\":%0d,\"last_rx_axis_cycle\":%0d,\"last_rx_term_cycle\":%0d,\"mac_faults\":%0d}",rx_axis_frames,legacy_axis_frames,wire_frames,mac_rx_completed,mac_legacy_completed,selected_words,good_frames,bad_frames,overflow_frames,early_cycle,early_complete,early_bank,last_rx_axis_cycle,last_rx_term_cycle,mac_faults);$fclose(n);
  $fclose(accept_file);$fclose(wire_file);$fclose(bank_file);$fclose(event_file);$fclose(source_file);$fclose(legacy_file);
  n=$fopen("OWNER_DEADLINES.json","w");
  $fdisplay(n,"{\"frame_limit\":%0d,\"wire_limit\":%0d}",dut.boundary.FRAME_DEADLINE_CYCLES,dut.boundary.WIRE_DEADLINE_CYCLES);$fclose(n);
  done=1;$display("PASS rxr1_actual_mac_drop_preserves_prefix_and_exports_fatal");$display("RESULT PASS rxr1_mac_tb");$finish;
 end
 initial begin #3000000;check(0,"bounded RXR1 MAC simulation deadline");end
endmodule
