"""Actual C snapshot backend -> new RTL CSR -> original digital MAC.

RX/MM2S/cache/clock hooks and AXM target replies are explicit substitutes.
The accepted HRT bytes, CSR AXI reads and MAC TERM belong to this execution.
"""
import ctypes as C
import os,sys,time
from pathlib import Path
from helix_isac.storage import atomic_bytes,atomic_json,descriptor
import test_dma_duplex as duplex

NOW=C.CFUNCTYPE(C.c_uint64,C.c_void_p)
READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint64,C.POINTER(C.c_uint32))
WRITE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint64)


def configure(lib):
    lib.hwe_size.restype=C.c_size_t
    lib.hwe_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,NOW,READ,WRITE,C.c_void_p]
    lib.hwe_bind.argtypes=[C.c_void_p,C.c_uint64]
    lib.hwe_begin.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint64]
    lib.hwe_poll.argtypes=[C.c_void_p,C.c_uint64,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64)]
    lib.hwe_ack.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64]
    lib.hwe_poison.argtypes=[C.c_void_p]
    lib.hwe_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64),C.POINTER(C.c_uint32)]


class WireBridge:
    def __init__(self,root,case):
        self.root=root;self.work=root/'work';self.case=case;self.serial=0;self.cycle=0;self.rows=[];self.errors=[]
        self.now=NOW(lambda _:self.cycle*64//10000) # 6.4ns model edge, not RF time
        self.read=READ(self._read);self.write=WRITE(self._write)
    def wait(self,p):
        deadline=time.monotonic()+15
        while not p.exists():
            if (self.work/'BRIDGE_EXIT').exists() or (self.root/'STOP_REQUEST.json').exists():raise InterruptedError('wire actor stop')
            if time.monotonic()>=deadline:raise TimeoutError(str(p))
            time.sleep(.0005)
    def access(self,kind,offset=0,value=0):
        self.serial+=1;n=self.serial
        request=self.work/f'WE_REQ_{self.case}_{n:06d}.hex'
        atomic_bytes(request,(' '.join(f'{v:08x}' for v in [n,kind,offset,value,15,n%3,n%4])+'\n').encode())
        self.wait(self.work/f'WE_REPLY_{self.case}_{n:06d}.ready')
        reply=self.work/f'WE_REPLY_{self.case}_{n:06d}.hex';fields=[int(x,16) for x in reply.read_text().split()]
        assert len(fields)==5 and fields[:2]==[n,offset]
        self.cycle=fields[4]
        self.rows.append(dict(serial=n,kind=kind,offset=offset,value=value,data=fields[3],response=fields[2],cycle=fields[4],request=descriptor(request),reply=descriptor(reply)))
        return fields[3],fields[2]
    def _read(self,_,offset,deadline,value):
        try:
            data,response=self.access(1,offset);value[0]=data;return 0 if response==0 else -1
        except BaseException as error:self.errors.append(repr(error));return -1
    def _write(self,_,offset,value,deadline):
        try:return 0 if self.access(2,offset,value)[1]==0 else -1
        except BaseException as error:self.errors.append(repr(error));return -1


def diagnostic(lib,state):
    fault=C.c_uint32();pending=C.c_uint32();delivered=C.c_uint32();retired=C.c_uint64();bank=(C.c_uint32*32)()
    assert lib.hwe_diagnostics(state,C.byref(fault),C.byref(pending),C.byref(delivered),C.byref(retired),bank)==0
    return dict(fault=fault.value,pending=pending.value,delivered=delivered.value,retired=retired.value,bank=list(bank))


def main(root):
    os.environ['HELIX_DMA_DUPLEX_TEST_ROOT']=str(root)
    duplex.DmaDuplexTests.setUpClass();lib=duplex.DmaDuplexTests.lib;configure(lib)
    cases=[];contexts=[]
    try:
        for case in range(3):
            test=duplex.DmaDuplexTests();f,s,p=test.fixture();bridge=WireBridge(root,case);contexts.append(bridge)
            bridge.wait(bridge.work/f'WE_READY_{case}')
            source=C.create_string_buffer(lib.hwe_size())
            assert lib.hwe_init(source,len(source),777,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.hwe_bind(source,1000000)==0
            assert test.request(f,s,p)==0 and p[1][0]==p[5] and not p[2]
            packed=C.string_at(lib.hdd_buffer(f,1),96);assert packed==p[4]
            capture=lib.hdd_info(f,7);assert capture==1
            assert lib.hwe_begin(source,packed,len(packed),1000000)==0
            target=root/f'FRESH_HRT_{case}.bin';atomic_bytes(target,packed)
            atomic_bytes(bridge.work/f'WE_HRT_{case}.hex',''.join(f'{int.from_bytes(packed[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
            assert bridge.access(3)==(0 if case==2 else 1,0)
            life=C.c_uint64(0xfeedface);seq=C.c_uint64(0xfeedface)
            before=None
            if case<2:
                # Explicit MM2S substitute after LAST acceptance. The bad last
                # beat in case2 is fenced, so it receives no fake DMA IOC.
                assert test.tx_dma_done(f,s)==0 and test.info(f,4,11)==(0,1)
                assert lib.hwe_poll(source,1000000,C.byref(life),C.byref(seq))==0
                assert (life.value,seq.value)==(0xfeedface,0xfeedface)
                before=diagnostic(lib,source);assert before['bank'][2]==19 and before['bank'][5]==12 and before['bank'][24]==0
                assert test.info(f,4,11)==(0,1)
                bridge.access(4)
            code=lib.hwe_poll(source,1000000,C.byref(life),C.byref(seq))
            if case==0:
                for _ in range(8):
                    if code!=0:break
                    code=lib.hwe_poll(source,1000000,C.byref(life),C.byref(seq))
                assert code==1 and (life.value,seq.value)==(777,1)
                assert lib.hds_wire_event(s,life.value,seq.value,1)==0 and lib.hds_step(s)==1
                assert test.info(f,4,5,10,11)==(1,0,0,0)
                assert lib.hwe_ack(source,1,1000000)==0
                final=diagnostic(lib,source);assert (final['fault'],final['pending'],final['delivered'],final['retired'])==(0,0,0,1)
            else:
                assert code<0 and (life.value,seq.value)==(0xfeedface,0xfeedface)
                assert lib.hds_stop(s)<0;test.assert_fault_locked(f,s)
                count=len(bridge.rows);assert lib.hwe_poll(source,1000000,C.byref(life),C.byref(seq))<0
                assert lib.hwe_begin(source,packed,len(packed),1000000)<0 and len(bridge.rows)==count
                final=diagnostic(lib,source);assert (final['fault'],final['pending'],final['delivered'],final['retired'])==(1,1,0,0)
            assert not bridge.errors
            bridge.access(5)
            cases.append(dict(case=case,packed=descriptor(target),sequence=capture,early=before,final=final,source_rows=bridge.rows,
                supervisor=dict(completed=lib.hdd_info(f,4),failed_pending=lib.hdd_info(f,5),hct_fault=lib.hdd_info(f,10),hct_pending=lib.hdd_info(f,11)),
                saved_axi_callback_count=p[1][0],actual_mac_fault_injection='BAD_FRAME_AT_ACTUAL_XGMII_TERM' if case==1 else 'ONE_BIT_LAST_PAYLOAD_OFFER' if case==2 else None,
                dma_ioc_substitute_provided=case<2))
            test.doCleanups()
        atomic_json(root/'WIRE_EVENT_NATIVE_QA.json',dict(schema='HELIX_WIRE_EVENT_NATIVE_QA_V1',status='PASS_FRESH_C_CSR_TO_SAME_MAC_HRT_EVENT',cases=cases,
            accepted_wire_events=1,expected_faults=2,rx_mm2s_cache_and_clock_are_host_fakes=True,axi_target_responses_are_saved_replay=True,
            csr_axi_reads_and_hrt_mac_events_are_same_run=True,hardware_accessed=False,rf_operations=0,physical_25ms_or_rf_stop_qualified=False))
        print('PASS exact96-byte CSR/C/MAC: one completion, one same-TERM fault, one bad payload fenced before LAST')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'wire actor ended\n')


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
