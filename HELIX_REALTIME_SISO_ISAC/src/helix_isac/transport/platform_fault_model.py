"""Full-top raw-reset/fault bank and pending retained-C transaction models."""
import difflib,struct,shutil,zlib
from pathlib import Path
from ..storage import atomic_bytes,atomic_json,descriptor,checked,load
from .legacy_duplex import replace_once


FAULT_EXTRA=r'''
 localparam FAULT_CASE=__CASE__;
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
   case(FAULT_CASE)
    0:begin pulse_domain(1);expected=2;end
    1,2:begin pulse_domain(2);expected=4;end
    3:begin pulse_domain(0);expected=1;end
    4:begin
     @(negedge udp_clk);udp_on=0;#13;pulse_domain(1);#80;
     irq_before_resume=fault_irq_ps;bank_before_resume=snapshot_valid_ps;
     check(irq_before_resume && !bank_before_resume,"IRQ independent of stopped UDP snapshot");udp_on=1;expected=2;
    end
    5:begin @(negedge rf_clk);rf_on=0;pulse_domain(2);expected=4;end
    6:begin
     @(negedge ps_clk);ps_on=0;pulse_domain(1);repeat(32)@(negedge udp_clk);
     check(!snapshot_valid_ps,"stopped PS publication");ps_on=1;expected=2;
    end
   endcase
   wait(fault_irq_ps && snapshot_valid_ps);repeat(16)@(negedge udp_clk);
   check(!run_udp_resetn && !run_rf_resetn && !lifetime_valid && irq_ps,"platform fence and combined IRQ");
   check((first_causes&expected)!=0 && (snapshot_ps[447:416]&expected)!=0,"raw reset category");
   check(snapshot_ps[383:192]==owner_enqueued && snapshot_ps[191:0]==owner_completed,"snapshot is fenced completion prefix");
   check(owner_completed===frozen_completed,"reset never credits pending HRT");
   frozen_enqueued=owner_enqueued;frozen_completed=owner_completed;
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
'''


def prepare_fault(root,pins,inputs,case):
    from .ps_legacy_stream import prepare_legacy
    origin=prepare_legacy(root,pins,inputs);text=origin.read_text();archive=root/'source_archive'
    text=text.replace('ps_legacy_native_tb','ps_fault_native_tb').replace('ps_legacy_data_mac_island #(','ps_fault_data_mac_island #(').replace('dut.','dut.core.')
    text=replace_once(text,' reg io_clock=1,stream_clock=0;', ' reg udp_on=1,rf_on=1,ps_on=1;reg io_clock=1,stream_clock=0;')
    for old,new in [('if(clock_on)ps_clk','if(clock_on && ps_on)ps_clk'),('if(clock_on)rf_clk','if(clock_on && rf_on)rf_clk'),('if(clock_on)udp_clk','if(clock_on && udp_on)udp_clk')]:text=replace_once(text,old,new)
    text=replace_once(text,' ps_fault_data_mac_island #(',FAULT_EXTRA.replace('__CASE__',str(case))+'\n ps_fault_data_mac_island #(')
    text=replace_once(text,'    16,17,18,19:legacy_operation();','    16,17,18,19:legacy_operation();\n    23,24:fault_operation();')
    text=replace_once(text,'$fclose(file);finished=1;', '$fclose(file);$fflush(axis_file);$fflush(wire_file);$fflush(tap_file);$fflush(owner_file);$fflush(ps_file);$fflush(target_file);$fflush(hrt_file);')
    if case!=0:
        start=text.index('     check(inputs==15360');end=text.index('     file=$fopen("COUNTS.json"',start)
        text=text[:start]+'''     check(inputs==0 && words==0 && selected==0 && job==1,"short prefix without FFT");
     check(owner_completed=={64'd0,64'd0,64'd1} && dut.core.core.event_source.retired==1,"one normal C prefix");
'''+text[end:]
    target=root/'ps_fault_native_tb.sv';atomic_bytes(target,text.encode())
    atomic_bytes(root/'FAULT_FIXTURE.diff',''.join(difflib.unified_diff(origin.read_text().splitlines(True),text.splitlines(True))).encode())
    original=archive/'tests/ps_data_native_checks.py';actor=original.read_text()
    actor=replace_once(actor,'bridge=NativeBridge(root,0,lib);','from ps_legacy_native_checks import LegacyBridge\n    bridge=LegacyBridge(root,0,lib);')
    actor=replace_once(actor,'def control(op,window,offset,value=0,expected=None):','def control(op,window,offset,value=0,expected=None,complete=True):')
    actor=replace_once(actor,'            bridge.access(3,job)', '''            if not complete:
                return dict(job=job,request=descriptor(rp),envelope=descriptor(ep),actual_hre_words=hp,packed=descriptor(pp),backend=diag,first_row=first+1,last_row=len(bridge.rows))
            bridge.access(3,job)''')
    if case!=0:
        start=actor.index('        cp=176');end=actor.index('        bridge.access(5)',start)
        actor=actor[:start]+'''        control(1,1,20,expected=0x46434731)
'''+actor[end:]
        actor=replace_once(actor,"        assert overlap,'no actual C job overlapped the new FFT source'","        assert not overlap")
        actor=actor.replace('PASS_ACTUAL_C_HRC_HRE_HRT_WITH_FULL_FFT_SAME_TOP','PASS_RETAINED_C_CONTROL_PREFIX_ONLY').replace('PASS retained C:8 fresh HRC/HRE/HRT,3actual RXR banks, concurrent full FFT; no saved request/reply','PASS one fresh C control prefix, no FFT input')
    anchor="        print('PASS "
    index=actor.index(anchor)
    actor=actor[:index]+'''        from platform_fault_tail import run_fault
        run_fault(root,bridge,lib,fixture,supervisor,source,control,len(jobs))
'''+actor[index:]
    entry=root/'platform_fault_checks.py';atomic_bytes(entry,actor.encode())
    atomic_bytes(root/'FAULT_ACTOR.diff',''.join(difflib.unified_diff(original.read_text().splitlines(True),actor.splitlines(True))).encode())
    atomic_json(root/'FAULT_INPUT.json',dict(case=case,normal_full_fft=case==0,normal_prefix=8 if case==0 else 1,fixture=descriptor(target),actor=descriptor(entry),
        fault_profiles=['FULL_FFT_PREFIX_MAC_RX_RESET_PARTIAL_HRT','RF_RESET_PARTIAL_HRT','RF_RESET_QUEUED_HRT','UDP_RESET_VISIBLE_TERM','UDP_STOPPED_MAC_RESET','RF_STOPPED_RF_RESET','PS_STOPPED_MAC_RESET'],
        physical_qualified=False))
    inputs.extend(descriptor(root/name) for name in ['ps_fault_native_tb.sv','platform_fault_checks.py','FAULT_INPUT.json','FAULT_FIXTURE.diff','FAULT_ACTOR.diff'])
    return target,entry


