"""Same HSC bulk owner under bounded faults; complete top, idle FFT source."""
import ast,difflib
from ..storage import load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once as rep

CASES=['MAC_RESET_DURING_PARTIAL_XGMII','UDP_STOP_EARLY_PS_IRQ','RF_STOP_RESET','PS_WARM_RESET','CONSTRUCTED_LATE_PS_USER','VALID_FCS_WRONG_BULK_LENGTH','MODELED_S2MM_ERROR_AFTER_8192_PREFIX']

OPERATIONS=r'''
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
    check(dmq_tx_sr[0] && dmq_rx_sr[0],"both modeled DMA engines halted");
    if(offset<6)begin
     check(pf_irq_ps && !dma_tx_ready && !dma_rx_valid && !in_re_ready && !return_input_ready,"PL gates closed");
     udp_resetn=0;#19;udp_resetn=1;repeat(16)@(negedge ps_clk);
     check(snapshot_ps===guard_frozen_bank && owner_completed===guard_frozen_completed && dut.pf_status.nonce==777,"fault bank immutable, no warm adoption");
    end
    file=$fopen("BULK_FAULT_FINAL.json","w");
    $fdisplay(file,"{\"case\":%0d,\"packets\":%0d,\"irq\":%0d,\"bank\":%0d,\"udp_run\":%0d,\"rf_run\":%0d,\"causes\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"inputs\":%0d,\"selected\":%0d,\"user_injected\":%0d}",offset,dma_packets,pf_irq_ps,snapshot_valid_ps,run_udp_resetn,run_rf_resetn,snapshot_ps[447:416],dut.lwe.retired,dut.core.core.event_source.retired,inputs,selected,bulk_user_injected);$fclose(file);
    $fflush(wire_file);$fflush(tap_file);$fflush(bulk_fd);$fflush(dmq_file);finished=1;
   end
'''

def prepare_fault(root,pins,inputs,case):
    from .ssb_session_model import prepare_session_full
    assert case in range(len(CASES))
    original,parent=prepare_session_full(root,pins,inputs,int(case==6))
    text=original.read_text().replace('ssb_session_tb','ssb_bulk_fault_tb')
    text=rep(text,' task bulk_operation;begin',r''' reg bulk_user_request=0;integer bulk_user_injected=0;
 always @(negedge udp_clk)begin
  if(bulk_user_request && bulk_user_injected==0 && ps_valid && ps_last && dut.ps_ready)begin force dut.ps_user=1'b1;bulk_user_injected=1;end
  else if(bulk_user_injected==1)begin release dut.ps_user;bulk_user_injected=2;end
 end
 task bulk_operation;begin''')
    text=rep(text,'   68:begin',OPERATIONS+'   68:begin')
    text=rep(text,'60,61,62,63,64,65,66,68:bulk_operation();','60,61,62,63,64,65,66,67,68,69,70,71,72,73,76:bulk_operation();')
    fixture=root/'ssb_bulk_fault_tb.sv';atomic_bytes(fixture,text.encode())
    before=parent.read_text();actor=rep(before,'from ssb_session_full_checks import SessionActor as PlatformGuard','from ssb_bulk_fault_checks import BulkFaultActor as PlatformGuard')
    start=actor.index('        cp=176|');end=actor.index("    finally:atomic_bytes(root/'work/BRIDGE_EXIT'",start)
    actor=actor[:start]+"        control_job(1,1,20,expected=0x46434731)\n        assert bridge.access(73)[1]==0\n        guard.run_tail()\n        print('PASS same HSC bulk fault; no FFT data input')\n"+actor[end:]
    ast.parse(actor);entry=root/'ssb_bulk_fault_actor.py';atomic_bytes(entry,actor.encode())
    atomic_json(root/'BULK_FAULT_INPUT.json',dict(case=case,scenario=CASES[case],prefix='ONE_FRESH_HRC_NO_FFT_DATA',full_top_instantiated=True,device_dma_cache_loader_are_models=True,late_user_is_constructed_after_mac=case==4,physical_qualified=False))
    for name,before,after in [('BULK_FAULT_FIXTURE',original.read_text(),text),('BULK_FAULT_ACTOR',before,actor)]:
        path=root/(name+'.diff');atomic_bytes(path,''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True))).encode());inputs.append(descriptor(path))
    inputs.extend(descriptor(p) for p in [fixture,entry,root/'BULK_FAULT_INPUT.json',root/'source_archive/tests/ssb_bulk_fault_checks.py',root/'source_archive/tests/ssb_burst_checks.py'])
    return fixture,entry

def analyze_fault(root):
    from .platform_mac import decode_xgmii
    import zlib
    cfg=load(root/'BULK_FAULT_INPUT.json');case=cfg['case'];c=load(root/'BULK_FAULT_C_QA.json');r=load(root/'work/BULK_FAULT_FINAL.json')
    assert c['controller']['phase']==6 and c['controller']['ready']==0 and c['controller']['loader_abort_calls']==1
    assert c['upload']['phase']==6 and c['upload']['received']==(8192 if case==6 else 0) and c['mode']['phase']==4
    assert c['abort_owner_state']==[5,6,4] and c['loader_never_started'] and not c['callback_errors']
    assert c['dma']['phase']==3 and c['dma']['isolated']==1 and c['dma']['stop_calls']==1 and c['scheduler']['stopped']==1
    assert r['inputs']==r['selected']==0 and r['lwe_retired']==r['hrt_retired']==1 and r['packets']==(3 if case==6 else 2)
    assert (r['irq'],r['bank'],r['udp_run'],r['rf_run'])==((0,0,1,1) if case==6 else (1,1,0,0))
    if case<6:assert r['causes']!=0 and c['guard']['bank_valid']==1
    if case==1:assert c['early_stop_used_only_ps_and_dma_csr'] and c['initial_guard']['bank_valid']==0
    if case==4:assert r['user_injected']==2
    expected=checked(load(root/'SESSION_FULL_INPUT.json')['canonical_binary']).read_bytes();got=checked(c['reserved']).read_bytes()
    assert got==(expected[:8192]+b'\xa5'*(len(expected)-8192) if case==6 else b'\xa5'*len(expected))
    frames,_,_=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());assert frames[-1][42:46]==bytes.fromhex('10000000')
    for frame in frames:assert frame[-4:]==zlib.crc32(frame[:-4]).to_bytes(4,'little')
    for pin in c['dma_packets']+c['wire_inputs']+[c['runtime_libraries']]:checked(pin)
    assert (root/'work/TAP.hex').stat().st_size==0
    atomic_json(root/'QA.json',dict(status='PASS_BOUNDED_HSC_BULK_FAULT_FULL_TOP_NO_FFT_DATA_MODEL',case=case,scenario=cfg['scenario'],c=descriptor(root/'BULK_FAULT_C_QA.json'),rtl=descriptor(root/'work/BULK_FAULT_FINAL.json'),new_fft_runs=0,same_rx_owner=True,ack16_retired_before_bulk=True,software_gates_closed_before_loader_abort=True,partial_reserved_prefix_retained=case==6,pl_fault_bank_and_fence=case<6,late_user_is_post_mac_constructed=case==4,dma_error_is_device_callback_model=case==6,actual_vendor_dma_or_cache=False,physical_or_rf_qualified=False,hardware_accessed=False,rf_operations=0))
