"""Independent same-run identities for native RX controls, SDK TX and RXM1."""
from bisect import bisect_left
from collections import Counter
from pathlib import Path
import struct
import sys
import zlib

from helix_isac.storage import atomic_bytes, atomic_json, checked, descriptor, load
from helix_isac.transport.full_path import sum16
from helix_isac.transport.platform_mac import decode_xgmii
from helix_isac.transport.platform_owner import read_axis
from helix_isac.transport.rxm1 import Assembler, Context, Packet
from helix_isac.transport.tx_continuous_bank import Bank
from ssb_burst_checks import decode_dma_rows
import register_rpc_checks as rpc


def analyze(root):
    work = root / 'work'
    native = load(root / 'COMBINED_C_QA.json')
    sdk = load(root / 'DMA0_RTL_C_QA.json')
    host = load(root / 'HOST_TCC1_QA.json')
    counts = {key:int(value) for key,value in (line.split()
        for line in (work / 'COMBINED_COUNTS.tsv').read_text().splitlines())}
    assert native['status'] == 'PASS_SAME_HSC_HFS_HMS_SDK_TX_AND_CONTEXT_RX_C_MODEL'
    assert native['same_hsc_hfs_hms_owner'] and not native['hds_parallel_owner_used']
    jobs = native['jobs']
    replies = native['ascii_replies']
    n = len(jobs)
    assert n >= 137 and counts['jobs'] == counts['hrt_completed'] == counts['hwe_retired'] == n
    assert counts['legacy_completed'] == counts['lwe_retired'] == len(replies)
    assert counts['inputs'] == 15360
    assert counts['fft_words'] == counts['selected'] == counts['ram_writes'] == counts['cofactor_checks'] == 12180
    assert counts['rx_completed'] == 12 and counts['context_windows'] == counts['context_starts'] == 1
    assert counts['input_dac_overlap'] > 0 and counts['tap_dac_overlap'] > 0
    assert counts['start_cycle'] < counts['epoch_stop_cycle']
    rows = native['source_rows']
    assert rows == sdk['source_rows'] and [row['serial'] for row in rows] == list(range(1,len(rows)+1))
    for row in rows:
        for key in ['request','reply','model_observation']:
            checked(row[key])
        assert load(checked(row['model_observation'])) == row['model_status']
        status = row['model_status']
        assert status['unknown_fault_state'] == 0
        assert all(status[key] == '00000000' for key in [
            'session_faults_hex','source_faults_hex','context_faults_hex','mac_rx_status_faults_hex'])
    assert not any(row['kind'] in (5,14,15,50,51,131,132) for row in rows)
    assert native['rx_register_direct_operations'] == 0 and native['all_rx_register_controls_fresh_ethernet']
    assert [row['words'][3] for row in native['rx_banks']] == [0x33,0x285,0x131]
    assert native['rx_banks'][-1]['words'][22:24] == [12,0]
    assert native['source_final']['retired'] == n

    by_job = {}
    for expected, job in enumerate(jobs,1):
        assert job['job'] == expected
        request = checked(job['request']).read_bytes()
        packed = checked(job['packed']).read_bytes()
        envelope = decode_dma_rows(checked(job['actual_ps_dma']).read_text().splitlines())
        assert len(envelope) == len(packed) == 96 and envelope[:8] == b'HRE1\1\0\1\0'
        assert envelope[32:] == request and int.from_bytes(envelope[8:16],'little') == expected
        assert packed[:8] == b'HRT1\1\0\1\0' and int.from_bytes(packed[8:16],'little') == expected
        hra = rpc.WIRE.unpack(packed[32:])
        assert hra[2:8] == rpc.WIRE.unpack(request)[2:8] and hra[9:12] == (0,0,3)
        assert hra[8] == job['hra_data']
        segment = rows[job['first_row']-1:job['last_row']]
        bank_reads = [row for row in segment if row['kind']==1 and 512<=row['offset']<608]
        assert len(bank_reads) == 24 and sorted(row['offset'] for row in bank_reads) == list(range(512,608,4))
        ack = [row for row in segment if (row['kind'],row['offset'],row['value'])==(2,32,5)]
        assert len(ack) == 1
        assert ack[0]['control_before_ack']['retired'] == expected-1
        assert ack[0]['control_before_ack']['delivered'] == 1
        assert ack[0]['sdk_owners_before_access'][:3] == [1,1,3]
        assert job['source_after_retirement']['retired'] == expected
        by_job[expected] = job
    targets = [line.split() for line in (work/'TARGET.tsv').read_text().splitlines()]
    assert len(targets) == n
    assert {int(row[1]) for row in targets} == set(by_job)
    for kind,tag,window,offset,data,response in targets:
        job = by_job[int(tag)]
        assert (kind,int(window),int(offset),int(response)) == (
            'R' if job['op']==1 else 'B',job['window'],job['offset'],0)
        assert int(data,16) == job['hra_data' if kind=='R' else 'value']

    # Actual received XGMII sequence, following the two published source
    # namespaces in their real callback order, including repeated ASCII reads.
    rf_inputs = sdk['result']['rf_inputs']
    wire_by_ordinal = {}
    for pin in [*sdk['wire_inputs'],*rf_inputs]:
        path = checked(pin)
        ordinal = int(path.stem.split('_')[-1])
        assert ordinal not in wire_by_ordinal
        wire_by_ordinal[ordinal] = path.read_bytes()
    expected_rx = []
    for row in rows:
        if row['kind'] == 6:
            expected_rx.append(checked(by_job[row['offset']]['ethernet']).read_bytes())
        elif row['kind'] == 62:
            expected_rx.append(wire_by_ordinal[row['offset']])
    rx_frames,_,_ = decode_xgmii((work/'COMBINED_RX_XGMII.hex').read_text().splitlines())
    assert rx_frames == expected_rx and counts['mac_rx_good'] == len(rx_frames)
    assert all(raw[-4:] == zlib.crc32(raw[:-4]).to_bytes(4,'little') for raw in rx_frames)

    ctx_rows = [line.split() for line in (work/'CONTEXT_EVENTS.hex').read_text().splitlines()]
    assert len(ctx_rows)==2 and [row[0] for row in ctx_rows]==['W','S']
    assert ctx_rows[0][2:]==ctx_rows[1][2:] and int(ctx_rows[0][2])==1
    assert int(ctx_rows[0][1]) < int(ctx_rows[1][1])
    fields = {}; shift=0; opaque=int(ctx_rows[0][3],16)
    for name,width in [('flags',32),('tick',64),('sync_epoch',64),('cfo_epoch',64),
            ('cpe_epoch',64),('nco_epoch',64),('clock_epoch',64),('tick_hz_num',32),
            ('tick_hz_den',32),('tick_domain',32)]:
        fields[name]=(opaque>>shift)&((1<<width)-1);shift+=width
    context = Context(nonce=0x5566778800000202,epoch=1,sequence=1,**fields).validate()
    assert all(getattr(context,key)>2**53 for key in ['tick','sync_epoch','cfo_epoch','cpe_epoch','nco_epoch','clock_epoch'])

    axis = read_axis((work/'AXIS.tsv').read_text().splitlines(),owner_column=True)
    frames,starts,terms = decode_xgmii((work/'XGMII.hex').read_text().splitlines())
    assert len(axis)==len(frames)==len(starts)==len(terms)==n+len(replies)+12
    assert Counter(row['owner'] for row in axis)=={0:n,1:len(replies),2:12}
    assembler = Assembler(context.nonce,context.epoch,first_sequence=1)
    events = []; owner_ordinals=[0,0,0]; global_c_tx=[]; verified=[]; rx_packet_indices=[]
    for ordinal,(accepted,raw) in enumerate(zip(axis,frames),1):
        owner = accepted['owner'];owner_ordinals[owner]+=1;source_ordinal=owner_ordinals[owner]
        assert not accepted['bad']
        padded=accepted['data'].ljust(60,b'\0')
        assert raw==padded+zlib.crc32(padded).to_bytes(4,'little')
        assert raw[:14]==bytes.fromhex('0200000000020200000000010800')
        ip=raw[14:34];assert ip[0]==0x45 and ip[9]==17 and sum16(ip)==65535
        assert ip[12:]==bytes.fromhex('c6336402c0000201')
        udp_size=int.from_bytes(raw[38:40],'big');udp=raw[34:34+udp_size]
        assert len(udp)==udp_size and int.from_bytes(ip[2:4],'big')==20+udp_size
        assert sum16(ip[12:]+b'\0\x11'+len(udp).to_bytes(2,'big')+udp)==65535
        if owner==0:
            job=by_job[source_ordinal]
            assert udp[:4]==struct.pack('>HH',10000,42000)
            assert udp[8:]==checked(job['packed']).read_bytes()[32:]
            global_c_tx.append(job['global_tx_sequence'])
        elif owner==1:
            reply=replies[source_ordinal-1]
            stored=load(checked(reply['record']))
            assert all(stored[key]==reply[key] for key in stored)
            assert reply['ordinal']==source_ordinal and reply['actual_hle_before_ack']['retired']==source_ordinal-1
            assert udp[:4]==struct.pack('>HH',10000,42000) and udp_size==12
            assert udp[8:]==bytes.fromhex(reply['actual_c_payload_hex'])
            assert reply['actual_hle_before_ack']['bank'][10]==int.from_bytes(udp[8:],'little')
            global_c_tx.append(reply['global_tx_sequence'])
            path=root/'verified_control_frames'/f'ASCII_{source_ordinal:04d}.bin'
            atomic_bytes(path,raw)
            verified.append(dict(reply_record=reply['record'],actual_mac_frame=descriptor(path),
                mac_frame_ordinal=ordinal,owner=owner,owner_ordinal=source_ordinal,
                rx_ticket=reply['rx_ticket'],global_tx_sequence=reply['global_tx_sequence'],
                axis_last_cycle=accepted['last_cycle'],actual_term=terms[ordinal-1]))
        else:
            assert udp[:4]==struct.pack('>HH',10011,10011)
            packet=Packet.decode(udp[8:]);assert packet.context==context
            rx_packet_indices.append(packet.index);events.extend(assembler.feed(udp[8:],ordinal))
    assert global_c_tx==list(range(1,n+len(replies)+1))
    assert rx_packet_indices==list(range(12))
    assert len({row['rx_ticket'] for row in [*jobs,*replies]})==n+len(replies)
    complete=[event for event in events if event.status=='COMPLETE'];assert len(complete)==1
    tap=bytearray()
    for ordinal,line in enumerate((work/'TAP.hex').read_text().splitlines()):
        index,word,sof,last,selected=line.split()
        assert int(index)==ordinal and int(sof)==int(ordinal==0) and int(last)==int(ordinal==12179) and selected=='1'
        tap.extend(int(word,16).to_bytes(8,'little'))
    assert len(tap)==97440 and complete[0].raw==bytes(tap)
    atomic_bytes(root/'RECEIVED_GRID.bin',bytes(tap))
    atomic_json(root/'CONTROL_FRAME_BINDINGS.json',dict(status='PASS_EXACT_C_HLE_OWNER_ORDINAL_TO_COMPLETE_MAC_FRAME',
        bindings=verified,partial_online_mac_suffix_used_as_frame=False,nearest_timestamp_used=False))
    # Counter transitions retain their real cycles and are checked against
    # all actual AXIS last and MAC TERM events, not just a terminal total.
    axis_cycles=[[row['last_cycle'] for row in axis if row['owner']==lane] for lane in range(3)]
    term_cycles=[[term[0] for row,term in zip(axis,terms) if row['owner']==lane] for lane in range(3)]
    owner_rows=[line.split() for line in (work/'OWNERS.tsv').read_text().splitlines()]
    assert owner_rows
    for cycle,*values in owner_rows:
        cycle=int(cycle);enqueued=list(map(int,values[:3]));completed=list(map(int,values[3:6]))
        assert 0<=int(values[6])<=2 and int(values[7],16)==0
        assert enqueued==[bisect_left(lane,cycle) for lane in axis_cycles]
        assert completed==[bisect_left(lane,cycle) for lane in term_cycles]
    rf=[list(map(int,line.split())) for line in (work/'COMBINED_RF_EVENTS.tsv').read_text().splitlines()]
    assert rf and all(len(row)==11 for row in rf)
    assert sum(row[1] and row[6] for row in rf)==counts['input_dac_overlap']
    assert sum(row[2] and row[6] for row in rf)==counts['tap_dac_overlap']
    assert sum(row[1] for row in rf)==15360 and sum(row[2] for row in rf)==12180
    assert rf[0][0]==counts['start_cycle'] and rf[0][7]==1
    assert all(counts['start_cycle']<=row[0]<=counts['epoch_stop_cycle'] for row in rf)

    # The actual retained SDK upload and finite TX arithmetic path remain
    # mandatory. A separate saved-data numerical pass will follow this run.
    assert sdk['single_register_image'] and not sdk['callback_errors']
    cfg=load(root/'LBM_RTL_INPUT.json');assert checked(sdk['received']).read_bytes()==checked(cfg['payload']).read_bytes()
    assert sdk['result']['ack_bank']['bank'][10]==16 and sdk['result']['loader']['phase']==6
    assert host['status']=='PASS_SAME_SDK_MAC_TCR1_TCC1_FULL_DSP_CONTROL' and host['first_error'] is None
    assert host['fixture_trace_limits']=={'tx_handler_events':4096,'dma_device_events':65536}
    assert not host['handler_trace_exhausted'] and host['device_trace_violations']==0
    for pin,op,cookie in zip(host['banks'],[4,1,2,4],range(1,5)):
        bank=Bank(tuple(int(value,16) for value in checked(pin).read_text().splitlines()))
        bank.verify(cookie=cookie,nonce=host['nonce'],epoch=0 if cookie==1 else 1,
            operation=op,transport_fault=False,profile=0x00026b66003890c8 if op in (1,2) else None,context_epoch=1)
    assert bank.stages==(2,2,2,2,2,2) and bank.flags&8
    tx=load(root/'TX_INPUT.json');canonical=b''.join(checked(pin).read_bytes() for pin in tx['canonical_grids'])
    for name in ['TX_GRID.tsv','TX72_UPLOAD.tsv']:
        words=[int(line.split()[0],16) for line in (work/name).read_text().splitlines()]
        assert len(words)==24360 and b''.join(value.to_bytes(8,'little') for value in words)==canonical
    assert counts['tx_grid_words']==24360 and counts['tx_ofdm_words']==30944 and counts['tx_dac_words']==247552
    dac_cycles=[int(line.split()[-1]) for line in (work/'TX_DAC.tsv').read_text().splitlines()]
    assert len(dac_cycles)==247552 and all(b-a==1 for a,b in zip(dac_cycles,dac_cycles[1:]))
    atomic_json(root/'QA.json',dict(status='PASS_SAME_HSC_HFS_HMS_FULL_SDK_TX_GUARDED_CONTEXT_RX_COEXISTENCE_MODEL',
        native=descriptor(root/'COMBINED_C_QA.json'),sdk=descriptor(root/'DMA0_RTL_C_QA.json'),
        host=descriptor(root/'HOST_TCC1_QA.json'),counts=counts,context=context.__dict__,
        received_grid=descriptor(root/'RECEIVED_GRID.bin'),control_bindings=descriptor(root/'CONTROL_FRAME_BINDINGS.json'),
        actual_rf_events=descriptor(work/'COMBINED_RF_EVENTS.tsv'),actual_rx_wire=descriptor(work/'COMBINED_RX_XGMII.hex'),
        actual_native_transactions=n,ascii_reply_frames=len(replies),rxm1_frames=12,good_mac_tx_frames=len(frames),
        actual_same_rf_edge_input_and_fft_output_overlap=True,all_12_packets_exact_held_context=True,
        all_rx_controls_through_one_hsc_hfs_hms_owner=True,direct_rx_register_operations=0,
        tx_numeric_qualification_pending=True,indefinite_streaming_or_rf_video_or_coherent_rd_qualified=False,
        physical_adc_tick_or_applied_epochs_qualified=False,physical_dma_irq_or_25ms_or_rf_stop_qualified=False,
        new_top_mapped_cdc_or_routed_timing_qualified=False,cb_tb_crc_evaluations=0,hardware_accessed=False,rf_operations=0))
    print(f'PASS same-top finite SDK TX/Context RX: controls{n}, ASCII{len(replies)}, RX12, exact97440B; numerical pass pending')


if __name__=='__main__':
    analyze(Path(sys.argv[1]).resolve())
