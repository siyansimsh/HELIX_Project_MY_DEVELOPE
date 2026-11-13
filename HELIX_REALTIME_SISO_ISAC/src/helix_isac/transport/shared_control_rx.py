"""Shared raw-MAC routing fixture derivation and independent byte checks."""
import difflib
import struct
import zlib
from pathlib import Path
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,checked,load
from .control_rx_ingress import checksum,xgmii


def udp_body(payload,port):
    source=bytes([192,0,2,1]);dest=bytes([198,51,100,2]);length=8+len(payload)
    udp=bytearray(struct.pack('!HHHH',42000,port,length,0)+payload)
    struct.pack_into('!H',udp,6,checksum(source+dest+b'\0\x11'+struct.pack('!H',length)+udp) or 65535)
    ip=bytearray(struct.pack('!BBHHHBBH4s4s',0x45,0,20+length,0x1234,0x4000,64,17,0,source,dest))
    struct.pack_into('!H',ip,10,checksum(ip))
    return bytes.fromhex('0200000000010200000000020800')+ip+udp


def legacy_fixtures():
    arp=(bytes.fromhex('ffffffffffff0200000000020806')+bytes(range(28))).ljust(60,b'\0')
    ascii_frame=udp_body(b'READ 00000000\n'.ljust(18,b' '),10000)
    rf=udp_body(b'HRC1'+bytes((i*29+7)&255 for i in range(8188)),10001)
    plain=udp_body(b'HRC1'+bytes(range(60)),10000)
    vlan=plain[:12]+bytes.fromhex('810000010800')+plain[14:]
    return [('ARP',arp),('LEGACY_ASCII_PORT10000',ascii_frame),('RF10001_WITH_HRC1_PAYLOAD',rf),('UNSUPPORTED_VLAN',vlan)]


def axis_words(body,*,user=0):
    return [int.from_bytes(body[n:n+8].ljust(8,b'\0'),'little') |
            (((1<<len(body[n:n+8]))-1)<<64) | (int(n+8>=len(body))<<72) | (user<<73)
            for n in range(0,len(body),8)]


def read_axis(path):
    words=[]
    for line in Path(path).read_text().splitlines():
        fields=line.split()
        if len(fields)==1:words.append(int(fields[0],16))
        else:
            assert len(fields)==4
            data,keep,last,user=map(lambda s:int(s,16),fields)
            words.append(data|(keep<<64)|(last<<72)|(user<<73))
    return words


def valid_bytes(words):
    return b''.join((word&((1<<64)-1)).to_bytes(8,'little')[i:i+1] for word in words for i in range(8) if (word>>(64+i))&1)


def unit_frames():
    frames={i:udp_body(b'HRC1'+bytes([(i*31+17)&255])*60,10000) for i in range(4)}
    frames.update({4:legacy_fixtures()[0][1],5:legacy_fixtures()[1][1],6:legacy_fixtures()[2][1],
        7:legacy_fixtures()[3][1],8:bytes.fromhex('91a3b5c7d9'),
        9:udp_body(b'HRC1'+bytes(274),10000),10:udp_body(bytes((i*7)&255 for i in range(258)),10002)})
    for i,marker in [(11,0xa1),(13,0xb2),(14,0xc3)]:frames[i]=frames[0][:46]+bytes([marker,marker^255])
    frames[12]=(legacy_fixtures()[0][1][:14]+bytes((i*13+5)&255 for i in range(1536*8-14)))
    return {i:axis_words(body,user=int(i==8)) for i,body in frames.items()}


def _replace(text,before,after):
    assert text.count(before)==1,(before,text.count(before))
    return text.replace(before,after,1)


