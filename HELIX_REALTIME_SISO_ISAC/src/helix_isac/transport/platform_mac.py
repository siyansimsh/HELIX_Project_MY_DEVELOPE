"""Saved Ethernet frames through the original digital MAC; no PHY/RF claim."""
import zlib
from .full_path import ethernet_payload
from .rxm1 import Packet
from ..storage import atomic_bytes,atomic_json,descriptor,checked,load


def prepare(root,source):
    pin=descriptor(source.resolve(strict=True));q=load(checked(pin))
    if q['schema']!='HELIX_FFT_CONFIG_PATH_QA_V1' or q['status']!='PASS' or q['ethernet_frames']!=24:
        raise ValueError('pinned completed configured RX frame set required')
    frames=q['frames'];words=[];counts=[];copies=[]
    for index,pin in enumerate(frames):
        data=checked(pin).read_bytes();ethernet_payload(data);target=root/'input_frames'/f'FRAME_{index:02d}.bin';atomic_bytes(target,data)
        copies.append(dict(original=pin,archive=descriptor(target)));count=0
        for offset in range(0,len(data),8):
            part=data[offset:offset+8];last=offset+8>=len(data);word=int.from_bytes(part.ljust(8,b'\0'),'little')
            words.append(f'0{int(last):x}{(1<<len(part))-1:02x}{word:016x}\n');count+=1
        counts.append(count)
    if len(frames)!=24 or sum(counts)!=24888:raise ValueError('saved MAC input denominator')
    work=root/'work';atomic_bytes(work/'MAC_INPUT.hex',''.join(words).encode())
    atomic_bytes(work/'MAC_LIMITS.vh',f'`define MAC_WORDS {sum(counts)}\n`define MAC_FIRST_WORDS {counts[0]}\n'.encode())
    result=dict(schema='HELIX_PLATFORM_MAC_INPUT_V1',source_qa=descriptor(source),frames=copies,normal_frames=24,input_beats=sum(counts),
        stimulus=descriptor(work/'MAC_INPUT.hex'),limits=descriptor(work/'MAC_LIMITS.vh'),new_acquisitions=0,
        scope='replay saved synthetic FFT Ethernet frames into a fresh digital MAC simulation')
    atomic_json(root/'MAC_INPUT_BINDING.json',result);return result


def decode_xgmii(lines):
    data=None;frames=[];starts=[];terms=[]
    for line in lines:
        cycle,word,control=line.split();cycle=int(cycle);raw=int(word,16).to_bytes(8,'little');control=int(control,16)
        for lane,byte in enumerate(raw):
            if control>>lane&1:
                if byte==0xfb:
                    if data is not None or lane not in [0,4]:raise ValueError('XGMII_START')
                    data=bytearray();starts.append((cycle,lane))
                elif byte==0xfd:
                    if data is None or data[:7]!=b'\x55'*6+b'\xd5' or len(data)<7+64:raise ValueError('XGMII_TERMINATION_OR_PREAMBLE')
                    content=bytes(data[7:]);frames.append(content);terms.append((cycle,lane));data=None
                elif byte!=0x07 or data is not None:raise ValueError('XGMII_CONTROL')
            elif data is None:raise ValueError('XGMII_ORPHAN_DATA')
            else:data.append(byte)
    if data is not None:raise ValueError('XGMII_UNTERMINATED')
    return frames,starts,terms


def analyze(root):
    binding=load(root/'MAC_INPUT_BINDING.json');counts=load(root/'work/MAC_COUNTS.json');early=load(root/'work/MAC_INGRESS_DONE.json')
    expected=dict(axis_frames=26,normal_frames=24,good_frames=24,bad_frames=1,overflow_frames=1,xgmii_frames=24,fifo_capacity_bytes=16384)
    if counts!=expected or early['axis_frames']!=24 or early['xgmii_frames']>=24:raise ValueError('MAC_COUNT_OR_EARLY_DRAIN')
    frames,starts,terms=decode_xgmii((root/'work/MAC_XGMII.hex').read_text().splitlines())
    if len(frames)!=24:raise ValueError('MAC_WIRE_FRAME_DENOMINATOR')
    rows=[]
    for index,(wire,source) in enumerate(zip(frames,binding['frames'])):
        expected=checked(source['archive']).read_bytes();fcs=zlib.crc32(expected).to_bytes(4,'little')
        if wire!=expected+fcs:raise ValueError('MAC_WIRE_BYTES_OR_FCS')
        packet=Packet.decode(ethernet_payload(wire[:-4]));target=root/'xgmii_frames'/f'FRAME_{index:02d}_WITH_FCS.bin';atomic_bytes(target,wire)
        rows.append(dict(frame=descriptor(target),source=source['archive'],start_cycle=starts[index][0],start_lane=starts[index][1],term_cycle=terms[index][0],term_lane=terms[index][1],
            nonce=packet.context.nonce,epoch=packet.context.epoch,sequence=packet.context.sequence,packet_index=packet.index,fcs_hex=fcs.hex()))
    result=dict(schema='HELIX_PLATFORM_MAC_QA_V1',status='PASS',scope='fresh same-width64 original digital MAC replay of saved synthetic FFT Ethernet frames; RX input idle',
        input_binding=descriptor(root/'MAC_INPUT_BINDING.json'),counts=counts,ingress_last_witness=early,frames=rows,ethernet_fcs_checks=24,
        serializer_last_implies_xgmii_drain=False,source_order_binding='explicit archived frame ordinal and exact full bytes/FCS; not nearby timestamps',
        normal_wire_frames=24,injected_bad_replays=1,constructed_oversize_frames=1,negative_frames_on_wire=0,
        candidate_final_stop_currently_includes_mac=False,hardware_accessed=False,rf_operations=0,deployment_operations=0,board_commands=0,
        new_rf_acquisitions=0,cb_tb_crc_evaluations=0,full_rx_path_rerun=False,arp_or_control_arbitration_tested=False,phy_pcs_pma_tested=False,
        mac_fcs_verified=True,physical_transport_qualified=False,full_cdc_qualified=False,routed_timing_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False)
    atomic_json(root/'PLATFORM_MAC_QA.json',result);return result
