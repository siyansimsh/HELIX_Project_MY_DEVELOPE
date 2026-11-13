"""Fresh behavior of the canonical assembly, with explicit reset-gap probes."""
import ast,difflib,importlib.util,re,zlib
from .legacy_return import prepare as return_prepare
from .legacy_duplex import replace_once
from .control_rx_ingress import xgmii
from ..storage import atomic_bytes,atomic_json,descriptor,load,checked


def ports(source):
    header=source[:source.index('\n);')]
    result=re.findall(r'\b(input|output)\s+wire\s+(?:\[([0-9]+):0\]\s+)?([A-Za-z0-9_]+)',header)
    assert len(result)==102
    return [(d,int(w)+1 if w else 1,n)for d,w,n in result]


def difference(root,name,origin,target):
    path=root/name;atomic_bytes(path,''.join(difflib.unified_diff(origin.read_text().splitlines(True),
        target.read_text().splitlines(True),fromfile=str(origin),tofile=str(target))).encode());return descriptor(path)


def prepare(root,*,reset_probe_source=None):
    return_prepare(root);archive=root/'source_archive';rtl=archive/'src/helix_isac/transport/rtl'
    core=rtl/'legacy_return_assembly_candidate.sv';core_text=core.read_text();interface=ports(core_text)
    origin=root/'legacy_return_tb.sv';text=origin.read_text();removed=[]
    for start,end in [
        (' legacy_return_mac_candidate return_path(','.selected_other(selected_other));'),
        (' eth_mac_10g_fifo #(',".ifg_delay(8'd12));"),
        (' shared_control_rx #(','.route_queued(queued));'),
        (' legacy_udp_candidate legacy(','.observed_length(observed_length));'),
        (' `LEGACY_SM_MODULE sm(',".side_info_completed(1'b0));")]:
        a=text.index(start);b=text.index(end,a)+len(end);body=text[a:b];removed.append(body);text=text[:a]+text[b:]
    text=replace_once(text,' reg clk=0,rx_clk=0,rf_clk=0,resetn=0;',
        ' reg clk=0,rx_clk=0,rf_clk=0,resetn=0;reg rx_resetn=0,rf_resetn=0;integer cold_udp=0,cold_rx=0,cold_rf=0;')
    text=replace_once(text,'assign e_ready=!stress && !c_hct_busy && cycle%4!=0;',
        'reg e_ready_sample=0,ps_ready_sample=0;\n always @(negedge clk)begin e_ready_sample=!stress && !c_hct_busy && (cycle+1)%4!=0;ps_ready_sample=(cycle+1)%7!=0;end\n assign e_ready=e_ready_sample;')
    text=replace_once(text,'assign ps_ready=cycle%7!=0;','assign ps_ready=ps_ready_sample;')
    text=replace_once(text,'reg return_allow=0,return_ready=0;','reg return_ready=0;')
    text=replace_once(text,'always @* return_ready=return_allow && rf_return_ready;','always @* return_ready=assembly.return_ready;')
    text=replace_once(text,' reg tx_allow=0;integer tx_hold_cycles=0;',' integer tx_hold_cycles=0;')
    text=replace_once(text,' assign tx_ready=mac_tx_ready && tx_allow;','')
    text=replace_once(text,' initial begin wait(resetn);wait(hrt_dma_valid || stress);repeat(80)@(negedge clk);tx_allow=1;end','')
    text=replace_once(text,'rf_allow=1;return_allow=1;','rf_allow=1;')
    # All aliases observe actual signals inside the canonical synthesizable top.
    aliases=[]
    for width,names in re.findall(r'^ wire (?:\[([0-9]+):0\] )?([^;]+);',core_text,re.M):
        for name in names.split(','):
            if name!='return_ready':aliases.append(f' assign {name}=assembly.{name};\n')
    connections=[]
    for direction,width,name in interface:
        expression="1'b0"if name in ['session_cancel','side_info_completed']else name
        if name in ['awaddr','araddr']:expression+='[4:0]'
        connections.append(f'.{name}({expression})')
    instance=' legacy_return_assembly_candidate assembly(\n  '+',\n  '.join(connections)+');\n'+''.join(aliases)
    text=replace_once(text,' reg old_fault=0;integer i;',instance+' reg old_fault=0;integer i;')
    text=text.replace('sm.','assembly.sm.')
    text=replace_once(text,'  repeat(64)@(negedge clk);resetn=1;repeat(32)@(negedge clk);c_wait_start();',r'''
  repeat(16)@(negedge clk);
  if(ID==0)begin
   rf_resetn=1;cold_rf=cycle;repeat(8)@(negedge clk);rx_resetn=1;cold_rx=cycle;
   repeat(40)@(negedge clk);resetn=1;cold_udp=cycle;
  end else begin
   resetn=1;cold_udp=cycle;repeat(8)@(negedge clk);rx_resetn=1;cold_rx=cycle;
   repeat(8)@(negedge clk);rf_resetn=1;cold_rf=cycle;
  end
  repeat(32)@(negedge clk);c_wait_start();''')
    anchor='c_file=$fopen($sformatf("C_DONE_%0d.ready",ID),"w");'
    text=replace_once(text,anchor,r'''
  out=$fopen($sformatf("ASSEMBLY_COLD_%0d.json",ID),"w");
  $fdisplay(out,"{\"udp\":%0d,\"rx\":%0d,\"rf\":%0d}",cold_udp,cold_rx,cold_rf);$fclose(out);
'''+anchor)
    text=text.replace('legacy_return_tb','legacy_assembly_behavior_tb')
    prefix=None
    if reset_probe_source is not None:
        prefix=descriptor(reset_probe_source.resolve(strict=True));old=load(checked(prefix))
        assert old['schema']=='HELIX_ASSEMBLY_RESET_PREFIX_V1'and len(old['reset_probes'])==3
        assert checked(old['top']).read_bytes()==core.read_bytes()
        assert checked(old['reset_probe']).read_bytes()==(archive/'tests/rtl/legacy_assembly_reset_tb.sv').read_bytes()
    text=replace_once(text,'wire [1:0] mailbox_done;',"wire [1:0] mailbox_done;wire [2:0] reset_done"+("=3'b111;"if prefix else';'))
    anchor=' initial begin wait(&done && &mailbox_done);'
    text=replace_once(text,anchor,(''if prefix else' for(genvar r=0;r<3;r=r+1)begin:reset_probes legacy_assembly_reset_agent #(.ID(r)) probe(reset_done[r]);end\n')+
        ' initial begin wait(&done && &mailbox_done && &reset_done);')
    target=root/'legacy_assembly_behavior_tb.sv';atomic_bytes(target,text.encode());diff=difference(root,'ASSEMBLY_BEHAVIOR_FIXTURE.diff',origin,target)
    # The stress bank performs no target I/O, but still uses the same real
    # register-target fixture rather than an unrelated synthetic failure bank.
    origin=archive/'tests/rtl/axi_mailbox_tb.sv';target=root/'assembly_axi_mailbox_tb.sv'
    atomic_bytes(target,replace_once(origin.read_text(),'axm_fixture #(.ID(ID)) f(.*);','axm_fixture #(.ID(0)) f(.*);').encode())
    mailbox_diff=difference(root,'ASSEMBLY_MAILBOX.diff',origin,target)
    binding=load(root/'LEGACY_INPUT.json');frame=next(x for x in binding['cases'][0]['frames']if x['kind']=='CONTROL')
    body=checked(frame['body']).read_bytes();words=xgmii(body+zlib.crc32(body).to_bytes(4,'little'))
    path=root/'work/RESET_RX_FRAME.hex';atomic_bytes(path,''.join(f'{ctrl:02x}{data:016x}\n'for data,ctrl in words).encode())
    if prefix:assert descriptor(path)['sha256']==old['frame']['sha256']
    atomic_bytes(root/'work/ASSEMBLY_RESET.vh',f'`define ASSEMBLY_RESET_WORDS {len(words)}\n'.encode())
    method=stage_analysis(root)
    atomic_json(root/'LEGACY_ASSEMBLY_BEHAVIOR_INPUT.json',dict(schema='HELIX_LEGACY_ASSEMBLY_BEHAVIOR_INPUT_V1',
        canonical_top=descriptor(core),base=descriptor(root/'LEGACY_RETURN_INPUT.json'),fixture=descriptor(root/'legacy_assembly_behavior_tb.sv'),
        fixture_diff=diff,removed_instances=removed,ports=[dict(direction=d,width=w,name=n)for d,w,n in interface],
        mailbox=descriptor(root/'assembly_axi_mailbox_tb.sv'),mailbox_diff=mailbox_diff,
        reset_probe=descriptor(archive/'tests/rtl/legacy_assembly_reset_tb.sv'),reset_frame_body=frame['body'],reset_frame_words=descriptor(path),
        reset_limits=descriptor(root/'work/ASSEMBLY_RESET.vh'),analysis_method=method,
        cold_release_profiles=['RF_RX_UDP','UDP_RX_RF'],ready_policy='NEGEDGE_REGISTERED_NOT_POSEDGE_COUNTER_COMBINATIONAL',
        reset_probe_reuse=prefix,reset_probes_executed=prefix is None,reset_only_probe_c_actor=False,hardware_accessed=False))


