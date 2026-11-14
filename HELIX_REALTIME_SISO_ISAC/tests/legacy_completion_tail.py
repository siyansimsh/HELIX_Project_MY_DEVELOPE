"""Fresh LWE CSR callbacks in the common-clock single-DMA full-top actor."""
from pathlib import Path
import ctypes as C
from helix_isac.storage import load,checked,descriptor,atomic_json
from wire_event_checks import NOW,READ,WRITE


class LegacyWireSource:
    def __init__(self,root,bridge):
        self.root=root;self.bridge=bridge;self.rows=[];self.bank=[];self.bank_before_ack=None;self.first=0
        pin=load(root/'LWE_NATIVE_INPUT.json')['binary'];self.pin=pin;self.lib=lib=C.CDLL(str(checked(pin)))
        lib.hle_size.restype=C.c_size_t
        lib.hle_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,NOW,READ,WRITE,C.c_void_p]
        lib.hle_bind.argtypes=[C.c_void_p,C.c_uint64]
        lib.hle_begin.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_void_p,C.c_size_t,C.c_uint64]
        lib.hle_poll.argtypes=[C.c_void_p,C.c_uint64,*([C.POINTER(C.c_uint64)]*3)]
        lib.hle_ack.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64]
        lib.hle_diagnostics.argtypes=[C.c_void_p,*([C.POINTER(C.c_uint32)]*3),C.POINTER(C.c_uint64),C.POINTER(C.c_uint32)]
        self.state=C.create_string_buffer(lib.hle_size());self.read=READ(self._read);self.write=WRITE(self._write)
        assert lib.hle_init(self.state,len(self.state),777,128,bridge.now,self.read,self.write,None)==0
    def deadline(self):return self.bridge.cycle*64//10000+25000
    def _read(self,_,offset,deadline,data):
        try:
            value,response=self.bridge.access(42,offset);assert response==0;data[0]=value;return 0
        except BaseException as error:self.bridge.errors.append(repr(error));return -1
    def _write(self,_,offset,value,deadline):
        try:_,response=self.bridge.access(43,offset,value);assert response==0;return 0
        except BaseException as error:self.bridge.errors.append(repr(error));return -1
    def bind(self):assert self.lib.hle_bind(self.state,self.deadline())==0
    def begin(self,ticket,tx,payload):
        self.first=len(self.bridge.rows);self.ticket=ticket;self.tx=tx
        assert self.lib.hle_begin(self.state,ticket,tx,payload,len(payload),self.deadline())==0
    def diagnostic(self):
        f=C.c_uint32();p=C.c_uint32();d=C.c_uint32();r=C.c_uint64();bank=(C.c_uint32*32)()
        assert self.lib.hle_diagnostics(self.state,C.byref(f),C.byref(p),C.byref(d),C.byref(r),bank)==0
        return dict(fault=f.value,pending=p.value,delivered=d.value,retired=r.value,bank=list(bank))
    def complete(self,ticket,tx):
        life=C.c_uint64();rx=C.c_uint64();seq=C.c_uint64()
        for _ in range(8):
            code=self.lib.hle_poll(self.state,self.deadline(),C.byref(life),C.byref(rx),C.byref(seq));assert code>=0
            if code:break
        assert code==1 and (life.value,rx.value,seq.value)==(777,ticket,tx)
        self.bank_before_ack=self.diagnostic();assert self.bank_before_ack['retired']==0 and self.bank_before_ack['delivered']==1
    def ack(self,ticket,tx):
        assert self.lib.hle_ack(self.state,ticket,tx,self.deadline())==0
        final=self.diagnostic();assert final['fault']==final['pending']==final['delivered']==0 and final['retired']==1
        segment=self.bridge.rows[self.first:]
        readbacks=[v for v in segment if v['kind']==42 and 96<=v['offset']<=112]
        assert [v['offset'] for v in readbacks]==[96,100,104,108,112]
        assert all(not v['tx_started'] and v['serial']<next(row['serial'] for row in segment if row['kind']==18) for v in readbacks)
        ack=[v for v in segment if (v['kind'],v['offset'],v['value'])==(43,32,5)]
        assert len(ack)==1 and ack[0]['dispatcher_phase']==1 and self.bridge.lib.hpr_host_info(self.bridge.adapter,10)==6
        atomic_json(self.root/'LEGACY_WIRE_C_QA.json',dict(status='PASS_FRESH_LWE_ORIGIN_TICKET_BANK_BEFORE_HPR_ACK',binary=self.pin,ticket=ticket,tx_sequence=tx,
            bank_before_ack=self.bank_before_ack,source_final=final,source_rows=segment,immutable_commit_reads=readbacks,
            actual_csr_bfm=True,actual_mac_owner_counter=True,timestamps_used_to_join=False,physical_mmio_or_gic=False,hardware_accessed=False))
