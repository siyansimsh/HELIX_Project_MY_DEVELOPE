"""New native packing and digital reply route on pinned saved control outputs."""
import ctypes as C
import socket
import struct
import zlib
from pathlib import Path
from ..storage import PROJECT, load, checked, descriptor, atomic_json, atomic_bytes


def prepare(root, library, project):
    from control_envelope_checks import Reply
    lib=C.CDLL(str(library));lib.hrt_pack.argtypes=[C.POINTER(Reply),C.c_void_p,C.c_size_t]
    source=project/'results/control_envelope_001';receipt=load(source/'CONTROL_ENVELOPE_RECEIPT.json')
    if receipt['status']!='PASS':raise ValueError('completed envelope evidence required')
    qa=load(checked(receipt['oracle']))
    if qa['emitted_envelopes']!=6 or qa['c_cases']!=22:raise ValueError('saved envelope denominator')
    rows=[];native_cases=[]
    work=root/'work';archive=root/'source_archive'
    for mode in range(3):
        records=qa['cases'][mode]['replies'];words=[]
        for index,item in enumerate(records):
            original=qa['products'][sum(x['frames'] for x in qa['rtl'][:mode])+index]
            envelope=checked(original).read_bytes()
            if int.from_bytes(envelope[8:16],'little')!=item['capture_sequence']:raise ValueError('saved capture association')
            from .register_rpc import WIRE
            if WIRE.unpack(envelope[32:])[2:8]!=WIRE.unpack(bytes.fromhex(item['payload_hex']))[2:8]:
                raise ValueError('saved request/reply identity')
            if struct.unpack('<IHH',envelope[16:24])!=(item['peer_ip'],item['peer_port'],item['local_port']):
                raise ValueError('saved request/reply peer')
            row=_pack(lib,Reply,item)
            expected=struct.pack('<4sHHQIHHII',b'HRT1',1,1,item['capture_sequence'],item['peer_ip'],item['peer_port'],item['local_port'],64,0)+bytes.fromhex(item['payload_hex'])
            if row!=expected:raise ValueError('native reply packing bytes')
            target=root/'native_inputs'/f'HRT_{mode}_{index}.bin';atomic_bytes(target,row)
            rows.append(dict(mode=mode,index=index,kind='PINNED_RTL_HRE_AND_SAVED_C_HRA',
                source_envelope=original,source_reply=item,packed=descriptor(target)))
            words.extend(f'{int.from_bytes(row[n:n+8],"little"):016x}\n' for n in range(0,96,8))
        atomic_bytes(work/f'HRT_{mode}.hex',''.join(words).encode())
    error=next(x for x in qa['cases'] if x['name']=='backend_failure_reply_has_explicit_peer_and_no_retry')
    item=dict(payload_hex=error['payload_hex'],capture_sequence=1,peer_ip=0xc0000201,peer_port=42000,local_port=10000)
    wire=_pack(lib,Reply,item);target=root/'native_inputs/HRT_3_0.bin';atomic_bytes(target,wire)
    rows.append(dict(mode=3,index=0,kind='CONSTRUCTED_TUPLE_WITH_SAVED_C_ERROR_PAYLOAD',source_reply=item,packed=descriptor(target)))
    atomic_bytes(work/'HRT_3.hex',''.join(f'{int.from_bytes(wire[n:n+8],"little"):016x}\n' for n in range(0,96,8)).encode())
    for field,value in [('capture_sequence',0),('peer_ip',0),('peer_port',0),('local_port',0),('payload_hex','00'*64)]:
        bad=dict(item);bad[field]=value
        try:_pack(lib,Reply,bad)
        except ValueError:native_cases.append(field)
        else:raise ValueError('packer accepted invalid '+field)
    glue=stage_reply_egress(root)
    prior=project/'results/fft_config_analysis_001/CONFIGURED_PATH_QA.json';background=load(prior)
    pin=background['frames'][0];frame=checked(pin).read_bytes()
    from .full_path import ethernet_payload
    from .rxm1 import Packet
    packet=Packet.decode(ethernet_payload(frame))
    bg=root/'background/RXM1.bin';atomic_bytes(bg,frame)
    rxwords=_axis(frame);atomic_bytes(work/'BG_RX.hex',''.join(rxwords).encode())
    legacies=[];words=[]
    for index in range(2):
        mac=bytes.fromhex('020000000001');peer=bytes.fromhex('020000000002')
        arp=struct.pack('!HHBBH',1,0x0800,6,4,1+index)+mac+bytes([198,51,100,2])+peer+bytes([192,0,2,1])
        frame=(b'\xff'*6+mac+b'\x08\x06'+arp).ljust(60,b'\0')
        p=root/'background'/f'ARP_{index}.bin';atomic_bytes(p,frame);legacies.append(descriptor(p));words+=_axis(frame)
    atomic_bytes(work/'BG_LEGACY.hex',''.join(words).encode())
    limits=work/'CONTROL_REPLY_LIMITS.vh';atomic_bytes(limits,f'`define BG_RX_WORDS {len(rxwords)}\n`define BG_LEGACY_WORDS {len(words)}\n'.encode())
    result=dict(schema='HELIX_CONTROL_REPLY_INPUT_V1',status='PREPARED_FROM_PINNED_SAVED_OUTPUTS',
        saved_receipt=descriptor(source/'CONTROL_ENVELOPE_RECEIPT.json'),saved_qa=receipt['oracle'],replies=rows,
        new_native_reply_packings=7,native_rejections=native_cases,new_register_backend_calls=0,
        new_rx_envelope_simulations=0,derived_glue=glue,
        background=dict(source_qa=descriptor(prior),original=pin,copy=descriptor(bg),packet_index=packet.index,legacy=legacies),
        stimulus=[descriptor(p) for p in sorted(work.glob('*.hex'))]+[descriptor(limits)],
        physical_endpoint_selected=False,hardware_accessed=False,rf_operations=0)
    atomic_json(root/'CONTROL_REPLY_INPUT.json',result)


