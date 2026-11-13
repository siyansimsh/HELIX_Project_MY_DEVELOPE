"""Fresh loopback -> decoded-UDP RTL -> C/AXM -> HRT/original MAC -> loopback.

Explicit TEST-NET header mapping and10s Host fixture budget. Production Client
25ms, physical RX MAC/UDP parsing, DMA/MMIO/firmware are not qualified.
"""
import ctypes as C
from pathlib import Path
import socket,time,zlib,sys
from helix_isac.storage import atomic_json,atomic_bytes,descriptor
from helix_isac.transport.platform_mac import decode_xgmii
from helix_isac.transport.control_reply import _reply_payload
from axi_mailbox_checks import Bridge,READ,WRITE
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
    def reject_without_io(state,bridge,envelope,name):
        before=len(bridge.rows);out=C.create_string_buffer(b'\xa5'*96,96);seq=C.c_uint64(0xfeedface)
        code=lib.hct_handle(state,envelope,len(envelope),out,96,C.byref(seq))
        assert code<0 and len(bridge.rows)==before and out.raw==b'\xa5'*96 and seq.value==0xfeedface
        api_checks.append(dict(case=bridge.case,name=name,code=code,ps_requests_before=before,ps_requests_after=len(bridge.rows),diagnostics=glue_diagnostic(state)))
    try:
        for case in range(7):
            bridge=TransactionBridge(root,case);contexts.append(bridge);bridge.wait(bridge.work/f'MB_{case}_READY')
            backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size());dispatch=C.create_string_buffer(lib.hrd_size());state=C.create_string_buffer(lib.hct_size())
            assert lib.axm_init(backend,len(backend),100+case,8 if case==2 else 128,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.axm_bind(backend,25000)==0
            assert lib.hct_init(state,len(state),backend,service,len(service),dispatch,len(dispatch),100+case,202,1,0xc0000201,42000,10000)==0
            cp=176|(144<<9)|(14<<18);bins=153|(1894<<12)
            operations=[(1,1,20,0,0x46434731,0),(2,1,0,cp,0,0),(2,1,4,bins,0,0),(2,1,8,1,0,0),
                (1,1,0,0,cp,0),(1,2,0,0,0x31525852,0),(1,2,4,0,0x10000,0)] if case==0 else [
                    (1,2,64,0,0,2) if case==1 else (2,3,16,42,0,0) if case==2 else (2,1,0,cp,0,0) if case==3 else (1,1,20,0,0x46434731,0)]
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as client,socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as server:
                client.bind(('127.0.0.1',0));server.bind(('127.0.0.1',0));server.settimeout(10)
                client.connect(server.getsockname())
                mapping=dict(host_client=list(client.getsockname()),host_server=list(server.getsockname()),
                    rtl_peer_ip='192.0.2.1',rtl_peer_port=42000,rtl_local_ip='198.51.100.2',rtl_local_port=10000,kind='EXPLICIT_FIXTURE_RELAY_NOT_PHYSICAL_TUPLE')
                for job,(op,window,offset,value,expected,response) in enumerate(operations,1):
                    request=rpc.request(instance=100+case,session=203 if case==5 else 202,transaction=job,op=op,window=window,offset=offset,value=value,strobe=15 if op==2 else 0)
                    started=time.monotonic_ns();deadline=time.monotonic()+10
                    client.send(request);received,peer=server.recvfrom(65)
                    assert received==request and peer==client.getsockname()
                    target=root/f'network/REQUEST_{case}_{job}.bin';atomic_bytes(target,received)
                    words=''.join(f'{int.from_bytes(received[n:n+8],"little"):016x}\n' for n in range(0,64,8));atomic_bytes(bridge.work/f'HRC_{case}_{job}.hex',words.encode())
                    ps_start=len(bridge.rows);emitted,_=bridge.access(4,job)
                    envelope_path=bridge.work/f'HRE_{case}_{job}.hex';envelope=b''.join(int(x,16).to_bytes(8,'little') for x in envelope_path.read_text().split())
                    row=dict(case=case,job=job,mapping=mapping,host_request=descriptor(target),ingress_words=descriptor(bridge.work/f'HRC_{case}_{job}.hex'),
                        envelope_words=descriptor(envelope_path),ps_first=ps_start+1,started_host_monotonic_ns=started,host_fixture_deadline_seconds=10)
                    if case==4:
                        assert emitted==0 and envelope==b'';row.update(dispatch_called=False,reply_sent=False,reason='INJECTED_RTL_HEADER_PEER_REJECTION')
                    else:
                        assert emitted==1 and len(envelope)==96 and envelope[32:]==received
                        env=root/f'envelopes/HRE_{case}_{job}.bin';atomic_bytes(env,envelope)
                        output=C.create_string_buffer(96);sequence=C.c_uint64()
                        backend_first=len(bridge.rows)+1
                        assert lib.hct_handle(state,envelope,96,output,96,C.byref(sequence))==96,(case,bridge.errors)
                        diag=backend_diagnostic(backend);hra=rpc.WIRE.unpack(output.raw[32:]);expected_status=6 if case==2 else 3 if case==5 else 0
                        assert hra[10]==expected_status and sequence.value==job
                        assert hra[2:8]==rpc.WIRE.unpack(received)[2:8]
                        if case!=5:assert diag['tag']==job
                        else:assert len(bridge.rows)+1==backend_first and hra[11]==0
                        if case not in [2,5]:assert hra[8:12]==(expected,response,0,3)
                        if case==2:assert hra[10:12]==(6,1) and diag['bank'][2]==1
                        packed=root/f'packed/HRT_{case}_{job}.bin';atomic_bytes(packed,output.raw)
                        atomic_bytes(bridge.work/f'HRT_{case}_{job}.hex',''.join(f'{int.from_bytes(output.raw[n:n+8],"little"):016x}\n' for n in range(0,96,8)).encode())
                        row.update(dispatch_called=True,envelope=descriptor(env),packed=descriptor(packed),backend_ps_first=backend_first,
                            backend_ps_last=len(bridge.rows),backend=diag,capture_sequence=sequence.value,hra_status=hra[10],hra_effects=hra[11],hra_response=hra[9])
                        if case==3:
                            assert lib.hct_tx_complete(state,sequence.value,0)<0
                            row.update(reply_sent=False,reason='INJECTED_SEND_FAILURE_AFTER_COMPLETED_TARGET_WRITE')
                        else:
                            if case==6:reject_without_io(state,bridge,envelope,'PENDING_REPLY_REJECTED_WITHOUT_SECOND_BACKEND')
                            bridge.access(5,job)
                            frames,starts,terms=decode_xgmii((bridge.work/f'TXN_XGMII_{case}.hex').read_text().splitlines())
                            for frame in frames:assert frame[-4:]==zlib.crc32(frame[:-4]).to_bytes(4,'little')
                            controls=[(i,frame) for i,frame in enumerate(frames) if frame[34:38]==bytes.fromhex('2710a410')]
                            assert len(controls)==job
                            index,frame=controls[-1];payload=_reply_payload(frame[:-4]);assert payload==output.raw[32:]
                            actual=root/f'frames/CONTROL_{case}_{job}.bin';atomic_bytes(actual,frame)
                            txcode=lib.hct_tx_complete(state,sequence.value+(1 if case==6 else 0),1)
                            assert (txcode<0)==(case==6)
                            server.sendto(payload,peer)
                            row.update(reply_sent=True,wire=descriptor(actual),start_cycle=starts[index][0],term_cycle=terms[index][0],tx_completion_code=txcode)
                        row['glue']=glue_diagnostic(state)
                        if case in [1,2,3,5,6]:reject_without_io(state,bridge,envelope,'FAULTED_REPLY_NOT_REEXECUTED')
                    remaining=deadline-time.monotonic();assert remaining>0
                    client.settimeout(remaining if row['reply_sent'] else min(.05,remaining))
                    try:raw=client.recv(65)
                    except socket.timeout:
                        assert not row['reply_sent'];row['host_receive']='EXPECTED_TIMEOUT_NO_REPLY'
                    else:
                        assert row['reply_sent'] and raw==output.raw[32:]
                        path=root/f'network/REPLY_{case}_{job}.bin';atomic_bytes(path,raw);row.update(host_receive='REPLY_RECEIVED',host_reply=descriptor(path))
                    row.update(ps_last=len(bridge.rows),finished_host_monotonic_ns=time.monotonic_ns());rows.append(row)
            if case==0:
                other=C.create_string_buffer(lib.hct_size());fresh_service=C.create_string_buffer(lib.hrc_service_size());fresh_dispatch=C.create_string_buffer(lib.hrd_size());before=len(bridge.rows)
                assert lib.hct_init(other,len(other),backend,fresh_service,len(fresh_service),fresh_dispatch,len(fresh_dispatch),100,202,1,0xc0000201,42000,10000)<0
                assert len(bridge.rows)==before;api_checks.append(dict(case=case,name='USED_AXM_CANNOT_RESET_HRC_SEQUENCE',zero_new_io=True))
            if case==2:bridge.access(3,0,200)
            assert not bridge.errors,bridge.errors
        assert len(rows)==13 and sum(row['dispatch_called'] for row in rows)==12 and sum(row['reply_sent'] for row in rows)==11
        atomic_json(root/'CONTROL_TRANSACTION_NATIVE_QA.json',dict(schema='HELIX_CONTROL_TRANSACTION_NATIVE_QA_V1',status='PASS_FRESH_LOOPBACK_HRE_C_AXM_HRT_MAC_REPLY',
            transactions=rows,bridges=[dict(case=b.case,requests=b.rows,errors=b.errors) for b in contexts],api_checks=api_checks,
            fresh_network_requests=13,c_dispatches=12,native_backend_transactions=11,hrt_packings=12,actual_wire_control_replies=11,localhost_replies=11,
            expected_no_reply=2,host_budget_is_fixture_only=True,physical_tuple_or_25ms_qualified=False,physical_mmio_hooks_integrated=False,
            upstream_rx_mac_or_udp_parser_included=False,model_clock_gated_during_file_ipc=True,hardware_accessed=False,rf_operations=0,
            new_fft_or_mac_rx_experiments=0,new_cb_tb_crc_evaluations=0))
        print('PASS fresh control path13requests/12dispatch/11wire replies')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'end\n')


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
