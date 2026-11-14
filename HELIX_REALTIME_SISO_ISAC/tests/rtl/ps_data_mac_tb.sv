`timescale 1ns/1ps
// Fresh arithmetic FFT inputs and constructed HRC/HRT/legacy frames; no C actor or RF.
`include "PS_DATA_MAC_INPUT.vh"
module ps_data_mac_tb;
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
 wire [3:0] s_axi_awregion,s_axi_arregion;
 initial begin ps_clk=0; ctrl_clk=0; ps_resetn=0; ctrl_resetn=0; s_axi_awuser=0; s_axi_aruser=0; cfg_ctrl_resetn=0; rf_clk=0; cfg_rf_resetn=0; axis_resetn=0; udp_clk=0; udp_resetn=0; mac_rx_clk=0; mac_rx_resetn=0; seq_clk=0; seq_resetn=0; data_release_request=0; global_start=0; rx_bind_valid=0; rx_bind_nonce=0; commit_event=0; release_event=0; start_event=0; complete_event=0; p3_status_rf=0; din_re=0; din_im=0; din_valid=0; din_last=0; hrt_dma_data=0; hrt_dma_valid=0; hrt_dma_last=0; legacy_data=0; legacy_keep=0; legacy_valid=0; legacy_last=0; legacy_user=0; xgmii_rx_data=0; xgmii_rx_ctrl=0; session_cancel=0; e_ready=0; legacy_rx_ready=0; global_start=1;rx_bind_valid=1;rx_bind_nonce=64'h5566778800000202;e_ready=1;legacy_rx_ready=1;legacy_keep=255;xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;s_axi_awuser=16'ha55a;s_axi_aruser=16'h5aa5;end
 always #5 ps_clk=~ps_clk;always #5 ctrl_clk=~ctrl_clk;
 always #2.034505208 rf_clk=~rf_clk;always #3.2 udp_clk=~udp_clk;
 always #4.1 mac_rx_clk=~mac_rx_clk;always #3.7 seq_clk=~seq_clk;
 localparam [39:0] BASE=40'h00b0020000;
 localparam [63:0] AXM_NONCE=64'h1122334400000101,RX_NONCE=64'h5566778800000202;
 ps_data_mac_island #(.BASE_VALID(1),.BASE_ADDR(BASE),.ALLOW_USER_DROP(1),.OWNER_BITS(1)) dut(.*);
 ps_axi128_bfm bus(.*);
 integer ps_serial=0,tag=0,n,j,k,words=0,selected=0,inputs=0,udp_cycles=0;
 integer axis_file,wire_file,tap_file,owner_file,hre_file,ps_file,file;
 reg [31:0] value,result;reg [1:0] response;reg [63:0] packet[0:11];reg [71:0] hrc[0:63];
 reg [1023:0] bank_raw;reg input_done=0;
 task check(input ok,input string why);begin if(ok!==1'b1)$fatal(1,"PS data MAC: %s",why);end endtask
 task csr_write(input [12:0] a,input [31:0] d);begin
  ps_serial=ps_serial+1;bus.write32(BASE+a,d,ps_serial,15,ps_serial%3,ps_serial%4,response);
  $fdisplay(ps_file,"W %0d %04h %08h %0d",ps_serial,a,d,response);check(response==0,"PS write response");
 end endtask
 task csr_read(input [12:0] a);begin
  ps_serial=ps_serial+1;bus.read32(BASE+a,ps_serial,ps_serial%4,value,response);
  $fdisplay(ps_file,"R %0d %04h %08h %0d",ps_serial,a,value,response);check(response==0,"PS read response");
 end endtask
 task tx(input [31:0] op,window_id,offset,data);begin
  tag=tag+1;
  csr_write('h40,AXM_NONCE[31:0]);csr_write('h44,AXM_NONCE[63:32]);csr_write('h48,tag);csr_write('h4c,0);
  csr_write('h50,op);csr_write('h54,window_id);csr_write('h58,offset);csr_write('h5c,data);csr_write('h60,op==2?15:0);csr_write('h64,2048);csr_write('h20,2);
  n=0;csr_read(8);while(!value[2])begin csr_read(8);n=n+1;check(n<500,"mailbox completion");end
  csr_write('h20,3);csr_read('h108);check(value==0,"target outcome");csr_read('h118);check(value==tag,"target tag");
  csr_read('h13c);check(value==0,"target AXI response");csr_read('h140);result=value;
  csr_write('h48,tag);csr_write('h4c,0);csr_write('h20,4);
 end endtask
 task receiver_command(input [31:0] cookie,operation,ticket);integer polls,z;begin
  tx(2,2,'h10,cookie);tx(2,2,'h14,0);tx(2,2,'h18,RX_NONCE[31:0]);tx(2,2,'h1c,RX_NONCE[63:32]);tx(2,2,'h20,ticket);tx(2,2,'h24,0);tx(2,2,'h28,operation);
  polls=0;tx(1,2,8,0);while(!result[1])begin tx(1,2,8,0);polls=polls+1;check(polls<200,"RXR bank");end
  bank_raw=0;file=$fopen($sformatf("RX_BANK_%0d.hex",cookie),"w");
  for(z=0;z<32;z=z+1)begin tx(1,2,'h100+z*4,0);bank_raw[z*32+:32]=result;$fdisplay(file,"%08h",result);end
  $fclose(file);check(bank_raw[8*32+:64]==cookie && bank_raw[4*32+:64]==RX_NONCE,"RXR identity");check(!bank_raw[3*32+6],"RXR fault bank");
  tx(2,2,'h10,cookie);tx(2,2,'h14,0);tx(2,2,'h28,5);
 end endtask
 always @(posedge rf_clk)begin
  if(data_resetn && din_valid)begin inputs=inputs+1;check(in_re_ready && in_im_ready,"FFT input ready");end
  if(data_resetn && dut.event_fire)begin
   check(dut.count_sc==words%870+1 && dut.count_symbol==(words/870)%14+1,"FFT geometry");
   $fdisplay(tap_file,"%0d %016h %0d %0d %0d",words,dut.event_data,dut.event_sof,dut.event_last,dut.control.island.receiver.session.selected_fire);
   words=words+1;
  end
  if(dut.control.island.receiver.session.selected_fire)selected=selected+1;
 end
 always @(posedge udp_clk)begin
  udp_cycles=udp_cycles+1;
  if(udp_resetn)begin
   $fdisplay(wire_file,"%0d %016h %02h",udp_cycles,xgmii_data,xgmii_ctrl);
   $fdisplay(owner_file,"%0d %0d %0d %0d %0d %0d %0d %0d %08h",udp_cycles,owner_enqueued[0+:64],owner_enqueued[64+:64],owner_enqueued[128+:64],owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64],dut.pending_frames,owner_faults);
   if(dut.m_valid && dut.m_ready)$fdisplay(axis_file,"%0d %0d %016h %02h %1h %1h",udp_cycles,dut.selected_owner,dut.m_data,dut.m_keep,dut.m_last,dut.m_user);
   if(e_valid && e_ready)begin $fdisplay(hre_file,"%016h",e_data);end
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
 task send_hrt;integer z,waits;begin
  wait(dut.rx_valid);
  for(z=0;z<12;z=z+1)begin
   @(negedge udp_clk);hrt_dma_data=packet[z];hrt_dma_valid=1;hrt_dma_last=z==11;waits=0;
   do begin @(posedge udp_clk);waits=waits+1;check(waits<4096,"HRT ready");end while(!hrt_dma_ready);
   @(negedge udp_clk);hrt_dma_valid=0;hrt_dma_last=0;
  end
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
 task send_hrc;integer z;begin
  repeat(256)@(negedge rf_clk);
  for(z=0;z<`MODEL_HRC_WORDS;z=z+1)begin @(negedge mac_rx_clk);xgmii_rx_data=hrc[z][63:0];xgmii_rx_ctrl=hrc[z][71:64];end
  @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
 end endtask
 initial begin
  axis_file=$fopen("AXIS.tsv","w");wire_file=$fopen("XGMII.hex","w");tap_file=$fopen("TAP.hex","w");owner_file=$fopen("OWNERS.tsv","w");hre_file=$fopen("HRE.hex","w");ps_file=$fopen("PS.tsv","w");
  $readmemh("MODEL_HRT.hex",packet);$readmemh("MODEL_HRC.hex",hrc);
  repeat(32)@(negedge udp_clk);ps_resetn=1;ctrl_resetn=1;cfg_ctrl_resetn=1;cfg_rf_resetn=1;axis_resetn=1;udp_resetn=1;mac_rx_resetn=1;
  repeat(128)@(negedge udp_clk);check(lifetime_valid && event_attach_ready && target_resetn,"cold lifetime");
  csr_write('h40,AXM_NONCE[31:0]);csr_write('h44,AXM_NONCE[63:32]);csr_write('h20,1);
  tx(1,1,20,0);check(result==32'h46434731,"FCG ID");tx(1,2,0,0);check(result==32'h31525852,"RXR ID");tx(1,3,0,0);check(result==32'h49535152,"ISQ ID");
  tx(2,1,0,176|(144<<9)|(14<<18));tx(2,1,4,153|(1894<<12));tx(2,1,8,1);check(profile_ready && config_sealed && !data_resetn,"config seal hold");
  data_release_request=1;wait(data_resetn);repeat(32)@(negedge rf_clk);rx_bind_valid=0;
  receiver_command(1,1,0);receiver_command(2,2,1);check(capture_running,"RX START");
  csr_write('h1040,777);csr_write('h1044,0);csr_write('h1020,1);
  for(k=0;k<24;k=k+1)csr_write('h1080+k*4,packet[k/2][(k%2)*32+:32]);csr_write('h1020,2);
  fork send_inputs();send_hrt();send_legacy();send_hrc();join
  receiver_command(3,3,0);
  n=0;while(owner_completed!={64'd12,64'd4,64'd1})begin @(negedge udp_clk);n=n+1;check(n<200000,"final MAC completion");end
  check(bank_raw[22*32+:64]==12,"STOP bank attributed to RXR only");
  csr_read('h1008);check(value[2] && !value[3],"HWE DONE through asynchronous bridge");
  csr_write('h1020,3);file=$fopen("HWE_BANK.hex","w");for(k=0;k<32;k=k+1)begin csr_read('h1100+k*4);$fdisplay(file,"%08h",value);end $fclose(file);csr_write('h1020,4);
  csr_write('h1048,1);csr_write('h104c,0);csr_write('h1020,5);
  repeat(32)@(negedge udp_clk);
  check(inputs==15360 && words==12180 && selected==12180 && tap_complete==1,"full original FFT denominator");
  check(validated==1 && rejected==0 && envelopes==1,"actual MAC RX to HRE");
  check(bridge_faults==0 && config_faults==0 && session_faults==0 && tap_faults==0 && serializer_faults==0 && owner_faults==0 && event_fatal==0 && lifetime_faults==0,"normal unified top fault");
  check(dut.event_source.retired==1 && owner_idle==7 && !capture_running,"owners and RX stopped");
  file=$fopen("COUNTS.json","w");$fdisplay(file,"{\"input_beats\":%0d,\"fft_words\":%0d,\"selected_words\":%0d,\"ps_callbacks\":%0d,\"axm_targets\":%0d,\"validated_hrc\":%0d,\"owner_completed\":[%0d,%0d,%0d],\"owner_faults\":%0d,\"hwe_retired\":%0d}",inputs,words,selected,ps_serial,tag,validated,owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64],owner_faults,dut.event_source.retired);$fclose(file);
  $fclose(axis_file);$fclose(wire_file);$fclose(tap_file);$fclose(owner_file);$fclose(hre_file);$fclose(ps_file);
  $display("RESULT PASS ps_data_mac_tb fullFFT/PS39/RXR/HWE/oneMAC");$finish;
 end
 initial begin #20000000;$fatal(1,"unified top model deadline");end
endmodule