def prepare(root,*,reuse_units=None):
    from .control_rx_ingress import prepare as original_prepare
    original_prepare(root)
    archive=root/'source_archive';work=root/'work';fixtures=[]
    definitions='function automatic integer unit_words(input integer id);begin case(id)\n'
    for i,words in sorted(unit_frames().items()):
        path=work/f'UNIT_FRAME_{i}.hex';atomic_bytes(path,''.join(f'{word:019x}\n' for word in words).encode())
        fixtures.append(descriptor(path));definitions+=f'{i}:unit_words={len(words)};\n'
    definitions+='default:unit_words=0;endcase end endfunction\n'
    atomic_bytes(work/'ROUTER_UNIT_FIXTURE.vh',definitions.encode());fixtures.append(descriptor(work/'ROUTER_UNIT_FIXTURE.vh'))
    origin=archive/'tests/rtl/control_rx_ingress_tb.sv';text=origin.read_text()
    text=_replace(text,'module control_rx_ingress_tb;','module shared_control_rx_tb;')
    if reuse_units:
        unit_qa=load(reuse_units)
        assert unit_qa['status']=='PASS_UNIT_PREFIX_OUTER_INTEGRATION_FAILED'
        for row in unit_qa['dut_and_testbench']:
            original=checked(row)
            relative=original.relative_to(Path(unit_qa['execution_root'])/'source_archive')
            assert descriptor(archive/relative)['sha256']==row['sha256']
        unit_top=" wire [2:0] done;wire [10:0] unit_done=11'h7ff;"
    else:
        unit_top=' wire [2:0] done;wire [10:0] unit_done;\n for(genvar u=0;u<11;u=u+1)begin:units router_unit_agent #(.MODE(u)) unit(unit_done[u]);end'
    text=_replace(text,' wire [2:0] done;',unit_top)
    text=_replace(text,'wait(&done);','wait(&done && &unit_done);')
    text=_replace(text,'RESULT PASS control_rx_ingress_tb','RESULT PASS shared_control_rx_tb')
    text=_replace(text,' control_rx_ingress #(',' shared_control_rx #(')
    anchor=' integer cycle=0,envelope_file,envelope_beats=0,header_file,rx_mac_file;'
    extra='''
 wire [63:0] legacy_rx_data,route_enqueued,route_completed,route_dropped,route_legacy_completed;
 wire [7:0] legacy_rx_keep;wire legacy_rx_valid,legacy_rx_last,legacy_rx_user;
 wire route_control_fault,route_ingress_fault,route_counter_exhausted;wire [1:0] route_queued;
 wire legacy_rx_ready=cycle%5!=0;integer legacy_rx_file=0;
'''
    text=_replace(text,anchor,anchor+extra)
    anchor='  .clk(clk),.resetn(cfg_resetn),.s_data(raw_rx_data)'
    extra='''  .session_cancel(1'b0),.legacy_data(legacy_rx_data),.legacy_keep(legacy_rx_keep),.legacy_valid(legacy_rx_valid),
  .legacy_last(legacy_rx_last),.legacy_user(legacy_rx_user),.legacy_ready(legacy_rx_ready),
  .route_control_fault(route_control_fault),.route_ingress_fault(route_ingress_fault),.route_counter_exhausted(route_counter_exhausted),
  .route_enqueued(route_enqueued),.route_completed(route_completed),.route_dropped(route_dropped),.route_legacy_completed(route_legacy_completed),.route_queued(route_queued),
'''
    text=_replace(text,anchor,extra+anchor)
    anchor='   if(raw_rx_valid && raw_rx_ready)$fdisplay'
    text=_replace(text,anchor,'   if(legacy_rx_valid && legacy_rx_ready)$fdisplay(legacy_rx_file,"%016h %02h %1h %1h",legacy_rx_data,legacy_rx_keep,legacy_rx_last,legacy_rx_user);\n'+anchor)
    text=_replace(text,'incoming_words[0:63]','incoming_words[0:4095]')
    text=_replace(text,'if(beats>64)','if(beats>4096)')
    anchor='  envelope_beats=0;manual_hold=two_frame_stall;'
    text=_replace(text,anchor,anchor+'\n  legacy_rx_file=$fopen($sformatf("LEGACY_RX_%0d_%0d.hex",ID,job),"w");')
    text=_replace(text,'  repeat(512)@(negedge clk);','  repeat(4096)@(negedge clk);')
    text=_replace(text,'  $fclose(envelope_file);$fclose(header_file);$fclose(rx_mac_file);','  $fclose(envelope_file);$fclose(header_file);$fclose(rx_mac_file);$fclose(legacy_rx_file);')
    anchor=' end endtask\n initial begin\n  for(pi=0;pi<7;pi=pi+1)'
    extra='''  out=$fopen($sformatf("SHARED_COUNTS_%0d.json",ID),"w");
  $fdisplay(out,"{\\"enqueued\\":%0d,\\"completed\\":%0d,\\"dropped\\":%0d,\\"legacy\\":%0d,\\"queued\\":%0d,\\"control_fault\\":%0d,\\"ingress_fault\\":%0d}",route_enqueued,route_completed,route_dropped,route_legacy_completed,route_queued,route_control_fault,route_ingress_fault);$fclose(out);
'''
    text=_replace(text,anchor,extra+anchor)
    target=root/'shared_control_rx_tb.sv';atomic_bytes(target,text.encode());derivations=[dict(original=descriptor(origin),generated=descriptor(target))]
    origin=archive/'tests/control_rx_ingress_checks.py';text=origin.read_text()
    text=_replace(text,'from axi_mailbox_checks import Bridge,READ,WRITE','from axi_mailbox_checks import Bridge,READ,WRITE\nfrom helix_isac.transport.shared_control_rx import legacy_fixtures,axis_words,read_axis,valid_bytes')
    text=_replace(text,'    rows=[];contexts=[];api_checks=[]','    rows=[];contexts=[];api_checks=[];legacy_rows=[]')
    anchor='            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as client,'
    extra='''            for extra_job,(label,body) in enumerate(legacy_fixtures() if case==0 else legacy_fixtures()[:1],100):
                wire=body+zlib.crc32(body).to_bytes(4,'little');path=root/f'legacy/INPUT_{case}_{extra_job}.bin';atomic_bytes(path,wire)
                signals=xgmii(wire);stimulus=bridge.work/f'RX_FRAME_{case}_{extra_job}.hex'
                atomic_bytes(stimulus,''.join(f'{ctrl:02x}{data:016x}\\n' for data,ctrl in signals).encode())
                emitted,_=bridge.access(4,extra_job,len(signals));assert emitted==0
                trace=bridge.work/f'LEGACY_RX_{case}_{extra_job}.hex'
                raw_trace=bridge.work/f'RX_MAC_{case}_{extra_job}.hex'
                assert read_axis(trace)==read_axis(raw_trace) and valid_bytes(read_axis(trace))==body
                assert not (bridge.work/f'HRE_{case}_{extra_job}.hex').read_text().strip()
                legacy_rows.append(dict(case=case,job=extra_job,kind=label,input_frame=descriptor(path),trace=descriptor(trace),raw_mac_trace=descriptor(raw_trace),stimulus=descriptor(stimulus),c_dispatches=0))
'''
    text=_replace(text,anchor,extra+anchor)
    text=_replace(text,"assert len(parsed)==(0 if kind in ['BAD_FCS','BAD_IP_CHECKSUM'] else 1)","assert len(parsed)==(0 if kind in ['BAD_FCS','BAD_IP_CHECKSUM','WRONG_DEST_PORT','NON_UDP_PROTOCOL','WRONG_ETH_TYPE'] else 1)")
    anchor="                    assert bytes(raw)==(b'' if kind=='BAD_FCS' else wire[:-4])"
    extra='''
                    legacy_path=bridge.work/f'LEGACY_RX_{case}_{job}.hex'
                    routed_legacy=kind in ['WRONG_DEST_PORT','NON_UDP_PROTOCOL','WRONG_ETH_TYPE']
                    assert read_axis(legacy_path)==(read_axis(raw_path) if routed_legacy else [])
'''
    text=_replace(text,anchor,anchor+extra)
    text=_replace(text,'row=dict(case=case,job=job,transaction=transaction,kind=kind,','row=dict(case=case,job=job,transaction=transaction,kind=kind,legacy_trace=descriptor(legacy_path),routed_legacy=routed_legacy,')
    text=_replace(text,"root/'CONTROL_RX_NATIVE_QA.json'","root/'SHARED_RX_NATIVE_QA.json'")
    text=_replace(text,'transactions=rows,bridges=','transactions=rows,legacy_frames=legacy_rows,raw_legacy_output_preserved=True,original_legacy_consumer_executed=False,bridges=')
    target=root/'shared_control_rx_checks.py';atomic_bytes(target,text.encode());derivations.append(dict(original=descriptor(origin),generated=descriptor(target)))
    diff=''.join(''.join(difflib.unified_diff(checked(row['original']).read_text().splitlines(True),checked(row['generated']).read_text().splitlines(True),fromfile=row['original']['path'],tofile=row['generated']['path'])) for row in derivations)
    atomic_bytes(root/'SHARED_FIXTURES.diff',diff.encode())
    p3=PROJECT/'results/p3_boundary_query_validation_003/P3_BOUNDARY_ANALYSIS.json'
    atomic_json(root/'SHARED_RX_INPUT.json',dict(schema='HELIX_SHARED_RX_INPUT_V1',derivations=derivations,diff=descriptor(root/'SHARED_FIXTURES.diff'),
        unit_inputs=fixtures,p3_clock_reference=descriptor(p3),scope='New shared composite and unit cases using two explicitly derived old control fixtures; no historical execution upgraded',
        reused_router_unit_qa=descriptor(reuse_units) if reuse_units else None,
        unit_kind='CONSTRUCTED_ROUTER_FRAMES_NOT_C_REQUESTS',original_legacy_consumers_external=True,hardware_accessed=False))


