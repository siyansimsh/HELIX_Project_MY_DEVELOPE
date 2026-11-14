"""Observe real parser errors; recover headers, fence partial payload lifetimes."""
import difflib,struct,zlib,shutil
from pathlib import Path
from ..storage import load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once


EXTRA=r'''
 wire [9:0] legacy_protocol_errors;
 reg extra_capture=0,protocol_injection_active=0;
 integer extra_ps_file,extra_error_file,extra_ps_words=0,extra_bad_user=0,bad_fcs_seen=0;
 reg [71:0] extra_stim[0:127];
 initial begin extra_ps_file=$fopen("EXTRA_PS.hex","w");extra_error_file=$fopen("EXTRA_ERRORS.tsv","w");end
 always @(posedge udp_clk)begin
  if(dut.core.core.mac.rx_error_bad_fcs)bad_fcs_seen=bad_fcs_seen+1;
  if(extra_capture)begin
   if(ps_valid && ps_ready)begin
    extra_ps_words=extra_ps_words+1;extra_bad_user=extra_bad_user+ps_user;
    $fdisplay(extra_ps_file,"%016h %02h %1h %1h",ps_data,ps_keep,ps_last,ps_user);
   end
   if(dut.core.streams.protocol_error_pulses!=0)
    $fdisplay(extra_error_file,"%0d %03h %03h",udp_cycles,dut.core.streams.protocol_error_pulses,legacy_protocol_errors);
  end
 end
 task extra_send(input integer index,input integer count);integer z;begin
  $readmemh($sformatf("EXTRA_RX_%0d.hex",index),extra_stim,0,count-1);
  for(z=0;z<count;z=z+1)begin @(negedge mac_rx_clk);xgmii_rx_data=extra_stim[z][63:0];xgmii_rx_ctrl=extra_stim[z][71:64];end
  @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
 end endtask
 task recovery_operation;integer fd;begin
  if(kind==30)begin
   extra_capture=1;extra_send(offset,data);repeat(384)@(negedge udp_clk);$fflush(extra_ps_file);$fflush(extra_error_file);
   check(!fault_irq_ps && !snapshot_valid_ps && legacy_faults==0 && run_udp_resetn,"header diagnostic must not halt");
   case(offset)
    1:check(legacy_protocol_errors==16 && extra_ps_words==0,"IP checksum drop");
    2:check(legacy_protocol_errors==24 && extra_ps_words==0,"IP invalid-header drop");
    3:check(legacy_protocol_errors==56 && extra_ps_words==0,"UDP short-header drop");
    4:check(legacy_protocol_errors==56 && extra_ps_words==0 && bad_fcs_seen==1,"MAC bad FCS drop independent of parser flags");
    5:check(legacy_protocol_errors==56 && extra_ps_words==3 && extra_bad_user==0,"next valid PS recovered");
   endcase
  end else begin
   @(negedge udp_clk);ps_reply_data=data;ps_reply_valid=1;
   do @(posedge udp_clk);while(!ps_reply_ready);
   @(negedge udp_clk);ps_reply_valid=0;
   wait(owner_completed[64+:64]==(FAULT_CASE==13?5:1));repeat(32)@(negedge udp_clk);
   fd=$fopen("EXTRA_RECOVERY.json","w");
   $fdisplay(fd,"{\"header_errors\":%0d,\"ps_words\":%0d,\"bad_ps_user\":%0d,\"mac_bad_fcs\":%0d,\"reply_value\":%0d,\"legacy_completed\":%0d,\"fault_irq_ps\":%0d}",legacy_protocol_errors,extra_ps_words,extra_bad_user,bad_fcs_seen,ps_reply_data,owner_completed[64+:64],fault_irq_ps);$fclose(fd);
  end
 end endtask
'''


