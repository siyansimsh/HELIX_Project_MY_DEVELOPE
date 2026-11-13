"""Same-run FCG1/full FFT/RXR1/MAC identity, byte, FCS and STOP analysis.

Synthetic component inputs and TEST-NET endpoints only. No RF qualification.
"""
from dataclasses import asdict
import zlib
from .full_path import _packets, sum16
from .rxm1 import Assembler, Packet
from .rxs1 import Binding, Status, STOP
from .platform_owner import read_axis
from .platform_mac import decode_xgmii
from ..storage import atomic_bytes, atomic_json, descriptor, checked, load

DEST_MAC=bytes.fromhex('02aabbccdd02')
SOURCE_MAC=bytes.fromhex('02aabbccdd01')
SOURCE_IP=bytes.fromhex('c000020a')
DEST_IP=bytes.fromhex('c6336414')
PORT=10011


def endpoint_payload(frame):
    """Validate the nondefault model tuple and both independent checksums."""
    if len(frame)<42 or frame[:14]!=DEST_MAC+SOURCE_MAC+b'\x08\x00':
        raise ValueError('CONFIGURED_MAC_ETHERNET_ENDPOINT')
    ip=frame[14:34];udp=frame[34:]
    if ip[0]!=0x45 or ip[9]!=17 or ip[12:]!=SOURCE_IP+DEST_IP or sum16(ip)!=65535 or int.from_bytes(ip[2:4],'big')!=len(frame)-14:
        raise ValueError('CONFIGURED_MAC_IP_HEADER')
    if udp[:4]!=PORT.to_bytes(2,'big')*2 or int.from_bytes(udp[4:6],'big')!=len(udp) or udp[6:8]==b'\x00\x00':
        raise ValueError('CONFIGURED_MAC_UDP_HEADER')
    pseudo=SOURCE_IP+DEST_IP+b'\x00\x11'+len(udp).to_bytes(2,'big')
    if sum16(pseudo+udp)!=65535:raise ValueError('CONFIGURED_MAC_UDP_CHECKSUM')
    return udp[8:]


def verify_input(work,counts):
    admitted=[0,0,0];last_cycle=0
    for line in (work/'FULL_INPUT_0.hex').read_text().splitlines():
        p,cycle,re,im,last=line.split();p=int(p);cycle=int(cycle)
        if p not in range(3) or cycle<=last_cycle:raise ValueError('CONFIGURED_MAC_INPUT_ORDER')
        i=admitted[p];first=int(i%15360==0)
        a=(i*13+p*5000)&65534;b=(i*7+p*7777+100)&65534
        expected_re=a|first|((b|first)<<16)
        expected_im=((i*19+p*10000+9)&65535)|(((i*23+p*1234+88)&65535)<<16)
        if (int(re,16),int(im,16),int(last,16))!=(expected_re,expected_im,int(i%15360==15359)):
            raise ValueError('CONFIGURED_MAC_SYNTHETIC_INPUT_BYTES')
        admitted[p]+=1;last_cycle=cycle
    if admitted[:2]!=[15360,15360] or not 0<admitted[2]<15360 or sum(admitted)!=counts['input_beats_admitted_to_reference']:
        raise ValueError('CONFIGURED_MAC_INPUT_DENOMINATOR')
    return admitted


