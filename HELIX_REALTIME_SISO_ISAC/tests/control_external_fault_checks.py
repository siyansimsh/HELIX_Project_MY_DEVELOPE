"""Execute new C fault API against pinned saved RTL mailbox responses only."""
import ctypes as C
from pathlib import Path
import sys
from helix_isac.storage import checked,load,atomic_json,descriptor

NOW=C.CFUNCTYPE(C.c_uint64,C.c_void_p)
READ=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32))
WRITE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint64,C.POINTER(C.c_uint32))


class Actor:
    def __init__(self,lib,tape,envelope,inject=None):
        self.lib=lib;self.tape=tape;self.envelope=envelope;self.inject=inject
        self.position=0;self.cycles=0;self.errors=[];self.fault_calls=[]
        self.backend=C.create_string_buffer(lib.axm_backend_size())
        self.service=C.create_string_buffer(lib.hrc_service_size())
        self.dispatch=C.create_string_buffer(lib.hrd_size())
        self.state=C.create_string_buffer(lib.hct_size())
        self.now=NOW(lambda _:self.cycles//100)
        self.read=READ(self._read);self.write=WRITE(self._write)
        assert lib.axm_init(self.backend,len(self.backend),103,128,128,self.now,self.read,self.write,None)==0
        assert lib.axm_bind(self.backend,25000)==0
        assert self.position==26
        assert lib.hct_init(self.state,len(self.state),self.backend,self.service,len(self.service),
                            self.dispatch,len(self.dispatch),103,202,1,0xc0000201,42000,10000)==0

    def _take(self,kind,offset,value=0):
        row=self.tape[self.position]
        assert (row['kind'],row['offset'])==(kind,offset)
        if kind==2:assert row['value']==value
        self.position+=1;self.cycles=row['cycles']
        if self.position-27==self.inject:
            before=self.position;code=self.lib.hct_external_fault(self.state)
            assert code==0 and self.position==before
            self.fault_calls.append(dict(callback_index=self.inject,position=before,diagnostic=self.diagnostic()))
        return row

    def _read(self,_,offset,deadline,data,response):
        try:
            row=self._take(1,offset);data[0]=row['data'];response[0]=row['response'];return 0
        except BaseException as error:self.errors.append(repr(error));return -1

    def _write(self,_,offset,value,deadline,response):
        try:
            row=self._take(2,offset,value);response[0]=row['response'];return 0
        except BaseException as error:self.errors.append(repr(error));return -1

    def diagnostic(self):
        fault=C.c_uint32();pending=C.c_uint32();sequence=C.c_uint64()
        assert self.lib.hct_diagnostics(self.state,C.byref(fault),C.byref(pending),C.byref(sequence))==0
        return dict(faulted=fault.value,pending=pending.value,sequence=sequence.value)

    def backend_diagnostic(self):
        tag=C.c_uint64();view=C.c_uint64();fields=[C.c_uint32() for _ in range(4)]
        bank=(C.c_uint32*24)();calls=C.c_uint32()
        assert self.lib.axm_diagnostics(self.backend,C.byref(tag),C.byref(view),*[C.byref(x) for x in fields],bank,C.byref(calls))==0
        return dict(tag=tag.value,view=view.value,faulted=fields[0].value,attempted=fields[1].value,
                    completed=fields[2].value,words=fields[3].value,bank=list(bank),calls=calls.value)

    def handle(self,accepted):
        out=C.create_string_buffer(b'\xa5'*96,96);sequence=C.c_uint64(0xfeedface)
        code=self.lib.hct_handle(self.state,self.envelope,len(self.envelope),out,96,C.byref(sequence))
        assert not self.errors,self.errors
        if accepted:assert code==96 and sequence.value==1
        else:assert code<0 and out.raw==b'\xa5'*96 and sequence.value==0xfeedface
        return out.raw

    def notify(self):
        before=self.position
        assert self.lib.hct_external_fault(self.state)==0
        assert before==self.position

    def reject_without_io(self):
        before=self.position;diagnostic=self.backend_diagnostic()
        self.handle(False)
        assert self.position==before and diagnostic==self.backend_diagnostic()

    def reject_reinitialization(self):
        before=self.position
        other=C.create_string_buffer(self.lib.hct_size());service=C.create_string_buffer(self.lib.hrc_service_size());dispatch=C.create_string_buffer(self.lib.hrd_size())
        assert self.lib.hct_init(other,len(other),self.backend,service,len(service),dispatch,len(dispatch),103,202,1,0xc0000201,42000,10000)<0
        assert self.position==before


def main(library,root):
    binding=load(root/'INPUT.json');qa=load(checked(binding['saved_native_qa']))
    transaction=next(row for row in qa['transactions'] if row['case']==3)
    bridge=next(row for row in qa['bridges'] if row['case']==3)
    # Remove the saved ingress command: this new run directly supplies the saved
    # HRE. It executes no RTL, DMA, target MMIO or newly received network data.
    tape=[row for row in bridge['requests'] if row['kind'] in [1,2]]
    assert len(tape)==101 and len(bridge['requests'])==102
    for row in tape:checked(row['request']);checked(row['reply'])
    envelope=checked(transaction['envelope']).read_bytes();packed=checked(transaction['packed']).read_bytes()
    assert len(envelope)==len(packed)==96
    lib=C.CDLL(str(library))
    for name in ['hct_size','hrc_service_size','hrd_size','axm_backend_size']:getattr(lib,name).restype=C.c_size_t
    lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,NOW,READ,WRITE,C.c_void_p]
    lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
    lib.hct_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,
                          C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]
    lib.hct_handle.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.POINTER(C.c_uint64)]
    lib.hct_tx_complete.argtypes=[C.c_void_p,C.c_uint64,C.c_int]
    lib.hct_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)]
    lib.axm_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*6)]
    lib.hct_external_fault.argtypes=[C.c_void_p]
    assert lib.hct_external_fault(None)==-1
    zero=C.create_string_buffer(lib.hct_size());before=zero.raw
    assert lib.hct_external_fault(zero)==-1 and zero.raw==before
    rows=[]
    for scenario in ['idle','pending','completed','failed_tx']:
        actor=Actor(lib,tape,envelope)
        if scenario!='idle':assert actor.handle(True)==packed and actor.position==101
        if scenario=='completed':assert lib.hct_tx_complete(actor.state,1,1)==0
        before=actor.diagnostic();actor.notify();actor.notify();notified=actor.diagnostic()
        assert notified==dict(before,faulted=1)
        actor.reject_without_io()
        stale=None;exact=None
        if scenario in ['pending','failed_tx']:
            stale=lib.hct_tx_complete(actor.state,2,1)
            assert stale==-1 and actor.diagnostic()==notified
            exact=lib.hct_tx_complete(actor.state,1,0 if scenario=='failed_tx' else 1)
            assert exact==(-1 if scenario=='failed_tx' else 0)
            assert actor.diagnostic()==dict(faulted=1,pending=0,sequence=1)
            assert lib.hct_tx_complete(actor.state,1,1)==-1
            actor.reject_without_io()
        if scenario!='idle':actor.reject_reinitialization()
        rows.append(dict(scenario=scenario,before=before,after_notification=notified,final=actor.diagnostic(),
                         callbacks=actor.position,stale_completion=stale,exact_completion=exact,
                         replayed_backend=actor.backend_diagnostic()))
    injections=[]
    # Every one of the saved transaction's 75 AXM callbacks, including before
    # submit and after completion. Hook return still follows the pinned tape.
    for index in range(75):
        actor=Actor(lib,tape,envelope,inject=index);actor.handle(False)
        assert actor.position==101 and len(actor.fault_calls)==1
        assert actor.diagnostic()==dict(faulted=1,pending=0,sequence=0)
        backend=actor.backend_diagnostic()
        assert (backend['tag'],backend['view'],backend['completed'],backend['words'])==(1,1,1,24)
        assert backend['bank']==transaction['backend']['bank']
        actor.reject_without_io();actor.reject_reinitialization()
        injections.append(dict(callback_index=index,notification=actor.fault_calls[0],final=actor.diagnostic(),
                               replayed_backend=backend,total_callbacks=actor.position))
    atomic_json(root/'EXTERNAL_FAULT_QA.json',dict(schema='HELIX_EXTERNAL_FAULT_QA_V1',
        status='PASS_C_ACTOR_FAULT_SAVED_MAILBOX_REPLAY',input=descriptor(root/'INPUT.json'),binary=descriptor(library),
        idle_pending_completed_failed_tx=rows,reentrant_callback_faults=injections,
        new_c_actor_instances=79,saved_transaction_callback_count=75,saved_bootstrap_callback_count=26,
        replayed_callbacks=sum(r['callbacks']for r in rows)+sum(r['total_callbacks']for r in injections),
        invalid_pointer_checks=['NULL','ZERO_INITIALIZED_STORAGE'],
        output_preserved_on_rejection=True,pending_identity_preserved=True,no_post_fault_reexecution=True,
        cannot_preempt_inflight_backend=True,actual_router_fault_delivery_bound=False,
        interrupt_or_thread_safe=False,new_rtl_runs=0,new_target_writes=0,hardware_accessed=False,rf_operations=0,
        actual_firmware_or_dma_integrated=False,physical_25ms_qualified=False))
    print('PASS 79 C actors; 75 callback fault positions; saved mailbox replay only')


if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
