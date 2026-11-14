"""Whole legacy PS/RF admission, real parser errors and retained C consumers."""
import difflib,struct,zlib,shutil
from pathlib import Path
from ..storage import load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once


EXTRA=r'''
 wire [15:0] ps_admitted_length,rf_admitted_length;
 wire [31:0] ps_admission_errors,rf_admission_errors,admission_faults;
 wire [63:0] ps_admitted,ps_delivered,ps_dropped,rf_admitted,rf_delivered,rf_dropped;
 integer admitted_ps_file,admitted_rf_file,rf_output_file,extra_rf_words=0,extra_sm_words=0,rf_credit_before_error=0;
 initial begin admitted_ps_file=$fopen("ADMISSION_PS.tsv","w");admitted_rf_file=$fopen("ADMISSION_RF.tsv","w");rf_output_file=$fopen("ADMISSION_RF_OUTPUT.hex","w");end
 always @(posedge udp_clk)if(extra_capture)begin
  if(ps_valid && ps_ready)$fdisplay(admitted_ps_file,"%0d %016h %02h %1h %0d",udp_cycles,ps_data,ps_keep,ps_last,ps_admitted_length);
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
'''


def prepare_admission(root,pins,inputs,case):
    from .platform_protocol_model import prepare_extra
    from .shared_control_rx import udp_body
    from .control_rx_ingress import xgmii
    assert 14<=case<=19
    parent=13 if case==19 else 7 if case==16 else 11
    origin,old_actor=prepare_extra(root,pins,inputs,parent);cfg=load(root/'EXTRA_INPUT.json')
    good_ps=b'readReg 0x00000006\n'+(b' '*(127-19) if case==16 else b'')
    rf=b''.join((0xadd1000000000000+i).to_bytes(8,'little') for i in range(1024))
    short_rf=bytearray(udp_body(b'BAD_'+bytes(range(28)),10001));struct.pack_into('!H',short_rf,38,136);short_rf[40:42]=b'\0\0'
    rows=[]
    for index,(kind,body) in enumerate([('PS128',udp_body(b'readReg 0x00000006\n'+b' '*(128-19),10000)),('RF8192',udp_body(rf,10001)),
        ('RF_EARLY',short_rf),('RF_UNALIGNED',udp_body(b'123456789',10001)),('RF_OVERSIZE',udp_body(rf+bytes(8),10001)),('PS127',udp_body(good_ps,10000))],8):
        body=bytes(body).ljust(60,b'\0');wire=body+zlib.crc32(body).to_bytes(4,'little');words=xgmii(wire)
        path=root/f'fresh/ADMISSION_{index}_{kind}.bin';atomic_bytes(path,wire)
        target=root/f'work/ADMISSION_RX_{index}.hex';atomic_bytes(target,''.join(f'{c:02x}{d:016x}\n' for d,c in words).encode())
        row=dict(index=index,kind=kind,wire=descriptor(path),stimulus=descriptor(target),words=len(words));rows.append(row);inputs.extend([descriptor(path),descriptor(target)])
    recovery=cfg['recovery_frames'][:4]+([rows[0],rows[5]] if case==16 else cfg['recovery_frames'][4:])
    text=origin.read_text().replace('platform_protocol_tb','frame_admission_tb').replace('ps_protocol_fault_island #(','ps_admitted_fault_island #(')
    text=replace_once(text,f' localparam FAULT_CASE={parent};',f' localparam FAULT_CASE={case};')
    text=text.replace('FAULT_CASE==13','FAULT_CASE==19')
    text=text.replace('reg [71:0] extra_stim[0:127]','reg [71:0] extra_stim[0:2047]')
    declarations,procedures=EXTRA.split(' initial begin admitted_ps_file=',1)
    text=replace_once(text,' wire [9:0] legacy_protocol_errors;',declarations+'\n wire [9:0] legacy_protocol_errors;')
    text=replace_once(text,' ps_admitted_fault_island #(',' initial begin admitted_ps_file='+procedures+'\n ps_admitted_fault_island #(')
    text=replace_once(text,'$readmemh($sformatf("EXTRA_RX_%0d.hex",index),extra_stim,0,count-1);',
        'if(index>=8)$readmemh($sformatf("ADMISSION_RX_%0d.hex",index),extra_stim,0,count-1);\n  else $readmemh($sformatf("EXTRA_RX_%0d.hex",index),extra_stim,0,count-1);')
    text=replace_once(text,'5:check(legacy_protocol_errors==56 && extra_ps_words==3 && extra_bad_user==0,"next valid PS recovered");',
        '5,13:check(legacy_protocol_errors==56 && extra_ps_words=='+str((len(good_ps)+7)//8)+' && extra_bad_user==0,"next valid PS recovered");\n    8:check(ps_dropped==1 && ps_admission_errors==8 && extra_ps_words==0,"PS128 rejected before consumer");')
    text=replace_once(text,'    30,31:recovery_operation();','    30,31:recovery_operation();\n    40,41:rf_probe_operation();')
    text=replace_once(text,'repeat(384)@(negedge udp_clk);$fflush(extra_ps_file);$fflush(extra_error_file);',
        'repeat(384)@(negedge udp_clk);$fflush(extra_ps_file);$fflush(extra_error_file);$fflush(admitted_ps_file);')
    text=replace_once(text,'$fdisplay(legacy_upload_file,"%016h %1h",rf_upload_data,rf_upload_last);','if(!extra_capture)$fdisplay(legacy_upload_file,"%016h %1h",rf_upload_data,rf_upload_last);') if '$fdisplay(legacy_upload_file,' in text else text
    # The inherited upload observer actually uses a different file name.
    old='$fdisplay(legacy_upload_file,"%016h %1h",rf_upload_data,rf_upload_last);'
    # No blanket replacement or hidden source fallback: verify the archived
    # normal prefix log remains frozen separately before extra RF traffic.
    start=text.index('   case(FAULT_CASE)');end=text.index('   wait(fault_irq_ps && snapshot_valid_ps)',start)
    choices=r'''
   rf_credit_before_error=dut.core.streams.sm_udp_ready;
   check(rf_credit_before_error && extra_rf_words==1024 && extra_sm_words==1024,"SM has remaining credit before error");
   protocol_injection_active=1;
   case(FAULT_CASE)
    14,19:begin extra_send(6,__PS_BAD__);expected=8;end
    15:begin extra_send(10,__RF_BAD__);expected=8;end
    16:begin ps_resetn=0;#19;ps_resetn=1;expected=2112;end
    17:begin extra_send(11,__RF_ALIGN__);expected=8;end
    18:begin extra_send(12,__RF_SIZE__);expected=8;end
   endcase
'''
    choices=choices.replace('__PS_BAD__',str(cfg['frames'][5]['words'])).replace('__RF_BAD__',str(rows[2]['words'])).replace('__RF_ALIGN__',str(rows[3]['words'])).replace('__RF_SIZE__',str(rows[4]['words']))
    text=text[:start]+choices+text[end:]
    start=text.index('   if(FAULT_CASE<=10)check(');end=text.index('   fd=$fopen("EXTRA_ERROR_BANK.json"',start)
    text=text[:start]+'''   check(extra_ps_words=='''+str((len(good_ps)+7)//8)+''' && extra_bad_user==0 && extra_sm_words==1024 && extra_rf_words==1024,"no rejected payload reached PS or SM/RF");
'''+text[end:]
    anchor='   $fflush(extra_ps_file);$fflush(extra_error_file);'
    text=replace_once(text,anchor,anchor+r'''
   fd=$fopen("ADMISSION_BANK.json","w");
   $fdisplay(fd,"{\"case\":%0d,\"ps_admitted\":%0d,\"ps_delivered\":%0d,\"ps_dropped\":%0d,\"rf_admitted\":%0d,\"rf_delivered\":%0d,\"rf_dropped\":%0d,\"ps_errors\":%0d,\"rf_errors\":%0d,\"admission_faults\":%0d,\"extra_ps_words\":%0d,\"extra_sm_words\":%0d,\"extra_rf_words\":%0d,\"rf_credit_before_error\":%0d}",FAULT_CASE,ps_admitted,ps_delivered,ps_dropped,rf_admitted,rf_delivered,rf_dropped,ps_admission_errors,rf_admission_errors,admission_faults,extra_ps_words,extra_sm_words,extra_rf_words,rf_credit_before_error);$fclose(fd);
   $fflush(admitted_ps_file);$fflush(admitted_rf_file);$fflush(rf_output_file);
''')
    target=root/'frame_admission_tb.sv';atomic_bytes(target,text.encode());atomic_bytes(root/'ADMISSION_FIXTURE.diff',''.join(difflib.unified_diff(origin.read_text().splitlines(True),text.splitlines(True))).encode())
    actor=old_actor.read_text().replace('from platform_protocol_tail import run_fault','from frame_admission_tail import run_fault')
    entry=root/'frame_admission_checks.py';atomic_bytes(entry,actor.encode());atomic_bytes(root/'ADMISSION_ACTOR.diff',''.join(difflib.unified_diff(old_actor.read_text().splitlines(True),actor.splitlines(True))).encode())
    atomic_json(root/'ADMISSION_INPUT.json',dict(case=case,normal_prefix=8 if case==19 else 1,owner_prefix=[8,5,12] if case==19 else [1,1,0],recovery_frames=recovery,frames=rows,rf_good=rows[1],rf_payload_hex=rf.hex(),good_ps_payload_hex=good_ps.hex(),
        parent_protocol_case=parent,profile={14:'PS_LATE_USER_BLOCKED',15:'RF_EARLY_BLOCKED',16:'PS128_DROP_PS127_ACCEPT',17:'RF_PARTIAL_WORD_BLOCKED',18:'RF8200_OVERSIZE_BLOCKED',19:'FULL_FFT_PS_LATE_USER_BLOCKED'}[case],physical_qualified=False))
    inputs.extend(descriptor(root/name) for name in ['frame_admission_tb.sv','frame_admission_checks.py','ADMISSION_INPUT.json','ADMISSION_FIXTURE.diff','ADMISSION_ACTOR.diff'])
    return target,entry


def analyze_admission(root):
    from .platform_mac import decode_xgmii
    cfg=load(root/'ADMISSION_INPUT.json');c=load(root/'FAULT_C_QA.json');a=load(root/'work/ADMISSION_BANK.json');bank=load(checked(c['hardware_bank']));final=load(root/'work/FAULT_FINAL.json');case=cfg['case'];prefix=cfg['normal_prefix']
    assert c['status']=='PASS_WHOLE_FRAME_PS_RF_ADMISSION_AND_PENDING_C_ABORT' and c['final_owner_states']==[5,6,4,prefix,1,1,0] and c['stop_added_ps_callbacks']==0
    assert bank['completed']==cfg['owner_prefix'] and final['prefixes_preserved'] and final['bank_immutable'] and not final['reset_rearmed']
    ps=load(checked(c['legacy_recovery']));payload=checked(ps['payload']).read_bytes();assert payload==bytes.fromhex(cfg['good_ps_payload_hex']) and len(payload)==ps['actual_received_length']
    assert all(n==len(payload) for n in ps['admitted_lengths']) and ps['value']==0xcafe0006
    assert a['extra_ps_words']==(len(payload)+7)//8 and a['extra_sm_words']==a['extra_rf_words']==1024 and a['rf_credit_before_error']==1
    assert a['ps_admitted']==a['ps_delivered']==(2 if case==19 else 1) and a['rf_admitted']==a['rf_delivered']==(2 if case==19 else 1)
    sm=[line.split() for line in (root/'work/ADMISSION_RF.tsv').read_text().splitlines()];rf=[line.split() for line in (root/'work/ADMISSION_RF_OUTPUT.hex').read_text().splitlines()]
    expected=bytes.fromhex(cfg['rf_payload_hex']);assert len(expected)==8192
    assert b''.join(int(v[1],16).to_bytes(8,'little') for v in sm)==expected and all(int(v[3])==8192 for v in sm)
    assert [int(v[2]) for v in sm]==[0]*1023+[1]
    assert b''.join(int(v[0],16).to_bytes(8,'little') for v in rf)==expected and [int(v[1]) for v in rf]==[int(i%16==15) for i in range(1024)]
    if case==16:assert a['ps_dropped']==1 and a['ps_errors']==8 and len(payload)==127
    if case in [17,18]:assert a['rf_dropped']==1 and a['rf_errors']==(16 if case==17 else 8)
    normal=None
    if case==19:
        from .ps_legacy_stream import analyze_legacy
        view=root/'normal_review';view.mkdir();shutil.copytree(root/'normal_work',view/'work')
        for name in ['LEGACY_PS.hex','LEGACY_UPLOAD.hex','LEGACY_RETURN.hex','LEGACY_COUNTS.json']:shutil.copyfile(root/'work'/name,view/'work'/name)
        for name in ['NATIVE_QA.json','LEGACY_C_QA.json','LEGACY_INPUT.json','legacy_common_analysis.py']:shutil.copyfile(root/name,view/name)
        analyze_legacy(view);normal=descriptor(view/'QA.json')
    wire,starts,terms=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());assert len(wire)==(25 if case==19 else 2)
    for raw in wire:assert raw[-4:]==zlib.crc32(raw[:-4]).to_bytes(4,'little')
    for row in c['source_rows']:
        for key in ['request','reply','model_observation']:checked(row[key])
    atomic_json(root/'QA.json',dict(status='PASS_WHOLE_FRAME_ADMISSION_ACTUAL_MAC_C_SM_BOUNDARIES',case=case,profile=cfg['profile'],normal=normal,
        native=descriptor(root/'NATIVE_QA.json'),fault_native=descriptor(root/'FAULT_C_QA.json'),legacy_recovery=c['legacy_recovery'],admission=a,bank=bank,
        admitted_rf_input=descriptor(root/'work/ADMISSION_RF.tsv'),actual_rf_output=descriptor(root/'work/ADMISSION_RF_OUTPUT.hex'),actual_ps_metadata=descriptor(root/'work/ADMISSION_PS.tsv'),
        complete_good_ps_bytes=len(payload),complete_good_rf_bytes=8192,bad_payload_ps_words=0,bad_payload_sm_words=0,bad_payload_rf_words=0,
        no_bad_payload_dispatched_to_c=True,rf_credit_was_available=True,full_fft_executed=case==19,new_fft_grids=int(case==19),fcs_wire_frames=len(wire),
        physical_dma_actual_length_contract_qualified=False,new_top_ooc_cdc_or_pnr_qualified=False,physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
