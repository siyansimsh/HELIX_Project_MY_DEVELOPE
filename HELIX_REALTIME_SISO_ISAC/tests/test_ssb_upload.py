"""Canonical SSB session and original Host sender, exclusively on loopback."""
import ctypes as C,hashlib,os,socket,subprocess,sys,unittest,uuid,fcntl
from pathlib import Path
from helix_isac.storage import PROJECT,load,checked,descriptor,atomic_json
from helix_isac.processes import process_identity,publish_terminal
from test_dma_rx_owner import View
from test_ps_rx_dispatch import Reply
NOW=C.CFUNCTYPE(C.c_uint64,C.c_void_p)
MODE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.c_uint64,C.c_size_t,C.c_uint64)
BEGIN=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint64)
POLL=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64)
ABORT=C.CFUNCTYPE(None,C.c_void_p)
class Ops(C.Structure):
    _fields_=[('context',C.c_void_p),('now',NOW),('enter_mode',MODE),('load_begin',BEGIN),('load_poll',POLL),('leave_mode',POLL),('abort',ABORT)]
class Diagnostic(C.Structure):
    _fields_=[(n,C.c_uint64) for n in ['lifetime','upload','request_ticket','ack_tx','next_rx','deadline','last_time']]+[(n,C.c_uint32) for n in ['total','received','packets','phase','fault','mode_entered','load_started','load_completed','mode_left','abort_calls']]

class SsbUploadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        v=os.environ.get('HELIX_SSB_UPLOAD_TEST_ROOT');root=Path(v) if v else Path(checked(load(PROJECT/'results/ssb_upload_validation_001/ACCEPTED_NATIVE.json')['receipt'])).parent
        cls.root=root;cls.binding=load(root/'NATIVE_INPUT.json');cls.lib=lib=C.CDLL(str(checked(cls.binding['binary'])))
        lib.hsu_size.restype=C.c_size_t
        lib.hsu_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64,C.c_uint32,C.POINTER(Ops)]
        lib.hsu_prepare.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint64]
        lib.hsu_ack_complete.argtypes=[C.c_void_p,C.POINTER(Reply),C.c_uint64,C.c_int]
        lib.hsu_ingest.argtypes=[C.c_void_p,C.POINTER(View)]
        for n in ['hsu_step','hsu_abort']:getattr(lib,n).argtypes=[C.c_void_p]
        lib.hsu_diagnostics.argtypes=[C.c_void_p,C.POINTER(Diagnostic)]
        cls.canonical=checked(cls.binding['canonical_binary']).read_bytes()
    def fresh(self,data=None,*,budget=250000,valid=True,capacity=None,bias=0):
        lib=self.lib;data=self.canonical if data is None else data;source=C.create_string_buffer(data)
        cap=((len(data)+63)//64)*64 if capacity is None else capacity
        out=C.create_string_buffer(max(cap,1)+63);buffer=((C.addressof(out)+63)&~63)+bias;state=C.create_string_buffer(lib.hsu_size())
        x=dict(state=state,buffer=buffer,source=source,data=data,time=0,events=[],errors=[],fail=None,reenter=None,advance=0,ready=False,loaded=None)
        def event(name):
            x['events'].append(name);x['time']+=x['advance']
            if x['reenter']==name:lib.hsu_step(state)
            return -1 if x['fail']==name else 0
        def mode(_,life,upload,total,deadline):
            if (life,upload,total)!=(777,9,len(data)):x['errors'].append('mode identity')
            return event('mode')
        def begin(_,pointer,length,deadline):
            x['loaded']=C.string_at(pointer,length);return event('begin')
        def poll(_,deadline):return -1 if event('poll') else int(x['ready'])
        def finish(_,deadline):return event('leave')
        def abort(_):x['events'].append('abort')
        callbacks=NOW(lambda _:x['time']),MODE(mode),BEGIN(begin),POLL(poll),POLL(finish),ABORT(abort)
        ops=Ops(None,*callbacks);x['ops']=ops;x['capacity']=cap
        self.addCleanup(lambda:(state,out,source,ops,callbacks,x))
        self.assertEqual(lib.hsu_init(state,len(state),source,len(data),buffer,cap,777,9,budget,C.byref(ops))==0,valid)
        self.assertEqual(x['events'],[]);return x
    def diag(self,x):
        d=Diagnostic();self.assertEqual(self.lib.hsu_diagnostics(x['state'],C.byref(d)),0);return d
    def prepare(self,x,command=None,rx=7,tx=11):
        data=command if command is not None else f'loadSSB {len(x["data"])} \n'.encode()
        buf=C.create_string_buffer(data);return self.lib.hsu_prepare(x['state'],buf,len(data),rx,tx)
    def ack(self,x,**changes):
        raw=C.create_string_buffer(b'\x10\0\0\0');r=Reply(C.addressof(raw),4,777,7,0,1)
        tx=changes.pop('tx',11);success=changes.pop('success',1)
        for n,v in changes.items():setattr(r,n,v)
        return self.lib.hsu_ack_complete(x['state'],C.byref(r),tx,success)
    def packet(self,x,data,ticket=None,life=777):
        b=C.create_string_buffer(data);v=View(C.addressof(b),len(data),life,self.diag(x).next_rx if ticket is None else ticket)
        return self.lib.hsu_ingest(x['state'],C.byref(v))
    def all_packets(self,x):
        for i in range(0,len(x['data']),8192):self.assertEqual(self.packet(x,x['data'][i:i+8192]),0)
    def sticky(self,x):
        self.assertEqual(self.diag(x).phase,6);self.assertEqual(self.diag(x).abort_calls,1);before=list(x['events'])
        self.assertLess(self.lib.hsu_step(x['state']),0);self.assertLess(self.prepare(x),0);self.assertLess(self.lib.hsu_abort(x['state']),0)
        self.assertEqual(x['events'],before);self.assertFalse(x['errors'])
    def test_canonical_single_packet_then_nonblocking_loader_and_mode_restore(self):
        x=self.fresh();self.assertEqual(self.prepare(x),0);self.assertEqual(x['events'],['mode'])
        self.assertEqual(self.lib.hsu_step(x['state']),0);self.assertEqual(self.ack(x),0);self.all_packets(x)
        self.assertEqual(self.lib.hsu_step(x['state']),0);self.assertEqual(self.diag(x).phase,4)
        self.assertEqual(x['loaded'],x['data']);self.assertEqual(self.lib.hsu_step(x['state']),0)
        x['ready']=True;self.assertEqual(self.lib.hsu_step(x['state']),1);self.assertEqual(self.diag(x).phase,5)
        self.assertEqual((self.diag(x).load_completed,self.diag(x).mode_left),(1,1));self.assertEqual(C.string_at(x['buffer'],len(x['data'])),x['data'])
    def test_multipart_8192_then_final_remainder_exact_content(self):
        data=bytes((n*73+n//256)%256 for n in range(16400));x=self.fresh(data)
        self.assertEqual(self.prepare(x),0);self.assertEqual(self.ack(x),0);self.all_packets(x)
        self.assertEqual((self.diag(x).packets,self.diag(x).received),(3,16400));self.lib.hsu_step(x['state']);self.assertEqual(x['loaded'],data)
    def test_geometry_and_alignment_rejected_without_any_callback(self):
        for data,kwargs in [(b'',{}),(b'x'*15,{}),(b'x'*262160,{}),(None,{'bias':1}),(None,{'capacity':4033}),(None,{'budget':0}),(None,{'budget':1000001})]:
            self.fresh(data,valid=False,**kwargs)
    def test_wrong_command_size_or_stale_tail_rejected_before_mode(self):
        for command in [b'loadSSB 0\n',b'loadSSB 16 x',b'readReg 4',b'loadSSB 4032\x00tail',b'loadSSB 4032 7']:
            x=self.fresh();self.assertLess(self.prepare(x,command),0);self.assertEqual(x['events'],['abort']);self.sticky(x)
    def test_ticket_and_sequence_overflow_rejected_before_mode(self):
        for rx,tx in [(0,1),(2**64-1,1),(1,0),(1,2**64-1)]:
            x=self.fresh();self.assertLess(self.prepare(x,rx=rx,tx=tx),0);self.assertEqual(x['events'],['abort']);self.sticky(x)
    def test_data_before_exact_ack_retirement_never_copies_or_loads(self):
        x=self.fresh();self.prepare(x);before=C.string_at(x['buffer'],len(x['data']))
        self.assertLess(self.packet(x,x['data']),0);self.assertEqual(C.string_at(x['buffer'],len(x['data'])),before);self.assertNotIn('begin',x['events']);self.sticky(x)
    def test_wrong_ack_identity_kind_value_or_failed_completion_is_fatal(self):
        for changes in [dict(lifetime=778),dict(transfer=8),dict(tx=12),dict(kind=2),dict(control_sequence=1),dict(length=3),dict(success=0)]:
            x=self.fresh();self.prepare(x);self.assertLess(self.ack(x,**changes),0);self.sticky(x)
    def test_corruption_wrong_ticket_reorder_and_duplicate_never_load(self):
        for mode in range(4):
            data=bytes((n*73+n//256)%256 for n in range(16400));x=self.fresh(data);self.prepare(x);self.ack(x)
            if mode==0:bad=bytearray(data[:8192]);bad[30]^=1;code=self.packet(x,bytes(bad))
            elif mode==1:code=self.packet(x,data[:8192],ticket=9)
            elif mode==2:code=self.packet(x,data[8192:16384])
            else:self.assertEqual(self.packet(x,data[:8192]),0);code=self.packet(x,data[:8192],ticket=8)
            self.assertLess(code,0);self.assertNotIn('begin',x['events']);self.sticky(x)
    def test_short_long_fragment_and_wrong_lifetime_rejected_not_capacity(self):
        for payload,life in [(self.canonical[:-8],777),(self.canonical+b'\0'*8,777),(self.canonical,778)]:
            x=self.fresh();self.prepare(x);self.ack(x);self.assertLess(self.packet(x,payload,life=life),0);self.sticky(x)
    def test_partial_upload_cannot_start_loader_and_missing_tail_times_out(self):
        x=self.fresh(b'a'*8208);self.prepare(x);self.ack(x);self.packet(x,x['data'][:8192])
        self.assertEqual(self.lib.hsu_step(x['state']),0);self.assertNotIn('begin',x['events'])
        x['time']=250000;self.assertLess(self.lib.hsu_step(x['state']),0);self.assertEqual(self.diag(x).fault,7);self.sticky(x)
    def test_ack_25ms_gate_does_not_use_longer_upload_budget(self):
        x=self.fresh();self.prepare(x);x['time']=25000;self.assertLess(self.ack(x),0);self.assertEqual(self.diag(x).fault,7);self.sticky(x)
    def test_regressing_and_overflowing_clock_fail_closed(self):
        for initial in [False,True]:
            x=self.fresh();x['time']=2**64-1 if initial else 100
            if initial:code=self.prepare(x)
            else:self.prepare(x);x['time']=99;code=self.ack(x)
            self.assertLess(code,0);self.assertEqual(self.diag(x).fault,6);self.sticky(x)
    def test_each_backend_failure_preserves_uncertainty_without_reexecution(self):
        for name in ['mode','begin','poll','leave']:
            x=self.fresh();x['fail']=name;code=self.prepare(x)
            if name!='mode':self.ack(x);self.all_packets(x);code=self.lib.hsu_step(x['state'])
            if name in ['poll','leave']:x['ready']=True;code=self.lib.hsu_step(x['state'])
            self.assertLess(code,0);self.assertEqual(x['events'].count(name),1);self.sticky(x)
    def test_callback_reentry_poison_prevents_next_load_stage(self):
        for name in ['mode','begin','poll','leave']:
            x=self.fresh();x['reenter']=name;code=self.prepare(x)
            if name!='mode':self.ack(x);self.all_packets(x);code=self.lib.hsu_step(x['state'])
            if name in ['poll','leave']:x['ready']=True;code=self.lib.hsu_step(x['state'])
            self.assertLess(code,0);self.assertEqual(self.diag(x).fault,9);self.sticky(x)
    def test_cancel_each_live_phase_never_restores_or_reuses_uncertain_buffer(self):
        for phase in range(4):
            x=self.fresh()
            if phase>=1:self.prepare(x)
            if phase>=2:self.ack(x)
            if phase==3:self.all_packets(x);self.lib.hsu_step(x['state'])
            self.assertLess(self.lib.hsu_abort(x['state']),0);self.assertNotIn('leave',x['events']);self.sticky(x)
    def test_ready_is_idempotent_and_new_command_cannot_rebind(self):
        x=self.fresh();self.prepare(x);self.ack(x);self.all_packets(x);self.lib.hsu_step(x['state']);x['ready']=True;self.lib.hsu_step(x['state'])
        before=list(x['events']);self.assertEqual(self.lib.hsu_step(x['state']),1);self.assertEqual(x['events'],before)
        self.assertLess(self.prepare(x),0);self.sticky(x)
    def test_input_and_diagnostic_aliases_never_overwrite_reserved_data(self):
        x=self.fresh();self.prepare(x);self.ack(x);v=View(x['buffer'],len(x['data']),777,8)
        self.assertLess(self.lib.hsu_ingest(x['state'],C.byref(v)),0);self.sticky(x)
        self.assertLess(self.lib.hsu_diagnostics(x['state'],C.cast(x['buffer'],C.POINTER(Diagnostic))),0)
    def test_original_host_sender_profile_and_multipart_wait_for_ack_and_queue_next_command(self):
        rows=[]
        for data in [self.canonical,bytes((n*73+n//256)%256 for n in range(16400))]:
            rows.append(self.original_host(data))
        if os.environ.get('HELIX_SSB_UPLOAD_TEST_ROOT'):atomic_json(self.root/'ORIGINAL_HOST_QA.json',dict(status='PASS_ORIGINAL_HOST_SSB_ACK_AND_QUEUED_COMMAND_LOOPBACK',cases=rows,hardware_accessed=False,wire_ack_completion_constructed=True,bulk_mode_and_loader_hooks_are_fakes=True))
    def original_host(self,data):
        x=self.fresh(data);runtime=self.root.parent/f'ssb_host_{uuid.uuid4().hex}';runtime.mkdir();blob=runtime/'SSB.bin';blob.write_bytes(data)
        pin=self.binding['host_client'];binary=checked(pin);listener=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);listener.bind(('127.0.0.1',0));listener.settimeout(5)
        argv=[str(binary),str(listener.getsockname()[1]),str(blob)];atomic_json(runtime/'INPUT.json',dict(binary=pin,blob=descriptor(blob),argv=argv,scope='literal loopback only'))
        gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
        project=self.root.parent.parent;record=None;code=None;error=None;sizes=[];queued=None
        with (runtime/'stdout').open('xb') as out,(runtime/'stderr').open('xb') as err:
            with (project/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);child=subprocess.Popen([sys.executable,'-c',gate,*argv],stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(runtime),kind='ORIGINAL_SSB_HOST_LOOPBACK_CLIENT',hardware_accessed=False)
                self.assertTrue(record['process_identity']);registry=project/f'state/runtime/PROCESS_HSU_HOST_{child.pid}.json'
                atomic_json(runtime/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            try:
                command,peer=listener.recvfrom(1024);self.assertEqual(self.prepare(x,command),0)
                listener.settimeout(.05)
                with self.assertRaises(socket.timeout):listener.recvfrom(9000)
                listener.settimeout(5);listener.sendto(b'\x10\0\0\0',peer);self.assertEqual(self.ack(x),0)
                while self.diag(x).received<len(data):
                    packet,source=listener.recvfrom(9000);self.assertEqual(source,peer);sizes.append(len(packet));self.assertEqual(self.packet(x,packet),0)
                self.assertEqual(self.lib.hsu_step(x['state']),0);self.assertEqual(self.diag(x).phase,4)
                queued,source=listener.recvfrom(1024);self.assertEqual(source,peer);self.assertTrue(queued.startswith(b'readReg '))
                self.assertEqual(self.lib.hsu_step(x['state']),0);self.assertEqual(self.diag(x).phase,4)
                x['ready']=True;self.assertEqual(self.lib.hsu_step(x['state']),1);listener.sendto(bytes.fromhex('df9b5713'),peer)
            except BaseException as e:error=repr(e)
            finally:
                listener.close();code=child.wait();publish_terminal(record,registry,returncode=code)
        received=C.string_at(x['buffer'],len(data));result=dict(status='PASS' if not error and code==0 else 'FAILED',returncode=code,error=error,source_bytes=len(data),datagram_lengths=sizes,source_sha256=hashlib.sha256(data).hexdigest(),received_sha256=hashlib.sha256(received).hexdigest(),queued_command=queued.decode() if queued else None,ready_before_next_reply=self.diag(x).phase==5,events=x['events'],input=descriptor(runtime/'INPUT.json'),process=descriptor(runtime/'PROCESS.json'),terminal=descriptor(runtime/'PROCESS_TERMINAL.json'),stdout=descriptor(runtime/'stdout'),stderr=descriptor(runtime/'stderr'),hardware_accessed=False)
        atomic_json(runtime/'RECEIPT.json',result);self.assertIsNone(error);self.assertEqual(code,0);self.assertEqual(received,data)
        self.assertEqual(sizes,[len(data[i:i+8192]) for i in range(0,len(data),8192)]);return descriptor(runtime/'RECEIPT.json')
if __name__=='__main__':unittest.main()
