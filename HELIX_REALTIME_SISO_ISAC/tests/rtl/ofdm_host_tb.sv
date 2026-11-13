`timescale 1ns/1fs
// One canonical-grid-derived ideal OFDM slot; actual Host controls both AXI
// windows. No original TX, ADC/RF, PHY or physical endpoint is simulated.
module ofdm_host_tb;
 configured_mac_fixture f();wire failed=f.failed;
 reg [63:0] samples[0:15359];
 reg run_source=0,source_busy=0,stop_seen=0,active=0,held_saved=0,early_saved=0;
 integer request=1,request_id,kind,window,offset,value,mode,stalls,strobe,file,scan,hold_age=0;
 integer index=0,bytes=0,wire_file=0,lane;reg [7:0] octet;
 reg [31:0] reply_data;reg [1:0] reply_resp;
 task automatic marker(input string name);integer h;begin h=$fopen(name,"w");$fclose(h);end endtask
 task automatic snapshot;
  integer h;begin h=$fopen("OFDM_COUNTS.json","w");
   $fdisplay(h,"{\"input_beats\":%0d,\"reference_beats\":%0d,\"selected_words\":%0d,\"rx_completed\":%0d,\"legacy_completed\":%0d,\"wire_frames\":%0d,\"config_faults\":%0d,\"session_faults\":%0d,\"mac_faults\":%0d}",f.input_count,f.ref_count,f.selected_words,f.mac_rx_completed,f.mac_legacy_completed,f.wire_frames,f.config_faults,f.session_faults,f.mac_faults);$fclose(h);
  end
 endtask
 always @(posedge f.udp_clk)if(f.udp_resetn)begin
  for(lane=0;lane<8;lane=lane+1)begin
   octet=f.xgmii_data[lane*8+:8];
   if(f.xgmii_ctrl[lane])begin
    if(octet==8'hfb)begin
     f.check(!active && (lane==0 || lane==4),"OFDM wire START");active=1;bytes=0;wire_file=$fopen($sformatf("OFDM_WIRE_%04d.hex",index),"w");
    end else if(octet==8'hfd)begin
     f.check(active && bytes>=71,"OFDM wire TERM");$fclose(wire_file);active=0;
     marker($sformatf("OFDM_WIRE_%04d.ready",index));index=index+1;
    end else f.check(octet==8'h07 && !active,"OFDM wire control");
   end else begin
    f.check(active && bytes<9000,"OFDM wire data");$fdisplay(wire_file,"%02h",octet);bytes=bytes+1;
   end
  end
 end
 always @(negedge f.udp_clk)begin
  if(f.final_blocked && !held_saved)begin held_saved=1;marker("OFDM_FINAL_BLOCKED");end
  if(stop_seen && f.final_blocked)hold_age=hold_age+1;
  if(hold_age==64)begin
   f.check(!f.dut.path.network.receiver.session.bank_valid && f.mac_rx_enqueued==11,"OFDM STOP passed held LAST");
   marker("OFDM_STOP_HELD");f.hold_final=0;hold_age=65;
  end
  if(stop_seen && !early_saved && f.serialized_packets==12)begin
   f.check(f.mac_rx_completed<12 && !f.dut.path.network.receiver.session.bank_valid,"OFDM serializer falsely completed STOP");
   early_saved=1;marker("OFDM_SERIALIZER_EARLY");
  end
 end
 initial begin
  $readmemh("SLOT_INPUT.hex",samples);
  repeat(16)@(negedge f.rf_clk);f.bind_valid=0;f.axis_resetn=1;f.udp_resetn=1;f.axi_resetn=1;f.cfg_ctrl_resetn=1;f.cfg_rf_resetn=1;
  repeat(32)@(negedge f.ctrl_clk);marker("OFDM_READY");
  forever begin
   file=$fopen($sformatf("REQUEST_%06d.hex",request),"r");
   if(file)begin
    scan=$fscanf(file,"%h %h %h %h %h %h %h %h",request_id,kind,window,offset,value,mode,stalls,strobe);$fclose(file);
    f.check(scan==8 && request_id==request,"OFDM Host immutable request");reply_data=0;reply_resp=0;
    case(kind)
     1:if(window==0)f.cfg.read_reg(offset[11:0],stalls,reply_data,reply_resp);else f.bus.read_reg(offset[11:0],stalls,reply_data,reply_resp);
     2:begin
      if(window==0)f.cfg.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,reply_resp);
      else begin f.bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,reply_resp);if(offset==40 && value==3)stop_seen=1;end
     end
     3:case(offset)
      0:begin f.data_release_request=value!=0;repeat(16)@(negedge f.rf_clk);reply_data={f.config_faults[28:0],f.profile_ready,f.data_resetn,f.data_release_request};end
      1:begin f.check(f.capture_running && !source_busy,"OFDM source requires START");f.final_target=12;f.hold_final=1;run_source=1;end
      2:snapshot();
      default:f.check(0,"OFDM unknown fixture operation");
     endcase
     default:f.check(0,"OFDM unknown Host operation");
    endcase
    file=$fopen($sformatf("REPLY_%06d.hex",request),"w");$fdisplay(file,"%08h %08h %08h %08h %08h",request,window,offset,reply_resp,reply_data);$fclose(file);
    marker($sformatf("REPLY_%06d.ready",request));request=request+1;
   end
   repeat(16)@(negedge f.ctrl_clk);
  end
 end
 initial begin
  wait(run_source);source_busy=1;
  for(integer i=0;i<15360;i=i+1)begin
   @(negedge f.rf_clk);f.din_re=samples[i][31:0];f.din_im=samples[i][63:32];f.din_valid=1;f.din_last=i==15359;
   @(negedge f.rf_clk);f.din_valid=0;f.din_last=0;f.din_re[0]=0;f.din_re[16]=0;repeat(6)@(negedge f.rf_clk);
  end
  source_busy=0;marker("OFDM_SOURCE_DONE");
 end
endmodule
