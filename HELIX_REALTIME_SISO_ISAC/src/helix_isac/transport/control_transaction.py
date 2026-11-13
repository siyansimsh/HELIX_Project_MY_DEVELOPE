"""Saved background preparation and same-run control transaction wire analysis."""
from pathlib import Path
import zlib
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes


def prepare(root):
    from .control_reply import stage_reply_egress,_axis
    source=PROJECT/'results/control_reply_003';receipt=load(source/'CONTROL_REPLY_RECEIPT.json');assert receipt['status']=='PASS'
    old=load(checked(receipt['input_binding']));background=old['background'];rows=[]
    for name,pin in [('LEGACY',background['legacy'][0]),('RX',background['copy'])]:
        data=checked(pin).read_bytes();copy=root/'background'/f'{name}.bin';atomic_bytes(copy,data)
        words=_axis(data);axis=root/'work'/f'BG_{name}.hex';atomic_bytes(axis,''.join(words).encode())
        rows.append(dict(name=name,original=pin,copy=descriptor(copy),axis=descriptor(axis),word_count=len(words)))
    limits=root/'work/TRANSACTION_LIMITS.vh';atomic_bytes(limits,f'`define TX_LEGACY_WORDS {rows[0]["word_count"]}\n`define TX_RX_WORDS {rows[1]["word_count"]}\n'.encode())
    atomic_json(root/'CONTROL_TRANSACTION_INPUT.json',dict(schema='HELIX_CONTROL_TRANSACTION_INPUT_V1',
        status='SAVED_BACKGROUND_ONLY_NO_SAVED_CONTROL_REPLY',source_receipt=descriptor(source/'CONTROL_REPLY_RECEIPT.json'),source_binding=receipt['input_binding'],
        background=rows,limits=descriptor(limits),derived_glue=stage_reply_egress(root),new_saved_control_requests=0,new_control_payloads_precomputed=0,
        hardware_accessed=False,rf_operations=0))


def analyze(root):
    from .platform_mac import decode_xgmii
    from .control_reply import _reply_payload
    q=load(root/'CONTROL_TRANSACTION_NATIVE_QA.json');binding=load(root/'CONTROL_TRANSACTION_INPUT.json');frames=[];counts=[]
    for case in range(7):
        count=load(root/f'work/TXN_{case}_COUNTS.json');counts.append(count)
        decoded,starts,terms=decode_xgmii((root/f'work/TXN_XGMII_{case}.hex').read_text().splitlines())
        actual=[row for row in q['transactions'] if row['case']==case and row['reply_sent']];control=legacy=rx=0
        for index,frame in enumerate(decoded):
            assert frame[-4:]==zlib.crc32(frame[:-4]).to_bytes(4,'little')
            if frame[12:14]==b'\x08\x06':assert case==0 and frame[:-4]==checked(binding['background'][0]['copy']).read_bytes();legacy+=1;kind='SAVED_CONSTRUCTED_ARP'
            elif frame[34:38]==bytes.fromhex('2710a410'):
                row=actual[control];assert _reply_payload(frame[:-4])==checked(row['host_reply']).read_bytes()==checked(row['packed']).read_bytes()[32:]
                assert checked(row['wire']).read_bytes()==frame;control+=1;kind='FRESH_CONTROL_REPLY'
            else:assert case==0 and frame[:-4]==checked(binding['background'][1]['copy']).read_bytes();rx+=1;kind='SAVED_SYNTHETIC_RXM1_PACKET'
            path=root/f'frames/ALL_{case}_{index}.bin';atomic_bytes(path,frame)
            frames.append(dict(case=case,index=index,kind=kind,wire=descriptor(path),start_cycle=starts[index][0],term_cycle=terms[index][0]))
        assert (count['control_wire'],count['legacy_wire'],count['rx_wire'])==(control,legacy,rx)
        if control:assert count['last_control_term_cycle']>count['last_payload_cycle']
        # Each source owns an entire frame, selected input bytes equal wire+FCS.
        segments=[];part=bytearray();tag=None;tags=[]
        for line in (root/f'work/TXN_MAC_{case}.hex').read_text().splitlines():
            cycle,owner,word,keep,last,user=line.split();owner=int(owner);assert int(user,16)==0
            if tag is None:tag=owner
            assert owner==tag
            raw=int(word,16).to_bytes(8,'little');mask=int(keep,16)
            part.extend(raw[i] for i in range(8) if mask&(1<<i))
            if int(last,16):segments.append(bytes(part));tags.append(tag);part.clear();tag=None
        assert not part and [f[:-4] for f in decoded]==segments
        assert tags.count(1)==control and tags.count(0)==legacy and tags.count(2)==rx
    assert [c['envelopes'] for c in counts]==[7,1,1,1,0,1,1]
    assert [c['accepted'] for c in counts]==[7,1,1,1,0,0,1]
    assert counts[3]['original_writes']==1 and counts[3]['control_wire']==0
    assert counts[4]['rejected']==1 and counts[4]['ar']==counts[4]['aw']==0
    assert counts[5]['ar']==counts[5]['aw']==0 and counts[5]['control_wire']==1
    assert counts[2]['engine_faults']==96 and counts[2]['late_valid']==1
    assert len(frames)==13 and sum(f['kind']=='FRESH_CONTROL_REPLY' for f in frames)==11
    atomic_json(root/'CONTROL_TRANSACTION_QA.json',dict(schema='HELIX_CONTROL_TRANSACTION_QA_V1',status='PASS_SAME_REQUEST_LOOPBACK_TO_ORIGINAL_MAC_AND_REPLY',
        native_qa=descriptor(root/'CONTROL_TRANSACTION_NATIVE_QA.json'),input_binding=descriptor(root/'CONTROL_TRANSACTION_INPUT.json'),
        counts=counts,count_files=[descriptor(root/f'work/TXN_{case}_COUNTS.json') for case in range(7)],wire_frames=frames,
        mac_inputs=[descriptor(root/f'work/TXN_MAC_{case}.hex') for case in range(7)],xgmii=[descriptor(root/f'work/TXN_XGMII_{case}.hex') for case in range(7)],
        fresh_network_requests=13,emitted_hre=12,native_backend_transactions=11,hrt_packings=12,wire_control_replies=11,
        localhost_replies=11,expected_no_reply=2,wire_frames_with_fcs=13,saved_background_frames=2,
        same_request_control_path_proven_in_fixture=True,source_tag_never_changes_inside_frame=True,wire_equals_selected_input_plus_fcs=True,
        actual_firmware_or_dma_integrated=False,physical_mmio_or_25ms_qualified=False,upstream_rx_mac_or_udp_parser_included=False,
        hardware_accessed=False,rf_operations=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0))
    print('PASS same request13incoming/11control wire/13FCS including2saved background frames')