def verify_mac(root,counts,frames,windows):
    work=root/'work'
    expected=dict(serialized_packets=24,rx_enqueued=24,rx_completed=24,legacy_axis_packets=26,legacy_completed=25,
        wire_frames=49,good_frames=49,bad_frames=1,overflow_frames=0,mac_faults=18,aborted_epoch=2,aborted_sequence=2)
    if any(counts.get(k)!=v for k,v in expected.items()):raise ValueError('CONFIGURED_MAC_DENOMINATOR')
    accepted=read_axis((work/'OWNER_ACCEPT.hex').read_text().splitlines(),owner_column=True)
    legacy=read_axis((work/'OWNER_LEGACY_ETH.hex').read_text().splitlines())
    if len(accepted)!=50 or len(legacy)!=26:raise ValueError('CONFIGURED_MAC_ACCEPT_DENOMINATOR')
    actual_rx=[x for x in accepted if x['owner']==1];actual_legacy=[x for x in accepted if x['owner']==0]
    if any(x['bad'] for x in actual_rx) or [x['data'] for x in actual_rx]!=[checked(x).read_bytes() for x in frames]:
        raise ValueError('CONFIGURED_MAC_RX_BYTES')
    if [(x['data'],x['bad']) for x in actual_legacy]!=[(x['data'],x['bad']) for x in legacy]:
        raise ValueError('CONFIGURED_MAC_LEGACY_ORDER')
    for i,x in enumerate(legacy):
        data=b''.join((0x1111000000000000+(i<<8)+j).to_bytes(8,'little') for j in range(8))
        if x['data']!=data or x['bad']!=(i==25):raise ValueError('CONFIGURED_MAC_LEGACY_BYTES')
    wire,starts,terms=decode_xgmii((work/'OWNER_XGMII.hex').read_text().splitlines())
    normal=[x for x in accepted if not x['bad']]
    if len(wire)!=49 or len(normal)!=49:raise ValueError('CONFIGURED_MAC_WIRE_DENOMINATOR')
    rows=[]
    for i,(content,source) in enumerate(zip(wire,normal)):
        fcs=zlib.crc32(source['data']).to_bytes(4,'little')
        if content!=source['data']+fcs:raise ValueError('CONFIGURED_MAC_WIRE_BYTES_FCS')
        path=root/'mac_wire_frames'/f'FRAME_{i:02d}.bin';atomic_bytes(path,content)
        rows.append(dict(frame=descriptor(path),owner=source['owner'],input_first_cycle=source['first_cycle'],input_last_cycle=source['last_cycle'],
            start_cycle=starts[i][0],start_lane=starts[i][1],term_cycle=terms[i][0],term_lane=terms[i][1],fcs=fcs.hex()))
    peak=0
    for line in (work/'OWNER_COMPLETIONS.txt').read_text().splitlines():
        cycle,enqueued,rc,lc,pending,fault=(int(x,16) if i==5 else int(x) for i,x in enumerate(line.split()))
        completed=[x for x in rows if x['term_cycle']<cycle]
        if rc!=sum(x['owner']==1 for x in completed) or lc!=sum(x['owner']==0 for x in completed):raise ValueError('CONFIGURED_MAC_COMPLETION_PREFIX')
        if enqueued!=sum(x['owner']==1 and x['last_cycle']<cycle for x in accepted):raise ValueError('CONFIGURED_MAC_ENQUEUE_PREFIX')
        if pending<0 or pending>4:raise ValueError('CONFIGURED_MAC_OWNER_CAPACITY')
        peak=max(peak,pending)
    rx_wire=[x for x in rows if x['owner']==1];events=[]
    for line in (work/'OWNER_BANK_EVENTS.txt').read_text().splitlines():
        time,cookie,bank_completed,observed,cycle=map(int,line.split())
        if cookie in [3,6]:
            count=12 if cookie==3 else 24
            if bank_completed!=count or observed!=count or cycle<rx_wire[count-1]['term_cycle']:raise ValueError('CONFIGURED_MAC_STOP_BEFORE_TERM')
        events.append(dict(simulator_time_fs=time,cookie=cookie,bank_completed=bank_completed,observed_rx_completed=observed,udp_cycle=cycle))
    if [x['cookie'] for x in events]!=list(range(1,11)):raise ValueError('CONFIGURED_MAC_BANK_EVENTS')
    fences=[]
    for p in range(2):
        hp=descriptor(work/f'CONFIGURED_HELD_{p}.json');ep=descriptor(work/f'CONFIGURED_EARLY_{p}.json')
        held=load(checked(hp));early=load(checked(ep));target=12*(p+1)
        if held['target']!=target or held['enqueued']!=target-1 or held['completed']>=target or held['bank_valid']:
            raise ValueError('CONFIGURED_MAC_HELD_LAST_FENCE')
        if early['target']!=target or early['serialized']!=target or early['completed']>=target or early['bank_valid'] or early['cycle']>=rx_wire[target-1]['term_cycle']:
            raise ValueError('CONFIGURED_MAC_SERIALIZER_FENCE')
        fences.append(dict(held=hp,serialized_before_term=ep))
    raw=(work/'CFG_MAC_FAULT.hex').read_text().splitlines()
    if len(raw)!=32:raise ValueError('CONFIGURED_MAC_FATAL_BANK_LENGTH')
    fatal=Status.decode(b''.join(int(x,16).to_bytes(4,'little') for x in raw))
    if fatal.cookie!=10 or not fatal.flags&64 or fatal.flags&32 or fatal.egress_packets!=24 or fatal.faults[3]!=18<<16:
        raise ValueError('CONFIGURED_MAC_FATAL_BANK')
    return dict(mac_frames=rows,mac_bank_events=events,final_fences=fences,mac_fault_bank=descriptor(work/'CFG_MAC_FAULT.hex'),
        model_endpoint=dict(dest_mac=DEST_MAC.hex(),source_mac=SOURCE_MAC.hex(),source_ip=SOURCE_IP.hex(),dest_ip=DEST_IP.hex(),udp_port=PORT,physical_endpoint_selected=False),
        rx_wire_frames=24,constructed_legacy_wire_frames=25,ethernet_fcs_checks=49,actual_mac_bad_drops=1,owner_queue_peak=peak,owner_queue_capacity=4,
        rxr1_stop_includes_mac=True,full_configured_fft_to_mac_same_run=True,legacy_after_rx_config_fault=True,
        arp_or_phy_simulated=False,physical_p3_boundary_confirmed=False,cb_tb_crc_evaluations=0)


