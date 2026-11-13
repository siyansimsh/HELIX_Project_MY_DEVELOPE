"""Analyze the actual configured full-FFT trace; synthetic inputs, no RF claim."""
from dataclasses import asdict
from .full_path import _packets, ethernet_payload
from .rxm1 import Assembler, Packet
from .rxs1 import Binding, Status, STOP
from ..storage import atomic_bytes, atomic_json, descriptor, checked, load


def analyze_idle(root):
    rows=[]
    for case in [1,2]:
        counts=load(root/'work'/f'CONFIGURED_IDLE_{case}.json')
        if counts['config_faults']!=(16 if case==1 else 32) or not counts['session_faults']:
            raise ValueError('CONFIGURED_IDLE_FAULT_MISSING')
        for key in ['input_beats','reference_beats','selected_words','wire_packets','source_committed','egress_completed','running']:
            if counts[key]!=0:raise ValueError('CONFIGURED_IDLE_ADMISSION: '+key)
        path=root/'work'/f'IDLE_START_{case}.hex';words=path.read_text().splitlines()
        if len(words)!=32:raise ValueError('CONFIGURED_IDLE_BANK_LENGTH')
        status=Status.decode(b''.join(int(x,16).to_bytes(4,'little') for x in words))
        # START_ACK marks the returned START command, even when FATAL. It is
        # never sufficient for a healthy binding; FATAL takes precedence.
        if status.cookie!=2 or status.operation!=2 or not status.flags&64 or status.flags&4 or not status.faults[1]&0x20000000:
            raise ValueError('CONFIGURED_IDLE_START_FABRICATED')
        if any([status.grid_starts,status.grid_sent,status.source_packets,status.udp_packets,status.egress_packets]):
            raise ValueError('CONFIGURED_IDLE_COMPLETION_FABRICATED')
        rows.append(dict(counts=counts,bank=descriptor(path),decoded=asdict(status)))
    result=dict(schema='HELIX_FFT_CONFIG_IDLE_QA_V1',status='PASS',cases=rows,source_input_beats=0,crc_evaluated=False,new_rf_acquisitions=0,
        physical_transport_qualified=False,full_cdc_qualified=False,routed_timing_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False)
    atomic_json(root/'CONFIGURED_IDLE_QA.json',result);return result


def analyze(root):
    work=root/'work';counts=load(work/'CONFIGURED_COUNTS.json')
    for key,value in dict(wire_packets=24,egress_completed=24,source_committed=24,config_faults=16,aborted_sequence=2).items():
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
        payload=ethernet_payload(frame)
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
    result=dict(schema='HELIX_FFT_CONFIG_PATH_QA_V1',status='PASS',counts=counts,windows=windows,grids=grids,frames=frames,
        complete_grids=2,ethernet_frames=24,aborted_partial_source_words=partial,fault_bank=descriptor(work/'CFG_FAULT.hex'),
        partial_reservation=asdict(partial_binding),observed_current_fault_epoch=fault.epoch,observed_aborted_sequence=counts['aborted_sequence'],
        aborted_epoch_register_exported=False,
        full_reference_fft_executed=True,actual_vendor_clock_converter=True,control_period_ns=10,rf_period_ns=4.069010416,udp_period_ns=6.4,
        actual_register_readback_before_seal=True,first_sequence_inferred_from_packets=False,crc_evaluated=False,new_rf_acquisitions=0,
        physical_transport_qualified=False,full_cdc_qualified=False,routed_timing_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False)
    atomic_json(root/'CONFIGURED_PATH_QA.json',result);return result
