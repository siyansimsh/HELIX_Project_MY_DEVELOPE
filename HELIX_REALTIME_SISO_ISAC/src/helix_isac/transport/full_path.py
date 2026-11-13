"""Saved full-FFT/metadata/Ethernet simulation analyzer, never RF qualification."""
from dataclasses import asdict
from itertools import zip_longest
import struct
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,checked,load
from .rxm1 import Packet,Assembler
from .rxs1 import Status,Binding,STOP


def sum16(content):
    if len(content)%2:content+=b'\0'
    value=sum(struct.unpack('!'+str(len(content)//2)+'H',content))
    while value>65535:value=(value&65535)+(value>>16)
    return value


def ethernet_payload(content):
    if len(content) not in [8362,7498] or content[:14]!=bytes.fromhex('0200000000020200000000010800'):
        raise ValueError('FULL_PATH_ETHERNET_SHAPE')
    ip=content[14:];udp=ip[20:]
    if ip[0]!=0x45 or int.from_bytes(ip[2:4],'big')!=len(ip) or ip[6:8]!=b'\x40\0' or ip[9]!=17 or sum16(ip[:20])!=65535:
        raise ValueError('FULL_PATH_IPV4_HEADER_OR_CHECKSUM')
    if udp[:4]!=bytes.fromhex('27112711') or int.from_bytes(udp[4:6],'big')!=len(udp) or udp[6:8]==b'\0\0' or sum16(ip[12:20]+b'\0\x11'+udp[4:6]+udp)!=65535:
        raise ValueError('FULL_PATH_UDP_HEADER_OR_CHECKSUM')
    return udp[8:]


def _packets(path,ethernet=False):
    data=bytearray();phase=None
    with path.open() as stream:
        for line in stream:
            row=line.split();p=int(row[0]);word=int(row[1],16)
            if phase is None:phase=p
            if p!=phase:raise ValueError('TRACE_PHASE_CHANGED_WITHIN_PACKET')
            if ethernet:
                if len(row)!=5:raise ValueError('ETH_TRACE_FIELDS')
                keep,last,user=map(lambda x:int(x,16),row[2:]);n=keep.bit_count()
                if user or not keep or keep&(keep+1) or (not last and keep!=255):raise ValueError('ETH_TRACE_KEEP_OR_USER')
            else:
                if len(row)!=3:raise ValueError('RXM_TRACE_FIELDS')
                last=int(row[2],16);n=8
            if last not in [0,1]:raise ValueError('TRACE_LAST')
            data.extend(word.to_bytes(8,'little')[:n])
            if last:yield phase,bytes(data);data.clear();phase=None
    if data:raise ValueError('UNTERMINATED_FULL_PATH_PACKET')


def analyze(root):
    """Save authoritative tap bytes and compare the selected complete prefix.

    Fixture phase labels identify explicit control windows. They are not TX/RX
    association, RF time, or a replacement for actual RXS1 bank/header identity.
    """
    work=root/'work';counts=load(work/'FULL_COUNTS.json')
    expected=dict(input_beats=368640,reference_beats=292320,selected_words=280140,source_grids=24,selected_grids=23,
        wire_packets=276,source_committed=276,cdc_delivered=276,egress_accepted=276,egress_completed=276,
        tap_faults=0,session_faults=0,egress_faults=0,command_fault=0,frontend_faults=0)
    if any(counts.get(k)!=v for k,v in expected.items()) or counts['wire_stalls']<=0:raise ValueError('FULL_PATH_COUNTS')
    prior_path=PROJECT/'results/rx72_boundary_004/CROSS_LANGUAGE.json';prior=load(prior_path)
    prior_input=PROJECT/'results/rx72_boundary_004/work/INPUT.hex';prior_pins=[descriptor(prior_path),descriptor(prior_input)]
    # Same ordered SSR2 sample words, independent of each fixture's cycle labels.
    input_count=0
    with (work/'FULL_INPUT_0.hex').open() as new,prior_input.open() as old:
        for a,b in zip_longest(new,old):
            if a is None or b is None:raise ValueError('ORDERED_INPUT_LENGTH')
            x=a.split();y=b.split()
            if (int(x[0]),*[int(z,16) for z in x[2:]])!=(int(y[0]),*[int(z,16) for z in y[2:]]):raise ValueError('ORDERED_INPUT_CHANGED')
            input_count+=1
    if input_count!=368640:raise ValueError('ORDERED_INPUT_DENOMINATOR')
    refs=[];data=bytearray();phase=None;selected=None;first_cycle=0;phase_grids=[0]*8
    with (work/'FULL_REF_0.hex').open() as stream:
        for line in stream:
            row=line.split()
            if len(row)!=8:raise ValueError('FULL_REFERENCE_FIELDS')
            p,cycle,sc,symbol=map(int,row[:4]);word=int(row[4],16);last,sof,admitted=[int(x,16) for x in row[5:]];i=len(data)//8
            if not data:phase=p;selected=admitted;first_cycle=cycle
            if p!=phase or admitted!=selected or sc!=i%870+1 or symbol!=i//870+1 or sof!=(i==0) or last!=(i==12179):
                raise ValueError('FULL_REFERENCE_GEOMETRY_OR_PARTIAL_SELECTION')
            if word&1!=sof or word>>16&1!=sof:raise ValueError('REFERENCE_MARKER_CHANGED')
            data.extend(word.to_bytes(8,'little'))
            if last:
                index=phase_grids[p];phase_grids[p]+=1;path=root/'reference_raw'/f'PHASE_{p}_GRID_{index}.bin';atomic_bytes(path,bytes(data))
                old_pin=prior['grids'][p*3+index]['raw'];checked(old_pin);prior_pins.append(old_pin)
                # Comparison is diagnostic: window1 does not reset the FFT, and
                # the new control schedule also changes idle cycle boundaries.
                refs.append(dict(phase=p,source_grid_index=index,selected=bool(selected),raw=descriptor(path),first_cycle=first_cycle,last_cycle=cycle,
                    archived_reference=old_pin,archived_bytes_equal=bytes(data)==checked(old_pin).read_bytes(),
                    archived_comparison_scope='ordered inputs equal; new control/idle/reset schedule is not an identical numerical-equivalence method'))
                data.clear();phase=None;selected=None
    if data or phase_grids!=[3]*8 or sum(x['selected'] for x in refs)!=23:raise ValueError('FULL_REFERENCE_GRID_COUNT')
    if [x['source_grid_index'] for x in refs if not x['selected']]!=[2] or next(x for x in refs if not x['selected'])['phase']!=0:
        raise ValueError('UNADMITTED_SOURCE_GRID_IDENTITY')
    banks={};windows=[]
    for p in range(8):
        for name in ['PREPARE','START','STOP']:
            rows=(work/f'{name}_{p}.hex').read_text().splitlines()
            if len(rows)!=32:raise ValueError('BANK_WORD_COUNT')
            content=b''.join(int(w,16).to_bytes(4,'little') for w in rows)
            path=root/'banks'/f'{name}_{p}.bin';atomic_bytes(path,content)
            banks[f'{name}_{p}']=dict(file=descriptor(path),decoded=asdict(Status.decode(content)))
        prep=checked(banks[f'PREPARE_{p}']['file']).read_bytes();start=checked(banks[f'START_{p}']['file']).read_bytes();stop=checked(banks[f'STOP_{p}']['file']).read_bytes()
        b=Binding.from_banks(prep,start,expected_nonce=0x123456789abcdef0,prepare_cookie=3*p+1,start_cookie=3*p+2,source_kind='RTL_COMPONENT_SIMULATION',command_fault=False)
        s=Status.decode(stop).healthy().require_quiescent();expected_grids=2 if p==0 else 3
        if (b.epoch,b.first_sequence)!=(1 if p<2 else p,3 if p==1 else 1):raise ValueError('FULL_PATH_RESERVATION')
        if s.operation!=STOP or s.cookie!=3*p+3 or not s.flags&256 or (s.nonce,s.epoch,s.first_sequence,s.ticket_cookie)!=(b.nonce,b.epoch,b.first_sequence,b.prepare_cookie):raise ValueError('FULL_PATH_STOP_IDENTITY')
        if s.issued_sequence!=b.first_sequence+expected_grids-1 or s.grid_sent!=2+3*p:raise ValueError('FULL_PATH_STOP_SEQUENCE')
        witness=load(work/f'STOP_BLOCKED_{p}.json');packets=(2+3*p)*12
        if any(witness[k]!=packets for k in ['source_committed','cdc_delivered','egress_accepted']) or witness['egress_completed']!=packets-1 or witness['bank_valid'] or witness['control_status']&2 or not witness['control_status']&16:
            raise ValueError('STOP_DID_NOT_WAIT_FINAL_ETHERNET')
        windows.append(dict(phase=p,binding=asdict(b),prepare=banks[f'PREPARE_{p}']['file'],start=banks[f'START_{p}']['file'],stop=banks[f'STOP_{p}']['file'],stop_blocked=descriptor(work/f'STOP_BLOCKED_{p}.json'),selected_grids=expected_grids,qualification=b.qualification()))
    frames=[];datagrams=[];by_phase=[[] for _ in range(8)];raw_rxm=iter(_packets(work/'FULL_RXM_0.hex'))
    for n,(phase,frame) in enumerate(_packets(work/'FULL_ETH_0.hex',True)):
        payload=ethernet_payload(frame);a=next(raw_rxm,None)
        if a!=(phase,payload):raise ValueError('ETHERNET_CHANGED_ACTUAL_CDC_PACKET')
        packet=Packet.decode(payload);b=windows[phase]['binding']
        if (packet.context.nonce,packet.context.epoch)!=(b['nonce'],b['epoch']):raise ValueError('WIRE_IDENTITY_CHANGED')
        frame_path=root/'frames'/f'FRAME_{n:03d}.bin';wire_path=root/'datagrams'/f'PACKET_{n:03d}.bin'
        atomic_bytes(frame_path,frame);atomic_bytes(wire_path,payload);frames.append(descriptor(frame_path));datagrams.append(descriptor(wire_path));by_phase[phase].append(descriptor(wire_path))
    if next(raw_rxm,None) is not None or len(frames)!=276:raise ValueError('FULL_ETHERNET_PACKET_COUNT')
    grids=[]
    for p,window in enumerate(windows):
        b=window['binding'];pins=by_phase[p];selected=[x for x in refs if x['phase']==p and x['selected']]
        if len(pins)!=len(selected)*12:raise ValueError('WINDOW_PACKET_DENOMINATOR')
        for i,row in enumerate(selected):
            packets=[Packet.decode(checked(x).read_bytes()) for x in pins[i*12:(i+1)*12]]
            if [x.index for x in packets]!=list(range(12)) or any(x.context.sequence!=b['first_sequence']+i for x in packets):raise ValueError('FULL_GRID_PACKET_IDENTITY')
            raw=b''.join(x.payload for x in packets)
            if raw!=checked(row['raw']).read_bytes():raise ValueError('FULL_PATH_CHANGED_ACCEPTED_FFT_BYTES')
            path=root/'received_reference'/f'PHASE_{p}_SEQ_{b["first_sequence"]+i}.bin';atomic_bytes(path,raw)
            grids.append(dict(phase=p,nonce=b['nonce'],epoch=b['epoch'],sequence=b['first_sequence']+i,raw=descriptor(path),source_reference=row['raw'],new_rf_acquisitions=0,crc_evaluated=False))
        owner=Assembler(b['nonce'],b['epoch'],first_sequence=b['first_sequence']);events=[]
        for now,pin in enumerate(reversed(pins)):events+=owner.expire(now);events+=owner.feed(checked(pin).read_bytes(),now)
        if [e.raw for e in events]!=[checked(x['raw']).read_bytes() for x in selected]:raise ValueError('HOST_REORDER_CHANGED_FULL_FFT_BYTES')
        window['datagrams']=pins
    for pin in prior_pins:checked(pin)
    result=dict(schema='HELIX_FULL_RX_PATH_QA_V1',status='PASS',scope='same full reference FFT/tap/AXI/producer/CDC/UDP-IP-Ethernet simulated path; synthetic SSR2 input only',
        counts=counts,reference_grids=refs,banks=banks,windows=windows,grids=grids,frames=frames,datagrams=datagrams,prior_inputs=prior_pins,ordered_reference_input_identical=True,
        full_fft_executed=True,source_grids=24,selected_grids=23,unadmitted_source_grids=1,ethernet_frames=276,distinct_current_fft_raw_grids=len({x['raw']['sha256'] for x in refs}),
        first_sequence_inferred_from_packets=False,final_ethernet_stop_witnesses=8,new_rf_acquisitions=0,crc_evaluated=False,hardware_accessed=False,rf_operations=0,
        mac_fcs_verified=False,arp_or_phy_simulated=False,physical_transport_qualified=False,full_cdc_qualified=False,routed_timing_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False)
    atomic_json(root/'CROSS_LANGUAGE.json',result);return result
