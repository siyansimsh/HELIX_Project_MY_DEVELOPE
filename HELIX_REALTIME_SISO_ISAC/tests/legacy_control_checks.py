"""Live C actor consumes new MAC model events; no saved response replay."""
import ctypes as C
from pathlib import Path
import sys,time
from helix_isac.storage import atomic_bytes,atomic_json,descriptor
from axi_mailbox_checks import Bridge,READ,WRITE
import register_rpc_checks as rpc


def main(library,root):
    lib=C.CDLL(str(library));work=root/'work'
    for name in ['hct_size','hrc_service_size','hrd_size','axm_backend_size']:getattr(lib,name).restype=C.c_size_t
    lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
    lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
    lib.hct_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]
    lib.hct_handle.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.POINTER(C.c_uint64)]
    lib.hct_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)]
    lib.hct_external_fault.argtypes=[C.c_void_p]
    lib.hcp_run_legacy.argtypes=[C.c_void_p,C.c_size_t]
    lib.hc_host_reset.restype=None
    lib.hc_host_result.argtypes=[C.POINTER(C.c_uint64),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    cases=[];contexts=[];first_envelope=None
    def diagnostic(state):
        fault=C.c_uint32();pending=C.c_uint32();seq=C.c_uint64()
        assert lib.hct_diagnostics(state,C.byref(fault),C.byref(pending),C.byref(seq))==0
        return dict(faulted=fault.value,pending=pending.value,sequence=seq.value)
    def reject(state,bridge,data):
        before=len(bridge.rows);out=C.create_string_buffer(b'\xa5'*96,96);seq=C.c_uint64(0xfeedface)
        assert lib.hct_handle(state,data,len(data),out,96,C.byref(seq))<0
        assert len(bridge.rows)==before and out.raw==b'\xa5'*96 and seq.value==0xfeedface
    try:
        for case in [0,1]:
            bridge=Bridge(root,case);contexts.append(bridge);bridge.wait(work/f'MB_{case}_READY')
            backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size())
            dispatch=C.create_string_buffer(lib.hrd_size());state=C.create_string_buffer(lib.hct_size())
            assert lib.axm_init(backend,len(backend),701+case,128,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.axm_bind(backend,25000)==0 and len(bridge.rows)==26
            assert lib.hct_init(state,len(state),backend,service,len(service),dispatch,len(dispatch),103,202,1,0xc0000201,42000,10000)==0
            assert diagnostic(state)==dict(faulted=0,pending=0,sequence=0)
            atomic_bytes(work/f'C_START_{case}.ready',b'initialized C actor\n')
            sequence=1;ps=hre=faults=packed=ps_after_fault=0;events=[];post_fault_rejected=False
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
                    ps+=1;ps_after_fault+=int(faults>0)
                    row['ascii']=dict(address=address.value,value=value.value,reads=reads.value,replies=replies.value,device_functions_are_host_stubs=True)
                elif kind==2:
                    assert case==0 and length==96
                    out=C.create_string_buffer(b'\xa5'*96,96);capture=C.c_uint64(0xfeedface)
                    code=lib.hct_handle(state,payload,length,out,96,C.byref(capture));hre+=1;row['hct_code']=code
                    if hre==1:
                        assert code==96 and capture.value==1 and len(bridge.rows)==101 and not bridge.errors
                        assert rpc.WIRE.unpack(out.raw[32:])[8:12]==(0,0,0,3)
                        target=root/'events/PENDING_HRT_0.bin';atomic_bytes(target,out.raw);row['pending_hrt']=descriptor(target)
                        packed+=1;first_envelope=payload
                    else:
                        assert hre==2 and code<0 and out.raw==b'\xa5'*96 and capture.value==0xfeedface and len(bridge.rows)==calls_before
                        row['reason']='PENDING_HRT_NO_TX_COMPLETION_NEW_REQUEST_REJECTED'
                elif kind==3:
                    assert case==1 and length==0 and mask==1 and dropped>=1 and enqueued==4
                    assert lib.hct_external_fault(state)==0 and len(bridge.rows)==calls_before
                    assert diagnostic(state)==dict(faulted=1,pending=0,sequence=0)
                    faults+=1;assert first_envelope is not None
                    reject(state,bridge,first_envelope);post_fault_rejected=True
                else:raise AssertionError('unknown event kind')
                row.update(after=diagnostic(state),mailbox_callbacks_after=len(bridge.rows))
                ack=work/f'C_ACK_{case}_{sequence:06d}.hex';atomic_bytes(ack,f'{case:08x} {sequence:08x} {kind:08x} 00000001\n'.encode())
                row['ack']=descriptor(ack);events.append(row);sequence+=1
            assert ps==3 and not bridge.errors
            final=diagnostic(state)
            assert final==dict(faulted=1,pending=int(case==0),sequence=int(case==0))
            cases.append(dict(case=case,events=events,ps_consumers=ps,hre_events=hre,fault_notifications=faults,packed_hrt=packed,
                ps_after_fault=ps_after_fault,post_fault_rejected_without_io=post_fault_rejected,final=final,
                mailbox_requests=bridge.rows,mailbox_errors=bridge.errors,explicit_tx_completions=0))
        atomic_json(root/'LEGACY_CONTROL_NATIVE_QA.json',dict(schema='HELIX_LEGACY_CONTROL_NATIVE_QA_V1',status='PASS_FRESH_MODEL_EVENTS_TO_C_ACTOR',
            binary=descriptor(library),cases=cases,fresh_accepted_ps=6,router_fault_delivery='SAME_RUN_MODEL_EVENT_IPC_ACKNOWLEDGED',
            saved_callback_or_ps_replay=False,host_event_deadline_seconds=15,original_readreg_device_functions_are_host_stubs=True,
            actual_firmware_or_dma_integrated=False,physical_clock_or_25ms_qualified=False,hardware_accessed=False,rf_operations=0))
        print('PASS same-run C actor:6PS/2HRE/1pendingHRT/1routerfault;0TX completion')
    finally:atomic_bytes(work/'BRIDGE_EXIT',b'C actor complete or failed\n')


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