def analyze_fault(root):
    from .platform_mac import decode_xgmii
    from .platform_owner import read_axis
    config=load(root/'FAULT_INPUT.json');c=load(root/'FAULT_C_QA.json');n=load(root/'NATIVE_QA.json');bank=load(checked(c['hardware_bank']));final=load(root/'work/FAULT_FINAL.json')
    case=config['case'];prefix=config['normal_prefix']
    assert c['status']=='PASS_IRQ_SNAPSHOT_TO_SINGLE_ACTOR_STOP_PENDING_HRT' and c['final_owner_states']==[5,6,4,prefix,1,1,0]
    assert c['stop_added_ps_callbacks']==0 and c['late_success_rejected'] and not final['reset_rearmed']
    assert final['handoffs_fenced'] and final['prefixes_preserved'] and final['bank_immutable']
    assert bank['completed']==([8,4,12] if case==0 else [1,0,0]) and bank['fault_irq_ps']==bank['snapshot_valid_ps']==1
    assert bank['first_causes']&bank['expected_category']
    assert bank['dma_beats']==(12 if case in [2,3] else 1)
    assert bank['enqueued'][0]==prefix+int(case in [2,3])
    assert case!=3 or bank['term_visible_before_reset']==1
    assert case!=4 or (bank['irq_before_udp_resume']==1 and bank['bank_before_udp_resume']==0)
    pending=c['pending'];request=checked(pending['request']).read_bytes();hre=checked(pending['envelope']).read_bytes();hrt=checked(pending['packed']).read_bytes()
    observed=b''.join(int(word,16).to_bytes(8,'little') for word in checked(pending['actual_hre_words']).read_text().split())
    assert observed==hre and hre[32:]==request and len(hrt)==96 and int.from_bytes(hrt[8:16],'little')==prefix+1
    for row in c['source_rows']:
        for key in ['request','reply','model_observation']:checked(row[key])
        assert load(checked(row['model_observation']))==row['model_status']
    normal=None
    if case==0:
        from .ps_legacy_stream import analyze_legacy
        view=root/'normal_review';view.mkdir();shutil.copytree(root/'normal_work',view/'work')
        for name in ['LEGACY_PS.hex','LEGACY_UPLOAD.hex','LEGACY_RETURN.hex','LEGACY_COUNTS.json']:shutil.copyfile(root/'work'/name,view/'work'/name)
        for name in ['NATIVE_QA.json','LEGACY_C_QA.json','LEGACY_INPUT.json','legacy_common_analysis.py']:shutil.copyfile(root/name,view/name)
        analyze_legacy(view);normal=descriptor(view/'QA.json')
    else:
        assert n['status']=='PASS_RETAINED_C_CONTROL_PREFIX_ONLY' and len(n['jobs'])==1 and not n['banks']
        axis=read_axis((root/'normal_work/AXIS.tsv').read_text().splitlines(),owner_column=True)
        wire,starts,terms=decode_xgmii((root/'normal_work/XGMII.hex').read_text().splitlines())
        assert len(axis)==len(wire)==1 and axis[0]['owner']==0
        assert wire[0]==axis[0]['data']+zlib.crc32(axis[0]['data']).to_bytes(4,'little')
        assert wire[0][42:-4]==checked(n['jobs'][0]['packed']).read_bytes()[32:]
    atomic_json(root/'QA.json',dict(status='PASS_FULL_TOP_FAULT_IRQ_BANK_DEFERRED_C_STOP',case=case,profile=config['fault_profiles'][case],normal=normal,
        native=descriptor(root/'NATIVE_QA.json'),fault_native=descriptor(root/'FAULT_C_QA.json'),bank=bank,final=final,pending_control=prefix+1,
        same_run_actual_mac_hre_to_c_hrt=True,original_c_stop_used=True,completed_prefix_retained=True,uncompleted_hrt_not_credited=True,
        full_fft_executed=case==0,new_fft_grids=int(case==0),physical_irq_gic_or_mmio_qualified=False,new_top_ooc_cdc_or_pnr_qualified=False,
        legacy_protocol_error_levels_in_full_top_injected=False,hardware_accessed=False,rf_operations=0))