def stage_reply_egress(root):
    archive=root/'source_archive'
    # Preserve the reference glue, changing only module name and asymmetric ports.
    original=archive/'src/helix_isac/transport/rtl/rxm1_eth_egress.sv';text=original.read_text()
    changes=[('module rxm1_eth_egress #(','module control_reply_eth_egress #('),
             ('UDP_PORT=16\'d10001','SOURCE_PORT=16\'d10000,DEST_PORT=16\'d42000'),
             ('.s_udp_source_port(UDP_PORT)', '.s_udp_source_port(SOURCE_PORT)'),
             ('.s_udp_dest_port(UDP_PORT)', '.s_udp_dest_port(DEST_PORT)')]
    for before,after in changes:
        if text.count(before)!=1:raise ValueError('reply glue anchor '+before)
        text=text.replace(before,after)
    reverse=text
    for before,after in reversed(changes):reverse=reverse.replace(after,before)
    if reverse!=original.read_text():raise ValueError('reply glue preservation')
    derived=root/'control_reply_eth_egress.sv';atomic_bytes(derived,text.encode())
    return dict(original=descriptor(original),generated=descriptor(derived),changes=changes,reversible_exactly=True)


def _pack(lib,Reply,item):
    reply=Reply();reply.payload[:]=bytes.fromhex(item['payload_hex'])
    for name in ['capture_sequence','peer_ip','peer_port','local_port']:setattr(reply,name,item[name])
    output=C.create_string_buffer(96)
    if lib.hrt_pack(C.byref(reply),output,96)!=96:raise ValueError('native pack rejected')
    return output.raw


def _axis(data):
    rows=[]
    for n in range(0,len(data),8):
        part=data[n:n+8];word=int.from_bytes(part.ljust(8,bytes(1)),'little')
        rows.append(f'0{int(n+8>=len(data)):x}{(1<<len(part))-1:02x}{word:016x}\n')
    return rows


def _reply_payload(content):
    from .full_path import sum16
    if len(content)!=106 or content[:14]!=bytes.fromhex('0200000000020200000000010800'):
        raise ValueError('reply Ethernet geometry')
    ip=content[14:];udp=ip[20:]
    if ip[0]!=0x45 or int.from_bytes(ip[2:4],'big')!=92 or ip[9]!=17 or sum16(ip[:20])!=65535:
        raise ValueError('reply IP header/checksum')
    if udp[:4]!=struct.pack('!HH',10000,42000) or int.from_bytes(udp[4:6],'big')!=72 or udp[6:8]==bytes(2):
        raise ValueError('reply explicit UDP ports/length')
    if sum16(ip[12:20]+bytes([0,17])+udp[4:6]+udp)!=65535:
        raise ValueError('reply UDP checksum')
    return udp[8:]


