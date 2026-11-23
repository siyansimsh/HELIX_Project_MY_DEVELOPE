"""Exact native-C / MAC / Context analysis; no physical timing claims."""
from collections import Counter
import struct,zlib
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.transport.rxm1 import Context
def analyze_native(root):
    from helix_isac.transport.platform_owner import read_axis
    from helix_isac.transport.platform_mac import decode_xgmii
    from helix_isac.transport.full_path import sum16
    from helix_isac.transport.rxm1 import Assembler,Packet
    work=root/'work';native=load(root/'NATIVE_QA.json');counts=load(work/'COUNTS.json')
    assert native['status']=='PASS_NATIVE_ETHERNET_RX_CONTROL_WITH_GUARDED_FFT_CONTEXT'
    assert not native['saved_requests_used'] and not native['saved_axi_responses_used'] and not native['prebuilt_hrt_used']
    jobs=len(native['jobs']);assert jobs>=137
    assert native['all_rx_register_operations_use_fresh_ethernet'] and native['rx_register_direct_operations']==0 and not native['direct_operations']
    assert sum(job['window']==2 for job in native['jobs'])>=130
    contexts=load(work/'CONTEXT_COUNTS.json')
    assert contexts==dict(windows=1,source_starts=1,context_faults=0,cofactor_checks=12180,mac_rx_good=jobs,mac_rx_status_faults=0)
    token_rows=[line.split() for line in (work/'CONTEXT_EVENTS.hex').read_text().splitlines()]
    assert len(token_rows)==2 and [r[0] for r in token_rows]==['W','S']
    w,s=token_rows;assert int(w[2])==int(s[2])==1 and int(w[1])<int(s[1]) and w[3]==s[3]
    held=int(w[3],16)
    widths=[32,64,64,64,64,64,64,32,32,32];names=['flags','tick','sync_epoch','cfo_epoch','cpe_epoch','nco_epoch','clock_epoch','tick_hz_num','tick_hz_den','tick_domain']
    fields={};shift=0
    for name,width in zip(names,widths):fields[name]=(held>>shift)&((1<<width)-1);shift+=width
    expected_context=Context(nonce=0x5566778800000202,epoch=1,sequence=1,**fields).validate()
    assert all(getattr(expected_context,k)>2**53 for k in ['tick','sync_epoch','cfo_epoch','cpe_epoch','nco_epoch','clock_epoch'])
    assert counts['input_beats']==15360 and counts['fft_words']==counts['selected_words']==12180
    assert counts['owner_completed']==[jobs,4,12] and counts['owner_faults']==0 and counts['hwe_retired']==counts['validated_hrc']==jobs
    assert native['supervisor']==dict(completed=jobs,failed_pending=0,hct_fault=0,hct_pending=0) and native['source_final']['retired']==jobs
    assert len(native['jobs'])==jobs and native['overlapping_control_jobs']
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
    assert len(accepted)==len(wire)==jobs+16 and Counter(row['owner'] for row in accepted)=={0:jobs,1:4,2:12}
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
                assert udp[:4]==struct.pack('>HH',10011,10011) and Packet.decode(udp[8:]).context==expected_context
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
    assert overlap==native['overlapping_control_jobs'] and overlap
    assert len(native['banks'])==3 and native['banks'][-1]['words'][22:24]==[12,0]
    assert any(job['window']==2 and job['offset']==344 and job['hra_data']==12 for job in native['jobs'])
    atomic_json(root/'QA.json',dict(status='PASS_NATIVE_ETHERNET_C_GUARDED_FFT_CONTEXT_ONE_MAC',native=descriptor(root/'NATIVE_QA.json'),counts=counts,
        frames=frames,received_raw=descriptor(root/'RECEIVED_GRID.bin'),actual_ps_callbacks=len(ps),actual_axm_targets=len(targets),fresh_control_transactions=jobs,
        owner_completion_prefixes=[jobs,4,12],wire_fcs_frames=jobs+16,rxr_packets=12,rxr_grids=1,grid_bytes=97440,overlapping_control_jobs=overlap,
        actual_c_dispatcher_used=True,all_rx_register_operations_use_fresh_ethernet=True,rx_register_direct_operations=0,
        context=expected_context.__dict__,context_token_trace=descriptor(work/'CONTEXT_EVENTS.hex'),mac_rx_status=contexts,all_12_packets_exact_held_context=True,actual_mac_hrc_hre_to_c_hrt_same_transaction=True,source_owner_24_word_readback_before_dma=True,hwe_ack_only_after_c_retirement=True,
        saved_requests_used=False,saved_axi_responses_used=False,prebuilt_hrt_used=False,retained_current_c_binary=checked(native['native_binary']).as_posix(),
        original_fft_and_data_control_same_top=True,three_completion_owners=True,legacy_arp_sm_engine_integrated=False,
        source_kind='new synthetic arithmetic guarded FFT input and TB Context assertions; constructed legacy Ethernet; actual C replies from actual HRE',
        file_callbacks_use_model_clock=True,clocks_gated_during_idle_ipc=True,model_group_wall_budget_s=14400,
        actual_dma_cache_or_mmio_are_hardware=False,firmware_or_physical_irq_executed=False,new_top_ooc_cdc_or_pnr_qualified=False,
        physical_25ms_or_rf_stop_qualified=False,rf_time_or_phase_coherence_qualified=False,cb_tb_crc_evaluations=0,hardware_accessed=False,rf_operations=0))

if __name__=='__main__':
    import sys
    from pathlib import Path
    analyze_native(Path(sys.argv[1]).resolve())
