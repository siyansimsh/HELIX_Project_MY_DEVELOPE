"""Independent byte/order/FCS and same-run RXR1 MAC-fence checks."""
import zlib
from .platform_mac import decode_xgmii
from .full_path import ethernet_payload
from .rxm1 import Packet
from ..storage import atomic_bytes,atomic_json,descriptor,checked,load


def prepare(root,mac_input):
    packets=[Packet.decode(ethernet_payload(checked(row['archive']).read_bytes())) for row in mac_input['frames'][:12]]
    if [p.index for p in packets]!=list(range(12)) or len({p.context for p in packets})!=1:
        raise ValueError('one complete pinned synthetic grid required')
    raw=b''.join(p.payload for p in packets)
    if len(raw)!=97440:raise ValueError('saved synthetic grid size')
    target=root/'work/GRID_INPUT.hex'
    atomic_bytes(target,''.join(f'{int.from_bytes(raw[i:i+8],"little"):016x}\n' for i in range(0,len(raw),8)).encode())
    atomic_bytes(root/'input_grid.bin',raw)
    binding=dict(schema='HELIX_MAC_OWNER_INPUT_V1',source_binding=descriptor(root/'MAC_INPUT_BINDING.json'),
        source_frames=mac_input['frames'][:12],raw=descriptor(root/'input_grid.bin'),stimulus=descriptor(target),
        source_kind='SAVED_SYNTHETIC_FFT_OUTPUT',new_fft_executed=False,new_rf_acquisitions=0,
        scenario='two newly controlled RXR1 windows reuse the same saved grid words; constructed legacy Ethernet frames')
    atomic_json(root/'OWNER_INPUT_BINDING.json',binding);return binding


def read_axis(lines,*,owner_column=False):
    result=[];data=bytearray();owner=None;first_cycle=None;users=[]
    for line in lines:
        row=line.split()
        if owner_column:
            cycle,selected,word,keep,last,user=row;selected=int(selected);cycle=int(cycle)
        else:word,keep,last,user=row;selected=None;cycle=None
        keep=int(keep,16);last=int(last,16);user=int(user,16)
        if not keep or keep&(keep+1) or not last and keep!=255:raise ValueError('AXI_KEEP')
        if data and selected!=owner:raise ValueError('AXI_FRAME_OWNER_INTERLEAVED')
        if not data:owner=selected;first_cycle=cycle
        data.extend(int(word,16).to_bytes(8,'little')[:keep.bit_count()]);users.append(user)
        if last:
            result.append(dict(owner=owner,data=bytes(data),first_cycle=first_cycle,last_cycle=cycle,bad=any(users)))
            data=bytearray();users=[]
    if data:raise ValueError('AXI_UNTERMINATED')
    return result


def analyze_units(root):
    """Check exported observations as well as simulator PASS markers."""
    healthy={0,9,12,19,20}
    masks={1:2,2:4,3:8,4:16,5:1,6:128,7:64,8:64,10:128,11:16,13:128,
        14:256,15:256,16:256,17:512,18:512,21:256,22:512,23:512,24:512}
    rows=[]
    for index in range(25):
        pin=descriptor(root/'work'/f'OWNER_UNIT_{index}.json');q=load(checked(pin))
        if q['case']!=index:raise ValueError('OWNER_UNIT_IDENTITY')
        if index in healthy:
            if q['faults'] or q['fatal'] or q['pending']:raise ValueError('HEALTHY_UNIT_FAULT_OR_PENDING')
        else:
            if not q['faults']&masks[index] or q['fatal']!=1 or q['legacy_completed'] or q['rx_completed']!=(2**64-1 if index==7 else 0):
                raise ValueError('UNIT_FAULT_OR_KNOWN_PREFIX')
        rows.append(dict(file=pin,observed=q))
    for index,beats in [(14,0),(15,1),(16,16),(21,16)]:
        q=rows[index]['observed']
        if q['accepted_beats']!=beats or q['accepted_frames'] or q['frame_limit']!=16:raise ValueError('FRAME_DEADLINE_BUDGET')
    q=rows[19]['observed']
    if q['accepted_beats']!=16 or q['accepted_frames']!=1 or q['rx_completed']!=1:raise ValueError('FINAL_EDGE_LAST')
    q=rows[20]['observed']
    if q['last_term_cycle']-q['first_enqueue_cycle']!=16 or q['rx_completed']!=1 or q['wire_limit']!=16:raise ValueError('FINAL_EDGE_TERM')
    if rows[23]['observed']['wire_age']!=2**32-1 or rows[24]['observed']['pending']!=2:raise ValueError('AGE_WRAP_OR_ENQUEUE_RENEWAL')
    result=dict(schema='HELIX_MAC_OWNER_UNITS_QA_V1',status='PASS',unit_cases=25,deadline_cases=11,observations=rows,
        scope='constructed clock-edge boundary unit stimuli; no original MAC/PHY or wall-time qualification',
        hardware_accessed=False,rf_operations=0,cb_tb_crc_evaluations=0,physical_clock_stop_detected=False)
    atomic_json(root/'MAC_OWNER_UNITS_QA.json',result);return result


