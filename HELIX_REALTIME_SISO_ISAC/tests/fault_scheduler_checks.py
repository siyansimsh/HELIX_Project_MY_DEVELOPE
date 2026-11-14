"""Fresh PFS RTL + real scheduler/stop backend, redirected to a DMA CSR model."""
import ctypes as C,os
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_json
from helix_isac.processes import process_identity
from test_ps_fault_scheduler import Diagnostic,MMREAD,MMWRITE
from test_platform_fault_guard import Diagnostic as GuardDiagnostic
from test_dma_quarantine import Diagnostics as DmaDiagnostic,IO
from wire_event_checks import READ,WRITE

class FaultScheduler:
    def __init__(self,root,bridge,lib,supervisor):
        self.root=root;self.bridge=bridge;self.actor_lib=lib;self.supervisor=supervisor
        binding=load(root/'SCHEDULER_NATIVE_INPUT.json');self.lib=C.CDLL(str(checked(binding['binary'])))
        s=self.lib
        s.hfs_size.restype=s.hqb_size.restype=C.c_size_t;s.hqb_base.restype=C.c_uint64
        s.hfs_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.POINTER(IO),C.c_uint32,C.c_uint32,C.c_uint32,READ,WRITE,C.c_void_p]
        for n in ['hfs_bind','hfs_poll','hfs_arm','hfs_step']:getattr(s,n).argtypes=[C.c_void_p,C.c_uint64]
        s.hfs_stop.argtypes=[C.c_void_p];s.hfs_diagnostics.argtypes=[C.c_void_p,C.POINTER(Diagnostic),C.POINTER(GuardDiagnostic),C.POINTER(DmaDiagnostic)]
        s.hqb_init.argtypes=[C.c_void_p,C.c_uint32,MMREAD,MMWRITE,C.c_void_p];s.hqb_io_for_hms.argtypes=[C.c_void_p,C.c_void_p,C.POINTER(IO)]
        self.storage=C.create_string_buffer(s.hfs_size()+15);self.state=(C.addressof(self.storage)+15)&~15
        self.backend=C.create_string_buffer(s.hqb_size());self.io=IO()
        self.read=READ(self._read);self.write=WRITE(self._write);self.dmread=MMREAD(self._dma_read);self.dmwrite=MMWRITE(self._dma_write)
        assert s.hqb_init(self.backend,0,self.dmread,self.dmwrite,None)==0
        s.hqb_io_for_hms(self.backend,supervisor,C.byref(self.io))
        assert s.hfs_init(self.state,s.hfs_size(),supervisor,C.byref(self.io),25000,128,128,self.read,self.write,None)==0
        assert s.hfs_bind(self.state,self.deadline())==0
        maps=Path('/proc/self/maps').read_text().splitlines();rows=[]
        for name in ['binary','quarantine_binary','guard_binary','retained_actor_binary']:
            pin=binding[name];path=checked(pin);inode=path.stat().st_ino
            matches=[v for v in maps if v.split()[-1]==str(path) and int(v.split()[4])==inode];assert matches
            rows.append(dict(library=pin,inode=inode,mappings=matches))
        atomic_json(root/'SCHEDULER_RUNTIME_LIBRARIES.json',dict(status='FOUR_LIBRARIES_VERIFIED_WHILE_FRESH_RTL_ACTOR_ALIVE',pid=os.getpid(),process_identity=process_identity(os.getpid()),libraries=rows,hardware_accessed=False))
    def deadline(self):return self.bridge.cycle*64//10000+25000
    def _read(self,_,offset,deadline,out):
        try:out[0],response=self.bridge.access(44,offset);return 0 if response==0 else -1
        except BaseException as e:self.bridge.errors.append(repr(e));return -1
    def _write(self,_,offset,value,deadline):
        try:return 0 if self.bridge.access(45,offset,value)[1]==0 else -1
        except BaseException as e:self.bridge.errors.append(repr(e));return -1
    def _dma_read(self,_,address):
        try:
            value,response=self.bridge.access(50,address-self.lib.hqb_base());assert response==0;return value
        except BaseException as e:self.bridge.errors.append(repr(e));return 0xffffffff
    def _dma_write(self,_,address,value):
        try:assert self.bridge.access(51,address-self.lib.hqb_base(),value)[1]==0
        except BaseException as e:self.bridge.errors.append(repr(e))
    def arm(self):return self.lib.hfs_arm(self.state,self.deadline())
    def step(self):return self.lib.hfs_step(self.state,self.deadline())
    def poll(self):return self.lib.hfs_poll(self.state,self.deadline())
    def stop(self):return self.lib.hfs_stop(self.state)
    def all_diagnostics(self):
        d,g,q=Diagnostic(),GuardDiagnostic(),DmaDiagnostic()
        assert self.lib.hfs_diagnostics(self.state,C.byref(d),C.byref(g),C.byref(q))==0
        return ({n:getattr(d,n) for n,_ in Diagnostic._fields_},
                {n:getattr(g,n) for n in ['monitor_fault','stopped','bank_valid','last_status','local_faults','stop_io_calls','lifetime']}|dict(bank=list(g.bank)),
                {n:getattr(q,n) for n,_ in DmaDiagnostic._fields_})
    def diagnostic(self):return self.all_diagnostics()[1]
    def save(self):
        d,g,q=self.all_diagnostics()
        atomic_json(self.root/'SCHEDULER_QA.json',dict(status='FRESH_RTL_C_SCHEDULER_REAL_STOP_BACKEND_REDIRECTED_IO',scheduler=d,guard=g,dma=q,rows=[v for v in self.bridge.rows if v['kind'] in [44,45,50,51]],
            hms=[self.actor_lib.hmp_info(self.bridge.fixture,i) for i in range(14)],dma_csr_model_not_vendor_dma_ip=True,normal_dma_cache_device_hooks_are_fakes=True,test_only_hms_context_bridge=True,buffer_reclaimed=False,hardware_accessed=False))

def run_fault(*args):
    # The derivation is archived by prepare_scheduler, including the precise
    # two changes needed for scheduler stop and DMA CSR callbacks while UDP off.
    root,bridge,lib,fixture,supervisor,control,legacy,guard,*tail=args
    from scheduler_fault_sequence import run_fault as original
    original(*args);guard.save()