def analyze(root):
    work=root/'work';counts=load(work/'CONFIGURED_MAC_COUNTS.json')
    verify_input(work,counts)
    for key,value in dict(wire_packets=24,rx_completed=24,source_committed=24,config_faults=16,aborted_sequence=2).items():
        if counts.get(key)!=value:raise ValueError('CONFIGURED_PATH_COUNTS: '+key)
    if not counts['session_faults'] or counts['wire_stalls']<=0 or not 24360<counts['selected_words']<36540:
        raise ValueError('CONFIGURED_ABORT_OR_STALL_DENOMINATOR')
    refs=[];data=bytearray();partial=0
    with (work/'FULL_REF_0.hex').open() as stream:
        for line in stream:
            row=line.split()
            if len(row)!=8:raise ValueError('CONFIGURED_REFERENCE_FIELDS')
            phase,cycle,sc,symbol=map(int,row[:4]);word=int(row[4],16);last,sof,selected=[int(x,16) for x in row[5:]]
            index=len(data)//8
            if phase!=len(refs) or sc!=index%870+1 or symbol!=index//870+1 or sof!=(index==0) or last!=(index==12179) or selected!=1:
                raise ValueError('CONFIGURED_REFERENCE_GEOMETRY_OR_ADMISSION')
            if word&1!=sof or word>>16&1!=sof:raise ValueError('CONFIGURED_REFERENCE_MARKERS')
            data.extend(word.to_bytes(8,'little'))
            if last:
                if phase>=2:raise ValueError('FAULTED_GRID_COMPLETED')
                path=root/'reference_raw'/f'GRID_{phase}.bin';atomic_bytes(path,bytes(data));refs.append(descriptor(path));data.clear()
    partial=len(data)//8
    if len(refs)!=2 or not 0<partial<12180 or counts['reference_beats']!=24360+partial:
        raise ValueError('CONFIGURED_PARTIAL_PREFIX')
    windows=[]
    for phase in range(2):
        banks={}
        for name in ['PREPARE','START','STOP']:
            source=work/f'CFG_{name}_{phase}.hex';rows=source.read_text().splitlines()
            if len(rows)!=32:raise ValueError('CONFIGURED_BANK_LENGTH')
            content=b''.join(int(x,16).to_bytes(4,'little') for x in rows)
            path=root/'banks'/f'{name}_{phase}.bin';atomic_bytes(path,content);banks[name]=descriptor(path)
        binding=Binding.from_banks(checked(banks['PREPARE']).read_bytes(),checked(banks['START']).read_bytes(),
            expected_nonce=0x123456789abcdef0,prepare_cookie=3*phase+1,start_cookie=3*phase+2,source_kind='RTL_COMPONENT_SIMULATION',command_fault=False)
        stop=Status.decode(checked(banks['STOP']).read_bytes()).require_quiescent()
        if (binding.epoch,binding.first_sequence)!=(phase+1,1) or (stop.operation,stop.cookie,stop.ticket_cookie,stop.epoch,stop.nonce)!=(STOP,3*phase+3,3*phase+1,binding.epoch,binding.nonce):
            raise ValueError('CONFIGURED_WINDOW_IDENTITY')
        if stop.egress_packets!=12*(phase+1):raise ValueError('CONFIGURED_WIRE_FENCE')
        windows.append(dict(phase=phase,binding=asdict(binding),banks=banks))
    datagrams=[[],[]];frames=[];rxm=iter(_packets(work/'FULL_RXM_0.hex'))
    for index,(phase,frame) in enumerate(_packets(work/'FULL_ETH_0.hex',True)):
        payload=endpoint_payload(frame)
        if next(rxm,None)!=(phase,payload) or phase not in [0,1]:raise ValueError('CONFIGURED_ETHERNET_IDENTITY')
        packet=Packet.decode(payload);b=windows[phase]['binding']
        if (packet.context.nonce,packet.context.epoch,packet.context.sequence,packet.index)!=(b['nonce'],b['epoch'],b['first_sequence'],len(datagrams[phase])):
            raise ValueError('CONFIGURED_PACKET_OWNERSHIP')
        frame_path=root/'frames'/f'FRAME_{index:02d}.bin';path=root/'datagrams'/f'PACKET_{index:02d}.bin'
        atomic_bytes(frame_path,frame);atomic_bytes(path,payload);frames.append(descriptor(frame_path));datagrams[phase].append(descriptor(path))
    if next(rxm,None) is not None or [len(x) for x in datagrams]!=[12,12]:raise ValueError('CONFIGURED_PACKET_DENOMINATOR')
    grids=[]
    for phase,window in enumerate(windows):
        b=window['binding'];owner=Assembler(b['nonce'],b['epoch'],first_sequence=b['first_sequence']);events=[]
        for now,pin in enumerate(reversed(datagrams[phase])):events+=owner.expire(now);events+=owner.feed(checked(pin).read_bytes(),now)
        if len(events)!=1 or events[0].raw!=checked(refs[phase]).read_bytes():raise ValueError('CONFIGURED_HOST_BYTES_CHANGED')
        path=root/'reassembled'/f'GRID_{phase}.bin';atomic_bytes(path,events[0].raw)
        grids.append(dict(raw=descriptor(path),reference=refs[phase],datagrams=datagrams[phase],binding=b))
    # The configuration fault asserts data reset. The current producer epoch
    # advances to 3; the failed reservation remains explicitly bound to epoch2.
    partial_banks={}
    for name in ['PREPARE','START']:
        source=work/f'CFG_{name}_2.hex';rows=source.read_text().splitlines()
        if len(rows)!=32:raise ValueError('CONFIGURED_PARTIAL_BANK_LENGTH')
        partial_banks[name]=b''.join(int(x,16).to_bytes(4,'little') for x in rows)
    partial_binding=Binding.from_banks(partial_banks['PREPARE'],partial_banks['START'],expected_nonce=0x123456789abcdef0,
        prepare_cookie=7,start_cookie=8,source_kind='RTL_COMPONENT_SIMULATION',command_fault=False)
    if (partial_binding.epoch,partial_binding.first_sequence)!=(2,2):raise ValueError('CONFIGURED_PARTIAL_RESERVATION')
    fault_words=(work/'CFG_FAULT.hex').read_text().splitlines()
    if len(fault_words)!=32:raise ValueError('CONFIGURED_FAULT_BANK_LENGTH')
    fault=Status.decode(b''.join(int(x,16).to_bytes(4,'little') for x in fault_words))
    if (fault.cookie,fault.epoch,fault.issued_sequence,fault.egress_packets)!=(9,3,0,24) or not fault.faults[1]&0x20000000 or not any(fault.faults):
        raise ValueError('CONFIGURED_FAULT_BANK')
    result=dict(schema='HELIX_CONFIGURED_MAC_QA_V1',status='PASS',counts=counts,windows=windows,grids=grids,frames=frames,
        complete_grids=2,ethernet_frames=24,aborted_partial_source_words=partial,fault_bank=descriptor(work/'CFG_FAULT.hex'),
        partial_reservation=asdict(partial_binding),observed_current_fault_epoch=fault.epoch,observed_aborted_sequence=counts['aborted_sequence'],
        aborted_epoch_register_exported=True,observed_aborted_epoch=counts['aborted_epoch'],
        full_reference_fft_executed=True,actual_vendor_clock_converter=True,control_period_ns=10,rf_period_ns=4.069010416,udp_period_ns=6.4,
        actual_register_readback_before_seal=True,first_sequence_inferred_from_packets=False,crc_evaluated=False,new_rf_acquisitions=0,
        physical_transport_qualified=False,full_cdc_qualified=False,routed_timing_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False)
    result.update(verify_mac(root,counts,frames,windows))
    atomic_json(root/'CONFIGURED_MAC_QA.json',result);return result
