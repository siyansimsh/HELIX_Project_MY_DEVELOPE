"""Fresh constructed Ethernet/XGMII -> original RX MAC/parsers -> guarded HRE/C -> TX wire/localhost. No physical NIC, MMIO or RF."""
import ctypes as C
from pathlib import Path
import socket,time,zlib,sys
from helix_isac.storage import atomic_json,atomic_bytes,descriptor
from helix_isac.transport.platform_mac import decode_xgmii
from helix_isac.transport.control_reply import _reply_payload
from axi_mailbox_checks import Bridge,READ,WRITE
from helix_isac.transport.control_rx_ingress import frame,xgmii,BAD_KINDS
import register_rpc_checks as rpc


class TransactionBridge(Bridge):
    def _read(self,_,offset,deadline,data,response):
        try:data[0],response[0]=self.access(1,offset);return 0
        except BaseException as error:self.errors.append(repr(error));return -1
    def _write(self,_,offset,value,deadline,response):
        try:_,response[0]=self.access(2,offset,value);return 0
        except BaseException as error:self.errors.append(repr(error));return -1


def main(library,root):
    lib=C.CDLL(str(library))
    for name in ['hct_size','hrc_service_size','hrd_size','axm_backend_size']:getattr(lib,name).restype=C.c_size_t
    lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
    lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
    lib.axm_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*6)]
    lib.hct_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,
        C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]
    lib.hct_handle.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.POINTER(C.c_uint64)]
    lib.hct_tx_complete.argtypes=[C.c_void_p,C.c_uint64,C.c_int]
    lib.hct_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)]
    rows=[];contexts=[];api_checks=[]
    def backend_diagnostic(state):
        tag=C.c_uint64();seq=C.c_uint64();fields=[C.c_uint32() for _ in range(4)];bank=(C.c_uint32*24)();calls=C.c_uint32()
        assert lib.axm_diagnostics(state,C.byref(tag),C.byref(seq),*[C.byref(x) for x in fields],bank,C.byref(calls))==0
        return dict(tag=tag.value,view_sequence=seq.value,faulted=fields[0].value,submit_attempted=fields[1].value,
            completion_seen=fields[2].value,words_read=fields[3].value,bank=list(bank),io_calls=calls.value)
    def glue_diagnostic(state):
        fault=C.c_uint32();pending=C.c_uint32();seq=C.c_uint64()
        assert lib.hct_diagnostics(state,C.byref(fault),C.byref(pending),C.byref(seq))==0
        return dict(faulted=fault.value,pending=pending.value,sequence=seq.value)
    try:
        for case in range(2):
            bridge=TransactionBridge(root,case);contexts.append(bridge);bridge.wait(bridge.work/f'MB_{case}_READY')
            backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size());dispatch=C.create_string_buffer(lib.hrd_size());state=C.create_string_buffer(lib.hct_size())
            assert lib.axm_init(backend,len(backend),100+case,128,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.axm_bind(backend,25000)==0
            assert lib.hct_init(state,len(state),backend,service,len(service),dispatch,len(dispatch),100+case,202,1,0xc0000201,42000,10000)==0
            cp=176|(144<<9)|(14<<18);bins=153|(1894<<12)
            plan=[('VALID',op,win,off,val,expected,tx) for tx,(op,win,off,val,expected) in enumerate([
                (1,1,20,0,0x46434731),(2,1,0,cp,0),(2,1,4,bins,0),(2,1,8,1,0),(1,1,0,0,cp),(1,2,0,0,0x31525852),(1,2,4,0,0x10000)],1)] if case==0 else [
                (kind,1,1,20,0,0x46434731,1) for kind in [*BAD_KINDS,'VALID']]
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as client,socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as server:
                client.bind(('127.0.0.1',0));server.bind(('127.0.0.1',0));server.settimeout(10);client.connect(server.getsockname())
                mapping=dict(host_client=list(client.getsockname()),host_server=list(server.getsockname()),kind='HOST_PAYLOAD_TO_CONSTRUCTED_ETHERNET_NOT_NIC_CAPTURE')
                for job,(kind,op,window,offset,value,expected,transaction) in enumerate(plan,1):
                    request=rpc.request(instance=100+case,session=202,transaction=transaction,op=op,window=window,offset=offset,value=value,strobe=15 if op==2 else 0)
                    started=time.monotonic_ns();deadline=time.monotonic()+10;client.send(request);received,peer=server.recvfrom(65)
                    assert received==request and peer==client.getsockname()
                    source=root/f'network/REQUEST_{case}_{job}.bin';atomic_bytes(source,received)
                    wire=frame(received,kind=kind,identification=(case+1)*4096+job);ethernet=root/f'inputs/ETH_{case}_{job}.bin';atomic_bytes(ethernet,wire)
                    signals=xgmii(wire);stimulus=bridge.work/f'RX_FRAME_{case}_{job}.hex'
                    atomic_bytes(stimulus,''.join(f'{ctrl:02x}{data:016x}\n' for data,ctrl in signals).encode())
                    first=len(bridge.rows)+1;emitted,_=bridge.access(4,job,len(signals))
                    envelope_path=bridge.work/f'HRE_{case}_{job}.hex';envelope=b''.join(int(x,16).to_bytes(8,'little') for x in envelope_path.read_text().split())
                    parsed_path=bridge.work/f'PARSED_{case}_{job}.hex';parsed=[]
                    for line in parsed_path.read_text().splitlines():
                        fields=line.split();assert len(fields)==10
                        values=[int(v,16) for v in fields[1:]]
                        expected_header=[int.from_bytes(wire[26:30],'big'),int.from_bytes(wire[30:34],'big'),int.from_bytes(wire[34:36],'big'),int.from_bytes(wire[36:38],'big'),
                            int.from_bytes(wire[38:40],'big'),int.from_bytes(wire[40:42],'big'),int.from_bytes(wire[18:20],'big'),int.from_bytes(wire[20:22],'big')>>13,int.from_bytes(wire[20:22],'big')&8191]
                        assert values==expected_header;parsed.append(values)
                    assert len(parsed)==(0 if kind in ['BAD_FCS','BAD_IP_CHECKSUM'] else 1)
                    raw_path=bridge.work/f'RX_MAC_{case}_{job}.hex';raw=bytearray()
                    for line in raw_path.read_text().splitlines():
                        data,keep,last,user=line.split();word=int(data,16).to_bytes(8,'little');mask=int(keep,16)
                        assert int(user,16)==0;raw.extend(word[i] for i in range(8) if mask&(1<<i))
                    assert bytes(raw)==(b'' if kind=='BAD_FCS' else wire[:-4])
                    row=dict(case=case,job=job,transaction=transaction,kind=kind,mapping=mapping,host_request=descriptor(source),input_frame=descriptor(ethernet),
                        xgmii_stimulus=descriptor(stimulus),parsed_headers=parsed,parsed_trace=descriptor(parsed_path),rx_mac_trace=descriptor(raw_path),envelope_words=descriptor(envelope_path),ps_first=first,
                        started_host_monotonic_ns=started,dispatch_called=False,reply_sent=False)
                    if kind!='VALID':
                        assert emitted==0 and not envelope and len(bridge.rows)==first
                        row['host_receive']='EXPECTED_TIMEOUT_REJECTED_FRAME'
                    else:
                        assert emitted==1 and len(envelope)==96 and envelope[32:]==received
                        env=root/f'envelopes/HRE_{case}_{job}.bin';atomic_bytes(env,envelope)
                        output=C.create_string_buffer(96);sequence=C.c_uint64();backend_first=len(bridge.rows)+1
                        assert lib.hct_handle(state,envelope,96,output,96,C.byref(sequence))==96
                        diag=backend_diagnostic(backend);hra=rpc.WIRE.unpack(output.raw[32:])
                        assert hra[8:12]==(expected,0,0,3) and sequence.value==transaction and diag['tag']==transaction
                        packed=root/f'packed/HRT_{case}_{job}.bin';atomic_bytes(packed,output.raw)
                        atomic_bytes(bridge.work/f'HRT_{case}_{job}.hex',''.join(f'{int.from_bytes(output.raw[n:n+8],"little"):016x}\n' for n in range(0,96,8)).encode())
                        row.update(dispatch_called=True,envelope=descriptor(env),packed=descriptor(packed),backend_ps_first=backend_first,backend_ps_last=len(bridge.rows),backend=diag,capture_sequence=sequence.value)
                        bridge.access(5,job)
                        frames,starts,terms=decode_xgmii((bridge.work/f'TXN_XGMII_{case}.hex').read_text().splitlines())
                        for f in frames:assert f[-4:]==zlib.crc32(f[:-4]).to_bytes(4,'little')
                        controls=[(i,f) for i,f in enumerate(frames) if f[34:38]==bytes.fromhex('2710a410')]
                        assert len(controls)==transaction
                        index,actual=controls[-1];payload=_reply_payload(actual[:-4]);assert payload==output.raw[32:]
                        target=root/f'frames/CONTROL_{case}_{job}.bin';atomic_bytes(target,actual)
                        assert lib.hct_tx_complete(state,sequence.value,1)==0
                        server.sendto(payload,peer);row.update(reply_sent=True,wire=descriptor(target),start_cycle=starts[index][0],term_cycle=terms[index][0],glue=glue_diagnostic(state))
                    remaining=deadline-time.monotonic();assert remaining>0;client.settimeout(remaining if row['reply_sent'] else min(.05,remaining))
                    try:reply=client.recv(65)
                    except socket.timeout:assert not row['reply_sent']
                    else:
                        assert row['reply_sent'] and reply==output.raw[32:]
                        target=root/f'network/REPLY_{case}_{job}.bin';atomic_bytes(target,reply);row.update(host_receive='REPLY_RECEIVED',host_reply=descriptor(target))
                    row.update(ps_last=len(bridge.rows),finished_host_monotonic_ns=time.monotonic_ns());rows.append(row)
            assert not bridge.errors
        # Separate constructed two-frame unit: no Host request or C dispatch.
        unit=TransactionBridge(root,2);contexts.append(unit);unit.wait(unit.work/'MB_2_READY');unit_frames=[];signals=[];payloads=[]
        for transaction in [1,2]:
            payload=rpc.request(instance=199,session=299,transaction=transaction,value=0x11110000+transaction)
            wire=frame(payload,identification=0x3000+transaction);path=root/f'unit/ETH_{transaction}.bin';atomic_bytes(path,wire)
            unit_frames.append(descriptor(path));payloads.append(payload);signals+=xgmii(wire)
        stimulus=unit.work/'RX_FRAME_2_1.hex';atomic_bytes(stimulus,''.join(f'{ctrl:02x}{data:016x}\n' for data,ctrl in signals).encode())
        emitted,_=unit.access(6,1,len(signals));assert emitted==2
        output=unit.work/'HRE_2_1.hex';envelopes=b''.join(int(x,16).to_bytes(8,'little') for x in output.read_text().split())
        assert len(envelopes)==192
        for i in range(2):assert int.from_bytes(envelopes[i*96+8:i*96+16],'little')==i+1 and envelopes[i*96+32:(i+1)*96]==payloads[i]
        assert len(rows)==21 and sum(r['reply_sent'] for r in rows)==8
        atomic_json(root/'CONTROL_RX_NATIVE_QA.json',dict(schema='HELIX_CONTROL_RX_NATIVE_QA_V1',status='PASS_RAW_ETHERNET_TO_RX_MAC_PARSERS_HRE_C_AND_REPLY',
            transactions=rows,bridges=[dict(case=b.case,requests=b.rows,errors=b.errors) for b in contexts],
            backpressure_unit=dict(kind='TWO_CONSTRUCTED_FRAMES_NO_C_OR_HOST',frames=unit_frames,xgmii=descriptor(stimulus),envelopes=descriptor(output),count=2),
            host_requests=21,valid_host_requests=8,rejected_host_requests=13,host_replies=8,physical_nic_or_mmio_or_25ms_qualified=False,
            original_rx_mac_and_parsers_included=True,legacy_or_rf_ingress_routing_integrated=False,hardware_accessed=False,rf_operations=0,new_cb_tb_crc_evaluations=0))
        print('PASS raw Ethernet21Host requests/8valid replies/13rejects plus2frame stall unit')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'end\n')


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
