"""Fresh original RX/HRE -> HDS -> real AXM -> HWE/original MAC.

RX/TX DMA completion and cache callbacks remain explicit Host fakes. No saved
request, mailbox response, or expected HRT is used to drive this execution.
"""
import ctypes as C
import os
from pathlib import Path
import sys
import time
from helix_isac.storage import atomic_bytes,atomic_json,descriptor
from helix_isac.transport.control_rx_ingress import frame,xgmii
from axi_mailbox_checks import READ,WRITE
from wire_event_checks import WireBridge,configure,diagnostic
import register_rpc_checks as rpc
import test_dma_duplex as duplex


class IslandBridge(WireBridge):
    def __init__(self,root,case,lib):
        super().__init__(root,case);self.lib=lib;self.fixture=None
        self.axm_read=READ(self._axm_read);self.axm_write=WRITE(self._axm_write)
    def access(self,kind,offset=0,value=0):
        trace=[] if self.fixture is None else duplex.DmaDuplexTests().trace(self.fixture)
        owner=None if self.fixture is None else [self.lib.hdd_info(self.fixture,i) for i in [1,4,11]]
        ack=None
        if (kind,offset,value)==(2,32,5):ack=[self.lib.hdd_info(self.fixture,i) for i in [1,4,11]]
        self.serial+=1;n=self.serial
        request=self.work/f'WE_REQ_{self.case}_{n:06d}.hex'
        temporary=request.with_suffix('.pending')
        data=(' '.join(f'{v:08x}' for v in [n,kind,offset,value,15,n%3,n%4])+'\n').encode()
        with temporary.open('xb') as stream:stream.write(data)
        os.replace(temporary,request) # Atomic model publication; no per-request fsync.
        self.wait(self.work/f'WE_REPLY_{self.case}_{n:06d}.ready')
        reply=self.work/f'WE_REPLY_{self.case}_{n:06d}.hex';fields=[int(x,16) for x in reply.read_text().split()]
        assert len(fields)==5 and fields[:2]==[n,offset]
        self.cycle=fields[4]
        self.rows.append(dict(serial=n,kind=kind,offset=offset,value=value,data=fields[3],response=fields[2],cycle=fields[4],request=descriptor(request),reply=descriptor(reply)))
        result=(fields[3],fields[2])
        self.rows[-1].update(space='AXM' if kind in [8,9] else 'HWE' if kind in [1,2] else 'FIXTURE',
            owner_state_before_access=owner,trace_capacity=256,trace_saturated=len(trace)==256,tx_cache_prepare_seen=21 in trace,dma_start_seen=22 in trace,
            tx_cache_prepare_count=trace.count(21),dma_start_count=trace.count(22),rx_start_count=trace.count(12),ack_owner_state=ack)
        return result
    def _axm_read(self,_,offset,deadline,data,response):
        try:data[0],response[0]=self.access(8,offset);return 0
        except BaseException as error:self.errors.append(repr(error));return -1
    def _axm_write(self,_,offset,value,deadline,response):
        try:_,response[0]=self.access(9,offset,value);return 0
        except BaseException as error:self.errors.append(repr(error));return -1


def backend_diagnostic(lib,state):
    tag=C.c_uint64();view=C.c_uint64();values=[C.c_uint32() for _ in range(5)];bank=(C.c_uint32*24)()
    assert lib.axm_diagnostics(state,C.byref(tag),C.byref(view),*[C.byref(x) for x in values[:4]],bank,C.byref(values[4]))==0
    return dict(tag=tag.value,view=view.value,fault=values[0].value,attempted=values[1].value,
        completion_seen=values[2].value,words_read=values[3].value,calls=values[4].value,bank=list(bank))


