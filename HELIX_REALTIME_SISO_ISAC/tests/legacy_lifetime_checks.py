"""Real C transaction owner receives observed model lifetime fault, not IRQ."""
import ctypes as C
from pathlib import Path
import struct,sys,time
from helix_isac.storage import atomic_bytes,atomic_json,descriptor,checked,load
from axi_mailbox_checks import READ,WRITE
from legacy_return_fault_checks import ReturnBridge
import register_rpc_checks as rpc


def main(library,root):
    lib=C.CDLL(str(library));work=root/'work';inputs=load(root/'LEGACY_LIFETIME_INPUTS.json')
    for name in ['hct_size','hrc_service_size','hrd_size','axm_backend_size']:getattr(lib,name).restype=C.c_size_t
    lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
    lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
    lib.hct_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]
    lib.hct_handle.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.POINTER(C.c_uint64)]
    lib.hct_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)]
    lib.hct_external_fault.argtypes=[C.c_void_p];lib.hct_tx_complete.argtypes=[C.c_void_p,C.c_uint64,C.c_int]
    lib.hcp_run_legacy.argtypes=[C.c_void_p,C.c_size_t];lib.hc_host_reset.restype=None
    lib.hc_host_result.argtypes=[C.POINTER(C.c_uint64),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    cases=[];contexts=[]
    def diagnostic(state):
        fault=C.c_uint32();pending=C.c_uint32();seq=C.c_uint64()
        assert lib.hct_diagnostics(state,C.byref(fault),C.byref(pending),C.byref(seq))==0
        return dict(faulted=fault.value,pending=pending.value,sequence=seq.value)
    def reject_next(state,bridge,case):
        seq=1 if case==1 else 2
        body=next(checked(x['body']).read_bytes()for x in inputs['cases'][case]['frames']if x['kind']=='CONTROL')
        fields=list(rpc.WIRE.unpack(body[42:]));fields[5]=seq
        data=struct.pack('<4sHHQIHHII',b'HRE1',1,1,seq,0xc0000201,42000,10000,64,0)+rpc.WIRE.pack(*fields)
        out=C.create_string_buffer(b'\xa5'*96,96);capture=C.c_uint64(0xfeedface);before=len(bridge.rows)
        assert lib.hct_handle(state,data,len(data),out,96,C.byref(capture))==-1
        assert out.raw==b'\xa5'*96 and capture.value==0xfeedface and len(bridge.rows)==before
        path=root/f'events/REJECT_NEXT_{case}.bin';atomic_bytes(path,data)
        return dict(envelope=descriptor(path),capture_sequence=seq,transaction=seq,mailbox_before=before,mailbox_after=len(bridge.rows))
    try:
        for case in range(5):
            bridge=ReturnBridge(root,case);contexts.append(bridge);bridge.wait(work/f'MB_{case}_READY')
            backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size())
            dispatch=C.create_string_buffer(lib.hrd_size());state=C.create_string_buffer(lib.hct_size())
            assert lib.axm_init(backend,len(backend),701+case,128,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.axm_bind(backend,25000)==0 and len(bridge.rows)==26
            assert lib.hct_init(state,len(state),backend,service,len(service),dispatch,len(dispatch),103,202,1,0xc0000201,42000,10000)==0
            atomic_bytes(work/f'C_START_{case}.ready',b'initialized lifetime C actor\n')
            sequence=1;ps=hre=router_faults=lifetime_faults=tx_completions=ps_after_fault=0;pending=None;events=[];rejection=None
            while True:
                ready=work/f'C_EVENT_{case}_{sequence:06d}.ready';deadline=time.monotonic()+15
                while not ready.exists():
                    if(work/f'C_DONE_{case}.ready').exists():break
                    if(work/'BRIDGE_EXIT').exists()or(root/'STOP_REQUEST.json').exists():raise InterruptedError('lifetime C bridge stopped')
                    if time.monotonic()>=deadline:raise TimeoutError(str(ready))
                    time.sleep(.0005)
                if not ready.exists():break
                path=work/f'C_EVENT_{case}_{sequence:06d}.hex';fields=[int(x,16)for x in path.read_text().split()]
                assert len(fields)==9 and fields[:2]==[case,sequence]
                _,_,kind,cycle,length,mask,enqueued,completed,dropped=fields
                words=work/f'C_PAYLOAD_{case}_{sequence:06d}.hex';data=bytes(int(x,16)for x in words.read_text().split());assert len(data)==length
                blob=root/f'events/PAYLOAD_{case}_{sequence:06d}.bin';atomic_bytes(blob,data)
                before=diagnostic(state);calls_before=len(bridge.rows)
                row=dict(case=case,sequence=sequence,kind=kind,cycle=cycle,length=length,route_fault_mask=mask,enqueued=enqueued,completed=completed,dropped=dropped,
                    event=descriptor(path),payload_words=descriptor(words),payload=descriptor(blob),before=before,mailbox_callbacks_before=calls_before)
                if kind==1:
                    assert data==f'readReg 0x0000000{ps}\n'.encode()and length==19
                    lib.hc_host_reset();assert lib.hcp_run_legacy(data,length)==0
                    address=C.c_uint64();value=C.c_uint32();reads=C.c_uint32();replies=C.c_uint32()
                    assert lib.hc_host_result(C.byref(address),C.byref(value),C.byref(reads),C.byref(replies))==0
                    assert address.value==ps and value.value==(0xcafe0000^ps)and reads.value==replies.value==1
                    atomic_bytes(work/f'C_PS_REPLY_{case}_{ps}.hex',f'{value.value:08x}\n'.encode());atomic_bytes(work/f'C_PS_REPLY_{case}_{ps}.ready',b'reply available\n')
                    ps+=1;ps_after_fault+=int(before['faulted']!=0)
                    row['ascii']=dict(address=address.value,value=value.value,device_functions_are_host_stubs=True)
                elif kind==2:
                    assert case!=1 and length==96 and pending is None and before==dict(faulted=0,pending=0,sequence=hre)
                    out=C.create_string_buffer(b'\xa5'*96,96);capture=C.c_uint64(0xfeedface)
                    assert lib.hct_handle(state,data,length,out,96,C.byref(capture))==96
                    hre+=1;assert capture.value==hre and rpc.WIRE.unpack(out.raw[32:])[8:12]==(0,0,0,3)
                    target=root/f'events/HRT_{case}_{hre}.bin';atomic_bytes(target,out.raw);row['pending_hrt']=descriptor(target)
                    atomic_bytes(work/f'C_HRT_{case}_{hre}.hex',''.join(f'{int.from_bytes(out.raw[n:n+8],"little"):016x}\n'for n in range(0,96,8)).encode())
                    atomic_bytes(work/f'C_HRT_{case}_{hre}.ready',b'logical pending HRT\n');pending=hre
                elif kind==3:
                    assert case==1 and length==0 and mask==1 and enqueued==4 and dropped>=1
                    assert lib.hct_external_fault(state)==0;router_faults+=1;rejection=reject_next(state,bridge,case)
                elif kind==4:
                    assert case==0 and length==8 and int.from_bytes(data,'little')==pending==tx_completions+1
                    assert lib.hct_tx_complete(state,pending,1)==0;row['completed_sequence']=pending;pending=None;tx_completions+=1
                elif kind==5:
                    cause={2:2,3:4,4:1}[case]
                    assert struct.unpack('<QII',data)==(1,cause,case)and pending==1
                    assert before==dict(faulted=0,pending=1,sequence=1)
                    assert lib.hct_external_fault(state)==0 and diagnostic(state)==dict(faulted=1,pending=1,sequence=1)
                    assert lib.hct_tx_complete(state,1,0)==-1
                    pending=None;lifetime_faults+=1
                    assert lib.hct_tx_complete(state,1,1)==-1
                    row.update(lifetime_cause=cause,failed_completion_code=-1,late_success_api_probe_code=-1,
                        scope='LOGICAL_PENDING_FAILURE_NOT_DMA_QUIESCENCE_OR_RF_STOP')
                    rejection=reject_next(state,bridge,case)
                else:raise AssertionError(('unknown lifetime C event',kind))
                if kind!=2:assert len(bridge.rows)==calls_before
                row.update(after=diagnostic(state),mailbox_callbacks_after=len(bridge.rows))
                ack=work/f'C_ACK_{case}_{sequence:06d}.hex';atomic_bytes(ack,f'{case:08x} {sequence:08x} {kind:08x} 00000001\n'.encode())
                row['ack']=descriptor(ack);events.append(row);sequence+=1
            final=diagnostic(state);expected=dict(faulted=int(case!=0),pending=0,sequence=2 if case==0 else 0 if case==1 else 1)
            assert final==expected and pending is None and not bridge.errors
            assert ps==(3 if case<2 else 1)and hre==(2 if case==0 else 0 if case==1 else 1)
            assert tx_completions==(2 if case==0 else 0)and router_faults==int(case==1)and lifetime_faults==int(case>=2)
            cases.append(dict(case=case,events=events,final=final,ps_consumers=ps,hre_events=hre,ps_after_fault=ps_after_fault,
                healthy_tx_completions=tx_completions,router_faults=router_faults,lifetime_faults=lifetime_faults,
                post_fault_rejection=rejection,mailbox_requests=bridge.rows,mailbox_errors=bridge.errors))
        atomic_json(root/'LEGACY_LIFETIME_NATIVE_QA.json',dict(schema='HELIX_LEGACY_LIFETIME_NATIVE_QA_V1',status='PASS_OBSERVED_LIFETIME_FAULT_TO_C_OWNER',
            binary=descriptor(library),cases=cases,actual_firmware_or_irq_delivery=False,physical_dma_quiescence_or_25ms_qualified=False,
            notification='SAME_RUN_MODEL_EVENT_IPC_ACK_NOT_PHYSICAL_IRQ',hardware_accessed=False,rf_operations=0))
        print('PASS five fresh lifetime C contexts:505callbacks/5targetwrites;3failedpending/3lateAPIrejects')
    finally:atomic_bytes(work/'BRIDGE_EXIT',b'lifetime C actor complete or failed\n')


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
