`timescale 1ns/1fs
// Actual Host controls both symbolic AXI windows. Source/legacy bytes and
// control reset/quiet/final-LAST stimuli remain explicit simulation fixtures.
module configured_context_host_tb;
 configured_context_mac_fixture f();wire failed=f.failed;
 integer request=1,request_id,file,scan,kind,window,offset,value,mode,stalls,strobe;
 integer counts_file,wire_output=0,wire_index=0,wire_bytes=0,lane,hold_age=0;
 reg [31:0] reply_data;reg [1:0] reply_resp;
 reg run_source=0,source_busy=0,stop_seen=0,held_saved=0,early_saved=0,wire_active=0;
 reg [7:0] octet;
 task automatic marker(input string name);
  integer h;begin h=$fopen(name,"w");$fclose(h);end
 endtask
 task automatic snapshot;
  integer h;
  begin
   h=$fopen("HOST_COUNTS.json","w");
   $fdisplay(h,"{\"input_beats\":%0d,\"reference_beats\":%0d,\"selected_words\":%0d,\"wire_packets\":%0d,\"rx_enqueued\":%0d,\"rx_completed\":%0d,\"legacy_completed\":%0d,\"wire_frames\":%0d,\"source_committed\":%0d,\"config_faults\":%0d,\"session_faults\":%0d,\"mac_faults\":%0d,\"data_resetn\":%0d,\"profile_ready\":%0d,\"capture_running\":%0d,\"aborted_epoch\":%0d,\"aborted_sequence\":%0d}",f.input_count,f.ref_count,f.selected_words,f.wire_packets,f.mac_rx_enqueued,f.mac_rx_completed,f.mac_legacy_completed,f.wire_frames,f.dut.path.network.receiver.session.source_committed,f.config_faults,f.session_faults,f.mac_faults,f.data_resetn,f.profile_ready,f.capture_running,f.dut.path.network.receiver.session.producer.last_aborted_epoch,f.dut.path.network.receiver.session.producer.last_aborted_sequence);
   $fclose(h);
  end
 endtask
 // These are CLOSED actual XGMII exports, including preamble and FCS. Python
 // validates both independently before forwarding any payload to localhost.
 always @(posedge f.udp_clk)if(f.udp_resetn)begin
  for(lane=0;lane<8;lane=lane+1)begin
   octet=f.xgmii_data[lane*8+:8];
   if(f.xgmii_ctrl[lane])begin
    if(octet==8'hfb)begin
     f.check(!wire_active && (lane==0 || lane==4),"Host XGMII START");
     wire_active=1;wire_bytes=0;wire_output=$fopen($sformatf("HOST_WIRE_%04d.hex",wire_index),"w");
    end else if(octet==8'hfd)begin
     f.check(wire_active && wire_bytes>=71,"Host XGMII TERM");
     $fclose(wire_output);wire_output=0;wire_active=0;
     begin integer h;h=$fopen($sformatf("HOST_WIRE_%04d.ready",wire_index),"w");$fclose(h);end
     wire_index=wire_index+1;
    end else f.check(octet==8'h07 && !wire_active,"Host XGMII control");
   end else begin
    f.check(wire_active && wire_bytes<9000,"Host XGMII data bound");
    $fdisplay(wire_output,"%02h",octet);wire_bytes=wire_bytes+1;
   end
  end
 end
 // Observe the actual STOP while the final MAC LAST remains gated. Only this
 // fixture releases the artificial gate; Host still waits for actual TERM.
 always @(negedge f.udp_clk)begin
  if(f.phase<2 && f.final_blocked)begin
   if(!held_saved)begin
    counts_file=$fopen($sformatf("HOST_BLOCKED_%0d.json",f.phase),"w");
    $fdisplay(counts_file,"{\"phase\":%0d,\"enqueued\":%0d,\"completed\":%0d,\"bank_valid\":%0d}",f.phase,f.mac_rx_enqueued,f.mac_rx_completed,f.dut.path.network.receiver.session.bank_valid);$fclose(counts_file);
    held_saved=1;
   end
   if(stop_seen)hold_age=hold_age+1;
   if(hold_age==64)begin
    f.check(!f.dut.path.network.receiver.session.bank_valid && f.mac_rx_enqueued==f.final_target-1,"Host STOP passed final LAST");
    counts_file=$fopen($sformatf("HOST_STOP_HELD_%0d.json",f.phase),"w");
    $fdisplay(counts_file,"{\"phase\":%0d,\"target\":%0d,\"completed\":%0d,\"bank_valid\":%0d,\"cycle\":%0d}",f.phase,f.final_target,f.mac_rx_completed,f.dut.path.network.receiver.session.bank_valid,f.udp_cycles);$fclose(counts_file);
    f.hold_final=0;
   end
  end
  if(f.phase<2 && stop_seen && !early_saved && f.serialized_packets==f.final_target)begin
   f.check(f.mac_rx_completed<f.final_target && !f.dut.path.network.receiver.session.bank_valid,"Host serializer falsely completed STOP");
   counts_file=$fopen($sformatf("HOST_SERIALIZED_%0d.json",f.phase),"w");
   $fdisplay(counts_file,"{\"phase\":%0d,\"target\":%0d,\"completed\":%0d,\"bank_valid\":%0d,\"cycle\":%0d}",f.phase,f.final_target,f.mac_rx_completed,f.dut.path.network.receiver.session.bank_valid,f.udp_cycles);$fclose(counts_file);
   early_saved=1;
  end
 end
 initial begin
  repeat(16)@(negedge f.rf_clk);f.bind_valid=0;f.axis_resetn=1;f.udp_resetn=1;f.axi_resetn=1;f.cfg_ctrl_resetn=1;f.cfg_rf_resetn=1;
  repeat(32)@(negedge f.ctrl_clk);file=$fopen("HOST_READY","w");$fclose(file);
  forever begin
   file=$fopen($sformatf("REQUEST_%06d.hex",request),"r");
   if(file)begin
    scan=$fscanf(file,"%h %h %h %h %h %h %h %h",request_id,kind,window,offset,value,mode,stalls,strobe);$fclose(file);
    f.check(scan==8 && request_id==request,"Host immutable request");reply_data=0;reply_resp=0;
    case(kind)
     1:if(window==0)f.cfg.read_reg(offset[11:0],stalls,reply_data,reply_resp);else f.bus.read_reg(offset[11:0],stalls,reply_data,reply_resp);
     2:begin
      if(window==0)f.cfg.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,reply_resp);
      else begin
       f.bus.write_reg(offset[11:0],value,strobe[3:0],mode,stalls,reply_resp);
       if(offset==40 && value==3)stop_seen=1;
      end
     end
     3:case(offset)
      0:begin
       f.data_release_request=value!=0;repeat(16)@(negedge f.rf_clk);
       reply_data={f.config_faults[28:0],f.profile_ready,f.data_resetn,f.data_release_request};
      end
      1:begin
       f.check(!source_busy && !f.capture_running,"phase changed while running");
       f.phase=value;f.ref_phase=0;stop_seen=0;held_saved=0;early_saved=0;hold_age=0;
      end
      2:begin
       f.check(!source_busy && f.capture_running,"source without healthy START");
       f.final_target=12*(f.phase+1);f.hold_final=f.phase<2;run_source=1;
      end
      3:snapshot();
      4:begin snapshot();f.finish();end
      default:f.check(0,"unknown Host fixture stimulus");
     endcase
     default:f.check(0,"unknown Host request kind");
    endcase
    file=$fopen($sformatf("REPLY_%06d.hex",request),"w");
    $fdisplay(file,"%08h %08h %08h %08h %08h",request,window,offset,reply_resp,reply_data);$fclose(file);
    file=$fopen($sformatf("REPLY_%06d.ready",request),"w");$fclose(file);request=request+1;
   end
   repeat(16)@(negedge f.ctrl_clk);
  end
 end
 initial forever begin
  wait(run_source);source_busy=1;run_source=0;
  fork
   f.input_slots(f.phase,1);
   begin if(f.phase<2)begin wait(f.dut.path.network.rx_valid);f.legacy_frame(f.phase);end end
  join
  source_busy=0;marker($sformatf("HOST_SOURCE_DONE_%0d",f.phase));
 end
 initial begin wait(f.phase==2 && f.ref_phase>=1000 && f.capture_in_grid);marker("HOST_PARTIAL_READY");end
endmodule