def analyze_timeout_banks(root):
    rows=[]
    for index in range(2):
        pin=descriptor(root/'work'/f'OWNER_TIMEOUT_COUNTS_{index}.json');counts=load(checked(pin));mask=256 if index==0 else 512
        if counts['case']!=index or counts['mac_faults']!=mask or any(counts[k] for k in ['rx_completed','legacy_completed','selected_grids']):
            raise ValueError('TIMEOUT_BANK_DENOMINATOR')
        if counts['accepted_beats']!=(16 if index==0 else 8) or counts['accepted_frames']!=index or counts['final_fault_level']!=1 or counts['rf_fault_sync']!=1:
            raise ValueError('TIMEOUT_BANK_FAULT_LAUNCH')
        banks=[]
        for cookie in [1,2,3]:
            bpin=descriptor(root/'work'/f'OWNER_TIMEOUT_BANK_{index}_{cookie}.hex');words=[int(s,16) for s in checked(bpin).read_text().splitlines()]
            if len(words)!=32 or words[8]|words[9]<<32!=cookie or words[4]|words[5]<<32!=0x123456789abcdef0:raise ValueError('TIMEOUT_BANK_IDENTITY')
            if cookie==3 and (not words[3]&64 or words[3]&32 or words[22] or words[23] or not words[27]&(mask<<16)):
                raise ValueError('TIMEOUT_STOP_FABRICATED_HEALTHY_QUIET')
            banks.append(dict(file=bpin,cookie=cookie,flags=words[3],udp_faults=words[27],completed=words[22]|words[23]<<32))
        rows.append(dict(counts_file=pin,counts=counts,banks=banks))
    result=dict(schema='HELIX_MAC_TIMEOUT_BANK_QA_V1',status='PASS',cases=rows,
        scope='fresh symbolic RXR1 AXI/RXS1/serializer/owner timeout fault propagation with held-idle XGMII; no original MAC/FFT/RF',
        rxr1_stop_timeout_fault_banks=2,selected_rx_grids=0,original_mac_instantiated=False,ethernet_fcs_checks=0,
        hardware_accessed=False,rf_operations=0,cb_tb_crc_evaluations=0,physical_transport_qualified=False)
    atomic_json(root/'MAC_DEADLINE_BANK_QA.json',result);return result