def prepare_extra(root,pins,inputs,case):
    from .platform_fault_model import prepare_fault
    from .shared_control_rx import udp_body
    from .control_rx_ingress import checksum,xgmii
    assert 7<=case<=13
    origin,old_actor=prepare_fault(root,pins,inputs,0 if case==13 else 1)
    def ip_checksum(body):
        body[24:26]=b'\0\0';struct.pack_into('!H',body,24,checksum(body[14:34]));return body
    payload=b'BAD_'+bytes(range(28));base=bytearray(udp_body(payload,10000))
    invalid_checksum=bytearray(base);invalid_checksum[24]^=1
    invalid_header=bytearray(base);invalid_header[14]=0x65;ip_checksum(invalid_header)
    short_udp=bytearray(base[:38]);struct.pack_into('!H',short_udp,16,24);ip_checksum(short_udp)
    early_udp=bytearray(base);struct.pack_into('!H',early_udp,38,108);early_udp[40:42]=b'\0\0'
    early_ip=bytearray(base);struct.pack_into('!H',early_ip,16,200);ip_checksum(early_ip)
    rows=[]
    for index,(kind,body,bad_fcs) in enumerate([('IP_CHECKSUM',invalid_checksum,False),('IP_HEADER',invalid_header,False),('UDP_HEADER',short_udp,False),
        ('MAC_BAD_FCS',base,True),('GOOD_PS',udp_body(b'readReg 0x00000006\n',10000),False),('UDP_PAYLOAD',early_udp,False),('IP_PAYLOAD',early_ip,False)],1):
        body=bytes(body).ljust(60,b'\0');crc=zlib.crc32(body).to_bytes(4,'little')
        if bad_fcs:crc=bytes([crc[0]^1])+crc[1:]
        wire=body+crc;words=xgmii(wire);path=root/f'fresh/EXTRA_{index}_{kind}.bin';atomic_bytes(path,wire)
        stimulus=root/f'work/EXTRA_RX_{index}.hex';atomic_bytes(stimulus,''.join(f'{c:02x}{d:016x}\n' for d,c in words).encode())
        inputs.extend([descriptor(path),descriptor(stimulus)]);rows.append(dict(index=index,kind=kind,wire=descriptor(path),stimulus=descriptor(stimulus),words=len(words),fcs_valid=not bad_fcs))
    text=origin.read_text().replace('ps_fault_native_tb','platform_protocol_tb').replace('ps_fault_data_mac_island #(','ps_protocol_fault_island #(')
    text=replace_once(text,' localparam FAULT_CASE='+('0' if case==13 else '1')+';',' localparam FAULT_CASE='+str(case)+';')
    text=replace_once(text,'reg udp_on=1,rf_on=1,ps_on=1;','reg udp_on=1,rf_on=1,ps_on=1,ctrl_on=1;')
    text=replace_once(text,'if(clock_on)ctrl_clk','if(clock_on && ctrl_on)ctrl_clk')
    declarations,procedures=EXTRA.split(' initial begin extra_ps_file=',1)
    text=replace_once(text,' reg [31:0] ps_reply_data=0;',declarations+'\n reg [31:0] ps_reply_data=0;')
    text=replace_once(text,' ps_protocol_fault_island #(',' initial begin extra_ps_file='+procedures+'\n ps_protocol_fault_island #(')
    text=replace_once(text,'check(!ps_user,"legacy PS USER");','check(!ps_user || protocol_injection_active,"legacy PS USER");')
    text=replace_once(text,'check(legacy_faults==0,"legacy serializers");','check(legacy_faults==0 || protocol_injection_active,"legacy serializers");')
    text=replace_once(text,'$fdisplay(legacy_ps_file,"%016h %02h %1h",ps_data,ps_keep,ps_last);','if(!extra_capture)$fdisplay(legacy_ps_file,"%016h %02h %1h",ps_data,ps_keep,ps_last);')
    text=replace_once(text,'    23,24:fault_operation();','    23,24:fault_operation();\n    30,31:recovery_operation();')
    start=text.index('   case(FAULT_CASE)');end=text.index('   wait(fault_irq_ps && snapshot_valid_ps)',start)
    choices=r'''
   case(FAULT_CASE)
    7:begin ps_resetn=0;#19;ps_resetn=1;expected=2112;end
    8:begin ctrl_resetn=0;#19;ctrl_resetn=1;expected=2112;end
    9:begin @(negedge ps_clk);ps_on=0;ps_resetn=0;#19;ps_resetn=1;repeat(32)@(negedge udp_clk);check(!snapshot_valid_ps,"PS reset stopped-clock bank waits");ps_on=1;expected=2112;end
    10:begin @(negedge ctrl_clk);ctrl_on=0;ctrl_resetn=0;#19;ctrl_resetn=1;repeat(32)@(negedge udp_clk);ctrl_on=1;expected=2112;end
    11,13:begin protocol_injection_active=1;extra_send(6,__UDP_WORDS__);expected=8;end
    12:begin protocol_injection_active=1;extra_send(7,__IP_WORDS__);expected=8;end
   endcase
'''
    choices=choices.replace('__UDP_WORDS__',str(rows[5]['words'])).replace('__IP_WORDS__',str(rows[6]['words']))
    text=text[:start]+choices+text[end:]
    text=replace_once(text,'(first_causes&expected)!=0 && (snapshot_ps[447:416]&expected)!=0','(first_causes&expected)!=0 && (snapshot_ps[447:416]&expected)!=0')
    anchor='   fd=$fopen("FAULT_BANK.json","w");'
    text=replace_once(text,anchor,r'''
   if(FAULT_CASE<=10)check(bridge_faults!=0 && dut.fault_fence.ps_causes_udp[11],"actual PS/control reset category observed");
   else check((legacy_protocol_errors & (FAULT_CASE==12?4:64))!=0 && legacy_faults[31],"actual legacy payload error reached fence");
   fd=$fopen("EXTRA_ERROR_BANK.json","w");
   $fdisplay(fd,"{\"protocol_errors\":%0d,\"bridge_faults\":%0d,\"ps_category_observed\":%0d,\"ps_words_accepted_before_fence\":%0d,\"bad_ps_user\":%0d}",legacy_protocol_errors,bridge_faults,dut.fault_fence.ps_causes_udp[11],extra_ps_words,extra_bad_user);$fclose(fd);
   $fflush(extra_ps_file);$fflush(extra_error_file);
'''+anchor)
    target=root/'platform_protocol_tb.sv';atomic_bytes(target,text.encode())
    atomic_bytes(root/'EXTRA_FIXTURE.diff',''.join(difflib.unified_diff(origin.read_text().splitlines(True),text.splitlines(True))).encode())
    actor=old_actor.read_text().replace('from platform_fault_tail import run_fault','from platform_protocol_tail import run_fault')
    entry=root/'platform_protocol_checks.py';atomic_bytes(entry,actor.encode())
    atomic_bytes(root/'EXTRA_ACTOR.diff',''.join(difflib.unified_diff(old_actor.read_text().splitlines(True),actor.splitlines(True))).encode())
    atomic_json(root/'EXTRA_INPUT.json',dict(case=case,normal_prefix=8 if case==13 else 1,owner_prefix=[8,5,12] if case==13 else [1,1,0],recovery_frames=rows[:5],frames=rows,
        profile={7:'PS_RESET',8:'CONTROL_RESET',9:'PS_STOPPED_PS_RESET',10:'CONTROL_STOPPED_CONTROL_RESET',11:'UDP_PAYLOAD_EARLY',12:'IP_PAYLOAD_EARLY',13:'FULL_FFT_UDP_PAYLOAD_EARLY'}[case],
        normal_full_fft=case==13,header_diagnostics_nonfatal=True,payload_fatal_mask=964,physical_qualified=False))
    inputs.extend(descriptor(root/name) for name in ['platform_protocol_tb.sv','platform_protocol_checks.py','EXTRA_INPUT.json','EXTRA_FIXTURE.diff','EXTRA_ACTOR.diff'])
    return target,entry


