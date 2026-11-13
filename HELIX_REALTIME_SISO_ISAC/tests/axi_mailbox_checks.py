"""Fresh C HRC->native backend->actual PS AXI fixture->AXT1->C reply.

Model clock freezes between file requests. Hooks have separate Host deadlines;
they are not physical MMIO primitives or a production25ms implementation.
"""
import ctypes as C
import os,sys,time
from pathlib import Path
from helix_isac.storage import atomic_json,atomic_bytes,descriptor
import register_rpc_checks as rpc

READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32))
WRITE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint64,C.POINTER(C.c_uint32))


class Bridge:
    def __init__(self,root,case):
        self.root=root;self.work=root/'work';self.case=case;self.sequence=0;self.cycles=0;self.bias=0
        self.rows=[];self.errors=[];self.submitted=False;self.injected=False
        self.now=rpc.NOW(lambda _:self.cycles//100+self.bias)
        self.read=READ(self._read);self.write=WRITE(self._write)

    def wait(self,path):
        deadline=time.monotonic()+10
        while not path.exists():
            if (self.work/'BRIDGE_EXIT').exists() or (self.root/'STOP_REQUEST.json').exists():raise InterruptedError('mailbox fixture stopped')
            if time.monotonic()>=deadline:raise TimeoutError(str(path))
            time.sleep(.0005)

    def access(self,kind,offset,value=0,strobe=15):
        self.sequence+=1;n=self.sequence;stem=f'MB_{self.case}_'
        path=self.work/f'{stem}REQUEST_{n:06d}.hex';temp=path.with_suffix('.staged')
        # Fixture IPC uses immutable link publication; no power-loss claim.
        payload=' '.join(f'{x:08x}' for x in [n,kind,offset,value,strobe,n%3,n%4])+'\n'
        with temp.open('x') as stream:stream.write(payload)
        os.link(temp,path);temp.unlink()
        ready=self.work/f'{stem}REPLY_{n:06d}.ready';self.wait(ready)
        reply=self.work/f'{stem}REPLY_{n:06d}.hex';fields=[int(x,16) for x in reply.read_text().split()]
        assert len(fields)==5 and fields[:2]==[n,offset]
        self.cycles=fields[4]
        self.rows.append(dict(sequence=n,kind=kind,offset=offset,value=value,strobe=strobe,
            request=descriptor(path),reply=descriptor(reply),response=fields[2],data=fields[3],cycles=fields[4]))
        return fields[3],fields[2]

    def _read(self,_,offset,deadline,data,response):
        try:
            if self.case==2 and offset==288 and not self.injected:
                self.access(3,0);self.injected=True
            d,r=self.access(1,offset)
            if self.case==6 and self.submitted and offset==8:
                d&=~4;self.injected=True;self.rows[-1]['hook_visible_data']=d
            data[0]=d;response[0]=r;return 0
        except BaseException as error:self.errors.append(repr(error));return -1

    def _write(self,_,offset,value,deadline,response):
        try:
            _,r=self.access(2,offset,value);response[0]=r
            if offset==32 and value==2:
                self.submitted=True
                if self.case==3:
                    self.injected=True;self.rows[-1]['hook_return_code']=-1;return -1 # Actual B deliberately hidden from C.
            if self.case==4 and offset==84:
                self.bias=1000000;self.injected=True;self.rows[-1]['model_clock_bias_us']=self.bias
            return 0
        except BaseException as error:self.errors.append(repr(error));return -1


def main(library,root):
    lib=C.CDLL(str(library));lib.axm_backend_size.restype=C.c_size_t;lib.hrc_service_size.restype=C.c_size_t
    lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
    lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
    lib.axm_clock.argtypes=[C.c_void_p];lib.axm_clock.restype=C.c_uint64
    lib.axm_exchange.argtypes=[C.c_void_p,*([C.c_uint32]*5),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    lib.axm_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*6)]
    lib.hrc_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64,rpc.NOW,rpc.IO,C.c_void_p]
    lib.hrc_handle.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t]
    clock=rpc.NOW(('axm_clock',lib));exchange=rpc.IO(('axm_exchange',lib))
    rows=[];contexts=[]
    def diagnostic(state):
        tag=C.c_uint64();sequence=C.c_uint64();fields=[C.c_uint32() for _ in range(4)];bank=(C.c_uint32*24)();calls=C.c_uint32()
        assert lib.axm_diagnostics(state,C.byref(tag),C.byref(sequence),*[C.byref(x) for x in fields[:4]],bank,C.byref(calls))==0
        return dict(tag=tag.value,view_sequence=sequence.value,faulted=fields[0].value,submit_attempted=fields[1].value,
            completion_seen=fields[2].value,words_read=fields[3].value,bank=list(bank),io_calls=calls.value)
    try:
        for case in range(7):
            bridge=Bridge(root,case);contexts.append(bridge);bridge.wait(bridge.work/f'MB_{case}_READY')
            backend=C.create_string_buffer(lib.axm_backend_size())
            assert lib.axm_init(backend,len(backend),100+case,8 if case==1 else 128,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.axm_bind(backend,25000)==0,(case,bridge.errors)
            service=C.create_string_buffer(lib.hrc_service_size())
            assert lib.hrc_init(service,len(service),100+case,202,clock,exchange,backend)==0
            if case==5:
                before=len(bridge.rows);other=C.create_string_buffer(lib.axm_backend_size())
                assert lib.axm_init(other,len(other),100+case,128,128,bridge.now,bridge.read,bridge.write,None)==0
                assert lib.axm_bind(other,25000)!=0
                assert all(row['kind']==1 for row in bridge.rows[before:])
                before=len(bridge.rows);assert lib.axm_bind(backend,25000)!=0 and len(bridge.rows)==before
                rows.append(dict(case=case,scope='NO_ADOPTION_OR_REBIND',diagnostics=diagnostic(backend),new_target_requests=0));continue
            cp=176|(144<<9)|(14<<18);bins=153|(1894<<12)
            operations=[(1,1,20,0,0x46434731,0),(2,1,0,cp,0,0),(2,1,4,bins,0,0),(2,1,8,1,0,0),
                (1,1,0,0,cp,0),(1,1,4,0,bins,0),(1,1,12,0,31,0),(1,2,0,0,0x31525852,0),
                (1,2,4,0,0x10000,0),(1,2,64,0,0,2)] if case==0 else [(1 if case==2 or case==6 else 2,3,0 if case==2 or case==6 else 16,0 if case==2 or case==6 else 42,0,0)]
            for transaction,(op,window,offset,value,expected,response) in enumerate(operations,1):
                start=len(bridge.rows);request=rpc.request(instance=100+case,op=op,window=window,offset=offset,value=value,
                    strobe=15 if op==2 else 0,transaction=transaction)
                output=C.create_string_buffer(64);assert lib.hrc_handle(service,request,64,output,64)==64
                reply=rpc.WIRE.unpack(output.raw);diag=diagnostic(backend)
                if case==0:
                    assert reply[8:12]==(expected,response,0,3),(transaction,reply,diag,bridge.errors)
                    assert diag['tag']==diag['view_sequence']==transaction and diag['completion_seen']==1
                else:
                    assert reply[10:12]==(6,1),(case,reply,diag,bridge.errors)
                    assert diag['faulted']==1
                    if case==4:assert not diag['submit_attempted'] and not bridge.submitted
                    else:assert diag['submit_attempted']
                    if case==1:assert diag['words_read']==24 and diag['bank'][2]==1 and not diag['completion_seen']
                    if case==2:assert diag['words_read']==24 and diag['bank'][2]==0 and not diag['completion_seen']
                    if case==6:assert diag['io_calls']==128 and diag['words_read']==0
                req=root/f'C_REQUEST_{case}_{transaction}.bin';rep=root/f'C_REPLY_{case}_{transaction}.bin'
                atomic_bytes(req,request);atomic_bytes(rep,output.raw)
                rows.append(dict(case=case,transaction=transaction,request=descriptor(req),reply=descriptor(rep),ps_first=start+1,
                    ps_last=len(bridge.rows),diagnostics=diag,scope='FRESH_C_HRC_TO_RTL_MAILBOX_AND_TARGET'))
            # Poisoned native context and HRC service must issue zero further I/O.
            before=len(bridge.rows);data=C.c_uint32(0xdeadbeef);response=C.c_uint32(0xfeedface)
            assert lib.axm_exchange(backend,1,3,0,0,0,25000,C.byref(data),C.byref(response))!=0
            assert (data.value,response.value)==(0xdeadbeef,0xfeedface) and len(bridge.rows)==before
            request=rpc.request(instance=100+case,transaction=len(operations)+1,op=1,window=3,offset=0,value=0,strobe=0)
            output=C.create_string_buffer(64);assert lib.hrc_handle(service,request,64,output,64)==64
            assert rpc.WIRE.unpack(output.raw)[10:12]==(8,0) and len(bridge.rows)==before
            if case in [1,2,3,6]:bridge.access(3,1,200)
            assert not bridge.errors,bridge.errors
        atomic_json(root/'NATIVE_MAILBOX_QA.json',dict(schema='HELIX_NATIVE_MAILBOX_QA_V1',status='PASS_FRESH_C_REQUEST_TO_RTL_COMPLETION',
            transactions=rows,bridges=[dict(case=b.case,requests=b.rows,errors=b.errors,injected=b.injected) for b in contexts],
            fresh_hrc_requests=15,actual_target_hrc_requests=10,fixture_clock='10ns_GATED_WHILE_FILE_IPC_IDLE',
            native_call_limit=128,hardware_accessed=False,rf_operations=0,new_device_mmio_calls=0,
            physical_mmio_hooks_integrated=False,host_wall_time_or_25ms_qualified=False,live_network_rpc_proven=False))
        print('PASS fresh C/mailbox transactions',15,'actual reference target',10)
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'end\n')


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