def analyze(root,*,output_root=None):
    output_root=root if output_root is None else output_root
    work=root/'work';binding=load(root/'OWNER_INPUT_BINDING.json');counts=load(work/'OWNER_COUNTS.json')
    expected=dict(rx_axis_frames=24,legacy_axis_frames=25,wire_frames=48,rx_completed=24,legacy_completed=24,
        selected_words=24360,good_frames=48,bad_frames=1,overflow_frames=0,early_bank=0)
    if any(counts[k]!=v for k,v in expected.items()) or not counts['mac_faults'] or counts['early_completed']>=12:
        raise ValueError('OWNER_DENOMINATOR_OR_EARLY_STOP')
    accepted=read_axis((work/'OWNER_ACCEPT.hex').read_text().splitlines(),owner_column=True)
    rx=read_axis((work/'OWNER_RX_ETH.hex').read_text().splitlines());legacy=read_axis((work/'OWNER_LEGACY_ETH.hex').read_text().splitlines())
    if len(accepted)!=49 or len(rx)!=24 or len(legacy)!=25:raise ValueError('AXI_FRAME_DENOMINATOR')
    for kind,source in [(1,rx),(0,legacy)]:
        actual=[x for x in accepted if x['owner']==kind]
        if [(x['data'],x['bad']) for x in actual]!=[(x['data'],x['bad']) for x in source]:raise ValueError('ARBITER_SOURCE_BYTES_OR_ORDER')
    for i,frame in enumerate(legacy):
        data=b''.join((0x1111000000000000+(i<<8)+j).to_bytes(8,'little') for j in range(8))
        if frame['data']!=data or frame['bad']!=(i==24):raise ValueError('CONSTRUCTED_LEGACY_IDENTITY')
    packets=[Packet.decode(ethernet_payload(x['data'])) for x in rx]
    if [(p.context.nonce,p.context.epoch,p.context.sequence,p.index) for p in packets]!=[
            (0x123456789abcdef0,1,seq,i) for seq in [1,2] for i in range(12)]:raise ValueError('SAME_RUN_RX_IDENTITY')
    raw=checked(binding['raw']).read_bytes()
    for offset in [0,12]:
        if b''.join(p.payload for p in packets[offset:offset+12])!=raw:raise ValueError('SAVED_RAW_PAYLOAD_MISMATCH')
    wire,starts,terms=decode_xgmii((work/'OWNER_XGMII.hex').read_text().splitlines())
    normal=[x for x in accepted if not x['bad']]
    if len(wire)!=len(normal) or len(wire)!=48:raise ValueError('WIRE_DENOMINATOR')
    rows=[]
    for i,(frame,source) in enumerate(zip(wire,normal)):
        fcs=zlib.crc32(source['data']).to_bytes(4,'little')
        if frame!=source['data']+fcs:raise ValueError('WIRE_BYTES_OR_FCS')
        target=output_root/'owner_wire_frames'/f'FRAME_{i:02d}.bin';atomic_bytes(target,frame)
        rows.append(dict(frame=descriptor(target),owner=source['owner'],input_first_cycle=source['first_cycle'],
            input_last_cycle=source['last_cycle'],start_cycle=starts[i][0],start_lane=starts[i][1],term_cycle=terms[i][0],term_lane=terms[i][1],fcs=fcs.hex()))
    # Ports are sampled before the same clock edge's NBA updates. Account for
    # every established completion, never pair records by nearby timestamps.
    peak=0
    for line in (work/'OWNER_COMPLETIONS.txt').read_text().splitlines():
        cycle,enqueued,rc,lc,pending,fault=(int(x,16) if i==5 else int(x) for i,x in enumerate(line.split()))
        completed=[r for r in rows if r['term_cycle']<cycle]
        if rc!=sum(r['owner']==1 for r in completed) or lc!=sum(r['owner']==0 for r in completed):raise ValueError('OWNER_COMPLETION_PREFIX')
        if enqueued!=sum(r['owner']==1 and r['last_cycle']<cycle for r in accepted):raise ValueError('OWNER_ENQUEUE_PREFIX')
        if not 0<=pending<=4:raise ValueError('BOUNDED_OWNER_CAPACITY')
        peak=max(peak,pending)
    banks={}
    for cookie,name in [(1,'PREPARE_01'),(2,'START_02'),(3,'STOP_03'),(4,'PREPARE_04'),(5,'START_05'),(6,'STOP_06'),(7,'FATAL_07')]:
        path=work/f'OWNER_{name}.hex';words=[int(x,16) for x in path.read_text().splitlines()]
        if len(words)!=32 or words[8]|words[9]<<32!=cookie:raise ValueError('RXR1_BANK_IDENTITY')
        banks[cookie]=dict(file=descriptor(path),flags=words[3],completed=words[22]|words[23]<<32,udp_faults=words[27])
    for cookie,count in [(3,12),(6,24)]:
        if banks[cookie]['flags']!=0x131 or banks[cookie]['completed']!=count or banks[cookie]['udp_faults']:
            raise ValueError('HEALTHY_STOP_BANK')
    if not banks[7]['flags']&64 or banks[7]['flags']&32 or not banks[7]['udp_faults'] or banks[7]['completed']!=24:
        raise ValueError('FATAL_BANK')
    events=[]
    rx_rows=[r for r in rows if r['owner']==1]
    for line in (work/'OWNER_BANK_EVENTS.txt').read_text().splitlines():
        time,cookie,bank_completed,observed,cycle=map(int,line.split())
        if cookie in [3,6]:
            count={3:12,6:24}[cookie]
            if bank_completed!=count or observed!=count or cycle<rx_rows[count-1]['term_cycle']:raise ValueError('STOP_PRECEDED_ACTUAL_TERM')
        events.append(dict(simulator_time_fs=time,cookie=cookie,bank_completed=bank_completed,observed_rx_completed=observed,udp_cycle=cycle))
    if len(events)!=7:raise ValueError('BANK_EVENT_DENOMINATOR')
    result=dict(schema='HELIX_MAC_OWNER_QA_V1',status='PASS',scope='fresh symbolic RXR1/RXS1/serializer/owner/original MAC simulation on saved synthetic FFT words',
        input_binding=descriptor(root/'OWNER_INPUT_BINDING.json'),counts=counts,frames=rows,banks=banks,bank_events=events,owner_queue_peak=peak,owner_queue_capacity=4,
        rx_wire_frames=24,constructed_legacy_wire_frames=24,actual_mac_bad_drops=1,ethernet_fcs_checks=48,new_fft_executed=False,
        cb_tb_crc_evaluations=0,new_rf_acquisitions=0,rxr1_stop_includes_mac=True,source_order_binding='whole-frame grant, bounded owner FIFO and independent exact bytes/FCS',
        legacy_frame_contention_tested=True,actual_arp_protocol_tested=False,mac_clock_model='one 156.25 MHz clock for logic/TX/RX/boundary',
        fatal_recovery='both sources fenced until a fresh instance/lifetime; no auto reset/rearm',physical_p3_boundary_confirmed=False,
        hardware_accessed=False,rf_operations=0,deployment_operations=0,board_commands=0,physical_transport_qualified=False,
        full_cdc_qualified=False,routed_timing_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False)
    atomic_json(output_root/'MAC_OWNER_QA.json',result);return result
