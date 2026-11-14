"""One C HSC actor with fresh RTL PBM1/LWE and one-packet model S2MM gates."""
import ctypes as C,os,shutil,zlib
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.processes import process_identity
from helix_isac.transport.shared_control_rx import udp_body
from helix_isac.transport.control_rx_ingress import xgmii
from fault_scheduler_checks import FaultScheduler
from test_ssb_session import SessionOps,SessionDiagnostic,ModeDiagnostic
from test_ssb_upload import Diagnostic as UploadDiagnostic,BEGIN,POLL,ABORT
from wire_event_checks import READ,WRITE

def session_library(root,retained):
    pin=load(root/'SESSION_FULL_INPUT.json')['binary'];lib=C.CDLL(str(checked(pin)))
    for name,fn in list(vars(retained).items()):
        if isinstance(fn,C._CFuncPtr):
            target=getattr(lib,name);target.argtypes=fn.argtypes;target.restype=fn.restype
    for name in ['size','wire_size','init','object','buffer','now','clock','completion','fail','advance','info','trace']:
        fn=getattr(lib,'hbc_'+name);old=getattr(retained,'hmp_'+name);fn.argtypes=old.argtypes;fn.restype=old.restype;setattr(lib,'hmp_'+name,fn)
    lib.hsc_size.restype=C.c_size_t
    lib.hsc_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.POINTER(SessionOps)]
    for name in ['hsc_bind','hsc_arm','hsc_step']:getattr(lib,name).argtypes=[C.c_void_p,C.c_uint64]
    lib.hsc_diagnostics.argtypes=[C.c_void_p,C.POINTER(SessionDiagnostic),C.POINTER(UploadDiagnostic),C.POINTER(ModeDiagnostic)]
    return lib

