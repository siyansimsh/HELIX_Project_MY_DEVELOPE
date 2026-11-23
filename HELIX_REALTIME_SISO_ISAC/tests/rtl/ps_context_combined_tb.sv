`timescale 1ns/1ps
// Actual retained C drives every PS callback and HRT; DMA/cache and FFT source are models.
module ps_context_combined_tb;
 reg tcc_wire_frame_active=0;integer tcc_lane;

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
 wire commit_event;
 wire release_event;
 wire start_event;
 wire complete_event;
 wire [31:0] p3_status_rf;
 reg [31:0] din_re;
 reg [31:0] din_im;
 reg  din_valid;
 reg  din_last;
 wire  in_re_ready;
 wire  in_im_ready;

 wire dma_axis_clk=udp_clk;
 integer dma_packets=0,dma_rx_words=0,dma_file=0,dma_start_packets=0,ps_cycles=0;
 wire [63:0] dma_rx_data;wire [7:0] dma_rx_keep;wire dma_rx_valid,dma_rx_last;
 reg bulk_hold=0,bulk_capture=0,rx_permit=0;integer rx_permit_file;
 initial rx_permit_file=$fopen("DMA_PERMITS.tsv","w");reg dma_rx_ready=0;
 always @(negedge dma_axis_clk)dma_rx_ready=udp_resetn && rx_permit && !bulk_hold && ps_cycles%7!=0;
 reg [63:0] dma_tx_data=0;reg [7:0] dma_tx_keep=0;reg dma_tx_valid=0,dma_tx_last=0;wire dma_tx_ready;
 wire [31:0] dma_udp_faults,dma_ps_faults;
 wire [63:0] rx_committed,rx_delivered,tx_committed,tx_delivered,hrt_routed,reply_routed;
 always @(posedge dma_axis_clk)begin
  ps_cycles<=ps_cycles+1;
  if(dma_rx_valid && dma_rx_ready)begin
   if(dma_rx_words==0)dma_file=$fopen($sformatf("PS_DMA_RX_%0d.hex",dma_packets+1),"w");
   $fdisplay(dma_file,"%016h %02h %1h",dma_rx_data,dma_rx_keep,dma_rx_last);
   dma_rx_words=dma_rx_words+1;
   if(dma_rx_last)begin $fclose(dma_file);dma_packets=dma_packets+1;dma_rx_words=0;rx_permit=0;end
  end
 end
 task dma_send(input [63:0] value,input [7:0] keep,input last);integer q;begin
  @(negedge dma_axis_clk);dma_tx_data=value;dma_tx_keep=keep;dma_tx_last=last;dma_tx_valid=1;q=0;
  do begin @(posedge dma_axis_clk);q=q+1;check(q<4096 && dma_ps_faults==0,"PS MM2S ready");end while(!dma_tx_ready);
  @(negedge dma_axis_clk);dma_tx_valid=0;dma_tx_last=0;
 end endtask

 reg [63:0] hrt_dma_data;
 reg  hrt_dma_valid;
 reg  hrt_dma_last;
 wire  hrt_dma_ready;
 wire [63:0] legacy_data;
 wire [7:0] legacy_keep;
 wire  legacy_valid;
 wire  legacy_last;
 wire  legacy_user;
 wire  legacy_ready;
 reg [63:0] xgmii_rx_data;
 reg [7:0] xgmii_rx_ctrl;
 wire [63:0] xgmii_data;
 wire [7:0] xgmii_ctrl;
 reg  session_cancel;
 reg  e_ready;
 wire  legacy_rx_ready;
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
 always @(posedge rf_clk)rf_cycles<=rf_cycles+1;
 wire [3:0] s_axi_awregion,s_axi_arregion;
 initial begin ps_clk=0; ctrl_clk=0; ps_resetn=0; ctrl_resetn=0; s_axi_awuser=0; s_axi_aruser=0; cfg_ctrl_resetn=0; rf_clk=0; cfg_rf_resetn=0; axis_resetn=0; udp_clk=0; udp_resetn=0; mac_rx_clk=0; mac_rx_resetn=0; seq_clk=0; seq_resetn=0; data_release_request=0; global_start=0; rx_bind_valid=0; rx_bind_nonce=0;      din_re=0; din_im=0; din_valid=0; din_last=0; hrt_dma_data=0; hrt_dma_valid=0; hrt_dma_last=0;      xgmii_rx_data=0; xgmii_rx_ctrl=0; session_cancel=0; e_ready=0;  global_start=1;rx_bind_valid=1;rx_bind_nonce=64'h5566778800000202;e_ready=1;xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;s_axi_awuser=16'ha55a;s_axi_aruser=16'h5aa5;end
 reg udp_on=1,rf_on=1,ps_on=1,ctrl_on=1;reg dsp_on=0;reg io_clock=1,stream_clock=0;wire clock_on=io_clock || stream_clock || dsp_on;
 always #5 if(clock_on && ps_on)ps_clk=~ps_clk;always #5 if(clock_on && ctrl_on)ctrl_clk=~ctrl_clk;
 always begin #2.034;if(clock_on && rf_on)rf_clk=1;#2.035;if(clock_on && rf_on)rf_clk=0;end always #3.2 if(clock_on && udp_on)udp_clk=~udp_clk;
 always #4.1 if(clock_on)mac_rx_clk=~mac_rx_clk;always #3.7 if(clock_on)seq_clk=~seq_clk;
 localparam [39:0] BASE=40'h00b0020000;
 localparam [63:0] AXM_NONCE=64'h1122334400000101,RX_NONCE=64'h5566778800000202;
 integer ps_serial=0,tag=0,n,j,k,words=0,selected=0,inputs=0,udp_cycles=0;
 integer axis_file,wire_file,tap_file,owner_file,hre_file,ps_file,file;
 reg [31:0] value,result;reg [1:0] response;reg [63:0] packet[0:11];reg [71:0] hrc[0:63];
 reg [1023:0] bank_raw;reg input_done=0;
 reg failed=0;
 task automatic check(input ok,input string why);integer helix_failure_file;begin if(ok!==1'b1)begin failed=1;helix_failure_file=$fopen("TX_SIM_FAILED.txt","w");$fdisplay(helix_failure_file,"%s",why);$fclose(helix_failure_file);$fatal(1,"PS data MAC: %s",why);end end endtask

 integer serial=0,request_serial,kind,offset,data,strobe,mode,stalls,scan,request_file,reply_file,status_file,hrt_file,job=0,hre_words=0,dma_beats=0,trace_file,target_file;
 wire [31:0] ready_serial;wire stopping;reg finished=0,input_start=0;
 reg [63:0] hre[0:11];reg [31:0] reply_data;reg [1:0] reply_response;



 wire [15:0] ps_admitted_length=0;wire [15:0] rf_admitted_length;
 wire [31:0] ps_admission_errors=0;wire [31:0] rf_admission_errors,admission_faults;
 wire [63:0] ps_admitted,ps_delivered,ps_dropped,rf_admitted,rf_delivered,rf_dropped;
 integer admitted_ps_file,admitted_rf_file,rf_output_file,extra_rf_words=0,extra_sm_words=0,rf_credit_before_error=0;

 wire [9:0] legacy_protocol_errors;
 reg extra_capture=0,protocol_injection_active=0;
 integer extra_ps_file,extra_error_file,extra_ps_words=0,extra_bad_user=0,bad_fcs_seen=0;
 reg [71:0] extra_stim[0:2047];

 reg [31:0] ps_reply_data=0;reg ps_reply_valid=0;wire ps_reply_ready;
 wire [63:0] ps_data;wire [7:0] ps_keep;wire ps_valid,ps_last,ps_user;reg ps_ready=1;
 reg [63:0] return_input_data=0;reg return_input_valid=0,return_input_last=0;wire return_input_ready;
 wire [63:0] rf_upload_data;wire rf_upload_valid,rf_upload_last,rf_upload_user;wire rf_upload_ready;
 wire [4:0] sm_awaddr,sm_araddr;wire [11:0] bf_awaddr,bf_araddr;wire [31:0] sm_wdata,sm_rdata;
 wire [3:0] sm_wstrb;wire [1:0] sm_bresp,sm_rresp;
 wire sm_awvalid,sm_wvalid,sm_bready,sm_arvalid,sm_rready,sm_awready,sm_wready,sm_bvalid,sm_arready,sm_rvalid;
 wire side_info_completed=0;wire tx_init,rx_init,udp_local_resetn,rf_local_resetn;
 wire [63:0] ps_accepted,ps_serialized,rf_accepted,rf_serialized;wire [31:0] legacy_faults;
 wire observed_header;wire [15:0] observed_port,observed_length;
 assign sm_awaddr=bf_awaddr[4:0];assign sm_araddr=bf_araddr[4:0];
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) sm_bus(
  .axi_clk(udp_clk),.s_awaddr(bf_awaddr),.s_awvalid(sm_awvalid),.s_awready(sm_awready),
  .s_wdata(sm_wdata),.s_wstrb(sm_wstrb),.s_wvalid(sm_wvalid),.s_wready(sm_wready),
  .s_bresp(sm_bresp),.s_bvalid(sm_bvalid),.s_bready(sm_bready),
  .s_araddr(bf_araddr),.s_arvalid(sm_arvalid),.s_arready(sm_arready),
  .s_rdata(sm_rdata),.s_rresp(sm_rresp),.s_rvalid(sm_rvalid),.s_rready(sm_rready));
 integer legacy_ps_file,legacy_upload_file,legacy_return_file,ps_words=0,upload_words=0,return_words=0;
 reg return_start=0,return_done=0;reg [71:0] legacy_stim[0:127];
 reg held_ps=0,held_upload=0;reg [73:0] held_ps_word;reg [64:0] held_upload_word;
 initial begin
  legacy_ps_file=$fopen("LEGACY_PS.hex","w");legacy_upload_file=$fopen("LEGACY_UPLOAD.hex","w");legacy_return_file=$fopen("LEGACY_RETURN.hex","w");
  wait(return_start);
  for(integer q=0;q<32;q=q+1)begin
   repeat(3)@(negedge rf_clk);return_input_data=64'ha17e000000000000+q;return_input_last=q%7==6;return_input_valid=1;
   do @(posedge rf_clk);while(!return_input_ready);
   @(negedge rf_clk);return_input_valid=0;
  end
  return_done=1;
 end
 always @(negedge udp_clk)ps_ready=udp_cycles%5!=0;

 always @(posedge udp_clk)begin
  if(udp_local_resetn)begin
   if(held_ps)check(ps_valid && {ps_user,ps_last,ps_keep,ps_data}===held_ps_word,"legacy PS held data");
   held_ps=ps_valid && !dut.ps_ready;held_ps_word={ps_user,ps_last,ps_keep,ps_data};
   if(ps_valid && dut.ps_ready && !bulk_capture)begin check(!ps_user || protocol_injection_active,"legacy PS USER");ps_words=ps_words+1;if(!extra_capture)$fdisplay(legacy_ps_file,"%016h %02h %1h",ps_data,ps_keep,ps_last);end
   check(legacy_faults==0 || protocol_injection_active,"legacy serializers");
  end
 end
 always @(posedge rf_clk)begin
  if(rf_local_resetn)begin
   if(held_upload)check(rf_upload_valid && {rf_upload_last,rf_upload_data}===held_upload_word,"legacy RF held data");
   held_upload=rf_upload_valid && !rf_upload_ready;held_upload_word={rf_upload_last,rf_upload_data};
   if(rf_upload_valid && rf_upload_ready)begin upload_words=upload_words+1;if(!extra_capture)$fdisplay(legacy_upload_file,"%016h %1h",rf_upload_data,rf_upload_last);end
   if(return_input_valid && return_input_ready)begin return_words=return_words+1;$fdisplay(legacy_return_file,"%016h %1h",return_input_data,return_input_last);end
  end
 end
 task sm_write(input [11:0] a,input [31:0] d);reg [1:0] b;begin
  sm_bus.write_reg(a,d,15,0,2,b);check(b==0,"SM AXI write");
 end endtask
 task legacy_operation;integer t,fd;reg [31:0] d;reg [1:0] b;begin
  case(kind)
   16:begin
    check(udp_local_resetn && rf_local_resetn,"legacy domain release");
    sm_write(0,0);sm_write(4,16);sm_write(8,8);sm_write(12,32);
    sm_write(16,16);sm_write(20,8);sm_write(24,32);
    for(t=4;t<=24;t=t+4)begin
     sm_bus.read_reg(t,2,d,b);check(b==0 && d==(t%12==4?16:t%12==8?8:32),"SM geometry readback");
    end
    sm_write(0,32'hc0000000);return_start=1;
   end
   17:begin
    check(offset>=1 && offset<=3 && data>0 && data<=128,"legacy fresh frame");
    $readmemh($sformatf("LEGACY_RX_%0d.hex",offset),legacy_stim,0,data-1);
    for(t=0;t<data;t=t+1)begin @(negedge mac_rx_clk);xgmii_rx_data=legacy_stim[t][63:0];xgmii_rx_ctrl=legacy_stim[t][71:64];end
    @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
    repeat(384)@(negedge udp_clk);$fflush(legacy_ps_file);reply_data=ps_words;
   end
   18:begin check(ps_words==3,"fresh PS complete");dma_send({32'd0,data},15,1);end
   19:begin
    wait(upload_words==32 && return_words==32 && return_done && owner_completed[64+:64]==4);
    repeat(32)@(negedge udp_clk);
    check(ps_accepted==1 && ps_serialized==1 && rf_accepted==2 && rf_serialized==2,"legacy packet accounting");
    check(lifetime_valid && lifetime_faults==0 && legacy_faults==0,"legacy lifetime");
    fd=$fopen("LEGACY_COUNTS.json","w");
    $fdisplay(fd,"{\"upload_words\":%0d,\"return_words\":%0d,\"ps_words\":%0d,\"ps_packets\":%0d,\"return_packets\":%0d,\"legacy_completed\":%0d,\"inputs_at_legacy_completion\":%0d,\"selected_at_legacy_completion\":%0d}",upload_words,return_words,ps_words,ps_serialized,rf_serialized,owner_completed[64+:64],inputs,selected);$fclose(fd);
    $fclose(legacy_ps_file);$fclose(legacy_upload_file);$fclose(legacy_return_file);
   end
  endcase
 end endtask


 localparam FAULT_CASE=19;
 wire fault_irq_ps,snapshot_valid_ps,run_udp_resetn,run_rf_resetn,raw_lifetime_valid;
 wire [31:0] first_causes,raw_reset_faults;wire [447:0] snapshot_ps;
 reg [191:0] frozen_enqueued,frozen_completed;
 integer partial_beats=0,irq_before_resume=0,bank_before_resume=0,term_visible=0;
 task pulse_domain(input integer domain);begin
  case(domain)0:udp_resetn=0;1:mac_rx_resetn=0;2:cfg_rf_resetn=0;endcase
  #19;
  case(domain)0:udp_resetn=1;1:mac_rx_resetn=1;2:cfg_rf_resetn=1;endcase
 end endtask
 task fault_operation;integer q,fd,count,expected;reg saw_term;reg [447:0] held_bank;begin
  if(kind==23)begin
   check(offset==FAULT_CASE && data==job,"fault request identity");
   // job was advanced by the actual fresh HRC/HRE injection; no saved HRT.
   $readmemh($sformatf("NATIVE_HRT_%0d.hex",job),packet);
   count=(FAULT_CASE==2 || FAULT_CASE==3)?12:1;
   for(q=0;q<count;q=q+1)begin
    @(negedge udp_clk);hrt_dma_data=packet[q];hrt_dma_valid=1;hrt_dma_last=q==11;
    do @(posedge udp_clk);while(!hrt_dma_ready);
    partial_beats=partial_beats+1;@(negedge udp_clk);hrt_dma_valid=0;hrt_dma_last=0;
   end
   if(FAULT_CASE==2 || FAULT_CASE==3)begin
    wait(owner_enqueued[0+:64]==job);
    if(FAULT_CASE==3)begin
     saw_term=0;
     while(!saw_term)begin
      @(negedge udp_clk);
      for(q=0;q<8;q=q+1)if(xgmii_ctrl[q] && xgmii_data[q*8+:8]==8'hfd)saw_term=1;
     end
     term_visible=1;
    end else @(negedge udp_clk);
   end
   frozen_enqueued=owner_enqueued;frozen_completed=owner_completed;
   check(owner_completed[0+:64]==job-1,"pending HRT was not retired");


   rf_credit_before_error=dut.core.streams.sm_udp_ready;
   check(rf_credit_before_error && extra_rf_words==1024 && extra_sm_words==1024,"SM has remaining credit before error");
   protocol_injection_active=1;
   case(FAULT_CASE)
    14,19:begin extra_send(6,16);expected=8;end
    15:begin extra_send(10,16);expected=8;end
    16:begin ps_resetn=0;#19;ps_resetn=1;expected=2112;end
    17:begin extra_send(11,15);expected=8;end
    18:begin extra_send(12,1037);expected=8;end
   endcase
   wait(fault_irq_ps && snapshot_valid_ps);repeat(16)@(negedge udp_clk);
   check(!run_udp_resetn && !run_rf_resetn && !lifetime_valid && irq_ps,"platform fence and combined IRQ");
   check((first_causes&expected)!=0 && (snapshot_ps[447:416]&expected)!=0,"raw reset category");
   check(snapshot_ps[383:192]==owner_enqueued && snapshot_ps[191:0]==owner_completed,"snapshot is fenced completion prefix");
   check(owner_completed===frozen_completed,"reset never credits pending HRT");
   frozen_enqueued=owner_enqueued;frozen_completed=owner_completed;

   check(extra_ps_words==3 && extra_bad_user==0 && extra_sm_words==1024 && extra_rf_words==1024,"no rejected payload reached PS or SM/RF");
   fd=$fopen("EXTRA_ERROR_BANK.json","w");
   $fdisplay(fd,"{\"protocol_errors\":%0d,\"bridge_faults\":%0d,\"ps_category_observed\":%0d,\"ps_words_accepted_before_fence\":%0d,\"bad_ps_user\":%0d}",legacy_protocol_errors,bridge_faults,dut.fault_fence.ps_causes_udp[11],extra_ps_words,extra_bad_user);$fclose(fd);
   $fflush(extra_ps_file);$fflush(extra_error_file);
   fd=$fopen("ADMISSION_BANK.json","w");
   $fdisplay(fd,"{\"case\":%0d,\"ps_admitted\":%0d,\"ps_delivered\":%0d,\"ps_dropped\":%0d,\"rf_admitted\":%0d,\"rf_delivered\":%0d,\"rf_dropped\":%0d,\"ps_errors\":%0d,\"rf_errors\":%0d,\"admission_faults\":%0d,\"extra_ps_words\":%0d,\"extra_sm_words\":%0d,\"extra_rf_words\":%0d,\"rf_credit_before_error\":%0d}",FAULT_CASE,ps_admitted,ps_delivered,ps_dropped,rf_admitted,rf_delivered,rf_dropped,ps_admission_errors,rf_admission_errors,admission_faults,extra_ps_words,extra_sm_words,extra_rf_words,rf_credit_before_error);$fclose(fd);
   $fflush(admitted_ps_file);$fflush(admitted_rf_file);$fflush(rf_output_file);

   fd=$fopen("FAULT_BANK.json","w");
   $fdisplay(fd,"{\"case\":%0d,\"first_causes\":%0d,\"raw_reset_faults\":%0d,\"expected_category\":%0d,\"fault_irq_ps\":%0d,\"snapshot_valid_ps\":%0d,\"enqueued\":[%0d,%0d,%0d],\"completed\":[%0d,%0d,%0d],\"dma_beats\":%0d,\"irq_before_udp_resume\":%0d,\"bank_before_udp_resume\":%0d,\"term_visible_before_reset\":%0d}",FAULT_CASE,first_causes,raw_reset_faults,expected,fault_irq_ps,snapshot_valid_ps,owner_enqueued[0+:64],owner_enqueued[64+:64],owner_enqueued[128+:64],owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64],partial_beats,irq_before_resume,bank_before_resume,term_visible);$fclose(fd);
  end else begin
   held_bank=snapshot_ps;
   @(negedge udp_clk);hrt_dma_valid=1;hrt_dma_last=1;ps_reply_valid=1;
   return_input_valid=1;din_valid=1;data_release_request=1;
   repeat(32)begin
    @(negedge udp_clk);
    check(!hrt_dma_ready && !ps_reply_ready && !return_input_ready && !rf_upload_valid && !ps_valid && !e_valid && !in_re_ready && !in_im_ready,"post-fault handoffs fenced");
   end
   pulse_domain(0);repeat(32)@(negedge udp_clk);
   check(snapshot_ps===held_bank && owner_completed===frozen_completed && owner_enqueued===frozen_enqueued,"reset cannot rewrite bank or prefixes");
   check(!run_udp_resetn && !run_rf_resetn && fault_irq_ps && snapshot_valid_ps,"reset cannot rearm platform");
   hrt_dma_valid=0;ps_reply_valid=0;return_input_valid=0;din_valid=0;
   fd=$fopen("FAULT_FINAL.json","w");$fdisplay(fd,"{\"case\":%0d,\"handoffs_fenced\":true,\"prefixes_preserved\":true,\"bank_immutable\":true,\"reset_rearmed\":false}",FAULT_CASE);$fclose(fd);finished=1;
  end
 end endtask

 initial begin extra_ps_file=$fopen("EXTRA_PS.hex","w");extra_error_file=$fopen("EXTRA_ERRORS.tsv","w");end
 always @(posedge udp_clk)begin
  if(dut.core.core.mac.rx_error_bad_fcs)bad_fcs_seen=bad_fcs_seen+1;
  if(extra_capture)begin
   if(ps_valid && dut.ps_ready && !bulk_capture)begin
    extra_ps_words=extra_ps_words+1;extra_bad_user=extra_bad_user+ps_user;
    $fdisplay(extra_ps_file,"%016h %02h %1h %1h",ps_data,ps_keep,ps_last,ps_user);
   end
   if(dut.core.streams.protocol_error_pulses!=0)
    $fdisplay(extra_error_file,"%0d %03h %03h",udp_cycles,dut.core.streams.protocol_error_pulses,legacy_protocol_errors);
  end
 end
 task extra_send(input integer index,input integer count);integer z;begin
  if(index>=8)$readmemh($sformatf("ADMISSION_RX_%0d.hex",index),extra_stim,0,count-1);
  else $readmemh($sformatf("EXTRA_RX_%0d.hex",index),extra_stim,0,count-1);
  for(z=0;z<count;z=z+1)begin @(negedge mac_rx_clk);xgmii_rx_data=extra_stim[z][63:0];xgmii_rx_ctrl=extra_stim[z][71:64];end
  @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
 end endtask
 task recovery_operation;integer fd;begin
  if(kind==30)begin
   extra_capture=1;extra_send(offset,data);repeat(384)@(negedge udp_clk);$fflush(extra_ps_file);$fflush(extra_error_file);$fflush(admitted_ps_file);
   check(!fault_irq_ps && !snapshot_valid_ps && legacy_faults==0 && run_udp_resetn,"header diagnostic must not halt");
   case(offset)
    1:check(legacy_protocol_errors==16 && extra_ps_words==0,"IP checksum drop");
    2:check(legacy_protocol_errors==24 && extra_ps_words==0,"IP invalid-header drop");
    3:check(legacy_protocol_errors==56 && extra_ps_words==0,"UDP short-header drop");
    4:check(legacy_protocol_errors==56 && extra_ps_words==0 && bad_fcs_seen==1,"MAC bad FCS drop independent of parser flags");
    5,13:check(legacy_protocol_errors==56 && extra_ps_words==3 && extra_bad_user==0,"next valid PS recovered");
    8:check(ps_dropped==1 && ps_admission_errors==8 && extra_ps_words==0,"PS128 rejected before consumer");
   endcase
  end else begin
   @(negedge udp_clk);ps_reply_data=data;ps_reply_valid=1;
   do @(posedge udp_clk);while(!ps_reply_ready);
   @(negedge udp_clk);ps_reply_valid=0;
   wait(owner_completed[64+:64]==(FAULT_CASE==19?5:1));repeat(32)@(negedge udp_clk);
   fd=$fopen("EXTRA_RECOVERY.json","w");
   $fdisplay(fd,"{\"header_errors\":%0d,\"ps_words\":%0d,\"bad_ps_user\":%0d,\"mac_bad_fcs\":%0d,\"reply_value\":%0d,\"legacy_completed\":%0d,\"fault_irq_ps\":%0d}",legacy_protocol_errors,extra_ps_words,extra_bad_user,bad_fcs_seen,ps_reply_data,owner_completed[64+:64],fault_irq_ps);$fclose(fd);
  end
 end endtask

 initial begin admitted_ps_file=$fopen("ADMISSION_PS.tsv","w");admitted_rf_file=$fopen("ADMISSION_RF.tsv","w");rf_output_file=$fopen("ADMISSION_RF_OUTPUT.hex","w");end
 always @(posedge udp_clk)if(extra_capture)begin
  if(ps_valid && dut.ps_ready)$fdisplay(admitted_ps_file,"%0d %016h %02h %1h %0d",udp_cycles,ps_data,ps_keep,ps_last,ps_admitted_length);
  if(dut.core.streams.sm_udp_valid && dut.core.streams.sm_udp_ready)begin
   extra_sm_words=extra_sm_words+1;$fdisplay(admitted_rf_file,"%0d %016h %1h %0d",udp_cycles,dut.core.streams.sm_udp_data,dut.core.streams.sm_udp_last,rf_admitted_length);
  end
 end
 always @(posedge rf_clk)if(extra_capture && rf_upload_valid && rf_upload_ready)begin
  extra_rf_words=extra_rf_words+1;$fdisplay(rf_output_file,"%016h %1h",rf_upload_data,rf_upload_last);
 end
 task rf_probe_operation;begin
  if(kind==40)begin
   sm_write(0,0);sm_write(16,16);sm_write(20,8);sm_write(24,1056);sm_write(0,32'h40000000);
   repeat(128)@(negedge udp_clk);
  end else begin
   extra_send(offset,data);wait(extra_rf_words==1024 && extra_sm_words==1024);
   repeat(64)@(negedge udp_clk);$fflush(admitted_ps_file);$fflush(admitted_rf_file);$fflush(rf_output_file);
   check(!fault_irq_ps && rf_dropped==0,"8192byte good RF admitted");
  end
 end endtask


 wire legacy_origin_ps,legacy_ps_idle,lwe_irq_udp;
 wire [31:0] lwe_fatal,legacy_tracker_faults;wire [63:0] legacy_ps_enqueued,legacy_ps_completed,legacy_ps_completed_ticket;
 wire [11:0] lwe_awaddr,lwe_araddr;wire [31:0] lwe_wdata,lwe_rdata;wire [3:0] lwe_wstrb;
 wire lwe_awvalid,lwe_awready,lwe_wvalid,lwe_wready,lwe_bvalid,lwe_bready,lwe_arvalid,lwe_arready,lwe_rvalid,lwe_rready;
 wire [1:0] lwe_bresp,lwe_rresp;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) lwe_bus(
  .axi_clk(udp_clk),.s_awaddr(lwe_awaddr),.s_awvalid(lwe_awvalid),.s_awready(lwe_awready),
  .s_wdata(lwe_wdata),.s_wstrb(lwe_wstrb),.s_wvalid(lwe_wvalid),.s_wready(lwe_wready),
  .s_bresp(lwe_bresp),.s_bvalid(lwe_bvalid),.s_bready(lwe_bready),.s_araddr(lwe_araddr),.s_arvalid(lwe_arvalid),.s_arready(lwe_arready),
  .s_rdata(lwe_rdata),.s_rresp(lwe_rresp),.s_rvalid(lwe_rvalid),.s_rready(lwe_rready));
 integer legacy_tag_file;
 initial legacy_tag_file=$fopen("LEGACY_ORIGIN.tsv","w");
 always @(posedge udp_clk)if(run_udp_resetn)begin
  if(legacy_valid && legacy_ready && legacy_last)$fdisplay(legacy_tag_file,"Q %0d %0d %0d",owner_enqueued[64+:64]+1,legacy_origin_ps,dut.lwe_ticket);
  if(dut.origin_queue.pop)$fdisplay(legacy_tag_file,"C %0d %0d %0d",owner_completed[64+:64],dut.origin_queue.tickets[dut.origin_queue.rd],legacy_ps_completed);
 end
 task lwe_operation;begin
  if(kind==42)lwe_bus.read_reg(offset,2,reply_data,reply_response);
  else lwe_bus.write_reg(offset,data,15,mode,stalls,reply_response);
 end endtask


 wire [11:0] pf_awaddr,pf_araddr;wire [31:0] pf_wdata,pf_rdata,pf_local_faults;wire [3:0] pf_wstrb;
 wire pf_awvalid,pf_awready,pf_wvalid,pf_wready,pf_bvalid,pf_bready,pf_arvalid,pf_arready,pf_rvalid,pf_rready,pf_irq_ps;
 wire [1:0] pf_bresp,pf_rresp;
 integer pf_ps_cycles=0;
 always @(posedge ps_clk)pf_ps_cycles<=pf_ps_cycles+1;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) pf_bus(
  .axi_clk(ps_clk),.s_awaddr(pf_awaddr),.s_awvalid(pf_awvalid),.s_awready(pf_awready),
  .s_wdata(pf_wdata),.s_wstrb(pf_wstrb),.s_wvalid(pf_wvalid),.s_wready(pf_wready),
  .s_bresp(pf_bresp),.s_bvalid(pf_bvalid),.s_bready(pf_bready),.s_araddr(pf_araddr),.s_arvalid(pf_arvalid),.s_arready(pf_arready),
  .s_rdata(pf_rdata),.s_rresp(pf_rresp),.s_rvalid(pf_rvalid),.s_rready(pf_rready));
 task pf_access;begin
  if(kind==44)pf_bus.read_reg(offset,2,reply_data,reply_response);
  else pf_bus.write_reg(offset,data,15,mode,stalls,reply_response);
 end endtask

 localparam GUARD_CASE=0;
 reg [191:0] guard_frozen_enqueued,guard_frozen_completed;
 reg [447:0] guard_frozen_bank;
 integer guard_dma_beats=0,guard_term_visible=0;
 task guard_fault_operation;integer n,fd;reg saw_term;begin
  case(kind)
   49:begin
    $fflush(axis_file);$fflush(wire_file);$fflush(tap_file);$fflush(owner_file);$fflush(ps_file);$fflush(target_file);$fflush(hrt_file);
   end
   46:begin
    check(offset==GUARD_CASE && data==2,"guard fault identity");
    check(owner_completed[0+:64]==1 && owner_completed[64+:64]==0 && owner_completed[128+:64]==0,"normal MAC prefix");
    if(GUARD_CASE==3)begin
     dma_send(64'h00000000cafe0005,15,1);guard_dma_beats=1;wait(owner_enqueued[64+:64]==1);@(negedge udp_clk);
    end else if(GUARD_CASE==6)begin
     $readmemh("NATIVE_HRT_2.hex",packet);
     for(n=0;n<12;n=n+1)dma_send(packet[n],255,n==11);
     guard_dma_beats=12;wait(owner_enqueued[0+:64]==2);saw_term=0;
     while(!saw_term)begin @(negedge udp_clk);for(n=0;n<8;n=n+1)if(xgmii_ctrl[n] && xgmii_data[n*8+:8]==8'hfd)saw_term=1;end
     guard_term_visible=1;
    end else if(GUARD_CASE!=2)begin $readmemh("NATIVE_HRT_2.hex",packet);dma_send(packet[0],255,0);guard_dma_beats=1;end
    check(owner_completed=={64'd0,64'd0,64'd1},"pending frame not credited before fault");
    guard_frozen_completed=owner_completed;
    case(GUARD_CASE)
     1,2:begin mac_rx_resetn=0;#19;mac_rx_resetn=1;end
     3:begin cfg_rf_resetn=0;#19;cfg_rf_resetn=1;end
     4:begin @(negedge udp_clk);udp_on=0;#13;mac_rx_resetn=0;#19;mac_rx_resetn=1;repeat(12)@(negedge ps_clk);check(pf_irq_ps && !snapshot_valid_ps,"early PS IRQ without UDP bank");end
     5:begin @(negedge rf_clk);rf_on=0;cfg_rf_resetn=0;#19;cfg_rf_resetn=1;end
     6:begin udp_resetn=0;#19;udp_resetn=1;end
     7:begin ps_resetn=0;#19;ps_resetn=1;end
     8:begin protocol_injection_active=1;extra_send(6,16);end
     9:begin @(negedge ps_clk);ps_on=0;mac_rx_resetn=0;#19;mac_rx_resetn=1;repeat(32)@(negedge udp_clk);check(!snapshot_valid_ps,"stopped PS cannot publish");ps_on=1;end
    endcase
    repeat(16)@(negedge ps_clk);check(pf_irq_ps,"fault IRQ in PS domain");
    fd=$fopen("PFS_INJECTION.json","w");$fdisplay(fd,"{\"case\":%0d,\"pf_irq\":%0d,\"parent_irq\":%0d,\"snapshot_valid\":%0d,\"udp_stopped\":%0d,\"dma_beats\":%0d,\"term_visible\":%0d}",GUARD_CASE,pf_irq_ps,fault_irq_ps,snapshot_valid_ps,!udp_on,guard_dma_beats,guard_term_visible);$fclose(fd);
   end
   47:begin
    udp_on=1;rf_on=1;ps_on=1;wait(snapshot_valid_ps && dut.pf_status.captured);repeat(8)@(negedge ps_clk);
    check(!run_udp_resetn && !run_rf_resetn && owner_completed===guard_frozen_completed,"fenced pending completion prefix");
    guard_frozen_enqueued=owner_enqueued;guard_frozen_bank=snapshot_ps;
    fd=$fopen("PFS_FENCED_BANK.json","w");
    $fdisplay(fd,"{\"causes\":%0d,\"raw_reset\":%0d,\"enqueued\":[%0d,%0d,%0d],\"completed\":[%0d,%0d,%0d]}",snapshot_ps[447:416],snapshot_ps[415:384],snapshot_ps[192+:64],snapshot_ps[256+:64],snapshot_ps[320+:64],snapshot_ps[0+:64],snapshot_ps[64+:64],snapshot_ps[128+:64]);$fclose(fd);
   end
   48:begin
    repeat(16)@(negedge ps_clk);check(!dma_tx_ready && !dma_rx_valid && !in_re_ready && !return_input_ready,"post-fault data gates");
    udp_resetn=0;#19;udp_resetn=1;repeat(16)@(negedge ps_clk);
    check(snapshot_ps===guard_frozen_bank && owner_completed===guard_frozen_completed && owner_enqueued===guard_frozen_enqueued,"immutable bank and completion prefix");
    check(dut.pf_status.nonce==777 && dut.pf_status.bank===guard_frozen_bank && !run_udp_resetn && !run_rf_resetn,"no reset adoption");
    $fflush(axis_file);$fflush(wire_file);$fflush(owner_file);$fflush(hrt_file);
    fd=$fopen("PFS_FINAL.json","w");$fdisplay(fd,"{\"case\":%0d,\"prefix_preserved\":true,\"bank_immutable\":true,\"reset_rearmed\":false,\"inputs\":%0d}",GUARD_CASE,inputs);$fclose(fd);finished=1;
   end
  endcase
 end endtask


 // TEST MODEL ONLY: simple DMA CR/SR, not the vendor AXI DMA/datamover IP.
 reg [31:0] dmq_tx_cr=32'h10001,dmq_rx_cr=32'h20001;
 reg [31:0] dmq_tx_sr=2,dmq_rx_sr=2;
 integer dmq_tx_delay=0,dmq_rx_delay=0,dmq_file;
 initial dmq_file=$fopen("DMA_STOP_MODEL.tsv","w");
 always @(posedge ps_clk)begin
  if(dmq_tx_delay>0)begin dmq_tx_delay<=dmq_tx_delay-1;if(dmq_tx_delay==1)dmq_tx_sr<=1;end
  if(dmq_rx_delay>0)begin dmq_rx_delay<=dmq_rx_delay-1;if(dmq_rx_delay==1)dmq_rx_sr<=1;end
 end
 task dma_stop_access;begin
  @(negedge ps_clk);
  if(kind==50)begin
   case(offset)
    0:reply_data=dmq_tx_cr;4:reply_data=dmq_tx_sr;
    'h30:reply_data=dmq_rx_cr;'h34:reply_data=dmq_rx_sr;
    default:reply_response=2;
   endcase
  end else begin
   check(!(data&32'h701d),"stop only safe CR value");
   case(offset)
    0:begin dmq_tx_cr=data;dmq_tx_delay=3;end
    'h30:begin dmq_rx_cr=data;dmq_rx_delay=5;end
    default:reply_response=2;
   endcase
  end
  $fdisplay(dmq_file,"%0d %0d %0h %08h %08h %08h %08h %08h %0d %0d",serial,kind,offset,data,dmq_tx_cr,dmq_tx_sr,dmq_rx_cr,dmq_rx_sr,udp_on,ps_on);
  $fflush(dmq_file);
 end endtask


 wire [11:0] bm_awaddr,bm_araddr;wire [31:0] bm_wdata,bm_rdata;wire [3:0] bm_wstrb;
 wire bm_awvalid,bm_awready,bm_wvalid,bm_wready,bm_bvalid,bm_bready,bm_arvalid,bm_arready,bm_rvalid,bm_rready;
 wire [1:0] bm_bresp,bm_rresp;
 wire bm_bulk,bm_bound,bm_fatal,bm_enter_ready,bm_leave_ready,bm_deferred;
 wire [63:0] bm_lifetime,bm_upload;
 wire [31:0] bm_total,bm_remaining_in,bm_remaining_out,bm_local_faults,bm_path_faults;
 reg [71:0] bulk_stim[0:4095];integer bulk_fd,bulk_n,bulk_wait,bulk_frame=10;
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) bm_bus(
  .axi_clk(udp_clk),.s_awaddr(bm_awaddr),.s_awvalid(bm_awvalid),.s_awready(bm_awready),
  .s_wdata(bm_wdata),.s_wstrb(bm_wstrb),.s_wvalid(bm_wvalid),.s_wready(bm_wready),
  .s_bresp(bm_bresp),.s_bvalid(bm_bvalid),.s_bready(bm_bready),.s_araddr(bm_araddr),.s_arvalid(bm_arvalid),.s_arready(bm_arready),
  .s_rdata(bm_rdata),.s_rresp(bm_rresp),.s_rvalid(bm_rvalid),.s_rready(bm_rready));
 initial bulk_fd=$fopen("BULK_DMA_TRACE.tsv","w");
 // Own a frame ordinal here instead of racing the inherited DMA observer's
 // blocking LAST increment in another always block.
 always @(posedge udp_clk)if(bulk_capture && dma_rx_valid && dma_rx_ready)begin
  $fdisplay(bulk_fd,"%0d %016h %02h %0d %0d %0d",bulk_frame,dma_rx_data,dma_rx_keep,dma_rx_last,bm_bulk,bm_upload);
  if(dma_rx_last)bulk_frame=bulk_frame+1;
 end
 reg bulk_user_request=0;integer bulk_user_injected=0;
 always @(negedge udp_clk)begin
  if(bulk_user_request && bulk_user_injected==0 && ps_valid && ps_last && dut.ps_ready)begin force dut.ps_user=1'b1;bulk_user_injected=1;end
  else if(bulk_user_injected==1)begin release dut.ps_user;bulk_user_injected=2;end
 end
 task bulk_operation;begin
  case(kind)
   60:bm_bus.read_reg(offset,2,reply_data,reply_response);
   61:bm_bus.write_reg(offset,data,15,mode,stalls,reply_response);
   62:begin
    check(data>0 && data<=4096,"bulk wire stimulus bound");
    $readmemh($sformatf("BULK_WIRE_%0d.hex",offset),bulk_stim,0,data-1);
    for(bulk_n=0;bulk_n<data;bulk_n=bulk_n+1)begin
     @(negedge mac_rx_clk);xgmii_rx_data=bulk_stim[bulk_n][63:0];xgmii_rx_ctrl=bulk_stim[bulk_n][71:64];
    end
    @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
    repeat(64)@(negedge udp_clk);reply_data=dma_packets;
   end
   63:begin bulk_hold=data!=0;repeat(8)@(negedge udp_clk);reply_data=dma_packets;end
   64:begin
    bulk_wait=0;
    while(dma_packets<offset && bulk_wait<131072 && !fault_irq_ps)begin @(negedge udp_clk);bulk_wait=bulk_wait+1;end
    check(dma_packets==offset && !fault_irq_ps,"bounded bulk DMA packet delivery");
    repeat(8)@(negedge udp_clk);reply_data=dma_packets;$fflush(bulk_fd);
   end
   66:begin
    bulk_wait=0;
    while((offset==0?bm_remaining_in!=0:offset==1?!bm_deferred:!bm_leave_ready) && bulk_wait<131072 && !fault_irq_ps)
     begin @(negedge udp_clk);bulk_wait=bulk_wait+1;end
    check(!fault_irq_ps && (offset==0?bm_remaining_in==0:offset==1?bm_deferred:bm_leave_ready),"bounded bulk boundary");
    reply_data=dma_packets;
   end


   77:begin
    repeat(16)@(negedge ps_clk);
    check(inputs==0 && selected==0 && dma_packets==data && !rx_permit,"SDK idle FFT and exact RX tickets");
    check(!bm_fatal && !bm_bulk && bm_lifetime==777 && bm_upload==9 && bm_remaining_in==0 && bm_remaining_out==0,"SDK final bulk session");
    check(!pf_irq_ps && !fault_irq_ps && dma_udp_faults==0 && dma_ps_faults==0 && bm_path_faults==0 && bm_local_faults==0,"SDK normal path faults");
    check(rx_committed==data && rx_delivered==data && ps_dropped==0 && ps_admitted==data-1 && ps_delivered==data-1,"SDK receive denominators");
    check(tx_committed==3 && tx_delivered==3 && hrt_routed==1 && reply_routed==2,"SDK MM2S frame denominators");
    check(owner_completed=={64'd0,64'd2,64'd1} && dut.lwe.retired==2 && dut.core.core.event_source.retired==1,"SDK same-frame wire retirement");
    file=$fopen("SDK_RTL_FINAL.json","w");
    $fdisplay(file,"{\"packets\":%0d,\"rx_delivered\":%0d,\"tx_delivered\":%0d,\"ps_admitted\":%0d,\"ps_delivered\":%0d,\"ps_dropped\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"inputs\":%0d,\"selected\":%0d}",dma_packets,rx_delivered,tx_delivered,ps_admitted,ps_delivered,ps_dropped,dut.lwe.retired,dut.core.core.event_source.retired,inputs,selected);$fclose(file);
    $fflush(wire_file);$fflush(tap_file);$fflush(bulk_fd);finished=1;
   end
   67:begin dma_send({32'd0,data},15,1);end
   73:begin
    check(inputs==0 && selected==0 && dma_packets==1 && dut.core.core.event_source.retired==1,"quick actual HRC prefix, FFT idle");
    bulk_capture=1;bulk_frame=dma_packets+1;
    $fflush(wire_file);$fflush(axis_file);$fflush(tap_file);reply_data=dma_packets;
   end
   76:begin
    bulk_wait=0;while(!pf_irq_ps && bulk_wait<131072)begin @(negedge ps_clk);bulk_wait=bulk_wait+1;end
    check(pf_irq_ps,"bounded whole-frame rejection IRQ before C poll");
    file=$fopen("BULK_REJECTION_OBSERVATION.json","w");
    $fdisplay(file,"{\"irq\":%0d,\"user_injected\":%0d,\"packets\":%0d,\"rejected\":%0d,\"path_faults\":%0d}",pf_irq_ps,bulk_user_injected,dma_packets,ps_dropped,bm_path_faults);$fclose(file);
   end
   70:begin protocol_injection_active=1;bulk_user_request=1;end
   69:begin
    check(inputs==0 && selected==0 && dut.lwe.retired==1 && dma_packets==2 && rx_permit,"bulk RX owned before reset fault");
    guard_frozen_completed=owner_completed;
    case(offset)
     0:begin
      $readmemh($sformatf("BULK_WIRE_%0d.hex",data),bulk_stim,0,31);
      for(bulk_n=0;bulk_n<32;bulk_n=bulk_n+1)begin
       @(negedge mac_rx_clk);xgmii_rx_data=bulk_stim[bulk_n][63:0];xgmii_rx_ctrl=bulk_stim[bulk_n][71:64];
      end
      mac_rx_resetn=0;#19;mac_rx_resetn=1;xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
     end
     1:begin @(negedge udp_clk);udp_on=0;#13;mac_rx_resetn=0;#19;mac_rx_resetn=1;repeat(12)@(negedge ps_clk);check(pf_irq_ps && !snapshot_valid_ps,"early IRQ while UDP stopped");end
     2:begin @(negedge rf_clk);rf_on=0;cfg_rf_resetn=0;#19;cfg_rf_resetn=1;end
     3:begin ps_resetn=0;#19;ps_resetn=1;end
    endcase
    repeat(16)@(negedge ps_clk);check(pf_irq_ps,"bulk fault early IRQ");
    file=$fopen("BULK_FAULT_INJECTION.json","w");
    $fdisplay(file,"{\"case\":%0d,\"irq\":%0d,\"bank\":%0d,\"udp_stopped\":%0d,\"packets\":%0d}",offset,pf_irq_ps,snapshot_valid_ps,!udp_on,dma_packets);$fclose(file);
   end
   71:begin
    if(offset<6)begin
     udp_on=1;rf_on=1;ps_on=1;
     bulk_wait=0;while(!(snapshot_valid_ps && dut.pf_status.captured) && bulk_wait<131072)begin @(negedge ps_clk);bulk_wait=bulk_wait+1;end
     check(snapshot_valid_ps && dut.pf_status.captured && !run_udp_resetn && !run_rf_resetn,"bounded fault bank after clock resume");
     guard_frozen_completed=owner_completed;guard_frozen_bank=snapshot_ps;
    end else begin check(!pf_irq_ps && run_udp_resetn && run_rf_resetn,"software DMA error is not a PL fence");guard_frozen_completed=owner_completed;end
    reply_data=dma_packets;
   end
   72:begin
    repeat(16)@(negedge ps_clk);
    check(inputs==0 && selected==0 && dma_packets==data && owner_completed===guard_frozen_completed && dut.lwe.retired==1,"fault completion prefix preserved, no FFT input");
    // Halt is checked in the sole SDK register image by the C actor.
    if(offset<6)begin
     check(pf_irq_ps && !dma_tx_ready && !dma_rx_valid && !in_re_ready && !return_input_ready,"PL gates closed");
     udp_resetn=0;#19;udp_resetn=1;repeat(16)@(negedge ps_clk);
     check(snapshot_ps===guard_frozen_bank && owner_completed===guard_frozen_completed && dut.pf_status.nonce==777,"fault bank immutable, no warm adoption");
    end
    file=$fopen("BULK_FAULT_FINAL.json","w");
    $fdisplay(file,"{\"case\":%0d,\"packets\":%0d,\"irq\":%0d,\"bank\":%0d,\"udp_run\":%0d,\"rf_run\":%0d,\"causes\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"inputs\":%0d,\"selected\":%0d,\"user_injected\":%0d}",offset,dma_packets,pf_irq_ps,snapshot_valid_ps,run_udp_resetn,run_rf_resetn,snapshot_ps[447:416],dut.lwe.retired,dut.core.core.event_source.retired,inputs,selected,bulk_user_injected);$fclose(file);
    $fflush(wire_file);$fflush(tap_file);$fflush(bulk_fd);$fflush(dmq_file);finished=1;
   end
   68:begin
    check(!rx_permit && dma_rx_words==0 && offset==dma_packets+1 && data==8192,"same-owner one-packet S2MM permit");
    rx_permit=1;$fdisplay(rx_permit_file,"%0d %0d %0d",serial,offset,data);$fflush(rx_permit_file);reply_data=offset;
   end
   65:begin
    check(!bm_fatal && !bm_bulk && bm_lifetime==777 && bm_upload==9 && bm_remaining_in==0 && bm_remaining_out==0,"HSC final bulk identity");
    check(!pf_irq_ps && !fault_irq_ps && dma_udp_faults==0 && dma_ps_faults==0 && bm_path_faults==0 && bm_local_faults==0,"HSC final faults");
    check(dma_packets==data && rx_committed==rx_delivered && rx_delivered==data && ps_dropped==0 && ps_admitted==ps_delivered && tx_committed==11 && tx_delivered==11 && hrt_routed==8 && reply_routed==3,"HSC final one-DMA counts");
    check(owner_completed=={64'd12,64'd6,64'd8} && legacy_ps_completed==3 && dut.lwe.retired==3 && !rx_permit,"HSC exact ACK and next command retirement");
    file=$fopen("SESSION_FULL_COUNTS.json","w");
    $fdisplay(file,"{\"packets\":%0d,\"rx_delivered\":%0d,\"tx_delivered\":%0d,\"ps_admitted\":%0d,\"ps_delivered\":%0d,\"ps_dropped\":%0d,\"lwe_retired\":%0d,\"last_ticket\":%0d,\"owner_completed\":[%0d,%0d,%0d]}",dma_packets,rx_delivered,tx_delivered,ps_admitted,ps_delivered,ps_dropped,dut.lwe.retired,legacy_ps_completed_ticket,owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64]);$fclose(file);
    $fflush(bulk_fd);finished=1;
   end
  endcase
 end endtask


 reg lbm_on=0,lbm_dclk=0,lbm_lclk=0;reg [94:0] lbm_gpio=0;
 always begin #5;if(lbm_on && io_clock)lbm_dclk=~lbm_dclk;else lbm_dclk=0;end
 always begin #8.138020833;if(lbm_on && io_clock)lbm_lclk=~lbm_lclk;else lbm_lclk=0;end
 reg [255:0] lbm_sdata=0;reg [31:0] lbm_skeep=0;reg lbm_slast=0,lbm_svalid=0;
 wire lbm_sready;wire [255:0] lbm_mdata;wire [31:0] lbm_mkeep;wire lbm_mlast,lbm_mvalid;
 wire lbm_mready;reg lbm_unit=0;wire lbm_ld,lbm_lp,lbm_st,lbm_dr,lbm_lr;
 integer lbm_input_file,lbm_output_file,lbm_in_words=0,lbm_in_bytes=0,lbm_out_words=0,lbm_out_bytes=0,lbm_stalls=0,lbm_lcycles=0;
 reg lbm_held=0;reg [288:0] lbm_held_word;reg [288:0] lbm_words[0:255];
 initial begin lbm_input_file=$fopen("LBM_INPUT.hex","w");lbm_output_file=$fopen("LBM_OUTPUT.hex","w");end

 reg sample_resetn=0,sample_cfg_valid=0,sample_capture=0,sample_ready=0;
 reg [31:0] sample_control=0,sample_storage=0;
 wire sample_cfg_ready,sample_configured,sample_valid,sample_last,sample_trigger,sample_stopped,sample_wait;
 wire [63:0] sample_data,sample_vectors,sample_count,sample_frames,sample_dma_lasts;
 wire [7:0] sample_keep;wire [3:0] sample_faults;
 integer sample_file,sample_pairs=0,sample_cycles=0;reg sample_held=0;reg [72:0] sample_held_word;
 initial sample_file=$fopen("SAMPLE_OUTPUT.tsv","w");
 always @(negedge lbm_lclk)sample_ready=sample_capture && sample_cycles%7!=0 && sample_cycles%11!=1;
 always @(posedge lbm_lclk)begin
  sample_cycles=sample_cycles+1;
  if(sample_held)check(sample_valid && {sample_last,sample_keep,sample_data}===sample_held_word,"sample held pair stable");
  sample_held=sample_valid && !sample_ready;sample_held_word={sample_last,sample_keep,sample_data};
  if(sample_valid && sample_ready)begin
   check(sample_keep==255 && lbm_st && !sample_faults,"sample accepted only with complete pair and synchronized START");
   sample_pairs=sample_pairs+1;$fdisplay(sample_file,"%016h %02h %1h %1h",sample_data,sample_keep,sample_last,sample_trigger);
  end
 end

 wire [63:0] dsp_grid_words,dsp_ofdm_words,dsp_dac_words;
 tx_continuous_dsp_path dsp(.clk(rf_clk),.ctrl_clk(ctrl_clk),.resetn(rf_local_resetn),.ctrl_resetn(ctrl_resetn),.observe_clock(dsp_on),
  .s_data(rf_upload_data),.s_valid(rf_upload_valid),.s_last(rf_upload_last),.s_ready(rf_upload_ready),
  .commit_event(commit_event),.release_event(release_event),.start_event(start_event),.complete_event(complete_event),
  .status_rf(p3_status_rf),.grid_words(dsp_grid_words),.ofdm_words(dsp_ofdm_words),.dac_words(dsp_dac_words));
 // Passive pre-edge capture; no observer port drives the SDK/DSP or its clocks.
 dac_clock_witness_001 #(.MAX_SAMPLES(64'd67108864),.MAX_ROWS(64'd2097152)) dac_clock_witness(
  .clk(rf_clk),.resetn(dsp.resetn),.ctrl_resetn(dsp.ctrl_resetn),.observe_clock(dsp.observe_clock),
  .dac_valid(dsp.dac_valid),.dac_ready(dsp.up_dut.m00_axis_tready),.dac_keep(dsp.dac_keep),
  .dac_last(dsp.dac_last),.dac_trigger(dsp.dac_trigger),.starvation(dsp.starvation),
  .status_rf(dsp.status_rf),.profile_version(dsp.profile_version),.dac_data(dsp.dac_data));
 longint unsigned dac_last_rf_posedge_ps=0;
 always @(posedge rf_clk)dac_last_rf_posedge_ps<=$realtime*1000.0;
 final begin : dac_clock_boundary
  integer boundary_file;
  boundary_file=$fopen("DAC_CLOCK_BOUNDARY.json","w");
  $fdisplay(boundary_file,"{\"rf_posedges\":%0d,\"dsp_posedges\":%0d,\"last_rf_posedge_ps\":%0d,\"finished\":%0d,\"failed\":%0d}",
   rf_cycles,dsp.cycles,dac_last_rf_posedge_ps,finished,failed);
  $fclose(boundary_file);
 end
 integer tx_load_file;
 initial tx_load_file=$fopen("TX_LOAD.tsv","w");
 always @(posedge lbm_dclk)if(lbm_svalid&&lbm_sready)$fdisplay(tx_load_file,"%064h",lbm_sdata);


 integer tx72_file,tx72_words=0,tx72_lasts=0,tx72_wait;
 initial tx72_file=$fopen("TX72_UPLOAD.tsv","w");
 always @(posedge rf_clk)if(rf_local_resetn&&rf_upload_valid&&rf_upload_ready)begin
  check(rf_upload_last==(tx72_words%12180==12179),"TX72 radio MSS grid LAST");
  $fdisplay(tx72_file,"%016h %1h %0d",rf_upload_data,rf_upload_last,tx72_words);
  tx72_words=tx72_words+1;if(rf_upload_last)tx72_lasts=tx72_lasts+1;
 end

 task tx72_operation;begin
  case(kind)
   120:sm_bus.read_reg(offset,2,reply_data,reply_response);
   121:sm_bus.write_reg(offset,data,15,0,2,reply_response);
   122:begin check(data>0&&data<=20,"bounded original handler delay");#(data*1000);end
   124:dsp.profile_bus.read_reg(offset,2,reply_data,reply_response);
   125:dsp.profile_bus.write_reg(offset,data,15,0,2,reply_response);
   128:dsp.command_bus.read_reg(offset,2,reply_data,reply_response);
   129:dsp.command_bus.write_reg(offset,data,15,0,2,reply_response);
   130:begin $fflush(wire_file);$fflush(axis_file);end
   127:begin check(data==1&&!dsp_on,"start one uninterrupted model clock epoch");dsp_on=1;end
   126:begin
    check(offset==1&&data==247552,"two-frame continuous drain identity");tx72_wait=0;
    while(!dsp.tx_owner.owner.owner.core.finished&&tx72_wait<1200000)begin @(negedge rf_clk);tx72_wait++;end
    check(dsp.tx_owner.owner.owner.core.finished&&dsp_dac_words==data,"continuous END completed in actual RF core");
    repeat(4)@(negedge rf_clk);dsp.flush();reply_data=dsp_dac_words;
   end
   123:begin
    tx72_wait=0;
    while(tx72_words<data&&tx72_wait<1048576)begin @(negedge rf_clk);tx72_wait++;end
    check(tx72_words==data&&!pf_irq_ps&&!fault_irq_ps&&!legacy_faults,"actual SDK/MAC grid ingress");
    $fflush(tx72_file);reply_data=tx72_words;
    if(offset==1)begin
     check(tx72_words==24360&&tx72_lasts==2&&rf_admitted==24&&rf_delivered==24&&rf_dropped==0,"two distinct grids via24 actual UDP fragments");
     check(inputs==15360&&selected==12180&&job>=137&&dut.core.core.event_source.retired==job,"same HSC/HFS/HMS normal SDK TX and exact Context RX");
     check(dsp_grid_words==24360&&dsp_ofdm_words==30944&&dsp_dac_words==247552&&dsp.tx_owner.owner.owner.core.finished,"full original IFFT/CP/FIR with TCC1 END");
     file=$fopen("TX72_FINAL.json","w");
     $fdisplay(file,"{\"grid_words\":%0d,\"grid_lasts\":%0d,\"rf_admitted\":%0d,\"rf_delivered\":%0d,\"rf_dropped\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"input_fft_beats\":%0d}",tx72_words,tx72_lasts,rf_admitted,rf_delivered,rf_dropped,dut.lwe.retired,dut.core.core.event_source.retired,inputs);$fclose(file);
     dsp.flush();$fflush(tx_load_file);file=$fopen("TX_CONTINUOUS_DSP_FINAL.json","w");
     $fdisplay(file,"{\"grid_words\":%0d,\"ofdm_words\":%0d,\"dac_words\":%0d,\"core_faults\":%0d,\"frontend_faults\":%0d,\"legacy_arm\":%0d,\"epoch\":%0d}",dsp_grid_words,dsp_ofdm_words,dsp_dac_words,dsp.tx_owner.owner.owner.core.faults,dsp.frontend_faults,dsp.legacy_arm,dsp.tx_owner.owner.owner.core.epoch);$fclose(file);
     combined_final();$fflush(wire_file);$fflush(tap_file);finished=1;
    end
   end
  endcase
 end endtask

 task sample_operation;integer waits,fd;begin
  case(kind)
   100:begin
    lbm_on=1;repeat(8)@(negedge lbm_lclk);sample_resetn=1;repeat(8)@(negedge lbm_lclk);
    check(sample_cfg_ready && !lbm_st,"profile bound before start");sample_control=offset;sample_storage=data;sample_cfg_valid=1;
    @(negedge lbm_lclk);sample_cfg_valid=0;@(negedge lbm_lclk);
    check(sample_configured && !sample_faults,"sample profile accepted");lbm_on=0;
   end
   101:begin
    check(data>0 && data<=65536,"bounded two-frame sample pair count");sample_capture=1;lbm_on=1;waits=0;
    while(sample_pairs<data && waits<12*data+2048)begin @(negedge lbm_lclk);waits=waits+1;end
    check(sample_pairs==data && sample_frames==2 && sample_count==2*data && !sample_faults,"two exact logical sample frames");
    sample_capture=0;sample_ready=0;lbm_on=0;reply_data=sample_pairs;$fflush(sample_file);$fflush(lbm_output_file);
   end
   102:begin
    lbm_on=1;repeat(64)@(negedge lbm_dclk);lbm_on=0;
    check(inputs==0 && selected==0 && dut.core.core.event_source.retired==1 && dut.lwe.retired==2,"same HSC SDK MAC completion with FFT idle");
    check(lbm_in_bytes==data && sample_frames==2 && !sample_faults && lbm_st && sample_configured,"sample final upload and profile identity");
    fd=$fopen("SAMPLE_FINAL.json","w");
    $fdisplay(fd,"{\"case\":%0d,\"input_words\":%0d,\"input_bytes\":%0d,\"raw_words\":%0d,\"raw_bytes\":%0d,\"pairs\":%0d,\"samples\":%0d,\"frames\":%0d,\"vectors\":%0d,\"dma_lasts\":%0d,\"faults\":%0d,\"stalls\":%0d,\"packets\":%0d,\"tx_delivered\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"inputs\":%0d,\"selected\":%0d}",offset,lbm_in_words,lbm_in_bytes,lbm_out_words,lbm_out_bytes,sample_pairs,sample_count,sample_frames,sample_vectors,sample_dma_lasts,sample_faults,lbm_stalls,dma_packets,tx_delivered,dut.lwe.retired,dut.core.core.event_source.retired,inputs,selected);$fclose(fd);
    $fflush(wire_file);$fflush(tap_file);$fflush(lbm_input_file);$fflush(lbm_output_file);$fflush(sample_file);
   end
  endcase
 end endtask

 helix_lbm_sample_path lbm_path(.dma_clk(lbm_dclk),.loop_clk(lbm_lclk),.dma_resetn(1'b1),.loop_resetn(sample_resetn),.gpio(lbm_gpio),
 .s_data(lbm_sdata),.s_keep(lbm_skeep),.s_last(lbm_slast),.s_valid(lbm_svalid),.s_ready(lbm_sready),
 .cfg_valid(sample_cfg_valid),.cfg_control(sample_control),.cfg_storage_bytes(sample_storage),.cfg_ready(sample_cfg_ready),.configured(sample_configured),
 .m_data(sample_data),.m_keep(sample_keep),.m_last(sample_last),.m_valid(sample_valid),.m_ready(sample_ready),.trigger(sample_trigger),
 .faults(sample_faults),.stopped(sample_stopped),.wait_input(sample_wait),.vector_count(sample_vectors),.sample_count(sample_count),.frame_count(sample_frames),.dma_last_count(sample_dma_lasts),
 .load_sync(lbm_ld),.loop_sync(lbm_lp),.start_sync(lbm_st),.dma_run_resetn(lbm_dr),.loop_run_resetn(lbm_lr));
 always @(posedge lbm_dclk)begin
  if(lbm_held && !lbm_unit)check(lbm_svalid && {lbm_slast,lbm_skeep,lbm_sdata}===lbm_held_word,"LBM held input");
  lbm_held=lbm_svalid && !lbm_sready;lbm_held_word={lbm_slast,lbm_skeep,lbm_sdata};
  if(lbm_svalid && !lbm_sready)lbm_stalls=lbm_stalls+1;
  if(lbm_svalid && lbm_sready)begin
   check(lbm_ld && lbm_dr,"LBM READY/VALID share LOAD/reset gate");lbm_in_words=lbm_in_words+1;lbm_in_bytes=lbm_in_bytes+$countones(lbm_skeep);
   $fdisplay(lbm_input_file,"%064h %08h %1h",lbm_sdata,lbm_skeep,lbm_slast);
  end
 end

 always @(posedge lbm_lclk)begin
  lbm_lcycles=lbm_lcycles+1;
  if(lbm_mvalid && lbm_mready)begin
   check(lbm_st && lbm_lr,"LBM synchronized START gate");lbm_out_words=lbm_out_words+1;lbm_out_bytes=lbm_out_bytes+$countones(lbm_mkeep);
   $fdisplay(lbm_output_file,"%064h %08h %1h",lbm_mdata,lbm_mkeep,lbm_mlast);
  end
 end
 task lbm_operation;integer n,limit,waits,before_words,fd;begin
  case(kind)
   90:begin check(offset>=80 && offset<=83 && data<2,"LBM GPIO from C callback");lbm_gpio[offset-78]=data[0];end
   91:begin check(data>0 && data<=2000,"LBM bounded clock advance");lbm_on=1;repeat(data*100)@(negedge lbm_dclk);lbm_on=0;end
   92,96:begin
    check(data>0 && data<=256,"LBM SDK BTT stream bound");$readmemh($sformatf("LBM_TX_%0d.hex",offset),lbm_words,0,data-1);
    limit=kind==96 && data>32?32:data;lbm_on=1;before_words=lbm_in_words;
    for(n=0;n<limit;n=n+1)begin
     lbm_sdata=lbm_words[n][255:0];lbm_skeep=lbm_words[n][287:256];lbm_slast=lbm_words[n][288];lbm_svalid=1;
     waits=0;do begin @(posedge lbm_dclk);waits=waits+1;check(waits<131072,"bounded LBM DMA acceptance");end while(!lbm_sready);
     @(negedge lbm_dclk);
    end
    lbm_svalid=0;lbm_on=0;check(lbm_in_words-before_words==limit,"exact LBM SDK accepted beats");reply_data=limit;$fflush(lbm_input_file);
   end
   94:begin
    lbm_unit=1;lbm_on=1;repeat(64)@(negedge lbm_dclk);check(!lbm_ld && lbm_dr,"constructed LOAD0 while reset released");
    lbm_svalid=1;lbm_sdata=256'h1234;lbm_skeep='1;lbm_slast=1;repeat(8)begin @(negedge lbm_dclk);check(!lbm_sready && lbm_in_words==0,"LOAD0 must backpressure upstream");end
    lbm_svalid=0;lbm_held=0;lbm_unit=0;lbm_on=0;
   end
  endcase
 end endtask

 assign lbm_mdata=lbm_path.raw_data;assign lbm_mkeep=lbm_path.raw_keep;assign lbm_mlast=lbm_path.raw_last;assign lbm_mvalid=lbm_path.raw_valid;assign lbm_mready=lbm_path.raw_ready;

 ps_context_bulk_platform_island #(.BASE_VALID(1),.BASE_ADDR(BASE),.ALLOW_USER_DROP(1),.OWNER_BITS(1)) dut(.*);
 wire [63:0] combined_pending_observation=dut.core.core.pending_frames;
 wire [479:0] combined_owner_observation={owner_enqueued,owner_completed,combined_pending_observation,owner_faults};
 reg [479:0] previous_owner_observation=0;reg owner_observation_seen=0;


 // Finite coexistence gate. RX is new arithmetic stimulus, not RF loopback.
 reg combined_armed=0,combined_launched=0,combined_epoch_closed=0;
 longint combined_start_cycle=0,combined_epoch_stop_cycle=0;
 longint input_dac_overlap=0,tap_dac_overlap=0,ram_writes=0;
 integer context_file,combined_rf_file,combined_rx_file,combined_count_file;
 integer cofactor_checks=0,combined_wait=0,rx_lane;
 // Keep event-qualified identity at its acceptance edge. The live ordinal
 // legitimately returns to zero after retirement and is not a final state.
 rx_context_event_witness context_witness(.clk(rf_clk),.resetn(axis_resetn),
  .enqueue(context_enqueue),.retire(context_retire),.enqueue_context(source_context),
  .retire_context(dut.core.core.frozen_context),.retire_ordinal(context_token_ordinal));
 longint mac_rx_cycles=0;reg rx_wire_frame_active=0;
 initial begin
  context_file=$fopen("CONTEXT_EVENTS.hex","w");combined_rf_file=$fopen("COMBINED_RF_EVENTS.tsv","w");
  combined_rx_file=$fopen("COMBINED_RX_XGMII.hex","w");
 end
 always @(posedge mac_rx_clk)if(!finished)begin
  mac_rx_cycles=mac_rx_cycles+1;
  if(rx_wire_frame_active || xgmii_rx_ctrl!=8'hff || xgmii_rx_data!=64'h0707070707070707)
   $fdisplay(combined_rx_file,"%0d %016h %02h",mac_rx_cycles,xgmii_rx_data,xgmii_rx_ctrl);
  for(rx_lane=0;rx_lane<8;rx_lane=rx_lane+1)if(xgmii_rx_ctrl[rx_lane])begin
   if(xgmii_rx_data[rx_lane*8+:8]==8'hfb)rx_wire_frame_active=1;
   if(xgmii_rx_data[rx_lane*8+:8]==8'hfd)rx_wire_frame_active=0;
  end
 end
 always @(posedge rf_clk)if(!finished)begin
  if(combined_armed && !combined_launched && start_event)begin
   check(capture_running && !input_start && dsp_on,"actual first TX start owns RX source launch");
   combined_launched=1;combined_start_cycle=rf_cycles;input_start=1;stream_clock=1;
  end
  if(context_enqueue)$fdisplay(context_file,"W %0d %0d %0128h",rf_cycles,context_windows+1,source_context);
  if(context_retire)$fdisplay(context_file,"S %0d %0d %0128h",rf_cycles,context_token_ordinal,dut.core.core.frozen_context);
  if(dut.core.core.event_fire)begin
   check(dut.core.core.source_admission_fault === (dut.core.core.source_faults!=0),"actual source admission cofactor");
   cofactor_checks=cofactor_checks+1;
  end
  if(dut.core.core.control.island.receiver.session.selected_fire)
   check(dut.core.core.control.island.receiver.session.producer.write_admission_fault ===
    (dut.core.core.control.island.receiver.session.producer.source_faults!=0),"actual producer admission cofactor");
  if(dut.core.core.control.island.receiver.session.producer.ram_write)ram_writes=ram_writes+1;
  if(data_resetn && din_valid && dsp.dac_valid)input_dac_overlap=input_dac_overlap+1;
  if(dut.core.core.event_fire && dsp.dac_valid)tap_dac_overlap=tap_dac_overlap+1;
  if(combined_epoch_closed)check(!din_valid && !dsp.dac_valid && !dut.core.core.event_fire,"no late source data after finite epoch closure");
  if(combined_launched && (din_valid || dut.core.core.event_fire || dsp.dac_valid || start_event || complete_event || context_enqueue || context_retire))
   $fdisplay(combined_rf_file,"%0d %0d %0d %0d %0d %0d %0d %0d %0d %0d %0d",rf_cycles,
    data_resetn && din_valid,dut.core.core.event_fire,dut.core.core.control.island.receiver.session.selected_fire,
    dsp.s_valid && dsp.s_ready,dsp.ofdm_valid && dsp.up_ready,dsp.dac_valid,
    start_event,complete_event,context_enqueue,context_retire);
 end
 task combined_operation;begin
  case(kind)
   133:begin
    check(capture_running && !input_start && !combined_armed && context_windows==0,"arm one RX source for actual TX start");
    combined_armed=1;
   end
   134:begin
    check(combined_launched && input_start && dsp_on,"actual TX/RX common epoch started");combined_wait=0;
    while((!input_done || owner_completed[128+:64]!=12 || !dsp.tx_owner.owner.owner.core.finished) && combined_wait<1200000)
     begin @(negedge rf_clk);combined_wait=combined_wait+1;end
    check(input_done && owner_completed[128+:64]==12 && dsp.tx_owner.owner.owner.core.finished,"full finite TX END and RX source/MAC TERM complete");
    check(inputs==15360 && words==12180 && selected==12180 && ram_writes==12180,"exact actual RX source/tap/selection/RAM denominators");
    check(input_dac_overlap>0 && tap_dac_overlap>0,"actual same-RF-edge RX input/output overlap with TX DAC valid");
    // Gating idle IPC is allowed only after both finite streams completed.
    // No clock pause is inserted inside the observed TX/RX arithmetic epoch.
    combined_epoch_closed=1;combined_epoch_stop_cycle=rf_cycles;dsp_on=0;stream_clock=0;
    $fflush(context_file);$fflush(combined_rf_file);$fflush(combined_rx_file);$fflush(tap_file);
   end
  endcase
 end endtask
 task combined_final;begin
  check(combined_epoch_closed && !capture_running && owner_idle==7,"finite sources closed and native RX STOP retired");
  check(context_windows==1 && context_source_starts==1 && !context_pending && cofactor_checks==12180,"one exact Context association denominator");
  check(context_witness.faults===0 && context_witness.enqueues==1 && context_witness.retires==1 &&
   context_witness.last_ordinal==1 && !context_witness.pending &&
   context_witness.last_context===context_witness.saved_context,"one exact retained Context event identity");
  check(owner_completed[0+:64]==job && owner_completed[64+:64]==dut.lwe.retired && owner_completed[128+:64]==12,"three actual same-MAC owner completion totals");
  check(validated==job && envelopes==job && rejected==0,"every native control has exactly one actual HRE");
  check((bridge_faults|config_faults|session_faults|tap_faults|serializer_faults|owner_faults|event_fatal|lifetime_faults|context_faults|mac_rx_status_faults|dma_udp_faults|dma_ps_faults|legacy_faults|lwe_fatal|legacy_tracker_faults|pf_local_faults)==0 && !pf_irq_ps && !fault_irq_ps,"healthy combined top no source or platform faults");
  combined_count_file=$fopen("COMBINED_COUNTS.tsv","w");
  $fdisplay(combined_count_file,"jobs %0d",job);$fdisplay(combined_count_file,"inputs %0d",inputs);
  $fdisplay(combined_count_file,"fft_words %0d",words);$fdisplay(combined_count_file,"selected %0d",selected);
  $fdisplay(combined_count_file,"ram_writes %0d",ram_writes);$fdisplay(combined_count_file,"rx_completed %0d",owner_completed[128+:64]);
  $fdisplay(combined_count_file,"hrt_completed %0d",owner_completed[0+:64]);$fdisplay(combined_count_file,"legacy_completed %0d",owner_completed[64+:64]);
  $fdisplay(combined_count_file,"hwe_retired %0d",dut.core.core.event_source.retired);$fdisplay(combined_count_file,"lwe_retired %0d",dut.lwe.retired);
  $fdisplay(combined_count_file,"context_windows %0d",context_windows);$fdisplay(combined_count_file,"context_starts %0d",context_source_starts);
  $fdisplay(combined_count_file,"cofactor_checks %0d",cofactor_checks);$fdisplay(combined_count_file,"mac_rx_good %0d",mac_rx_good_count);
  $fdisplay(combined_count_file,"context_witness_enqueues %0d",context_witness.enqueues);
  $fdisplay(combined_count_file,"context_witness_retires %0d",context_witness.retires);
  $fdisplay(combined_count_file,"context_witness_last_ordinal %0d",context_witness.last_ordinal);
  $fdisplay(combined_count_file,"context_witness_faults %0d",context_witness.faults);
  $fdisplay(combined_count_file,"input_dac_overlap %0d",input_dac_overlap);$fdisplay(combined_count_file,"tap_dac_overlap %0d",tap_dac_overlap);
  $fdisplay(combined_count_file,"start_cycle %0d",combined_start_cycle);$fdisplay(combined_count_file,"epoch_stop_cycle %0d",combined_epoch_stop_cycle);
  $fdisplay(combined_count_file,"tx_grid_words %0d",dsp_grid_words);$fdisplay(combined_count_file,"tx_ofdm_words %0d",dsp_ofdm_words);
  $fdisplay(combined_count_file,"tx_dac_words %0d",dsp_dac_words);$fclose(combined_count_file);
  $fflush(context_file);$fflush(combined_rf_file);$fflush(combined_rx_file);$fflush(axis_file);$fflush(owner_file);$fflush(hre_file);$fflush(ps_file);$fflush(target_file);$fflush(hrt_file);
 end endtask

 ps_axi128_bfm bus(.*);
 native_file_probe probe(.serial(serial),.ready_serial(ready_serial),.stopping(stopping));
 always @(posedge stopping)if(!finished)check(0,"native model cooperative stop");
 task ps_read(input [12:0] address);begin
  ps_serial=ps_serial+1;bus.read32(BASE+address,16'hfff0+serial[15:0],stalls,reply_data,reply_response);
  $fdisplay(ps_file,"R %0d %04h %08h %0d",ps_serial,address,reply_data,reply_response);
 end endtask
 task ps_write(input [12:0] address);begin
  ps_serial=ps_serial+1;bus.write32(BASE+address,data,16'hfff0+serial[15:0],strobe[3:0],mode,stalls,reply_response);
  $fdisplay(ps_file,"W %0d %04h %08h %0d",ps_serial,address,data,reply_response);
 end endtask
 always @(posedge ctrl_clk)begin
  if(dut.core.core.control.island.m_bvalid && dut.core.core.control.island.m_bready)$fdisplay(target_file,"B %0d %0d %0d %08h %0d",dut.core.core.control.island.mailbox.committed_tag,dut.core.core.control.island.m_window,dut.core.core.control.island.m_awaddr,dut.core.core.control.island.m_wdata,dut.core.core.control.island.m_bresp);
  if(dut.core.core.control.island.m_rvalid && dut.core.core.control.island.m_rready)$fdisplay(target_file,"R %0d %0d %0d %08h %0d",dut.core.core.control.island.mailbox.committed_tag,dut.core.core.control.island.m_window,dut.core.core.control.island.m_araddr,dut.core.core.control.island.m_rdata,dut.core.core.control.island.m_rresp);
 end
 always @(posedge rf_clk)begin
  if(data_resetn && din_valid)begin inputs=inputs+1;check(in_re_ready && in_im_ready,"FFT input ready");end
  if(data_resetn && dut.core.core.event_fire)begin
   check(dut.core.core.count_sc==words%870+1 && dut.core.core.count_symbol==(words/870)%14+1,"FFT geometry");
   $fdisplay(tap_file,"%0d %016h %0d %0d %0d",words,dut.core.core.event_data,dut.core.core.event_sof,dut.core.core.event_last,dut.core.core.control.island.receiver.session.selected_fire);
   words=words+1;
  end
  if(dut.core.core.control.island.receiver.session.selected_fire)selected=selected+1;
 end
 always @(posedge udp_clk)begin
  udp_cycles=udp_cycles+1;
  if(udp_resetn)begin
   if(tcc_wire_frame_active||xgmii_ctrl!=8'hff||xgmii_data!=64'h0707070707070707)$fdisplay(wire_file,"%0d %016h %02h",udp_cycles,xgmii_data,xgmii_ctrl);

   for(tcc_lane=0;tcc_lane<8;tcc_lane++)if(xgmii_ctrl[tcc_lane])begin
    if(xgmii_data[tcc_lane*8+:8]==8'hfb)tcc_wire_frame_active=1;
    if(xgmii_data[tcc_lane*8+:8]==8'hfd)tcc_wire_frame_active=0;
   end
   if(!owner_observation_seen || combined_owner_observation!==previous_owner_observation)begin
    owner_observation_seen=1;previous_owner_observation=combined_owner_observation;
   $fdisplay(owner_file,"%0d %0d %0d %0d %0d %0d %0d %0d %08h",udp_cycles,owner_enqueued[0+:64],owner_enqueued[64+:64],owner_enqueued[128+:64],owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64],dut.core.core.pending_frames,owner_faults);
   end
   if(dut.core.core.m_valid && dut.core.core.m_ready)$fdisplay(axis_file,"%0d %0d %016h %02h %1h %1h",udp_cycles,dut.core.core.selected_owner,dut.core.core.m_data,dut.core.core.m_keep,dut.core.core.m_last,dut.core.core.m_user);
   if(e_valid && dut.e_ready)begin
    check(hre_words<12 && e_keep==255 && e_last==(hre_words==11),"actual HRE geometry");
    hre[hre_words]=e_data;hre_words=hre_words+1;$fdisplay(hre_file,"%016h",e_data);
   end
   if(dut.hrt_dma_valid && dut.hrt_dma_ready)begin dma_beats=dma_beats+1;$fdisplay(hrt_file,"%0d %016h ff %1h",udp_cycles,dut.hrt_dma_data,dut.hrt_dma_last);end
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

 initial begin wait(input_start);send_inputs();end

 initial begin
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
     job=offset;hre_words=0;dma_start_packets=dma_packets;
     $readmemh($sformatf("NATIVE_RX_%0d.hex",job),hrc,0,data-1);
     for(j=0;j<data;j=j+1)begin @(negedge mac_rx_clk);xgmii_rx_data=hrc[j][63:0];xgmii_rx_ctrl=hrc[j][71:64];end
     @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
     wait(dma_packets==dma_start_packets+1);repeat(8)@(negedge dma_axis_clk);reply_data=dma_packets;
    end

    3:begin
     check(offset==job,"HRT job");$readmemh($sformatf("NATIVE_HRT_%0d.hex",job),packet);
     for(j=0;j<12;j=j+1)dma_send(packet[j],255,j==11);
     repeat(8)@(negedge udp_clk);reply_data=12;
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
     check(lwe_fatal==0 && legacy_tracker_faults==0 && legacy_ps_enqueued==1 && legacy_ps_completed==1 && legacy_ps_completed_ticket==6 && dut.lwe.retired==1,"LWE exact legacy PS completion");
     file=$fopen("LWE_COUNTS.json","w");
     $fdisplay(file,"{\"enqueued\":%0d,\"completed\":%0d,\"ticket\":%0d,\"retired\":%0d,\"fatal\":%0d,\"tracker_faults\":%0d,\"lane_completed\":%0d}",legacy_ps_enqueued,legacy_ps_completed,legacy_ps_completed_ticket,dut.lwe.retired,lwe_fatal,legacy_tracker_faults,owner_completed[64+:64]);$fclose(file);$fflush(legacy_tag_file);
     check(dma_udp_faults==0 && dma_ps_faults==0 && rx_committed==9 && rx_delivered==9 && tx_committed==9 && tx_delivered==9 && hrt_routed==8 && reply_routed==1,"one DMA pair counters");
     file=$fopen("PS_DMA_COUNTS.json","w");
     $fdisplay(file,"{\"rx_committed\":%0d,\"rx_delivered\":%0d,\"tx_committed\":%0d,\"tx_delivered\":%0d,\"hrt_routed\":%0d,\"reply_routed\":%0d,\"udp_faults\":%0d,\"ps_faults\":%0d}",rx_committed,rx_delivered,tx_committed,tx_delivered,hrt_routed,reply_routed,dma_udp_faults,dma_ps_faults);$fclose(file);
     check(inputs==15360 && words==12180 && selected==12180 && tap_complete==1,"full FFT denominator");
     check(job==8 && owner_completed=={64'd12,64'd4,64'd8} && dut.core.core.event_source.retired==8,"independent completion prefixes");
     check(bridge_faults==0 && config_faults==0 && session_faults==0 && tap_faults==0 && serializer_faults==0 && owner_faults==0 && event_fatal==0 && lifetime_faults==0,"normal native top faults");
     check(validated==8 && rejected==0 && envelopes==8 && owner_idle==7 && !capture_running,"fresh ingress and stopped RX");
     file=$fopen("COUNTS.json","w");
     $fdisplay(file,"{\"input_beats\":%0d,\"fft_words\":%0d,\"selected_words\":%0d,\"ps_callbacks\":%0d,\"axm_targets\":%0d,\"validated_hrc\":%0d,\"owner_completed\":[%0d,%0d,%0d],\"owner_faults\":%0d,\"hwe_retired\":%0d}",inputs,words,selected,ps_serial,dut.core.core.control.island.mailbox.accepted,validated,owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64],owner_faults,dut.core.core.event_source.retired);$fclose(file);$fflush(axis_file);$fflush(wire_file);$fflush(tap_file);$fflush(owner_file);$fflush(ps_file);$fflush(target_file);$fflush(hrt_file);bulk_capture=1;
    end
    16,17,18,19:legacy_operation();
    23,24:fault_operation();
    30,31:recovery_operation();
    40,41:rf_probe_operation();
    42,43:lwe_operation();
    44,45:pf_access();
    90,91,92,94,96:lbm_operation();
    100,101,102:sample_operation();
    133,134:combined_operation();
    120,121,122,123,124,125,126,127,128,129,130:tx72_operation();
    50,51:check(0,"independent DMA stop register image forbidden");
    60,61,62,63,64,65,66,67,68,69,70,71,72,73,76,77:bulk_operation();
    46,47,48,49:guard_fault_operation();
    default:check(0,"unknown native operation");
   endcase
   @(negedge ps_clk);io_clock=0;
   status_file=$fopen($sformatf("NATIVE_STATUS_%06d.json",serial),"w");
   $fdisplay(status_file,"{\"serial\":%0d,\"inputs\":%0d,\"selected\":%0d,\"rx_completed\":%0d,\"hrt_completed\":%0d,\"legacy_completed\":%0d,\"input_done\":%0d,\"unknown_fault_state\":%0d,\"session_faults_hex\":\"%08h\",\"source_faults_hex\":\"%08h\",\"context_faults_hex\":\"%08h\",\"mac_rx_status_faults_hex\":\"%08h\",\"capture_running\":%0d}",serial,inputs,selected,owner_completed[128+:64],owner_completed[0+:64],owner_completed[64+:64],input_done,$isunknown({session_faults,dut.core.core.source_faults,context_faults,mac_rx_status_faults,capture_running}),session_faults,dut.core.core.source_faults,context_faults,mac_rx_status_faults,capture_running);$fclose(status_file);
   reply_file=$fopen($sformatf("WE_REPLY_0_%06d.hex",serial),"w");$fdisplay(reply_file,"%08h %08h %08h %08h %08h",serial,offset,reply_response,reply_data,(pf_ps_cycles*25)/16);$fclose(reply_file);
   file=$fopen($sformatf("WE_REPLY_0_%06d.ready",serial),"w");$fclose(file);
  end
  $fclose(axis_file);$fclose(wire_file);$fclose(tap_file);$fclose(owner_file);$fclose(hre_file);$fclose(ps_file);$fclose(target_file);$fclose(hrt_file);
  file=$fopen("TX_SIM_DONE.txt","w");$fdisplay(file,"same native SDK TX and guarded Context RX finite coexistence completed");$fclose(file);
  $display("RESULT PASS ps_context_combined_tb same HSC HFS HMS full SDK TX and guarded Context RX");$finish;
 end
endmodule
