`timescale 1ns/1ps
// Actual retained C drives every PS callback and HRT; DMA/cache and FFT source are models.
module ps_context_native_tb;
 reg  ps_clk;
 reg  ctrl_clk;
 reg  ps_resetn;
 reg  ctrl_resetn;
 wire [15:0] s_axi_awid;
 wire [39:0] s_axi_awaddr;
 wire [7:0] s_axi_awlen;
 wire [2:0] s_axi_awsize;
 wire [1:0] s_axi_awburst;
 wire [0:0] s_axi_awlock;
 wire [3:0] s_axi_awcache;
 wire [2:0] s_axi_awprot;
 reg [15:0] s_axi_awuser;
 wire [3:0] s_axi_awqos;
 wire  s_axi_awvalid;
 wire  s_axi_awready;
 wire [127:0] s_axi_wdata;
 wire [15:0] s_axi_wstrb;
 wire  s_axi_wlast;
 wire  s_axi_wvalid;
 wire  s_axi_wready;
 wire [15:0] s_axi_bid;
 wire [1:0] s_axi_bresp;
 wire  s_axi_bvalid;
 wire  s_axi_bready;
 wire [15:0] s_axi_arid;
 wire [39:0] s_axi_araddr;
 wire [7:0] s_axi_arlen;
 wire [2:0] s_axi_arsize;
 wire [1:0] s_axi_arburst;
 wire [0:0] s_axi_arlock;
 wire [3:0] s_axi_arcache;
 wire [2:0] s_axi_arprot;
 reg [15:0] s_axi_aruser;
 wire [3:0] s_axi_arqos;
 wire  s_axi_arvalid;
 wire  s_axi_arready;
 wire [15:0] s_axi_rid;
 wire [127:0] s_axi_rdata;
 wire [1:0] s_axi_rresp;
 wire  s_axi_rlast;
 wire  s_axi_rvalid;
 wire  s_axi_rready;
 wire  target_resetn;
 reg  cfg_ctrl_resetn;
 reg  rf_clk;
 reg  cfg_rf_resetn;
 reg  axis_resetn;
 reg  udp_clk;
 reg  udp_resetn;
 reg  mac_rx_clk;
 reg  mac_rx_resetn;
 reg  seq_clk;
 reg  seq_resetn;
 reg  data_release_request;
 reg  global_start;
 reg  rx_bind_valid;
 reg [63:0] rx_bind_nonce;
 reg  commit_event;
 reg  release_event;
 reg  start_event;
 reg  complete_event;
 reg [31:0] p3_status_rf;
 reg [31:0] din_re;
 reg [31:0] din_im;
 reg  din_valid;
 reg  din_last;
 wire  in_re_ready;
 wire  in_im_ready;
 reg [63:0] hrt_dma_data;
 reg  hrt_dma_valid;
 reg  hrt_dma_last;
 wire  hrt_dma_ready;
 reg [63:0] legacy_data;
 reg [7:0] legacy_keep;
 reg  legacy_valid;
 reg  legacy_last;
 reg  legacy_user;
 wire  legacy_ready;
 reg [63:0] xgmii_rx_data;
 reg [7:0] xgmii_rx_ctrl;
 wire [63:0] xgmii_data;
 wire [7:0] xgmii_ctrl;
 reg  session_cancel;
 reg  e_ready;
 reg  legacy_rx_ready;
 wire [63:0] e_data;
 wire [63:0] legacy_rx_data;
 wire [7:0] e_keep;
 wire [7:0] legacy_rx_keep;
 wire  e_valid;
 wire  e_last;
 wire  legacy_rx_valid;
 wire  legacy_rx_last;
 wire  legacy_rx_user;
 wire [63:0] validated;
 wire [63:0] rejected;
 wire [63:0] envelopes;
 wire  ingress_fault;
 wire  profile_ready;
 wire  data_resetn;
 wire  config_locked;
 wire  config_sealed;
 wire  capture_running;
 wire  capture_in_grid;
 wire  tap_active;
 wire [63:0] tap_starts;
 wire [63:0] tap_complete;
 wire [63:0] serialized_packets;
 wire [31:0] bridge_faults;
 wire [31:0] config_faults;
 wire [31:0] session_faults;
 wire [31:0] tap_faults;
 wire [31:0] serializer_faults;
 wire [31:0] owner_faults;
 wire [31:0] event_fatal;
 wire [191:0] owner_enqueued;
 wire [191:0] owner_completed;
 wire [2:0] owner_idle;
 wire [63:0] hrt_accepted;
 wire [63:0] hrt_submitted;
 wire [63:0] hrt_serialized;
 wire  event_attach_ready;
 wire  event_irq_udp;
 wire  irq_ps;
 wire  lifetime_valid;
 wire [31:0] lifetime_faults;
 wire din_qvalid=din_valid;
 wire [31:0] context_faults,mac_rx_status_faults;
 wire mac_rx_status_fault,context_pending,context_enqueue,context_retire;
 wire core_input_fault,window_source,core_input_active;
 wire [63:0] context_windows,context_source_starts,context_token_ordinal;
 wire [63:0] mac_rx_bad_frame_count,mac_rx_bad_fcs_count,mac_rx_overflow_count,mac_rx_fifo_bad_count,mac_rx_good_count;
 reg [63:0] rf_cycles=0;
 // Schema-valid TB assertions only, with all 64-bit fields above 2^53.
 // This free-running model tick is not physical ADC or phase qualification.
 wire [511:0] source_context={32'd1,32'd1,32'd245760000,
  64'hfedcba9876543211,64'hc000000000000005,64'hb000000000000004,
  64'ha000000000000003,64'h9000000000000002,(64'h0020000000000000+rf_cycles),32'd31};
 integer context_file,cofactor_checks=0;
 wire [3:0] s_axi_awregion,s_axi_arregion;
 initial begin ps_clk=0; ctrl_clk=0; ps_resetn=0; ctrl_resetn=0; s_axi_awuser=0; s_axi_aruser=0; cfg_ctrl_resetn=0; rf_clk=0; cfg_rf_resetn=0; axis_resetn=0; udp_clk=0; udp_resetn=0; mac_rx_clk=0; mac_rx_resetn=0; seq_clk=0; seq_resetn=0; data_release_request=0; global_start=0; rx_bind_valid=0; rx_bind_nonce=0; commit_event=0; release_event=0; start_event=0; complete_event=0; p3_status_rf=0; din_re=0; din_im=0; din_valid=0; din_last=0; hrt_dma_data=0; hrt_dma_valid=0; hrt_dma_last=0; legacy_data=0; legacy_keep=0; legacy_valid=0; legacy_last=0; legacy_user=0; xgmii_rx_data=0; xgmii_rx_ctrl=0; session_cancel=0; e_ready=0; legacy_rx_ready=0; global_start=1;rx_bind_valid=1;rx_bind_nonce=64'h5566778800000202;e_ready=1;legacy_rx_ready=1;legacy_keep=255;xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;s_axi_awuser=16'ha55a;s_axi_aruser=16'h5aa5;end
 reg io_clock=1,stream_clock=0;wire clock_on=io_clock || stream_clock;
 always #5 if(clock_on)ps_clk=~ps_clk;always #5 if(clock_on)ctrl_clk=~ctrl_clk;
 always #2.034505208 if(clock_on)rf_clk=~rf_clk;always #3.2 if(clock_on)udp_clk=~udp_clk;
 always #4.1 if(clock_on)mac_rx_clk=~mac_rx_clk;always #3.7 if(clock_on)seq_clk=~seq_clk;
 localparam [39:0] BASE=40'h00b0020000;
 localparam [63:0] AXM_NONCE=64'h1122334400000101,RX_NONCE=64'h5566778800000202;
 ps_context_data_mac_island #(.BASE_VALID(1),.BASE_ADDR(BASE),.ALLOW_USER_DROP(1),.OWNER_BITS(1)) dut(.*);
 ps_axi128_bfm bus(.*);
 integer ps_serial=0,tag=0,n,j,k,words=0,selected=0,inputs=0,udp_cycles=0;
 integer axis_file,wire_file,tap_file,owner_file,hre_file,ps_file,file;
 reg [31:0] value,result;reg [1:0] response;reg [63:0] packet[0:11];reg [71:0] hrc[0:63];
 reg [1023:0] bank_raw;reg input_done=0;
 reg failed=0;
 task automatic check(input ok,input string why);begin
  if(ok!==1'b1)begin failed=1;$fatal(1,"PS data MAC: %s",why);end
 end endtask

 integer serial=0,request_serial,kind,offset,data,strobe,mode,stalls,scan,request_file,reply_file,status_file,hrt_file,job=0,hre_words=0,dma_beats=0,trace_file,target_file;
 wire [31:0] ready_serial;wire stopping;reg finished=0,input_start=0;
 reg [63:0] hre[0:11];reg [31:0] reply_data;reg [1:0] reply_response;
 native_file_probe probe(.serial(serial),.ready_serial(ready_serial),.stopping(stopping));
 always @(posedge stopping)if(!finished)$fatal(1,"native model cooperative stop");
 task ps_read(input [12:0] address);begin
  ps_serial=ps_serial+1;bus.read32(BASE+address,16'hfff0+serial[15:0],stalls,reply_data,reply_response);
  $fdisplay(ps_file,"R %0d %04h %08h %0d",ps_serial,address,reply_data,reply_response);
 end endtask
 task ps_write(input [12:0] address);begin
  ps_serial=ps_serial+1;bus.write32(BASE+address,data,16'hfff0+serial[15:0],strobe[3:0],mode,stalls,reply_response);
  $fdisplay(ps_file,"W %0d %04h %08h %0d",ps_serial,address,data,reply_response);
 end endtask
 always @(posedge ctrl_clk)begin
  if(!finished && dut.control.island.m_bvalid && dut.control.island.m_bready)$fdisplay(target_file,"B %0d %0d %0d %08h %0d",dut.control.island.mailbox.committed_tag,dut.control.island.m_window,dut.control.island.m_awaddr,dut.control.island.m_wdata,dut.control.island.m_bresp);
  if(!finished && dut.control.island.m_rvalid && dut.control.island.m_rready)$fdisplay(target_file,"R %0d %0d %0d %08h %0d",dut.control.island.mailbox.committed_tag,dut.control.island.m_window,dut.control.island.m_araddr,dut.control.island.m_rdata,dut.control.island.m_rresp);
 end
 always @(posedge rf_clk)begin
  rf_cycles<=rf_cycles+1;
  if(!finished)begin
   if(context_enqueue)$fdisplay(context_file,"W %0d %0d %0128h",rf_cycles,context_windows+1,source_context);
   if(context_retire)$fdisplay(context_file,"S %0d %0d %0128h",rf_cycles,context_token_ordinal,dut.frozen_context);
   if(dut.event_fire)begin
    check(dut.source_admission_fault===(dut.source_faults!=0),"actual source admission cofactor");
    cofactor_checks=cofactor_checks+1;
   end
   if(dut.control.island.receiver.session.selected_fire)
    check(dut.control.island.receiver.session.producer.write_admission_fault ===
      (dut.control.island.receiver.session.producer.source_faults!=0),"actual producer admission cofactor");
  end
  if(!finished && data_resetn && din_valid)begin inputs=inputs+1;check(in_re_ready && in_im_ready,"FFT input ready");end
  if(!finished && data_resetn && dut.event_fire)begin
   check(dut.count_sc==words%870+1 && dut.count_symbol==(words/870)%14+1,"FFT geometry");
   $fdisplay(tap_file,"%0d %016h %0d %0d %0d",words,dut.event_data,dut.event_sof,dut.event_last,dut.control.island.receiver.session.selected_fire);
   words=words+1;
  end
  if(!finished && dut.control.island.receiver.session.selected_fire)selected=selected+1;
 end
 always @(posedge udp_clk)begin
  udp_cycles=udp_cycles+1;
  if(udp_resetn && !finished)begin
   $fdisplay(wire_file,"%0d %016h %02h",udp_cycles,xgmii_data,xgmii_ctrl);
   $fdisplay(owner_file,"%0d %0d %0d %0d %0d %0d %0d %0d %08h",udp_cycles,owner_enqueued[0+:64],owner_enqueued[64+:64],owner_enqueued[128+:64],owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64],dut.pending_frames,owner_faults);
   if(dut.m_valid && dut.m_ready)$fdisplay(axis_file,"%0d %0d %016h %02h %1h %1h",udp_cycles,dut.selected_owner,dut.m_data,dut.m_keep,dut.m_last,dut.m_user);
   if(e_valid && e_ready)begin
    check(hre_words<12 && e_keep==255 && e_last==(hre_words==11),"actual HRE geometry");
    hre[hre_words]=e_data;hre_words=hre_words+1;$fdisplay(hre_file,"%016h",e_data);
   end
   if(hrt_dma_valid && hrt_dma_ready)begin dma_beats=dma_beats+1;$fdisplay(hrt_file,"%0d %016h ff %1h",udp_cycles,hrt_dma_data,hrt_dma_last);end
  end
 end
 task send_inputs;integer sent,c;reg [15:0] a,b;begin
  sent=0;c=0;
  while(sent<15360)begin
   @(negedge rf_clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;
   if(c%8==0)begin
    a=(sent*13)&16'hfffe;b=(sent*7+100)&16'hfffe;din_re={b[15:1],(sent==0),a[15:1],(sent==0)};
    a=sent*19+9;b=sent*23+88;din_im={b,a};din_valid=1;din_last=sent==15359;sent=sent+1;
   end
   c=c+1;
  end
  @(negedge rf_clk);din_valid=0;din_last=0;din_re[0]=0;din_re[16]=0;input_done=1;
 end endtask
 task send_legacy;integer f,z;begin
  wait(dut.rx_valid);
  for(f=0;f<4;f=f+1)begin
   for(z=0;z<8;z=z+1)begin
    @(negedge udp_clk);legacy_data=64'h1111000000000000+(f<<8)+z;legacy_valid=1;legacy_last=z==7;
    do @(posedge udp_clk);while(!legacy_ready);
   end
   @(negedge udp_clk);legacy_valid=0;legacy_last=0;
  end
 end endtask
 initial begin wait(input_start);send_inputs();end
 initial begin wait(input_start);send_legacy();end
 initial begin
  context_file=$fopen("CONTEXT_EVENTS.hex","w");
  axis_file=$fopen("AXIS.tsv","w");wire_file=$fopen("XGMII.hex","w");tap_file=$fopen("TAP.hex","w");owner_file=$fopen("OWNERS.tsv","w");hre_file=$fopen("HRE.hex","w");ps_file=$fopen("PS.tsv","w");target_file=$fopen("TARGET.tsv","w");hrt_file=$fopen("HRT_ACCEPT.tsv","w");
  repeat(32)@(negedge udp_clk);ps_resetn=1;ctrl_resetn=1;cfg_ctrl_resetn=1;cfg_rf_resetn=1;axis_resetn=1;udp_resetn=1;mac_rx_resetn=1;
  repeat(128)@(negedge udp_clk);check(lifetime_valid && event_attach_ready && target_resetn,"cold lifetime");
  io_clock=0;file=$fopen("WE_READY_0","w");$fclose(file);
  while(!finished)begin
   serial=serial+1;wait(ready_serial==serial || stopping);check(!stopping,"request stop");
   request_file=$fopen($sformatf("WE_REQ_0_%06d.hex",serial),"r");scan=$fscanf(request_file,"%h %h %h %h %h %h %h",request_serial,kind,offset,data,strobe,mode,stalls);$fclose(request_file);
   check(scan==7 && request_serial==serial,"request identity");io_clock=1;reply_data=0;reply_response=0;
   case(kind)
    1:ps_read('h1000+offset);
    2:ps_write('h1000+offset);
    8:ps_read(offset);
    9:ps_write(offset);
    6:begin
     check(offset==job+1 && data>0 && data<=64,"fresh frame identity");job=offset;hre_words=0;
     $readmemh($sformatf("NATIVE_RX_%0d.hex",job),hrc,0,data-1);
     for(j=0;j<data;j=j+1)begin @(negedge mac_rx_clk);xgmii_rx_data=hrc[j][63:0];xgmii_rx_ctrl=hrc[j][71:64];end
     @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;repeat(256)@(negedge udp_clk);
     file=$fopen($sformatf("NATIVE_HRE_%0d.hex",job),"w");for(j=0;j<hre_words;j=j+1)$fdisplay(file,"%016h",hre[j]);$fclose(file);
     check(hre_words==12,"actual complete HRE");reply_data=hre_words;
    end
    3:begin
     check(offset==job,"HRT source job");$readmemh($sformatf("NATIVE_HRT_%0d.hex",job),packet);
     for(j=0;j<12;j=j+1)begin
      @(negedge udp_clk);hrt_dma_data=packet[j];hrt_dma_valid=1;hrt_dma_last=j==11;n=0;
      do begin @(posedge udp_clk);n=n+1;check(n<4096 && event_fatal==0,"HRT admission");end while(!hrt_dma_ready);
      @(negedge udp_clk);hrt_dma_valid=0;hrt_dma_last=0;
     end
     repeat(8)@(negedge udp_clk);reply_data=dma_beats;
    end
    13:begin
     check(config_sealed && profile_ready && !data_resetn,"release after C SEAL");data_release_request=1;
     wait(data_resetn);repeat(32)@(negedge rf_clk);rx_bind_valid=0;
    end
    14:begin
     check(capture_running && !input_start,"source start gate");stream_clock=1;input_start=1;
    end
    15:begin
     check(input_start,"source wait before start");wait(input_done && owner_completed[128+:64]==12);
     repeat(32)@(negedge udp_clk);stream_clock=0;
    end
    5:begin
     check(inputs==15360 && words==12180 && selected==12180 && tap_complete==1,"full FFT denominator");
     check(job>=137 && owner_completed[0+:64]==job && owner_completed[64+:64]==4 && owner_completed[128+:64]==12 && dut.event_source.retired==job,"independent completion prefixes");
     check(bridge_faults==0 && config_faults==0 && session_faults==0 && tap_faults==0 && serializer_faults==0 && owner_faults==0 && event_fatal==0 && lifetime_faults==0,"normal native top faults");
     check(validated==job && rejected==0 && envelopes==job && owner_idle==7 && !capture_running,"fresh ingress and stopped RX");
     check(mac_rx_good_count==job && mac_rx_bad_frame_count==0 && mac_rx_bad_fcs_count==0 && mac_rx_overflow_count==0 && mac_rx_fifo_bad_count==0 && mac_rx_status_faults==0 && !mac_rx_status_fault,"healthy actual MAC RX status events");
     check(context_faults==0 && context_windows==1 && context_source_starts==1 && !context_pending && !core_input_fault && cofactor_checks==12180,"source Context token association");
     file=$fopen("CONTEXT_COUNTS.json","w");
     $fdisplay(file,"{\"windows\":%0d,\"source_starts\":%0d,\"context_faults\":%0d,\"cofactor_checks\":%0d,\"mac_rx_good\":%0d,\"mac_rx_status_faults\":%0d}",context_windows,context_source_starts,context_faults,cofactor_checks,mac_rx_good_count,mac_rx_status_faults);$fclose(file);
     file=$fopen("COUNTS.json","w");
     $fdisplay(file,"{\"input_beats\":%0d,\"fft_words\":%0d,\"selected_words\":%0d,\"ps_callbacks\":%0d,\"axm_targets\":%0d,\"validated_hrc\":%0d,\"owner_completed\":[%0d,%0d,%0d],\"owner_faults\":%0d,\"hwe_retired\":%0d}",inputs,words,selected,ps_serial,dut.control.island.mailbox.accepted,validated,owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64],owner_faults,dut.event_source.retired);$fclose(file);finished=1;
    end
    default:$fatal(1,"unknown native operation");
   endcase
   @(negedge udp_clk);io_clock=0;
   status_file=$fopen($sformatf("NATIVE_STATUS_%06d.json",serial),"w");
   $fdisplay(status_file,"{\"serial\":%0d,\"inputs\":%0d,\"selected\":%0d,\"rx_completed\":%0d,\"hrt_completed\":%0d,\"legacy_completed\":%0d,\"input_done\":%0d,\"unknown_fault_state\":%0d,\"session_faults_hex\":\"%08h\",\"source_faults_hex\":\"%08h\",\"context_faults_hex\":\"%08h\",\"mac_rx_status_faults_hex\":\"%08h\",\"capture_running\":%0d}",serial,inputs,selected,owner_completed[128+:64],owner_completed[0+:64],owner_completed[64+:64],input_done,$isunknown({session_faults,dut.source_faults,context_faults,mac_rx_status_faults,capture_running}),session_faults,dut.source_faults,context_faults,mac_rx_status_faults,capture_running);$fclose(status_file);
   reply_file=$fopen($sformatf("WE_REPLY_0_%06d.hex",serial),"w");$fdisplay(reply_file,"%08h %08h %08h %08h %08h",serial,offset,reply_response,reply_data,udp_cycles);$fclose(reply_file);
   file=$fopen($sformatf("WE_REPLY_0_%06d.ready",serial),"w");$fclose(file);
  end
  $fclose(context_file);$fclose(axis_file);$fclose(wire_file);$fclose(tap_file);$fclose(owner_file);$fclose(hre_file);$fclose(ps_file);$fclose(target_file);$fclose(hrt_file);
  $display("RESULT PASS ps_context_native_tb retainedC/fullFFT/oneMAC");$finish;
 end
endmodule
