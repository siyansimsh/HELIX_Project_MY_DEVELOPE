"""Construct explicit Ethernet fixtures and analyze actual RX/TX MAC traces."""
import struct,zlib
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes

BAD_KINDS=['BAD_FCS','BAD_IP_CHECKSUM','BAD_UDP_CHECKSUM','ZERO_UDP_CHECKSUM','FRAGMENTED',
 'WRONG_DEST_IP','WRONG_SOURCE_IP','WRONG_DEST_PORT','TRUNCATED_PAYLOAD','UDP_LENGTH_71','WRONG_DEST_MAC','NON_UDP_PROTOCOL','WRONG_ETH_TYPE']


def checksum(data):
    if len(data)%2:data+=b'\0'
    value=sum(int.from_bytes(data[n:n+2],'big') for n in range(0,len(data),2))
    while value>>16:value=(value&65535)+(value>>16)
    return (~value)&65535


def frame(payload,*,kind='VALID',identification=1):
    assert len(payload)==64
    source=bytes([192,0,2,2 if kind=='WRONG_SOURCE_IP' else 1]);dest=bytes([198,51,100,3 if kind=='WRONG_DEST_IP' else 2])
    protocol=6 if kind=='NON_UDP_PROTOCOL' else 17;length=71 if kind=='UDP_LENGTH_71' else 72
    udp=bytearray(struct.pack('!HHHH',42000,10001 if kind=='WRONG_DEST_PORT' else 10000,length,0)+payload)
    check=checksum(source+dest+bytes([0,protocol])+struct.pack('!H',length)+udp)
    struct.pack_into('!H',udp,6,check or 65535)
    if kind=='BAD_UDP_CHECKSUM':udp[6]^=1
    if kind=='ZERO_UDP_CHECKSUM':udp[6:8]=bytes(2)
    flags=0x2001 if kind=='FRAGMENTED' else 0x4000
    ip=bytearray(struct.pack('!BBHHHBBH4s4s',0x45,0,92,identification,flags,64,protocol,0,source,dest))
    struct.pack_into('!H',ip,10,checksum(ip))
    if kind=='BAD_IP_CHECKSUM':ip[10]^=1
    ethernet=bytes.fromhex('020000000003' if kind=='WRONG_DEST_MAC' else '020000000001')+bytes.fromhex('020000000002')+struct.pack('!H',0x86dd if kind=='WRONG_ETH_TYPE' else 0x0800)
    content=ethernet+ip+udp
    if kind=='TRUNCATED_PAYLOAD':content=content[:-1]
    result=content+zlib.crc32(content).to_bytes(4,'little')
    if kind=='BAD_FCS':result=result[:-1]+bytes([result[-1]^1])
    return bytes(result)


def xgmii(data):
    # START at lane0 replaces one preamble byte; all frames have explicit FCS.
    rows=[(int.from_bytes(b'\x07'*8,'little'),255),(int.from_bytes(b'\xfb'+b'\x55'*6+b'\xd5','little'),1)]
    remaining=data
    while len(remaining)>=8:rows.append((int.from_bytes(remaining[:8],'little'),0));remaining=remaining[8:]
    tail=remaining+b'\xfd'+b'\x07'*(7-len(remaining));ctrl=((1<<(8-len(remaining)))-1)<<len(remaining)
    rows.append((int.from_bytes(tail,'little'),ctrl));rows.extend([(int.from_bytes(b'\x07'*8,'little'),255)]*4)
    return rows