def main(root):
    os.environ['HELIX_DMA_DUPLEX_TEST_ROOT']=str(root)
    duplex.DmaDuplexTests.setUpClass();lib=duplex.DmaDuplexTests.lib;configure(lib)
    assert duplex.DmaDuplexTests.control_replay is None
    lib.hds_attach_hwe.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64]
    lib.axm_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*6)]
    cases=[];contexts=[];cp=176|(144<<9)|(14<<18);bins=153|(1894<<12)
    try:
        for case in range(5):
            test=duplex.DmaDuplexTests();bridge=IslandBridge(root,case,lib);contexts.append(bridge)
            bridge.wait(bridge.work/f'WE_READY_{case}')
            storage=C.create_string_buffer(lib.hdd_size()+63);f=(C.addressof(storage)+63)&~63;bridge.fixture=f
            assert lib.hdd_init(f,None,0,25000)==0;s=lib.hdd_object(f,2)
            backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size())
            dispatch=C.create_string_buffer(lib.hrd_size());transaction=C.create_string_buffer(lib.hct_size())
            assert lib.axm_init(backend,len(backend),100+case,128,128,bridge.now,bridge.axm_read,bridge.axm_write,None)==0
            assert lib.axm_bind(backend,bridge.cycle*64//10000+25000)==0
            assert lib.hct_init(transaction,len(transaction),backend,service,len(service),dispatch,len(dispatch),100+case,202,1,0xc0000201,42000,10000)==0
            assert lib.hds_init(s,lib.hdd_object(f,0),lib.hdd_object(f,1),transaction,bridge.now,None,25000)==0
            source=C.create_string_buffer(lib.hwe_size())
            assert lib.hwe_init(source,len(source),777,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.hwe_bind(source,bridge.cycle*64//10000+25000)==0
            assert lib.hds_attach_hwe(s,source,bridge.cycle*64//10000+25000)==0
            bank_expected=[0]*32
            bank_expected[:10]=[0x49535131,0x10020,3,0,0x404,0x99aabbcc,1,0,77,0]
            bank_expected[10:12]=[None,None];bank_expected[12:20]=[1,0]*4;bank_expected[21:23]=[15,1]
            operations=[(1,1,20,0,0x46434731),(2,1,0,cp,0),(2,1,4,bins,0),(2,1,8,1,0),
                (1,1,0,0,cp),(1,1,12,0,31),(1,2,0,0,0x31525852),(1,2,4,0,0x10000),
                (1,3,0,0,0x49535152),(1,3,4,0,0x10000),
                (2,3,0x18,0x404,0),(2,3,0x1c,0x99aabbcc,0),(2,3,0x20,3,0),
                (2,3,0x10,77,0),(2,3,0x14,0,0),(2,3,0x20,4,0),
                *[(1,3,0x100+i*4,0,expected) for i,expected in enumerate(bank_expected)],
                (2,3,0x10,77,0),(2,3,0x14,0,0),(2,3,0x20,5,0)] if case==0 else [
                    (1,2,64,0,0) if case==2 else (2,1,0,cp,0) if case==4 else (1,1,20,0,0x46434731)]
            jobs=[]
            for job,(op,window,offset,value,expected) in enumerate(operations,1):
                if case==0 and job==14:bridge.access(12)
                started=time.monotonic_ns();first=len(bridge.rows)
                request=rpc.request(instance=100+case,session=202,transaction=job,op=op,window=window,offset=offset,value=value,strobe=15 if op==2 else 0)
                wire=frame(request,kind='WRONG_SOURCE_IP' if case==1 else 'VALID',identification=job)
                words=xgmii(wire)
                request_path=root/f'fresh/HRC_{case}_{job}.bin';frame_path=root/f'fresh/ETHERNET_{case}_{job}.bin'
                atomic_bytes(request_path,request);atomic_bytes(frame_path,wire)
                rx_words=bridge.work/f'JOINT_RX_{case}_{job}.hex'
                atomic_bytes(rx_words,''.join(f'{ctrl:02x}{data:016x}\n' for data,ctrl in words).encode())
                assert lib.hds_arm(s)==0
                emitted,response=bridge.access(6,job,len(words));assert response==0
                hre_file=bridge.work/f'JOINT_HRE_{case}_{job}.hex'
                envelope=b''.join(int(x,16).to_bytes(8,'little') for x in hre_file.read_text().split())
                row=dict(case=case,job=job,request=descriptor(request_path),ethernet=descriptor(frame_path),
                    rx_words=descriptor(rx_words),actual_hre_words=descriptor(hre_file),first_row=first+1)
                if case==1:
                    assert emitted==0 and envelope==b''
                    before=len(bridge.rows);assert lib.hds_step(s)==0 and len(bridge.rows)==before
                    assert lib.hds_stop(s)<0;test.assert_fault_locked(f,s,failed=0)
                    row.update(hre_received=False,control_dispatched=False,wire_reply=False,fault='ACTUAL_RX_GUARD_PEER_REJECTION')
                else:
                    assert emitted==12 and len(envelope)==96 and envelope[:8]==b'HRE1\x01\x00\x01\x00' and envelope[32:]==request
                    assert int.from_bytes(envelope[8:16],'little')==job
                    env_path=root/f'fresh/HRE_{case}_{job}.bin';atomic_bytes(env_path,envelope)
                    rxbuf=lib.hdd_buffer(f,0);C.memset(rxbuf,0xa5,512);C.memmove(rxbuf,envelope,96)
                    assert C.string_at(rxbuf,96)==envelope
                    lib.hdd_completion(f,0,5,95 if case==3 else 96)
                    axm_before=sum(r['kind'] in [8,9] for r in bridge.rows)
                    code=lib.hds_step(s)
                    if case==3:
                        assert code<0 and sum(r['kind'] in [8,9] for r in bridge.rows)==axm_before
                        test.assert_fault_locked(f,s,failed=0)
                        row.update(hre_received=True,envelope=descriptor(env_path),rx_reported_length=95,
                            control_dispatched=False,wire_reply=False,fault='FAKE_DMA_SHORT_LENGTH_BEFORE_BACKEND')
                    else:
                        assert code==0
                        packed=C.string_at(lib.hdd_buffer(f,1),96);hra=rpc.WIRE.unpack(packed[32:]);diag=backend_diagnostic(lib,backend)
                        assert packed[:8]==b'HRT1\x01\x00\x01\x00' and int.from_bytes(packed[8:16],'little')==job
                        assert hra[2:8]==rpc.WIRE.unpack(request)[2:8] and hra[9:12]==(2 if case==2 else 0,0,3)
                        assert hra[8]==diag['bank'][16]
                        if expected is not None:assert hra[8]==expected
                        assert (diag['tag'],diag['view'],diag['completion_seen'])==(job,job,1)
                        packed_path=root/f'fresh/HRT_{case}_{job}.bin';atomic_bytes(packed_path,packed)
                        atomic_bytes(bridge.work/f'JOINT_HRT_{case}_{job}.hex',''.join(f'{int.from_bytes(packed[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
                        bridge.access(3,job)
                        if case==4:
                            assert lib.hds_step(s)<0;test.assert_fault_locked(f,s)
                        else:
                            for _ in range(8):
                                assert lib.hds_step(s)==0
                                if diagnostic(lib,source)['delivered']:break
                            assert diagnostic(lib,source)['delivered']==1 and lib.hdd_info(f,11)==1
                            lib.hdd_completion(f,1,5,0);code=lib.hds_step(s)
                            if case==2:
                                assert code<0;test.assert_fault_locked(f,s,completed=1,failed=0)
                            else:assert code==1
                            assert diagnostic(lib,source)['retired']==job
                        row.update(hre_received=True,envelope=descriptor(env_path),rx_reported_length=96,control_dispatched=True,
                            packed=descriptor(packed_path),backend=diag,hra_data=hra[8],hra_axi=hra[9],hra_status=hra[10],hra_effects=hra[11],expected_data=expected,observation_only_data=expected is None,
                            wire_reply=case!=4,dma_ioc_substitute_provided=case!=4,event_observed_before_ioc=case!=4,
                            successful_control=case==0,fault='ACTUAL_RRESP2_ERROR_REPLY_RETIRED_THEN_SERVICE_FAULT' if case==2 else 'LAST_PAYLOAD_BIT_FENCED_AFTER_TARGET_WRITE' if case==4 else None)
                row.update(last_row=len(bridge.rows),host_wall_elapsed_us=(time.monotonic_ns()-started)//1000)
                jobs.append(row)
            assert not bridge.errors
            if case!=0:
                before=len(bridge.rows);self_trace=test.trace(f)
                assert lib.hds_arm(s)<0 and lib.hds_step(s)<0 and len(bridge.rows)==before and test.trace(f)==self_trace
            bridge.access(5)
            cases.append(dict(case=case,jobs=jobs,source_rows=bridge.rows,backend_final=backend_diagnostic(lib,backend),source_final=diagnostic(lib,source),
                supervisor=dict(completed=lib.hdd_info(f,4),failed_pending=lib.hdd_info(f,5),hct_fault=lib.hdd_info(f,10),hct_pending=lib.hdd_info(f,11))))
        atomic_json(root/'TRANSACTION_OBSERVED_NATIVE_QA.json',dict(status='PASS_FRESH_RX_HRE_HDS_REAL_AXM_HWE_MAC_RETIRE_ACK',cases=cases,
            fresh_hrc_requests=55,actual_hre_received=54,actual_axm_transactions=53,successful_control_transactions=51,
            transmitted_error_replies=1,wire_control_replies=52,saved_requests_used=False,saved_axi_responses_used=False,
            current_c_binary_retained=True,rx_tx_dma_cache_are_fakes=True,model_request_atomic_rename=True,per_model_request_fsync=False,model_request_power_loss_qualified=False,clock_is_shared_gated_model=True,
            actual_mmio_irq_or_firmware_integrated=False,physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
        print('PASS PS/island/RX/HDS/HWE/MAC:55requests/54HRE/53AXM/51successful+1error/52FCS; retained C and owner-state evidence')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'joint actor ended\n')


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