def analyze(root):
    from .platform_mac import decode_xgmii
    from .control_reply import _reply_payload
    q=load(root/'SHARED_RX_NATIVE_QA.json');counts=[load(root/f'work/TXN_{i}_COUNTS.json') for i in range(3)]
    route=[load(root/f'work/SHARED_COUNTS_{i}.json') for i in range(3)]
    assert [row['enqueued'] for row in route]==[7,10,2] and [row['legacy'] for row in route]==[4,4,0]
    for row in route:assert row['completed']==row['enqueued'] and not any(row[k] for k in ['dropped','queued','control_fault','ingress_fault'])
    assert [c['envelopes'] for c in counts]==[7,1,2] and [c['rx_good'] for c in counts]==[11,14,2]
    assert counts[1]['rx_bad_fcs']==counts[1]['ip_bad_checksum']==1 and counts[1]['rejected']==8
    assert len(q['transactions'])==21 and len(q['legacy_frames'])==5
    for row in q['transactions']:
        wire=checked(row['input_frame']).read_bytes();expected=read_axis(checked(row['rx_mac_trace'])) if row['routed_legacy'] else []
        assert read_axis(checked(row['legacy_trace']))==expected
        if row['routed_legacy']:assert not row['dispatch_called'] and row['ps_first']==row['ps_last']
    frames=[]
    for case in range(3):
        wires,starts,terms=decode_xgmii((root/f'work/TXN_XGMII_{case}.hex').read_text().splitlines())
        replies=[r for r in q['transactions'] if r['case']==case and r['reply_sent']];index=0
        for i,wire in enumerate(wires):
            assert wire[-4:]==zlib.crc32(wire[:-4]).to_bytes(4,'little')
            if wire[34:38]==bytes.fromhex('2710a410'):
                assert _reply_payload(wire[:-4])==checked(replies[index]['host_reply']).read_bytes();index+=1;kind='FRESH_CONTROL_REPLY'
            else:kind='SAVED_TX_BACKGROUND'
            path=root/f'frames/SHARED_ALL_{case}_{i}.bin';atomic_bytes(path,wire)
            frames.append(dict(case=case,kind=kind,wire=descriptor(path),start_cycle=starts[i][0],term_cycle=terms[i][0]))
        assert index==len(replies)
    assert len(frames)==10
    binding=load(root/'SHARED_RX_INPUT.json')
    cases=load(checked(binding['reused_router_unit_qa']))['cases'] if binding['reused_router_unit_qa'] else analyze_units(root)
    atomic_json(root/'SHARED_RX_QA.json',dict(schema='HELIX_SHARED_RX_QA_V1',status='PASS_SHARED_ROUTER_ORIGINAL_MAC_COMPLETE_CONTROL_GRAPH',
        native_qa=descriptor(root/'SHARED_RX_NATIVE_QA.json'),counts=counts,route_counts=route,
        count_files=[descriptor(root/f'work/{name}.json') for i in range(3) for name in [f'TXN_{i}_COUNTS',f'SHARED_COUNTS_{i}']],
        router_units=cases,unit_cases=11,reused_router_unit_qa=binding['reused_router_unit_qa'],new_router_unit_instances=0 if binding['reused_router_unit_qa'] else 11,
        host_requests=21,host_replies=8,unadmitted_host_requests=13,
        mac_fcs_reject=1,ip_checksum_reject=1,guard_reject=8,host_frames_routed_legacy=3,additional_legacy_frames=5,
        control_backpressure_frames=2,raw_mac_input_frames=28,legacy_output_frames=8,tx_wire_frames=frames,
        original_rx_mac_and_parsers_included=True,raw_legacy_output_preserved=True,original_legacy_consumer_executed=False,
        physical_reset_or_cdc_or_timing_qualified=False,physical_mmio_or_25ms_qualified=False,
        new_fft_runs=0,new_cb_tb_crc_evaluations=0,hardware_accessed=False,rf_operations=0))
    print('PASS shared RX:21Host/8reply/13unadmitted,8legacy frames,11router units')


