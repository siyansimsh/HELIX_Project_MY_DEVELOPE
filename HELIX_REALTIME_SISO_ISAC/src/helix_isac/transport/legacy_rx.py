"""Constructed bounded mixed burst through original MAC and complete legacy RX."""
import struct
import zlib
from .control_rx_ingress import xgmii
from .shared_control_rx import udp_body,read_axis,valid_bytes
from .platform_mac import decode_xgmii
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_bytes,atomic_json


def arp_request():
    return (bytes.fromhex('ffffffffffff0200000000020806')+
        struct.pack('!HHBBH',1,0x800,6,4,1)+bytes.fromhex('020000000002c0000201000000000000c6336402')).ljust(60,b'\0')


def frames(stress,*,followup=False):
    request=PROJECT/'results/control_transaction_001/network/REQUEST_3_1.bin'
    control=checked(descriptor(request)).read_bytes()
    rf=[b'HRC1'+b''.join(struct.pack('<I',i*256+j)for j in range(255))for i in range(12)]
    ps=[f'readReg 0x0000000{i}\n'.encode()for i in range(3)]
    rows=[('ARP',arp_request()),('RF',udp_body(rf[0],10001))]
    rows += [('CONTROL',udp_body(control,10000)),('PS',udp_body(ps[0],10000)),('CONTROL',udp_body(control,10000))]
    for i in range(1,12):
        if stress and i<7:rows.append(('CONTROL',udp_body(control,10000)))
        rows.append(('RF',udp_body(rf[i],10001)))
        if i in [4,8]:rows.append(('PS',udp_body(ps[i//4],10000)))
    if followup:
        rows += [('RF',udp_body(b'NEXT'+bytes(range(124)),10001)),
                 ('RF',udp_body(struct.pack('<Q',0xfedcba9876543210),10001).ljust(60,b'\0'))]
    rows += [('UNKNOWN_UDP',udp_body(bytes(range(31)),10002)),
             ('UNKNOWN_ETH',bytes.fromhex('02000000000102000000000288b5')+bytes(range(46)))]
    return rows


def prepare(root,*,original=False):
    archive=root/'source_archive';work=root/'work';rows=[];limits=[]
    for case in range(1 if original else 2):
        inputs=[];stimulus=[];rf=bytearray();ps=[]
        for index,(kind,body)in enumerate(frames(case==1,followup=not original)):
            path=root/f'input_frames/{case}_{index:02d}_{kind}.bin';atomic_bytes(path,body)
            # Always start lane0; two full idle words after TERM, >=16 idle
            # octets plus unused lanes. Bounded near-rate burst, no per-request
            # waits; this is not a saturated 10GbE throughput qualification.
            encoded=xgmii(body+zlib.crc32(body).to_bytes(4,'little'))
            begin=len(stimulus);stimulus.extend(encoded[1:-4]);stimulus.extend(encoded[-2:])
            inputs.append(dict(kind=kind,body=descriptor(path),first_stimulus_word=begin,last_stimulus_word=len(stimulus)-3))
            if kind=='RF':rf.extend(body[42:42+int.from_bytes(body[38:40],'big')-8])
            if kind=='PS':ps.append(body[42:].hex())
        path=work/f'BURST_{case}.hex';atomic_bytes(path,''.join(f'{ctrl:02x}{data:016x}\n'for data,ctrl in stimulus).encode())
        rf_path=root/f'RF_EXPECTED_{case}.bin';atomic_bytes(rf_path,bytes(rf))
        assert len(rf)==(12288 if original else 12424)
        rows.append(dict(case=case,frames=inputs,stimulus=descriptor(path),rf_payload=descriptor(rf_path),ps_payloads=ps))
        limits.append(f'`define LEGACY_WORDS_{case} {len(stimulus)}')
    if original:limits.append('`define LEGACY_WORDS_1 0')
    limits.extend([f'`define LEGACY_CASES {len(rows)}',
                   f'`define LEGACY_FOLLOWUP {int(not original)}',
                   '`define LEGACY_SM_MODULE '+('stream_manager_top'if original else 'stream_manager_candidate')])
    atomic_bytes(work/'LEGACY_FIXTURE.vh',('\n'.join(limits)+'\n').encode())
    core=archive/'src/helix_isac/transport/rtl/legacy_udp_candidate.sv'
    original_top=REPO/'fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v';source=original_top.read_text()
    start=source.index('eth_axis_rx #(\n');end=source.index('//udp_fragmentation #(',start)
    assert source[start:end]in core.read_text()
    a=load(REPO/'fpga/IP_REPO/stream_manager_1_0/src/fifo_CCD/fifo_CCD.xci')['ip_inst']
    b=load(REPO/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001/tests/integrated_S3/inputs/ip/fifo_CCD/fifo_CCD.xci')['ip_inst']
    assert a['parameters']['component_parameters']==b['parameters']['component_parameters'] and a['component_reference']==b['component_reference']
    atomic_json(root/'LEGACY_INPUT.json',dict(schema='HELIX_LEGACY_RX_INPUT_V1',original_stream_manager=original,cases=rows,
        limits=descriptor(work/'LEGACY_FIXTURE.vh'),original_top=descriptor(original_top),candidate_core=descriptor(core),
        three_core_instance_bodies_identical=True,fifo_xci_component_parameters_identical=True,
        fifo_xci_project_and_runtime_parameters_differ=True,
        clocks_ns=dict(logic_tx=6.4,rx=6.4,rx_phase=1.1,rf=4.069),cold_reset_only=True,
        actual_ascii_command_parser_executed=False,physical_timing_or_cdc_qualified=False,hardware_accessed=False))


def split_axis(words):
    result=[];frame=[]
    for word in words:
        frame.append(word)
        if(word>>72)&1:result.append(frame);frame=[]
    return result,frame


def analyze(root,*,return_tx=False):
    binding=load(root/'LEGACY_INPUT.json');original=binding['original_stream_manager'];observations=[]
    for row in binding['cases']:
        case=row['case'];work=root/'work';counts=load(work/f'COUNTS_{case}.json')
        expected_rf=checked(row['rf_payload']).read_bytes()
        observed=[tuple(int(v,16)for v in line.split())for line in(work/f'RF_OUT_{case}.hex').read_text().splitlines()]
        expected=[(int.from_bytes(expected_rf[n:n+8],'little'),int(n//8>=1536 or n//8%16==15))for n in range(0,len(expected_rf),8)]
        mismatches=[i for i,(a,b)in enumerate(zip(observed,expected))if a!=b]
        in_words=read_axis(work/f'RF_IN_{case}.hex');rf_input=valid_bytes(in_words)
        raw,raw_partial=split_axis(read_axis(work/f'RAW_{case}.hex'))
        legacy,legacy_partial=split_axis(read_axis(work/f'LEGACY_{case}.hex'))
        ps,ps_partial=split_axis(read_axis(work/f'PS_{case}.hex'))
        traces={name:descriptor(work/f'{name}_{case}.{ext}')for name,ext in [
            ('COUNTS','json'),('RAW','hex'),('LEGACY','hex'),('RF_IN','hex'),('RF_OUT','hex'),('PS','hex'),('HRE','hex'),('FAULT','hex'),('HEADERS','hex'),('TX_XGMII','hex')]}
        wire,starts,terms=decode_xgmii((work/f'TX_XGMII_{case}.hex').read_text().splitlines())
        expected_arp=(bytes.fromhex('0200000000020200000000010806')+struct.pack('!HHBBH',1,0x800,6,4,2)+
                      bytes.fromhex('020000000001c6336402020000000002c0000201')).ljust(60,b'\0')
        arp_indices=[n for n,data in enumerate(wire)if data[12:14]==b'\x08\x06']
        assert len(arp_indices)==1
        arp_index=arp_indices[0];assert wire[arp_index]==expected_arp+zlib.crc32(expected_arp).to_bytes(4,'little')
        if not return_tx:assert len(wire)==1
        if original:
            assert counts['hidden_captures']>0 and (mismatches or len(observed)!=len(expected))
            assert observed and expected and observed[0]==expected[0]
        else:
            assert observed==expected,(case,'RF_WORDS_OR_LAST',len(observed),len(expected),mismatches[:5],counts)
            assert rf_input==expected_rf and counts['rf_inputs']==counts['rf_outputs']==1553 and counts['hidden_captures']==0
            assert not raw_partial and not legacy_partial and not ps_partial
            assert len(raw)==len(row['frames'])==counts['good']
            for frame,input_row in zip(raw,row['frames']):assert valid_bytes(frame)==checked(input_row['body']).read_bytes()
            expected_legacy=[frame for frame,input_row in zip(raw,row['frames'])if input_row['kind']!='CONTROL']
            assert legacy==expected_legacy
            assert [valid_bytes(frame).hex()for frame in ps]==row['ps_payloads'] and counts['ps_frames']==3
            assert counts['headers']==18 and counts['route_legacy']==20
            if case==0:
                assert counts['fault']==counts['route_fault']==counts['route_dropped']==counts['queued']==counts['rejected']==0
                assert counts['route_enqueued']==counts['route_completed']==counts['envelopes']==2
            else:
                assert counts['fault']==counts['route_fault']==1 and counts['route_dropped']>0
                assert counts['route_enqueued']+counts['route_dropped']==8
                assert counts['route_completed']<=counts['route_enqueued']
        observations.append(dict(case=case,counts=counts,rf_expected_words=len(expected),rf_observed_words=len(observed),
            first_rf_mismatch=mismatches[0]if mismatches else None,rf_exact=observed==expected,
            raw_complete_frames=len(raw),legacy_complete_frames=len(legacy),traces=traces,arp_wire_frames=1,tx_wire_frames=len(wire),
            arp_fcs_exact=True,arp_start=starts[arp_index],arp_term=terms[arp_index]))
    atomic_json(root/'LEGACY_RX_QA.json',dict(schema='HELIX_LEGACY_RX_QA_V1',
        status='OBSERVED_ORIGINAL_HIDDEN_CAPTURE_AND_RF_CORRUPTION'if original else 'PASS_BOUNDED_MIXED_MAC_LEGACY_RF',
        input=descriptor(root/'LEGACY_INPUT.json'),original_stream_manager=original,cases=observations,
        original_full_arp_ip_udp_executed=True,full_stream_manager_executed=True,real_vendor_fifo_and_register_slice=True,
        actual_ascii_command_parser_executed=return_tx,actual_c_actor_executed=return_tx,actual_router_fault_delivery_bound='OFFLINE_EVENT_IPC'if return_tx else False,
        continuous_throughput_qualified=False,physical_reset_or_cdc_or_25ms_qualified=False,
        new_fft_runs=0,new_cb_tb_crc_evaluations=0,hardware_accessed=False,rf_operations=0))