def analyze_extra(root):
    from .platform_mac import decode_xgmii
    from .platform_owner import read_axis
    config=load(root/'EXTRA_INPUT.json');c=load(root/'FAULT_C_QA.json');n=load(root/'NATIVE_QA.json');bank=load(checked(c['hardware_bank']));final=load(root/'work/FAULT_FINAL.json');errors=load(root/'work/EXTRA_ERROR_BANK.json')
    case=config['case'];prefix=config['normal_prefix'];recovery=load(checked(c['legacy_recovery']))
    status=load(checked(recovery['model_recovery']));assert status['header_errors']==56 and status['mac_bad_fcs']==1 and status['fault_irq_ps']==0
    assert status['ps_words']==3 and status['bad_ps_user']==0 and status['legacy_completed']==config['owner_prefix'][1]
    assert checked(recovery['payload']).read_bytes()==b'readReg 0x00000006\n' and recovery['value']==0xcafe0006 and not recovery['saved_reply_used']
    assert c['final_owner_states']==[5,6,4,prefix,1,1,0] and c['stop_added_ps_callbacks']==0 and c['late_success_rejected']
    assert c['source_final']['fault']==c['source_final']['pending']==1 and c['source_final']['retired']==prefix
    assert bank['completed']==config['owner_prefix'] and bank['enqueued']==config['owner_prefix'] and bank['dma_beats']==1
    assert final['handoffs_fenced'] and final['bank_immutable'] and not final['reset_rearmed']
    if case<=10:assert errors['bridge_faults']!=0 and errors['ps_category_observed']==1 and errors['protocol_errors']==56
    else:assert errors['protocol_errors']&(4 if case==12 else 64) and bank['first_causes']&8
    pending=c['pending'];request=checked(pending['request']).read_bytes();hre=checked(pending['envelope']).read_bytes();hrt=checked(pending['packed']).read_bytes()
    assert hre[32:]==request and int.from_bytes(hrt[8:16],'little')==prefix+1
    for row in c['source_rows']:
        for key in ['request','reply','model_observation']:checked(row[key])
        assert load(checked(row['model_observation']))==row['model_status']
    wire,starts,terms=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());axis=read_axis((root/'work/AXIS.tsv').read_text().splitlines(),owner_column=True)
    assert len(wire)==len(axis)==(25 if case==13 else 2)
    for raw,item in zip(wire,axis):
        body=item['data'].ljust(60,b'\0');assert not item['bad'] and raw==body+zlib.crc32(body).to_bytes(4,'little')
    ps=[raw for raw,item in zip(wire,axis) if item['owner']==1 and raw[12:14]==b'\x08\x00' and raw[34:38]==struct.pack('!HH',10000,42000) and int.from_bytes(raw[38:40],'big')==12]
    assert ps[-1][42:46]==recovery['value'].to_bytes(4,'little')
    normal=None
    if case==13:
        from .ps_legacy_stream import analyze_legacy
        view=root/'normal_review';view.mkdir();shutil.copytree(root/'normal_work',view/'work')
        for name in ['LEGACY_PS.hex','LEGACY_UPLOAD.hex','LEGACY_RETURN.hex','LEGACY_COUNTS.json']:shutil.copyfile(root/'work'/name,view/'work'/name)
        for name in ['NATIVE_QA.json','LEGACY_C_QA.json','LEGACY_INPUT.json','legacy_common_analysis.py']:shutil.copyfile(root/name,view/name)
        analyze_legacy(view);normal=descriptor(view/'QA.json')
    else:assert n['status']=='PASS_RETAINED_C_CONTROL_PREFIX_ONLY' and len(n['jobs'])==1
    atomic_json(root/'QA.json',dict(status='PASS_REAL_PROTOCOL_RECOVERY_AND_PS_CONTROL_PAYLOAD_FAULT_STOP',case=case,profile=config['profile'],normal=normal,
        native=descriptor(root/'NATIVE_QA.json'),fault_native=descriptor(root/'FAULT_C_QA.json'),recovery=descriptor(root/'EXTRA_LEGACY_C_QA.json'),bank=bank,errors=errors,final=final,
        fcs_wire_frames=len(wire),actual_protocol_header_drops=3,mac_bad_fcs_drops=1,good_ascii_after_errors=True,actual_pending_c_failed_once=True,
        header_error_halts_platform=False,payload_termination_halts_platform=case>=11,partial_legacy_effects_before_fence_possible=True,
        full_fft_executed=case==13,new_fft_grids=int(case==13),physical_irq_gic_or_mmio_qualified=False,new_top_ooc_cdc_or_pnr_qualified=False,hardware_accessed=False,rf_operations=0))
