"""Fresh MAC/CSR streams with the single SDK-backed DMA0 device model.

Only device memory, DMA registers, cache and loader are substituted. HDB,
owners, SDK submit, HSC, HFS and HMW/HWE/HLE execute in one native library.
"""
import ctypes as C
import os,sys
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.processes import process_identity
from helix_isac.transport.control_rx_ingress import frame,xgmii
from test_dma0_binding import Dma0BindingTests
from test_dma_quarantine import IO
from test_ps_mixed_supervisor import WireOps
from test_ssb_session import SessionOps
from test_ssb_upload import BEGIN,POLL,ABORT
from wire_event_checks import NOW,READ,WRITE,configure,diagnostic
from ps_dma_native_checks import DmaBridge
from ssb_session_full_checks import SessionActor
from ssb_burst_checks import decode_dma_rows
import register_rpc_checks as rpc


def legacy_diagnostic(lib,state):
    f,p,d=C.c_uint32(),C.c_uint32(),C.c_uint32();r=C.c_uint64();bank=(C.c_uint32*32)()
    assert lib.hle_diagnostics(state,C.byref(f),C.byref(p),C.byref(d),C.byref(r),bank)==0
    return dict(fault=f.value,pending=p.value,delivered=d.value,retired=r.value,bank=list(bank))