def stage_analysis(root):
    source=root/'source_archive/src/helix_isac/transport/legacy_return.py';text=source.read_text()
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)and n.name=='analyze')
    body=ast.get_source_segment(text,node)
    revised=replace_once(body,"if i==0:assert counts['hold_cycles']>0","assert counts['hold_cycles']>=0  # No artificial MAC admission gate in canonical assembly.")
    target=root/'ASSEMBLY_RETURN_ANALYSIS.py'
    imports='from .legacy_duplex import analyze as duplex_analyze\nfrom ..storage import atomic_bytes,atomic_json,descriptor,checked,load\nimport zlib\n'
    atomic_bytes(target,(imports+revised+'\n').encode())
    path=root/'ASSEMBLY_ANALYSIS.diff';atomic_bytes(path,''.join(difflib.unified_diff(body.splitlines(True),revised.splitlines(True),fromfile=str(source)+':analyze',tofile=str(target))).encode())
    return dict(original=descriptor(source),generated=descriptor(target),diff=descriptor(path),
        scope='reuse wire/C exact checks; no claim of an unarranged artificial MAC stall')


def analyze(root):
    from .platform_mac import decode_xgmii
    from .full_path import sum16
    binding=load(root/'LEGACY_ASSEMBLY_BEHAVIOR_INPUT.json');path=checked(binding['analysis_method']['generated'])
    spec=importlib.util.spec_from_file_location('helix_isac.transport.assembly_return_analysis',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.analyze(root)
    q=load(root/'LEGACY_RETURN_QA.json');cold=[load(root/f'work/ASSEMBLY_COLD_{i}.json')for i in range(2)]
    assert cold[0]['rf']<cold[0]['rx']<cold[0]['udp']and cold[1]['udp']<cold[1]['rx']<cold[1]['rf']
    prefix=binding['reset_probe_reuse'];reset_root=__import__('pathlib').Path(load(checked(prefix))['execution_root'])if prefix else root
    resets=[]
    for case in range(3):
        data=load(reset_root/f'work/ASSEMBLY_RESET_{case}.json')
        wire,starts,terms=decode_xgmii((reset_root/f'work/ASSEMBLY_RESET_WIRE_{case}.hex').read_text().splitlines())
        assert len(wire)==data['wire_completed']==(1 if case==2 else 4)
        assert data['source_accepted']==(1 if case==2 else 4)
        assert data['hre_accepted']==0 and data['input_raw_accepted']==0
        assert data['owner_faults']==(1 if case==2 else 0)and data['endpoint_fault']==0
        assert data['accept_during_rf_reset']==0
        for index,frame in enumerate(wire):
            assert frame[-4:]==zlib.crc32(frame[:-4]).to_bytes(4,'little')
            ip=frame[14:];n=int.from_bytes(ip[2:4],'big');udp=ip[20:n]
            assert sum16(ip[:20])==65535 and sum16(ip[12:20]+b'\0\x11'+udp[4:6]+udp)==65535
            assert udp[8:]==(0xc01d100000000000+index).to_bytes(8,'little')
        resets.append(dict(case=case,counts=data,wire_frames=len(wire),
            counts_pin=descriptor(reset_root/f'work/ASSEMBLY_RESET_{case}.json'),wire_pin=descriptor(reset_root/f'work/ASSEMBLY_RESET_WIRE_{case}.hex'),
            input_pin=descriptor(reset_root/f'work/ASSEMBLY_RESET_INPUT_{case}.hex'),
            event_pin=descriptor(reset_root/f'work/ASSEMBLY_RESET_EVENTS_{case}.hex')))
    atomic_json(root/'LEGACY_ASSEMBLY_BEHAVIOR_QA.json',dict(schema='HELIX_LEGACY_ASSEMBLY_BEHAVIOR_QA_V1',
        status='PASS_BOUNDED_CANONICAL_ASSEMBLY_WITH_RESET_LIFETIME_GAP',input=descriptor(root/'LEGACY_ASSEMBLY_BEHAVIOR_INPUT.json'),
        wire_and_c=descriptor(root/'LEGACY_RETURN_QA.json'),cold_release_orders=cold,reset_probes=resets,
        normal_and_router_fault_wire_frames=q['wire_frames_with_fcs'],reset_probe_wire_frames=sum(r['wire_frames']for r in resets),
        reset_probe_reuse=prefix,reset_probe_execution_root=str(reset_root),reset_probes_executed_in_current_run=prefix is None,
        canonical_assembly_exercised=True,fixture_tx_or_return_admission_gates=False,
        rx_reset_interrupted_hrc_requests=1,rx_or_rf_reset_publishes_retained_lifetime_fault=False,
        warm_domain_reset_qualified=False,actual_firmware_fault_delivery=False,rf_stop_qualified=False,
        full_cdc_or_physical_clock_reset_timing_qualified=False,continuous_throughput_qualified=False,
        actual_firmware_or_dma_integrated=False,new_synthesis_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0))