def prepare(root):
    from .control_transaction import prepare as background_prepare
    background_prepare(root)
    paths=['fpga/IP_REPO/udp_stack_1_0/hdl/udp_stack_64b_top.v','fpga/IP_REPO/udp_stack_1_0/hdl/udp_ip_rx_64.v','fpga/IP_REPO/udp_stack_1_0/hdl/ip_eth_rx_64.v','fpga/IP_REPO/udp_stack_1_0/hdl/eth_mac_10g_fifo.v']
    from ..storage import REPO
    inputs=[descriptor(REPO/name) for name in paths]
    text=checked(inputs[0]).read_text();assert '|| no_match_rf || no_match_ps' in text
    atomic_json(root/'RX_SOURCE_AUDIT.json',dict(schema='HELIX_RX_SOURCE_AUDIT_V1',status='REFERENCE_SOURCE_OBSERVATIONS_NOT_P3_IDENTITY',
        sources=inputs,udp_checksum_is_extracted_without_verification=True,ip_checksum_validator_present=True,
        reference_rx_frame_fifo_drops_bad_frame_by_default=True,
        legacy_header_ready_no_match_or_is_tautology=True,
        header_ready_proof=[dict(port=port,match_rf=port==10001,match_ps=port==10000,no_match_or=(port!=10001 or port!=10000)) for port in [10000,10001,42000]],
        legacy_routing_unmodified=True,dedicated_control_candidate_only=True,actual_p3_net_identity='UNKNOWN',hardware_accessed=False))


def analyze(root):
    from .platform_mac import decode_xgmii
    from .control_reply import _reply_payload
    q=load(root/'CONTROL_RX_NATIVE_QA.json');counts=[load(root/f'work/TXN_{case}_COUNTS.json') for case in range(3)]
    frames=[]
    for case in range(3):
        data,starts,terms=decode_xgmii((root/f'work/TXN_XGMII_{case}.hex').read_text().splitlines())
        actual=[r for r in q['transactions'] if r['case']==case and r['reply_sent']];index=0
        for n,wire in enumerate(data):
            assert wire[-4:]==zlib.crc32(wire[:-4]).to_bytes(4,'little')
            if wire[34:38]==bytes.fromhex('2710a410'):
                row=actual[index];assert _reply_payload(wire[:-4])==checked(row['host_reply']).read_bytes()==checked(row['packed']).read_bytes()[32:];index+=1;kind='FRESH_CONTROL_REPLY'
            else:kind='SAVED_BACKGROUND'
            path=root/f'frames/ALL_{case}_{n}.bin';atomic_bytes(path,wire);frames.append(dict(case=case,index=n,kind=kind,wire=descriptor(path),start_cycle=starts[n][0],term_cycle=terms[n][0]))
        assert index==len(actual)
    assert [c['envelopes'] for c in counts]==[7,1,2]
    assert [c['accepted'] for c in counts]==[7,1,0]
    assert counts[1]['rx_bad_fcs']==1 and counts[1]['ip_bad_checksum']==1
    assert counts[1]['rejected']==11 and counts[1]['validated']==1
    assert [c['rx_good'] for c in counts]==[7,13,2]
    assert len(frames)==10 and sum(f['kind']=='FRESH_CONTROL_REPLY' for f in frames)==8
    atomic_json(root/'CONTROL_RX_QA.json',dict(schema='HELIX_CONTROL_RX_QA_V1',status='PASS_ORIGINAL_RX_PARSERS_GUARDED_HRE_C_AND_TX_MAC',
        native_qa=descriptor(root/'CONTROL_RX_NATIVE_QA.json'),counts=counts,count_files=[descriptor(root/f'work/TXN_{case}_COUNTS.json') for case in range(3)],wire_frames=frames,
        host_requests=21,expected_no_reply=13,emitted_hre_for_host=8,backend_transactions=8,wire_control_replies=8,host_replies=8,
        rx_fcs_rejected=1,ip_checksum_rejected=1,udp_guard_rejected=11,two_frame_backpressure_unit=2,tx_fcs_frames=10,saved_background_frames=2,
        original_rx_mac_and_parsers_included=True,udp_payload_admitted_only_after_full_validation=True,
        physical_nic_or_mmio_or_25ms_qualified=False,legacy_or_rf_ingress_routing_integrated=False,hardware_accessed=False,rf_operations=0,
        new_fft_runs=0,new_cb_tb_crc_evaluations=0))
    print('PASS RX21Host requests/8replies/13rejects plus2constructed backpressure frames')