class SdkBridge(DmaBridge):
    def access(self,kind,offset=0,value=0):
        assert kind not in [50,51], 'independent RTL stop register image is forbidden'
        if (kind,offset,value)==(43,32,5):
            self.legacy_before_ack=legacy_diagnostic(self.lib,self.legacy)
        before=None if self.fixture is None else [self.lib.hjd_info(self.fixture,k) for k in [0,1,2,4,8,9]]
        result=super().access(kind,offset,value)
        if self.fixture is not None:self.lib.hjd_now(self.fixture,self.cycle*64//10000)
        self.rows[-1]['sdk_owners_before_access']=before
        return result
    def legacy_read(self,_,off,deadline,out):
        try:out[0],response=self.access(42,off);return 0 if response==0 else -1
        except BaseException as e:self.errors.append(repr(e));return -1
    def legacy_write(self,_,off,value,deadline):
        try:return 0 if self.access(43,off,value)[1]==0 else -1
        except BaseException as e:self.errors.append(repr(e));return -1


class SdkActor(SessionActor):
    def __init__(self,root,bridge,lib,supervisor):
        # Deliberately bypass SessionActor/FaultScheduler constructors: neither
        # old shared libraries nor hqb's independent stop image may be loaded.
        self.root=root;self.bridge=bridge;self.actor_lib=self.ctl=self.lib=lib;self.supervisor=supervisor
        self.data=self.load_data(root)
        self.storage=C.create_string_buffer(lib.hfs_size()+15);self.state=(C.addressof(self.storage)+15)&~15
        self.io=IO();assert lib.hjd_stop_io(bridge.fixture,C.byref(self.io))==0
        self.read=READ(self._read);self.write=WRITE(self._write)
        assert lib.hfs_init(self.state,lib.hfs_size(),supervisor,C.byref(self.io),25000,128,128,self.read,self.write,None)==0
        assert lib.hfs_bind(self.state,self.deadline())==0
        self.controller_storage=C.create_string_buffer(lib.hsc_size()+15);self.controller=(C.addressof(self.controller_storage)+15)&~15
        self.source=C.create_string_buffer(self.data);self.buffer=lib.hjd_buffer(bridge.fixture,2);capacity=lib.hjd_info(bridge.fixture,18)
        self.loaded=None;self.loader_ready=False;self.events=[];self.callback_errors=[];self.last_permit=0;self.permits=[];self.wire_serial=0;self.dma_packets=[];self.wire_inputs=[]
        def read(_,off,deadline,out):
            try:out[0],response=bridge.access(60,off);return 0 if response==0 else -1
            except BaseException as e:self.callback_errors.append(repr(e));return -1
        def write(_,off,value,deadline):
            try:return 0 if bridge.access(61,off,value)[1]==0 else -1
            except BaseException as e:self.callback_errors.append(repr(e));return -1
        self.callbacks=READ(read),WRITE(write),*self.make_loader_callbacks();self.ops=SessionOps(None,*self.callbacks)
        assert lib.hsc_init(self.controller,lib.hsc_size(),supervisor,self.state,self.source,len(self.data),self.buffer,capacity,9,1000000,C.byref(self.ops))==0
        assert lib.hsc_bind(self.controller,self.deadline())==0
    def load_data(self,root):return checked(load(root/'DMA0_RTL_INPUT.json')['payload']).read_bytes()
    def make_loader_callbacks(self):
        def begin(_,data,length,deadline):self.loaded=C.string_at(data,length);self.events.append('modeled_loader_begin');return 0
        def poll(_,deadline):return int(self.loader_ready)
        def abort(_):self.events.append(dict(loader_abort_owners=self.info(0,1,2)))
        return BEGIN(begin),POLL(poll),ABORT(abort)
    def info(self,*fields):return [self.lib.hjd_info(self.bridge.fixture,k) for k in fields]
    def received(self,ticket):
        assert self.bridge.access(64,ticket)[1]==0
        pin=descriptor(self.bridge.work/f'PS_DMA_RX_{ticket}.hex');payload=decode_dma_rows(checked(pin).read_text().splitlines())
        assert self.info(0,8)==[2,ticket]
        assert self.lib.hjd_receive(self.bridge.fixture,payload,len(payload),0x1002)==0
        self.dma_packets.append(pin);return payload,pin
    def tx_complete(self):
        assert self.lib.hjd_tx_done(self.bridge.fixture,0x1002)==0
        for _ in range(16):
            code=self.step();assert code>=0
            if code:break
        assert code==1
    def retire_ascii(self,value):
        assert self.info(2,12)==[3,4]
        assert C.string_at(self.lib.hjd_buffer(self.bridge.fixture,1),4)==value.to_bytes(4,'little')
        self.bridge.tx_started=True;assert self.bridge.access(67,0,value)[1]==0
        # A real MAC bank alone cannot credit the SDK's pending transfer.
        assert self.step()==0
        self.tx_complete();return self.bridge.legacy_before_ack
    def prefix(self,control):
        request=rpc.request(instance=100,session=202,transaction=1,op=1,window=1,offset=20,value=0,strobe=0)
        raw=frame(request,identification=1);words=xgmii(raw)
        atomic_bytes(self.root/'fresh/HRC_1.bin',request);atomic_bytes(self.root/'fresh/HRC_WIRE_1.bin',raw)
        atomic_bytes(self.bridge.work/'NATIVE_RX_1.hex',''.join(f'{c:02x}{d:016x}\n' for d,c in words).encode())
        assert self.arm()==0 and self.bridge.access(6,1,len(words))[1]==0
        envelope,_=self.received(1);assert envelope[32:]==request and len(envelope)==96
        assert self.step()==0 and self.info(2,12)==[3,96]
        packed=C.string_at(self.lib.hjd_buffer(self.bridge.fixture,1),96);hra=rpc.WIRE.unpack(packed[32:])
        atomic_bytes(self.root/'fresh/HRT_1.bin',packed)
        assert packed[:8]==b'HRT1\1\0\1\0' and hra[8]==0x46434731 and hra[9:12]==(0,0,3)
        atomic_bytes(self.bridge.work/'NATIVE_HRT_1.hex',''.join(f'{int.from_bytes(packed[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
        self.bridge.tx_started=True;assert self.bridge.access(3,1)[1]==0
        assert self.step()==0 and self.info(4)==[0]
        self.tx_complete();assert diagnostic(self.lib,control)['retired']==1 and self.info(4,7,8,9)==[1,2,1,1]
        assert self.bridge.access(73)[1]==0
    def run_tail(self,case):
        assert self.arm()==0
        command=f'loadSSB {len(self.data)} \n'.encode();self.wire_inputs.append(self.send(command));payload,_=self.received(2);assert payload==command
        assert self.step()==0 and self.controller_diagnostics()[0]['phase']==3
        bank=self.retire_ascii(16);assert bank['bank'][10]==16 and bank['retired']==0 and bank['delivered']==1
        assert self.info(4,7,8,9)==[2,3,2,2] and self.controller_diagnostics()[0]['phase']==4
        if case==2:
            assert self.step()==0 and self.info(0,8)==[2,3]
            assert self.bridge.access(69,1)[1]==0
            first=len(self.bridge.rows);assert self.step()<0
            d,g,q=self.all_diagnostics();assert g['bank_valid']==0
            assert all(row['kind']==44 for row in self.bridge.rows[first:])
            assert self.info(0,1,2)==[5,6,4] and self.loaded is None
            assert self.bridge.access(71,1)[1]==0
            for _ in range(4):assert self.lib.hsc_poll_stop(self.controller,self.deadline())>=0
            d,g,q=self.all_diagnostics();assert q['phase']==3 and q['isolated']==1 and q['stop_calls']==1 and g['bank_valid']==1
            assert self.events==[dict(loader_abort_owners=[5,6,4])]
            assert C.string_at(self.buffer,len(self.data))==b'\xa5'*len(self.data)
            assert self.lib.hjd_get_reg(self.bridge.fixture,4)&1 and self.lib.hjd_get_reg(self.bridge.fixture,0x34)&1
            assert self.bridge.access(72,1,2)[1]==0
            return dict(early_ps_only_stop=True,scheduler=d,guard=g,dma=q,ack_bank=bank)
        parts=[]
        for offset in range(0,len(self.data),8192):
            assert self.step()==0;ticket=self.info(8)[0];assert ticket==3+len(parts)
            self.wire_inputs.append(self.send(self.data[offset:offset+8192]));payload,_=self.received(ticket);parts.append(payload);assert self.step()==0
        assert self.loaded==self.data==b''.join(parts) and self.controller_diagnostics()[0]['phase']==5
        last=self.info(8)[0];self.wire_inputs.append(self.send(b'readReg 0x00000006\n'));assert self.bridge.access(66,1)[1]==0
        assert self.step()==0 and self.info(0,8)==[1,last]
        self.loader_ready=True;assert self.step()==3 and self.info(0,8)==[1,last]
        assert self.arm()==0;payload,_=self.received(last+1);assert payload==b'readReg 0x00000006\n'
        assert self.step()==0;next_bank=self.retire_ascii(0xcafe0006);assert next_bank['bank'][10]==0xcafe0006 and next_bank['retired']==1
        assert self.info(4,7,8,9)==[3,4,last+1,3]
        assert self.bridge.access(77,0,last+1)[1]==0
        return dict(datagram_lengths=list(map(len,parts)),ack_bank=bank,next_bank=next_bank,next_command_waited_for_ready=True)


def main(root,*,actor_type=SdkActor,bridge_type=SdkBridge,config_name='DMA0_RTL_INPUT.json'):
    cfg=load(root/config_name);os.environ['HELIX_DMA0_BINDING_TEST_ROOT']=str(Path(checked(cfg['native_input'])).parent)
    Dma0BindingTests.setUpClass();lib=Dma0BindingTests.lib;configure(lib)
    for name in ['hle_size','hjd_wire_size']:getattr(lib,name).restype=C.c_size_t
    lib.hmw_init.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,NOW,READ,WRITE,C.c_void_p,NOW,READ,WRITE,C.c_void_p]
    lib.hmw_ops.argtypes=[C.c_void_p,C.POINTER(WireOps)]
    lib.hle_diagnostics.argtypes=[C.c_void_p,*([C.POINTER(C.c_uint32)]*3),C.POINTER(C.c_uint64),C.POINTER(C.c_uint32)]
    bridge=bridge_type(root,0,lib);bridge.wait(bridge.work/'WE_READY_0')
    backing=C.create_string_buffer(lib.hjd_size()+63);f=(C.addressof(backing)+63)&~63;bridge.fixture=f
    payload=checked(cfg['payload']).read_bytes();assert lib.hjd_init(f,len(payload),0)==lib.hjd_bind(f)==0
    backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size());dispatch=C.create_string_buffer(lib.hrd_size());transaction=C.create_string_buffer(lib.hct_size())
    control=C.create_string_buffer(lib.hwe_size());legacy=C.create_string_buffer(lib.hle_size());mixed=C.create_string_buffer(lib.hjd_wire_size());wireops=WireOps();bridge.legacy=legacy
    lread=READ(bridge.legacy_read);lwrite=WRITE(bridge.legacy_write)
    actor=None
    try:
        assert lib.axm_init(backend,len(backend),100,128,128,bridge.now,bridge.axm_read,bridge.axm_write,None)==0
        assert lib.axm_bind(backend,bridge.cycle*64//10000+25000)==0
        assert lib.hct_init(transaction,len(transaction),backend,service,len(service),dispatch,len(dispatch),100,202,1,0xc0000201,42000,10000)==0
        assert lib.hjd_attach(f,transaction)==0;s=lib.hjd_object(f,2)
        assert lib.hmw_init(mixed,control,len(control),legacy,len(legacy),777,128,bridge.now,bridge.read,bridge.write,None,bridge.now,lread,lwrite,None)==0
        assert lib.hmw_ops(mixed,C.byref(wireops))==0 and lib.hms_attach_wire(s,C.byref(wireops),bridge.cycle*64//10000+25000)==0
        actor=actor_type(root,bridge,lib,s);actor.prefix(control);result=actor.run_tail(cfg['case'])
        assert not actor.callback_errors and not bridge.errors and lib.hjd_info(f,20)==0
        atomic_bytes(root/'SDK_RECEIVED.bin',C.string_at(actor.buffer,len(payload)))
        events=[[lib.hjd_event(f,i,j) for j in range(4)] for i in range(lib.hjd_info(f,19))]
        binary=load(checked(cfg['native_input']))['binary'];path=checked(binary);inode=path.stat().st_ino
        maps=Path('/proc/self/maps').read_text().splitlines();mapping=[row for row in maps if row.split()[-1]==str(path) and int(row.split()[4])==inode];assert mapping
        oldlibs=['ssb_session.so','ps_fault_scheduler.so','ps_mixed_supervisor.so','dma_quarantine.so'];assert not any(any(n in row for n in oldlibs) for row in maps)
        atomic_json(root/'SDK_RUNTIME_LIBRARY.json',dict(binary=binary,inode=inode,mappings=mapping,pid=os.getpid(),process_identity=process_identity(os.getpid()),old_fixture_libraries_loaded=False))
        d,u,b=actor.controller_diagnostics()
        atomic_json(root/'DMA0_RTL_C_QA.json',dict(status='PASS_FRESH_RTL_SINGLE_SDK_DMA0_MODEL',case=cfg['case'],result=result,controller=d,upload=u,mode=b,owners=actor.info(0,1,2,4,7,8,9),events=events,loader_events=actor.events,received=descriptor(root/'SDK_RECEIVED.bin'),dma_packets=actor.dma_packets,wire_inputs=actor.wire_inputs,permits=actor.permits,source_rows=bridge.rows,runtime_library=descriptor(root/'SDK_RUNTIME_LIBRARY.json'),callback_errors=actor.callback_errors+bridge.errors,single_register_image=True,cache_and_device_registers_are_models=True,physical_mmio_or_rf=False))
        print('PASS SDK DMA0 with fresh MAC/CSR and one register image')
    finally:
        if actor is not None and hasattr(actor,'close'):actor.close()
        lib.hjd_release(f);atomic_bytes(root/'work/BRIDGE_EXIT',b'exit\n')

if __name__=='__main__':main(Path(sys.argv[1]).resolve())