def analyze(root):
    from .platform_mac import decode_xgmii
    from .platform_owner import read_axis
    from .full_path import ethernet_payload
    binding=load(root/'CONTROL_REPLY_INPUT.json');rows=[];relays=[]
    for mode,expected in [(0,5),(1,3),(2,1),(3,1)]:
        path=root/'work'/f'REPLY_XGMII_{mode}.hex'
        frames,starts,terms=decode_xgmii(path.read_text().splitlines())
        if len(frames)!=expected:raise ValueError('reply wire denominator')
        input_rows=[row for row in binding['replies'] if row['mode']==mode]
        control=legacy=rx=0
        for index,frame in enumerate(frames):
            if frame[-4:]!=zlib.crc32(frame[:-4]).to_bytes(4,'little'):raise ValueError('reply FCS')
            if frame[12:14]==b'\x08\x06':
                if frame[:-4]!=checked(binding['background']['legacy'][legacy]).read_bytes():raise ValueError('legacy ARP altered')
                kind='CONSTRUCTED_LEGACY_ARP';legacy+=1
            elif frame[34:38]==struct.pack('!HH',10000,42000):
                payload=_reply_payload(frame[:-4]);item=input_rows[control]
                if frame[26:34]!=bytes([198,51,100,2,192,0,2,1]):raise ValueError('explicit reply IP')
                if payload!=bytes.fromhex(item['source_reply']['payload_hex']):raise ValueError('saved C HRA changed on wire')
                kind=item['kind'];control+=1
                # Separate loopback batch per fixture, never a new RPC request.
                relays.append(dict(mode=mode,index=control-1,payload=payload.hex()))
            else:
                if mode!=0 or frame[:-4]!=checked(binding['background']['copy']).read_bytes():raise ValueError('background RXM1 altered')
                kind='ONE_SAVED_SYNTHETIC_RXM1_PACKET';rx+=1
            target=root/'frames'/f'FRAME_{mode}_{index}.bin';atomic_bytes(target,frame)
            rows.append(dict(mode=mode,index=index,kind=kind,wire=descriptor(target),start_cycle=starts[index][0],term_cycle=terms[index][0]))
        if (control,legacy,rx)!=(len(input_rows),2 if mode==0 else 0,1 if mode==0 else 0):raise ValueError('reply owner classification')
        counts=load(root/'work'/f'REPLY_COUNTS_{mode}.json')
        dma=[];part=bytearray()
        for line in (root/'work'/f'DMA_INPUT_{mode}.hex').read_text().splitlines():
            word,keep,last,user=line.split()
            if int(keep,16)!=255 or int(user,16):raise ValueError('reply DMA trace shape')
            part.extend(int(word,16).to_bytes(8,'little'))
            if int(last,16):dma.append(bytes(part));part.clear()
        if part or dma!=[checked(row['packed']).read_bytes() for row in input_rows]:
            raise ValueError('actual DMA input differs from native packed bytes')
        if counts['control_wire']!=control or counts['legacy_wire']!=legacy or counts['rx_wire']!=rx or counts['faults']:
            raise ValueError('same-run reply owner counts')
        if counts['last_control_term_cycle']<=counts['last_payload_cycle']:raise ValueError('payload LAST wrongly treated as wire completion')
    received=[]
    for mode in range(4):
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sink,socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as source:
            sink.bind(('127.0.0.1',0));sink.settimeout(1)
            for row in [r for r in relays if r['mode']==mode]:
                payload=bytes.fromhex(row['payload']);source.sendto(payload,sink.getsockname());wire,peer=sink.recvfrom(65)
                if wire!=payload:raise ValueError('localhost reply bytes')
                target=root/'received'/f'HRA_{mode}_{row["index"]}.bin';atomic_bytes(target,wire)
                received.append(dict(mode=mode,index=row['index'],raw=descriptor(target),relay_peer=list(peer)))
    output=(root/'simulate/stdout').read_text();labels=[line[5:] for line in output.splitlines() if line.startswith('PASS reply_')]
    if len(labels)!=17 or len(set(labels))!=17:raise ValueError('reply RTL scenario denominator')
    result=dict(schema='HELIX_CONTROL_REPLY_QA_V1',status='PASS_SAVED_C_REPLY_RTL_MAC_AND_LOCALHOST_BYTES',
        input_binding=descriptor(root/'CONTROL_REPLY_INPUT.json'),rtl_scenarios=labels,wire_frames=rows,ethernet_fcs_checks=10,
        control_reply_frames=7,legacy_arp_frames=2,saved_rxm1_packets=1,received_replies=received,
        same_request_live_round_trip_proven=False,wire_spacing_preserved_by_relay=False,
        actual_firmware_or_dma_integrated=False,physical_peer_or_25ms_qualified=False,
        new_register_backend_calls=0,new_cb_tb_crc_evaluations=0,new_rf_acquisitions=0,hardware_accessed=False,rf_operations=0)
    atomic_json(root/'CONTROL_REPLY_QA.json',result)
    print(result['status'],len(rows),'wire/FCS and',len(received),'localhost replies')