def analyze_units(root):
    unit=unit_frames();plans={
        0:([0,4,1,5,6,7,8,10],[0,1],[4,5,6,7,8,10],False),
        1:([0,1,2,6,4,3],[0],[6,4],False),2:([9,4,0],[],[4],False),
        3:([0],[],[],True),4:([10],[],[10],True),5:([0,10,1],[0],[10],False),
        6:([0,1,2,4],[0],[4],False),7:([10],[],[10],False),8:([12],[],[12],True),
        9:([11,13],[11,13],[],False),10:([11,13,14],[11,13,14],[],False)}
    cases=[]
    for mode,(inputs,controls,legacy,no_last) in plans.items():
        def joined(ids):return [word&~(1<<72) if no_last else word for i in ids for word in unit[i]]
        traces={name:root/f'work/UNIT_{name}_{mode}.hex' for name in ['IN','CONTROL','LEGACY']}
        for name,ids in [('IN',inputs),('CONTROL',controls),('LEGACY',legacy)]:assert read_axis(traces[name])==joined(ids),(mode,name)
        cases.append(dict(mode=mode,input_frames=inputs,forwarded_control_frames=controls,legacy_frames=legacy,partial_without_last=no_last,
            counts=load(root/f'work/UNIT_COUNTS_{mode}.json'),traces={k:descriptor(v) for k,v in traces.items()}))
    return cases