class SessionActor(FaultScheduler):
    def __init__(self,root,bridge,lib,supervisor):
        super().__init__(root,bridge,lib,supervisor)
        self.ctl=lib;binding=load(root/'SESSION_FULL_INPUT.json');self.data=checked(binding['canonical_binary']).read_bytes()
        # Keep the parent's HFS arena alive in self.storage. HSC owns a
        # separate allocation; replacing the parent reference frees live HFS.
        self.controller_storage=C.create_string_buffer(lib.hsc_size()+15);self.controller=(C.addressof(self.controller_storage)+15)&~15
        assert C.addressof(self.storage)<=self.state<C.addressof(self.storage)+C.sizeof(self.storage)
        self.source=C.create_string_buffer(self.data);capacity=(len(self.data)+63)//64*64
        self.backing=C.create_string_buffer(capacity+63);self.buffer=(C.addressof(self.backing)+63)&~63
        self.loaded=None;self.loader_ready=False;self.events=[];self.callback_errors=[];self.last_permit=0;self.permits=[];self.wire_serial=0
        def read(_,off,deadline,out):
            try:out[0],response=bridge.access(60,off);return 0 if response==0 else -1
            except BaseException as e:self.callback_errors.append(repr(e));return -1
        def write(_,off,value,deadline):
            try:return 0 if bridge.access(61,off,value)[1]==0 else -1
            except BaseException as e:self.callback_errors.append(repr(e));return -1
        def begin(_,data,length,deadline):self.loaded=C.string_at(data,length);self.events.append('constructed_loader_begin');return 0
        def poll(_,deadline):self.events.append('constructed_loader_poll');return int(self.loader_ready)
        def abort(_):self.events.append('loader_abort')
        self.callbacks=READ(read),WRITE(write),BEGIN(begin),POLL(poll),ABORT(abort);self.ops=SessionOps(None,*self.callbacks)
        assert lib.hsc_init(self.controller,lib.hsc_size(),supervisor,self.state,self.source,len(self.data),self.buffer,capacity,9,1000000,C.byref(self.ops))==0
        assert lib.hsc_bind(self.controller,self.deadline())==0
        native=load(checked(load(root/'SESSION_FULL_INPUT.json')['native_input']));maps=Path('/proc/self/maps').read_text().splitlines();rows=[]
        for key in ['binary','scheduler_binary','ssb_binary','retained_actor_binary','quarantine_binary','guard_binary']:
            pin=native[key];path=checked(pin);inode=path.stat().st_ino;matches=[v for v in maps if v.split()[-1]==str(path) and int(v.split()[4])==inode];assert matches
            rows.append(dict(role=key,binary=pin,inode=inode,mappings=matches))
        atomic_json(root/'SESSION_RUNTIME_LIBRARIES.json',dict(pid=os.getpid(),process_identity=process_identity(os.getpid()),libraries=rows,test_only_hbc_public_fixture_adapter=True,hardware_accessed=False))
    def info(self,*fields):return [self.actor_lib.hmp_info(self.bridge.fixture,k) for k in fields]
    def permit(self):
        if self.info(0)[0]!=2:return
        ticket=self.info(8)[0]
        if ticket==self.last_permit:return
        assert ticket==self.last_permit+1 and self.info(14,15)==[8192,8192]
        value,response=self.bridge.access(68,ticket,8192);assert response==0 and value==ticket
        self.permits.append(dict(ticket=ticket,owner_state=2,rx_capacity=8192,row=self.bridge.rows[-1]));self.last_permit=ticket
    def arm(self):
        code=self.ctl.hsc_arm(self.controller,self.deadline())
        if code>=0:self.permit()
        return code
    def step(self):
        code=self.ctl.hsc_step(self.controller,self.deadline())
        if code>=0:self.permit()
        return code
    def controller_diagnostics(self):
        d,u,b=SessionDiagnostic(),UploadDiagnostic(),ModeDiagnostic()
        assert self.ctl.hsc_diagnostics(self.controller,C.byref(d),C.byref(u),C.byref(b))==0
        return [{name:getattr(obj,name) for name,_ in obj._fields_} for obj in [d,u,b]]
    def freeze_prefix(self):
        view=self.root/'session_prefix';view.mkdir();(view/'work').mkdir()
        for path in self.root.iterdir():
            if path.is_file() and path.suffix in ['.json','.py','.diff']:shutil.copyfile(path,view/path.name)
        for path in self.bridge.work.iterdir():
            if path.is_file() and path.suffix in ['.hex','.tsv','.json'] and not path.name.startswith(('WE_','NATIVE_STATUS_')):
                shutil.copyfile(path,view/'work'/path.name)
    def send(self,payload):
        self.wire_serial+=1;n=self.wire_serial;body=udp_body(payload,10000).ljust(60,b'\0');raw=body+zlib.crc32(body).to_bytes(4,'little');words=xgmii(raw)
        pin=self.root/f'fresh/SESSION_WIRE_{n}.bin';atomic_bytes(pin,raw)
        atomic_bytes(self.bridge.work/f'BULK_WIRE_{n}.hex',''.join(f'{c:02x}{d:016x}\n' for d,c in words).encode())
        assert self.bridge.access(62,n,len(words))[1]==0
        return descriptor(pin)
    def received(self,ticket):
        assert self.bridge.access(64,ticket)[1]==0
        pin=descriptor(self.bridge.work/f'PS_DMA_RX_{ticket}.hex');rows=checked(pin).read_text().splitlines();buf=bytearray();assert rows
        for i,line in enumerate(rows):
            d,k,last=[int(v,16) for v in line.split()];assert 0<k<=255 and k&(k+1)==0 and last==int(i==len(rows)-1)
            buf.extend(d.to_bytes(8,'little')[:k.bit_count()])
        assert self.info(0,8)==[2,ticket]
        lib=self.actor_lib;rx=lib.hmp_buffer(self.bridge.fixture,0);C.memset(rx,0xa5,8192);C.memmove(rx,bytes(buf),len(buf));lib.hmp_completion(self.bridge.fixture,0,5,len(buf))
        return bytes(buf),pin
    def retire_ascii(self,value):
        lib=self.actor_lib;assert self.info(2)==[3] and C.string_at(lib.hmp_buffer(self.bridge.fixture,1),4)==value.to_bytes(4,'little')
        self.bridge.tx_started=True
        assert self.bridge.access(18,0,value)[1]==0
        lib.hmp_completion(self.bridge.fixture,1,5,0)
        for _ in range(16):
            code=self.step();assert code>=0
            if code:break
        assert code==1
        return self.bridge.legacy_before_ack
    def run_tail(self):
        self.freeze_prefix();root=self.root;lib=self.actor_lib;first=len(self.bridge.rows);dma=[];wire=[]
        assert self.info(4,7,8,9)==[9,10,9,9]
        assert self.arm()==0;wire.append(self.send(f'loadSSB {len(self.data)} \n'.encode()));command,pin=self.received(10);dma.append(pin)
        self.bridge.pending_kind=1;self.bridge.tx_started=False
        assert command==f'loadSSB {len(self.data)} \n'.encode() and self.step()==0
        assert self.controller_diagnostics()[0]['phase']==3 and self.info(8)==[10]
        before=len(self.permits);ack_bank=self.retire_ascii(16)
        assert self.controller_diagnostics()[0]['phase']==4 and len(self.permits)==before and self.info(8)==[10]
        assert ack_bank['bank'][10]==16 and ack_bank['retired']==1
        ack_owners=self.info(4,7,8,9);assert ack_owners==[10,11,10,10]
        parts=[]
        for offset in range(0,len(self.data),8192):
            assert self.step()==0;ticket=self.info(8)[0];assert ticket==11+len(parts)
            wire.append(self.send(self.data[offset:offset+8192]));payload,pin=self.received(ticket);dma.append(pin);parts.append(payload)
            assert self.step()==0
        assert self.loaded==self.data and self.controller_diagnostics()[0]['phase']==5
        # LOADING never arms the next receive. The actual PBM1 holds its header.
        last_ticket=self.info(8)[0];wire.append(self.send(b'readReg 0x00000006\n'));assert self.bridge.access(66,1)[1]==0
        assert self.step()==0 and self.info(0,8)==[1,last_ticket]
        self.loader_ready=True;assert self.step()==3 and self.info(0,8)==[1,last_ticket]
        assert self.arm()==0;payload,pin=self.received(last_ticket+1);dma.append(pin);assert payload==b'readReg 0x00000006\n'
        self.bridge.tx_started=False
        assert self.step()==0;next_bank=self.retire_ascii(0xcafe0006)
        assert next_bank['bank'][10]==0xcafe0006
        d,u,b=self.controller_diagnostics();received=root/'SESSION_RECEIVED.bin';atomic_bytes(received,C.string_at(self.buffer,len(self.data)));assert checked(descriptor(received)).read_bytes()==self.data==b''.join(parts)
        assert self.bridge.access(65,0,last_ticket+1)[1]==0
        atomic_json(root/'SESSION_FULL_C_QA.json',dict(status='PASS_FRESH_HSC_SAME_RX_OWNER_REAL_LWE_ACK16_BULK_MODE',
            controller=d,upload=u,mode=b,received=descriptor(received),dma_packets=dma,wire_inputs=wire,datagram_lengths=[len(v) for v in parts],
            load_ack_before_bulk_rx=True,ack_bank_before_retirement=ack_bank,ack_owner_sequences=ack_owners,next_bank_before_retirement=next_bank,
            next_command_waited_for_ready=True,final_owner_sequences=self.info(4,7,8,9),model_s2mm_permits=self.permits,
            runtime_libraries=descriptor(root/'SESSION_RUNTIME_LIBRARIES.json'),source_rows=self.bridge.rows[first:],callback_errors=self.callback_errors,
            mode_and_wire_csr_fresh=True,actual_dma_ioc_cache_and_loader=False,physical_reserved_ddr_or_firmware=False,hardware_accessed=False))
