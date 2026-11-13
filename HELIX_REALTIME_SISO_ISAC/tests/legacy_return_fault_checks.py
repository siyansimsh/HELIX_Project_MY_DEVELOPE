"""New MAC model events drive real C/AXM; fault probes never touch hardware."""
import ctypes as C
from pathlib import Path
import struct,sys,time
from helix_isac.storage import atomic_bytes,atomic_json,descriptor,load,checked
from axi_mailbox_checks import Bridge,READ,WRITE
import register_rpc_checks as rpc


class ReturnBridge(Bridge):
    # Mailbox IDs identify independent files, not the unrelated injected
    # backend failures in the original seven-case Bridge test.
    def _read(self,_,offset,deadline,data,response):
        try:data[0],response[0]=self.access(1,offset);return 0
        except BaseException as error:self.errors.append(repr(error));return -1
    def _write(self,_,offset,value,deadline,response):
        try:_,response[0]=self.access(2,offset,value);return 0
        except BaseException as error:self.errors.append(repr(error));return -1


def main(library,root):
    lib=C.CDLL(str(library));work=root/'work'
    for name in ['hct_size','hrc_service_size','hrd_size','axm_backend_size']:getattr(lib,name).restype=C.c_size_t
    lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
    lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
    lib.hct_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]
    lib.hct_handle.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.POINTER(C.c_uint64)]
    lib.hct_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)]
    lib.hct_external_fault.argtypes=[C.c_void_p];lib.hct_tx_complete.argtypes=[C.c_void_p,C.c_uint64,C.c_int]
    lib.hcp_run_legacy.argtypes=[C.c_void_p,C.c_size_t];lib.hc_host_reset.restype=None
    lib.hc_host_result.argtypes=[C.POINTER(C.c_uint64),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    cases=[];contexts=[];inputs=load(root/'LEGACY_RETURN_FAULT_INPUTS.json')
    def diagnostic(state):
        fault=C.c_uint32();pending=C.c_uint32();seq=C.c_uint64()
        assert lib.hct_diagnostics(state,C.byref(fault),C.byref(pending),C.byref(seq))==0
        return dict(faulted=fault.value,pending=pending.value,sequence=seq.value)
    def reject_next(state,bridge,case):
        next_sequence=1 if case==0 else 2
        request=next(checked(x['body']).read_bytes()[42:]for x in inputs['cases'][case]['frames']if x['kind']=='CONTROL')
        fields=list(rpc.WIRE.unpack(request));fields[5]=next_sequence
        request=rpc.WIRE.pack(*fields)
        envelope=struct.pack('<4sHHQIHHII',b'HRE1',1,1,next_sequence,0xc0000201,42000,10000,64,0)+request
        assert len(envelope)==96
        target=root/f'events/REJECT_NEXT_{case}.bin';atomic_bytes(target,envelope)
        before=len(bridge.rows);out=C.create_string_buffer(b'\xa5'*96,96);seq=C.c_uint64(0xfeedface)
        assert lib.hct_handle(state,envelope,96,out,96,C.byref(seq))<0
        assert len(bridge.rows)==before and out.raw==b'\xa5'*96 and seq.value==0xfeedface
        return dict(envelope=descriptor(target),capture_sequence=next_sequence,transaction=fields[5],
                    mailbox_callbacks_before=before,mailbox_callbacks_after=len(bridge.rows),output_unchanged=True)
    try:
        for case in range(5):
            bridge=ReturnBridge(root,case);contexts.append(bridge);bridge.wait(work/f'MB_{case}_READY')
            backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size())
            dispatch=C.create_string_buffer(lib.hrd_size());state=C.create_string_buffer(lib.hct_size())
            assert lib.axm_init(backend,len(backend),701+case,128,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.axm_bind(backend,25000)==0 and len(bridge.rows)==26
            assert lib.hct_init(state,len(state),backend,service,len(service),dispatch,len(dispatch),103,202,1,0xc0000201,42000,10000)==0
            atomic_bytes(work/f'C_START_{case}.ready',b'initialized fault/cancel C actor\n')
            sequence=1;ps=hre=router_faults=owner_faults=cancels=tx_completions=late_probes=ps_after_fault=0
            events=[];pending_sequence=None;rejection=None
            while True:
                ready=work/f'C_EVENT_{case}_{sequence:06d}.ready';deadline=time.monotonic()+15
                while not ready.exists():
                    if(work/f'C_DONE_{case}.ready').exists():break
                    if(work/'BRIDGE_EXIT').exists()or(root/'STOP_REQUEST.json').exists():raise InterruptedError('C event bridge stopped')
                    if time.monotonic()>=deadline:raise TimeoutError(str(ready))
                    time.sleep(.0005)
                if not ready.exists():break
                path=work/f'C_EVENT_{case}_{sequence:06d}.hex';fields=[int(x,16)for x in path.read_text().split()]
                assert len(fields)==9 and fields[:2]==[case,sequence]
                _,_,kind,cycle,length,mask,enqueued,completed,dropped=fields
                payload_path=work/f'C_PAYLOAD_{case}_{sequence:06d}.hex'
                payload=bytes(int(x,16)for x in payload_path.read_text().split());assert len(payload)==length
                binary=root/f'events/PAYLOAD_{case}_{sequence:06d}.bin';atomic_bytes(binary,payload)
                before=diagnostic(state);calls_before=len(bridge.rows)
                row=dict(case=case,sequence=sequence,kind=kind,cycle=cycle,length=length,fault_mask=mask,
                    enqueued=enqueued,completed=completed,dropped=dropped,event=descriptor(path),payload_words=descriptor(payload_path),
                    payload=descriptor(binary),before=before,mailbox_callbacks_before=calls_before)
                if kind==1:
                    assert payload==f'readReg 0x0000000{ps}\n'.encode()and length==19
                    lib.hc_host_reset();assert lib.hcp_run_legacy(payload,length)==0
                    address=C.c_uint64();value=C.c_uint32();reads=C.c_uint32();replies=C.c_uint32()
                    assert lib.hc_host_result(C.byref(address),C.byref(value),C.byref(reads),C.byref(replies))==0
                    assert address.value==ps and value.value==(0xcafe0000^ps)and reads.value==replies.value==1
                    atomic_bytes(work/f'C_PS_REPLY_{case}_{ps}.hex',f'{value.value:08x}\n'.encode())
                    atomic_bytes(work/f'C_PS_REPLY_{case}_{ps}.ready',b'reply bytes available\n')
                    ps+=1;ps_after_fault+=int(before['faulted']!=0)
                    row['ascii']=dict(address=address.value,value=value.value,reads=reads.value,replies=replies.value,device_functions_are_host_stubs=True)
                elif kind==2:
                    assert case!=0 and length==96 and hre==0 and pending_sequence is None
                    assert before==dict(faulted=0,pending=0,sequence=0)
                    out=C.create_string_buffer(b'\xa5'*96,96);capture=C.c_uint64(0xfeedface)
                    code=lib.hct_handle(state,payload,length,out,96,C.byref(capture))
                    assert code==96 and capture.value==1 and not bridge.errors
                    assert rpc.WIRE.unpack(out.raw[32:])[8:12]==(0,0,0,3)
                    target=root/f'events/HRT_{case}_1.bin';atomic_bytes(target,out.raw);row['pending_hrt']=descriptor(target)
                    atomic_bytes(work/f'C_HRT_{case}_1.hex',''.join(f'{int.from_bytes(out.raw[n:n+8],"little"):016x}\n'for n in range(0,96,8)).encode())
                    atomic_bytes(work/f'C_HRT_{case}_1.ready',b'pending HRT bytes available\n')
                    hre+=1;pending_sequence=1;row['hct_code']=code
                elif kind==3:
                    assert case==0 and length==0 and mask==1 and dropped>=1 and enqueued==4
                    assert lib.hct_external_fault(state)==0;router_faults+=1
                    rejection=reject_next(state,bridge,case)
                elif kind==5:
                    assert case in [1,2]and length==16 and pending_sequence==1
                    assert struct.unpack('<QII',payload)==(1,2,case)
                    assert before==dict(faulted=0,pending=1,sequence=1)
                    assert lib.hct_external_fault(state)==0
                    assert diagnostic(state)==dict(faulted=1,pending=1,sequence=1)
                    assert lib.hct_tx_complete(state,1,0)==-1
                    pending_sequence=None;owner_faults+=1;row['failed_completion_code']=-1
                    rejection=reject_next(state,bridge,case)
                elif kind==6:
                    assert case in [3,4]and length==16 and pending_sequence==1
                    assert struct.unpack('<QII',payload)==(1,0,case)
                    assert before==dict(faulted=0,pending=1,sequence=1)
                    assert lib.hct_external_fault(state)==0
                    assert diagnostic(state)==dict(faulted=1,pending=1,sequence=1)
                    cancels+=1;rejection=reject_next(state,bridge,case)
                    row['scope']='C_ACTOR_CANCEL_RETAINS_ALREADY_SUBMITTED_TX_NOT_RF_STOP'
                elif kind==7:
                    assert case==2 and payload==(1).to_bytes(8,'little')and owner_faults==1
                    assert pending_sequence is None and before==dict(faulted=1,pending=0,sequence=1)
                    assert lib.hct_tx_complete(state,1,1)==-1;late_probes+=1
                    row['late_success_callback_probe_code']=-1
                elif kind==4:
                    assert case in [3,4]and payload==(1).to_bytes(8,'little')and cancels==1
                    assert pending_sequence==1 and before==dict(faulted=1,pending=1,sequence=1)
                    assert lib.hct_tx_complete(state,1,1)==0
                    assert diagnostic(state)==dict(faulted=1,pending=0,sequence=1)
                    pending_sequence=None;tx_completions+=1
                    assert lib.hct_tx_complete(state,1,1)==-1
                    row.update(completed_sequence=1,scope='BOOKKEEPING_AFTER_CANCEL_NOT_APPLICATION_SUCCESS',duplicate_completion_code=-1)
                else:raise AssertionError(('unknown event kind',kind))
                if kind!=2:assert len(bridge.rows)==calls_before
                row.update(after=diagnostic(state),mailbox_callbacks_after=len(bridge.rows))
                ack=work/f'C_ACK_{case}_{sequence:06d}.hex';atomic_bytes(ack,f'{case:08x} {sequence:08x} {kind:08x} 00000001\n'.encode())
                row['ack']=descriptor(ack);events.append(row);sequence+=1
            final=diagnostic(state)
            assert final==dict(faulted=1,pending=0,sequence=int(case!=0))and pending_sequence is None
            assert ps==3 and hre==int(case!=0)and not bridge.errors
            assert router_faults==int(case==0)and owner_faults==int(case in [1,2])and cancels==int(case in [3,4])
            assert tx_completions==int(case in [3,4])and late_probes==int(case==2)and rejection is not None
            cases.append(dict(case=case,events=events,ps_consumers=ps,hre_events=hre,router_faults=router_faults,owner_faults=owner_faults,
                cancellations=cancels,late_success_probes=late_probes,explicit_tx_completions=tx_completions,final=final,
                ps_after_fault=ps_after_fault,post_fault_next_request_rejection=rejection,mailbox_requests=bridge.rows,mailbox_errors=bridge.errors))
        atomic_json(root/'LEGACY_RETURN_FAULT_NATIVE_QA.json',dict(schema='HELIX_LEGACY_RETURN_FAULT_NATIVE_QA_V1',
            status='PASS_SAME_RUN_FAULT_CANCEL_C_ACTOR',binary=descriptor(library),cases=cases,
            saved_callback_or_ps_replay=False,host_event_deadline_seconds=15,actual_firmware_or_dma_integrated=False,
            c_cancel_scope='BINARY_C_ACTOR_ONLY_NOT_GLOBAL_LEGACY_CANCEL_OR_RF_STOP',
            physical_clock_or_25ms_qualified=False,hardware_accessed=False,rf_operations=0))
        print('PASS five same-run C fault/cancel contexts;4fresh HRT;2canceled bookkeeping completions;1late rejection')
    finally:atomic_bytes(work/'BRIDGE_EXIT',b'C fault actor complete or failed\n')


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
