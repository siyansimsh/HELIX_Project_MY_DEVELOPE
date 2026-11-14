"""One HSC actor; fresh PBM1/LWE/PFS, model S2MM error, no storage reuse."""
import ctypes as C,zlib
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.transport.shared_control_rx import udp_body
from helix_isac.transport.control_rx_ingress import xgmii
from ssb_burst_checks import BurstActor

class BulkFaultActor(BurstActor):
    def __init__(self,*args):
        super().__init__(*args);actor=self
        class Events(list):
            def append(self,item):
                if item=='loader_abort':actor.abort_owner_state=actor.info(0,1,2)
                super().append(item)
        self.events=Events();self.abort_owner_state=None
        self.ctl.hsc_poll_stop.argtypes=[C.c_void_p,C.c_uint64];self.ctl.hsc_stop.argtypes=[C.c_void_p]
    def retire_ascii(self,value):
        lib=self.actor_lib;assert self.info(2)==[3] and C.string_at(lib.hmp_buffer(self.bridge.fixture,1),4)==value.to_bytes(4,'little')
        self.bridge.tx_started=True;assert self.bridge.access(67,0,value)[1]==0;lib.hmp_completion(self.bridge.fixture,1,5,0)
        for _ in range(16):
            code=self.step();assert code>=0
            if code:break
        assert code==1;return self.bridge.legacy_before_ack
    def partial_wire(self):
        self.wire_serial+=1;n=self.wire_serial;body=udp_body(self.data,10000).ljust(60,b'\0');raw=body+zlib.crc32(body).to_bytes(4,'little');words=xgmii(raw)
        pin=self.root/'fresh/PARTIAL_BULK_WIRE.bin';atomic_bytes(pin,raw)
        atomic_bytes(self.bridge.work/f'BULK_WIRE_{n}.hex',''.join(f'{c:02x}{d:016x}\n' for d,c in words).encode());return n,descriptor(pin)
    def run_tail(self):
        cfg=load(self.root/'BULK_FAULT_INPUT.json');case=cfg['case'];first=len(self.bridge.rows);dma=[];wire=[];capacity=(len(self.data)+63)//64*64
        C.memset(self.buffer,0xa5,capacity);assert self.info(4,7,8,9)==[1,2,1,1]
        assert self.arm()==0;command=f'loadSSB {len(self.data)} \n'.encode();wire.append(self.send(command));payload,pin=self.received(2);dma.append(pin);assert payload==command
        self.bridge.pending_kind=1;self.bridge.tx_started=False;assert self.step()==0 and self.controller_diagnostics()[0]['phase']==3
        ack=self.retire_ascii(16);assert ack['bank'][10]==16 and self.controller_diagnostics()[0]['phase']==4 and self.info(8)==[2]
        assert self.step()==0 and self.info(0,8)==[2,3]
        if case==6:
            wire.append(self.send(self.data[:8192]));payload,pin=self.received(3);dma.append(pin);assert payload==self.data[:8192] and self.step()==0
            assert self.controller_diagnostics()[1]['received']==8192 and self.step()==0 and self.info(0,8)==[2,4]
            self.actor_lib.hmp_completion(self.bridge.fixture,0,2,0)
        elif case==4:
            assert self.bridge.access(70)[1]==0;wire.append(self.send(self.data))
        elif case==5:wire.append(self.send(b'B'*24))
        elif case==0:
            n,pin=self.partial_wire();wire.append(pin);assert self.bridge.access(69,case,n)[1]==0
        else:assert self.bridge.access(69,case)[1]==0
        if case in [4,5]:assert self.bridge.access(76)[1]==0
        before_poll=len(self.bridge.rows);assert self.step()<0
        initial=self.all_diagnostics();early=self.bridge.rows[before_poll:]
        if case==1:assert initial[1]['bank_valid']==0 and all(row['kind'] in [44,50,51] for row in early)
        assert self.abort_owner_state==[5,6,4] and self.loaded is None and self.events==['loader_abort']
        assert self.bridge.access(71,case)[1]==0
        for _ in range(8):
            code=self.ctl.hsc_poll_stop(self.controller,self.deadline());assert code>=0
            if self.all_diagnostics()[2]['phase']==3 and (case==6 or code==2):break
        scheduler,guard,quarantine=self.all_diagnostics();atomic_json(self.root/'FAULT_STOP_DIAGNOSTIC.json',dict(scheduler=scheduler,guard=guard,dma=quarantine));assert quarantine['phase']==3 and quarantine['isolated']==1
        owner=self.info(0,1,2,4,7,8,9);before=len(self.bridge.rows)
        assert self.arm()<0 and self.step()<0 and len(self.bridge.rows)==before and self.info(0,1,2,4,7,8,9)==owner
        reserved=self.root/'FAULT_RESERVED.bin';atomic_bytes(reserved,C.string_at(self.buffer,len(self.data)))
        d,u,b=self.controller_diagnostics();assert self.bridge.access(72,case,3 if case==6 else 2)[1]==0
        atomic_json(self.root/'BULK_FAULT_C_QA.json',dict(status='PASS_HSC_BULK_FAULT_STOP_AND_BUFFER_QUARANTINE_MODEL',case=case,controller=d,upload=u,mode=b,scheduler=scheduler,guard=guard,dma=quarantine,initial_guard=initial[1],abort_owner_state=self.abort_owner_state,loader_never_started=self.loaded is None,reserved=descriptor(reserved),owner_after_fault=owner,events=self.events,dma_packets=dma,wire_inputs=wire,source_rows=self.bridge.rows[first:],early_stop_rows=early,early_stop_used_only_ps_and_dma_csr=case==1 and all(row['kind'] in [44,50,51] for row in early),runtime_libraries=descriptor(self.root/'SESSION_RUNTIME_LIBRARIES.json'),callback_errors=self.callback_errors,device_dma_cache_and_loader_are_models=True,hardware_accessed=False))
