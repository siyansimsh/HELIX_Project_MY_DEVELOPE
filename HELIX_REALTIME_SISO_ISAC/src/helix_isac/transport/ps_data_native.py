"""Retained native inputs and same-transaction C/full-FFT/MAC analysis."""
from pathlib import Path
from collections import Counter
import struct,zlib
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes


def prepare_native(root,pins,inputs):
    origin=PROJECT/'results/observed_control_001';receipt=descriptor(origin/'RECEIPT.json');r=load(checked(receipt));pins.append(receipt)
    for pin in r['compile_inputs']:
        path=checked(pin);pins.append(pin)
        if path.is_relative_to(origin/'source_archive') and path.suffix in ['.c','.h']:
            assert descriptor(PROJECT/path.relative_to(origin/'source_archive'))['sha256']==pin['sha256']
    checked(r['binary']);pins.append(r['binary'])
    native=load(origin/'NATIVE_INPUT.json');native=dict(native,control_replay=None,control_replay_used=False,retained_current_c_receipt=receipt)
    atomic_json(root/'NATIVE_INPUT.json',native);inputs.append(descriptor(root/'NATIVE_INPUT.json'))
    a53=descriptor(origin/'A53_WIRE_EVENT_QA.json');pins.append(a53)
    for row in load(checked(a53))['objects']:checked(row['object']);pins.append(row['object'])
    atomic_json(root/'RETAINED_C_AND_A53.json',dict(status='CURRENT_NATIVE_INPUTS_UNCHANGED_NO_REBUILD',receipt=receipt,binary=r['binary'],a53=a53))
    inputs.append(descriptor(root/'RETAINED_C_AND_A53.json'))


def analyze_native(root):
    from .platform_owner import read_axis
    from .platform_mac import decode_xgmii
    from .full_path import sum16
    from .rxm1 import Assembler,Packet
    work=root/'work';native=load(root/'NATIVE_QA.json');counts=load(work/'COUNTS.json')
    assert native['status']=='PASS_ACTUAL_C_HRC_HRE_HRT_WITH_FULL_FFT_SAME_TOP'
    assert not native['saved_requests_used'] and not native['saved_axi_responses_used'] and not native['prebuilt_hrt_used']
    assert counts['input_beats']==15360 and counts['fft_words']==counts['selected_words']==12180
    assert counts['owner_completed']==[8,4,12] and counts['owner_faults']==0 and counts['hwe_retired']==counts['validated_hrc']==8
    assert native['supervisor']==dict(completed=8,failed_pending=0,hct_fault=0,hct_pending=0) and native['source_final']['retired']==8
    assert len(native['jobs'])==8 and native['overlapping_control_jobs']
    rows=native['source_rows'];assert [row['serial'] for row in rows]==list(range(1,len(rows)+1))
    for row in rows:
        for key in ['request','reply','model_observation']:checked(row[key])
        assert load(checked(row['model_observation']))==row['model_status']
    ps=[row for row in rows if row['kind'] in [1,2,8,9]];assert counts['ps_callbacks']==len(ps)
    targets=[line.split() for line in (work/'TARGET.tsv').read_text().splitlines()]
    transactions={row['tag']:row for row in native['direct_operations']}
    for job in native['jobs']:
        request=checked(job['request']).read_bytes();envelope=checked(job['envelope']).read_bytes();packed=checked(job['packed']).read_bytes()
        assert len(envelope)==len(packed)==96 and envelope[32:]==request
        observed=b''.join(int(word,16).to_bytes(8,'little') for word in checked(job['actual_hre_words']).read_text().split());assert observed==envelope
        assert int.from_bytes(envelope[8:16],'little')==int.from_bytes(packed[8:16],'little')==job['job']
        tag=job['backend']['tag'];assert tag not in transactions
        transactions[tag]=dict(op=job['op'],window=job['window'],offset=job['offset'],value=job['value'],data=job['hra_data'],response=0)
        segment=rows[job['first_row']-1:job['last_row']]
        reads=[row for row in segment if row['kind']==1 and 512<=row['offset']<608]
        assert len(reads)==24 and all(row['owner_state_before_access']==[2,job['job']-1,1] for row in reads)
        ack=[row for row in segment if (row['kind'],row['offset'],row['value'])==(2,32,5)]
        assert len(ack)==1 and ack[0]['ack_owner_state']==[1,job['job']-1,0]
    assert len(targets)==len(transactions)==counts['axm_targets'] and set(transactions)==set(range(1,len(transactions)+1))
    for fields in targets:
        kind,tag,window,offset,data,response=fields;expected=transactions[int(tag)]
        assert (kind,int(window),int(offset),int(response))==('R' if expected['op']==1 else 'B',expected['window'],expected['offset'],0)
        assert int(data,16)==(expected['data'] if expected['op']==1 else expected['value'])
    accepted=read_axis((work/'AXIS.tsv').read_text().splitlines(),owner_column=True)
    wire,starts,terms=decode_xgmii((work/'XGMII.hex').read_text().splitlines())
    assert len(accepted)==len(wire)==24 and Counter(row['owner'] for row in accepted)=={0:8,1:4,2:12}
    assembler=Assembler(0x5566778800000202,1,first_sequence=1);events=[];frames=[];control=0
    for index,(axis,raw) in enumerate(zip(accepted,wire)):
        assert not axis['bad'] and raw==axis['data']+zlib.crc32(axis['data']).to_bytes(4,'little')
        path=root/'wire_frames'/f'{index:02d}.bin';atomic_bytes(path,raw)
        frames.append(dict(owner=axis['owner'],frame=descriptor(path),last_axis_cycle=axis['last_cycle'],start_cycle=starts[index][0],term_cycle=terms[index][0]))
        if axis['owner'] in [0,2]:
            data=axis['data'];ip=data[14:34];udp=data[34:]
            assert data[:14]==bytes.fromhex('0200000000020200000000010800') and ip[0]==0x45 and ip[9]==17
            assert ip[12:]==bytes.fromhex('c6336402c0000201') and sum16(ip)==65535
            assert int.from_bytes(ip[2:4],'big')==len(data)-14 and int.from_bytes(udp[4:6],'big')==len(udp)
            assert sum16(ip[12:]+b'\0\x11'+len(udp).to_bytes(2,'big')+udp)==65535
            if axis['owner']==0:
                job=native['jobs'][control];assert udp[:4]==struct.pack('>HH',10000,42000) and udp[8:]==checked(job['packed']).read_bytes()[32:];control+=1
            else:
                assert udp[:4]==struct.pack('>HH',10011,10011) and Packet.decode(udp[8:]).context.flags==0
                events.extend(assembler.feed(udp[8:],index))
    complete=[event for event in events if event.status=='COMPLETE'];assert len(complete)==1
    tap=bytearray()
    for index,line in enumerate((work/'TAP.hex').read_text().splitlines()):
        serial,word,sof,last,selected=line.split();assert int(serial)==index and int(sof)==int(index==0) and int(last)==int(index==12179) and selected=='1'
        tap.extend(int(word,16).to_bytes(8,'little'))
    assert len(tap)==97440 and complete[0].raw==bytes(tap)
    atomic_bytes(root/'RECEIVED_GRID.bin',complete[0].raw)
    hrt=b''.join(int(line.split()[1],16).to_bytes(8,'little') for line in (work/'HRT_ACCEPT.tsv').read_text().splitlines())
    assert hrt==b''.join(checked(job['packed']).read_bytes() for job in native['jobs'])
    for line in (work/'OWNERS.tsv').read_text().splitlines():
        cycle,*values=line.split();cycle=int(cycle);enqueued=list(map(int,values[:3]));completed=list(map(int,values[3:6]));pending=int(values[6]);fault=int(values[7],16)
        assert not fault and 0<=pending<=2
        for lane in range(3):
            assert enqueued[lane]==sum(row['owner']==lane and row['last_cycle']<cycle for row in accepted)
            assert completed[lane]==sum(row['owner']==lane and row['term_cycle']<cycle for row in frames)
    overlap=[]
    for job in native['jobs']:
        observations=[row['model_status'] for row in rows[job['first_row']-1:job['last_row']]]
        if any(0<value['inputs']<15360 and 0<value['selected']<12180 for value in observations):overlap.append(job['job'])
    assert overlap==native['overlapping_control_jobs'] and all(job in [6,7] for job in overlap)
    assert len(native['banks'])==3 and native['banks'][-1]['words'][22:24]==[12,0]
    assert native['jobs'][-1]['offset']==344 and native['jobs'][-1]['hra_data']==12
    atomic_json(root/'QA.json',dict(status='PASS_SAME_TRANSACTION_RETAINED_C_FULL_FFT_RXR_HWE_ONE_MAC',native=descriptor(root/'NATIVE_QA.json'),counts=counts,
        frames=frames,received_raw=descriptor(root/'RECEIVED_GRID.bin'),actual_ps_callbacks=len(ps),actual_axm_targets=len(targets),fresh_control_transactions=8,
        owner_completion_prefixes=[8,4,12],wire_fcs_frames=24,rxr_packets=12,rxr_grids=1,grid_bytes=97440,overlapping_control_jobs=overlap,
        actual_c_dispatcher_used=True,actual_mac_hrc_hre_to_c_hrt_same_transaction=True,source_owner_24_word_readback_before_dma=True,hwe_ack_only_after_c_retirement=True,
        saved_requests_used=False,saved_axi_responses_used=False,prebuilt_hrt_used=False,retained_current_c_binary=checked(native['native_binary']).as_posix(),
        original_fft_and_data_control_same_top=True,three_completion_owners=True,legacy_arp_sm_engine_integrated=False,
        source_kind='new synthetic arithmetic full-FFT input; constructed legacy Ethernet; actual C replies from actual HRE',
        file_callbacks_use_model_clock=True,clocks_gated_during_idle_ipc=True,model_group_wall_budget_s=600,
        actual_dma_cache_or_mmio_are_hardware=False,firmware_or_physical_irq_executed=False,new_top_ooc_cdc_or_pnr_qualified=False,
        physical_25ms_or_rf_stop_qualified=False,rf_time_or_phase_coherence_qualified=False,cb_tb_crc_evaluations=0,hardware_accessed=False,rf_operations=0))
