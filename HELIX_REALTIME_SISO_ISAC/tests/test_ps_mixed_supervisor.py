"""Mixed C ownership with Host DMA fakes; separate saved-CSR adapter replay."""
from pathlib import Path
import ctypes as C,os,unittest
from helix_isac.storage import PROJECT,load,checked,descriptor,atomic_json
import test_dma_rx_owner as rxchecks
import register_rpc_checks as rpc
from test_ps_rx_dispatch import Reply
from wire_event_checks import NOW,READ,WRITE

ATTEST=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64)
PREPARE=C.CFUNCTYPE(C.c_int,C.c_void_p,C.POINTER(Reply),C.c_uint64,C.c_uint64)
POLL=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,*([C.POINTER(C.c_uint64)]*3))
ACK=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64)
ABORT=C.CFUNCTYPE(None,C.c_void_p)
class WireOps(C.Structure):
    _fields_=[('context',C.c_void_p),('attest',ATTEST),('prepare',PREPARE),('poll',POLL),('ack',ACK),('abort',ABORT)]


def configure(cls):
    if name:=os.environ.get('HELIX_MIXED_SUPERVISOR_TEST_ROOT'):cls.root=Path(name)
    else:cls.root=Path(checked(load(PROJECT/'results/mixed_supervisor_validation_001/ACCEPTED_NATIVE.json')['receipt'])).parent
    old=os.environ.get('HELIX_DMA_RX_TEST_ROOT');os.environ['HELIX_DMA_RX_TEST_ROOT']=str(cls.root)
    try:rxchecks.NativeDmaRxOwnerTests.setUpClass.__func__(cls)
    finally:
        if old is None:os.environ.pop('HELIX_DMA_RX_TEST_ROOT')
        else:os.environ['HELIX_DMA_RX_TEST_ROOT']=old
    lib=cls.lib
    for name in ['hmp_size','hmp_wire_size','hpr_host_size','hwe_size','hle_size']:getattr(lib,name).restype=C.c_size_t
    lib.hmp_init.argtypes=[C.c_void_p,C.c_uint32]
    for name in ['hmp_object','hmp_buffer']:
        getattr(lib,name).argtypes=[C.c_void_p,C.c_uint32];getattr(lib,name).restype=C.c_void_p
    lib.hmp_info.argtypes=[C.c_void_p,C.c_uint32];lib.hmp_info.restype=C.c_uint64
    lib.hmp_trace.argtypes=[C.c_void_p,C.c_uint32];lib.hmp_trace.restype=C.c_uint32
    lib.hmp_clock.argtypes=[C.c_void_p];lib.hmp_clock.restype=C.c_uint64
    lib.hmp_now.argtypes=[C.c_void_p,C.c_uint64]
    lib.hmp_advance.argtypes=[C.c_void_p,C.c_uint32,C.c_uint64]
    lib.hmp_completion.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint32]
    lib.hmp_fail.argtypes=[C.c_void_p,C.c_uint32,C.c_uint32]
    lib.hpr_host_dispatch.argtypes=[C.c_void_p];lib.hpr_host_dispatch.restype=C.c_void_p
    lib.hpr_host_init.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int]
    lib.hms_init.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,NOW,C.c_void_p,C.c_uint32]
    lib.hms_attach_wire.argtypes=[C.c_void_p,C.POINTER(WireOps),C.c_uint64]
    for name in ['hms_arm','hms_step','hms_stop']:getattr(lib,name).argtypes=[C.c_void_p]
    lib.hmw_init.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,NOW,READ,WRITE,C.c_void_p,NOW,READ,WRITE,C.c_void_p]
    lib.hmw_ops.argtypes=[C.c_void_p,C.POINTER(WireOps)]


class MixedSupervisorTests(unittest.TestCase):
    transaction=rxchecks.NativeDmaRxOwnerTests.transaction
    @classmethod
    def setUpClass(cls):configure(cls)
    def info(self,x,*fields):return tuple(self.lib.hmp_info(x['f'],v) for v in fields)
    def trace(self,x):return [v for i in range(512) if (v:=self.lib.hmp_trace(x['f'],i))]
    def fresh(self,*,alias=0,budget=25000,valid=True,attach=True,wire_fail=None,custom_clock=None):
        lib=self.lib;payload=self.transaction();back=C.create_string_buffer(lib.hmp_size()+63);f=(C.addressof(back)+63)&~63
        self.assertEqual(lib.hmp_init(f,alias),0);a=C.create_string_buffer(lib.hpr_host_size())
        self.assertEqual(lib.hpr_host_init(a,lib.hmp_object(f,0),payload[0],0),0);d=lib.hpr_host_dispatch(a);s=lib.hmp_object(f,2)
        clock=NOW(lambda _:custom_clock(payload[1],payload[5]) if custom_clock else lib.hmp_clock(f))
        code=lib.hms_init(s,d,lib.hmp_object(f,1),clock,None,budget);self.assertEqual(code==0,valid)
        x=dict(f=f,s=s,payload=payload,adapter=a,dispatch=d,events=[],ready=False,delivered=False,prepared=None,wrong=None,aborts=0,fail=wire_fail,reenter=None,ack_advance=0,callback_errors=[])
        def action(name):
            x['events'].append(name)
            if x['reenter']==name:x['reenter']=None;lib.hms_arm(s)
            return -1 if x['fail']==name else 0
        def attest(_,life,tx,deadline):
            self.assertEqual((life,tx),(777,1));return action('attest')
        def prepare(_,pointer,tx,deadline):
            v=pointer.contents;x['prepared']=(v.lifetime,v.transfer,tx,v.control_sequence,v.kind,C.string_at(v.data,v.length))
            x['ready']=x['delivered']=False
            self.assertNotIn(21,self.trace(x)[-1:]);return action('prepare')
        def poll(_,deadline,life,ticket,tx):
            if action('poll'):return -1
            if not x['ready'] or x['delivered']:return 0
            values=list(x['prepared'][:3])
            if x['wrong'] is not None:values[x['wrong']]+=1
            life[0],ticket[0],tx[0]=values;x['delivered']=True;return 1
        def ack(_,ticket,tx,deadline):
            self.assertEqual((ticket,tx),x['prepared'][1:3]);self.assertEqual(self.info(x,1),(1,))
            lib.hmp_now(f,lib.hmp_clock(f)+x['ack_advance']);return action('ack')
        def abort(_):x['aborts']+=1
        def safe(fn):
            def call(*args):
                try:return fn(*args)
                except BaseException as error:x['callback_errors'].append(repr(error));return -1
            return call
        callbacks=(ATTEST(safe(attest)),PREPARE(safe(prepare)),POLL(safe(poll)),ACK(safe(ack)),ABORT(abort));ops=WireOps(None,*callbacks)
        self.addCleanup(lambda:(back,a,clock,callbacks,ops,x))
        if valid and attach:self.assertEqual(lib.hms_attach_wire(s,C.byref(ops),25000),-1 if wire_fail=='attest' else 0)
        x['ops']=ops;return x
    def request(self,x,data=None,actual=None,flags=5):
        lib=self.lib;self.assertEqual(lib.hms_arm(x['s']),0);data=x['payload'][3] if data is None else data
        C.memset(lib.hmp_buffer(x['f'],0),0xa5,512);C.memmove(lib.hmp_buffer(x['f'],0),data,len(data))
        lib.hmp_completion(x['f'],0,flags,len(data) if actual is None else actual);code=lib.hms_step(x['s'])
        self.assertFalse(x['callback_errors']);return code
    def done(self,x):
        x['ready']=True;self.lib.hmp_completion(x['f'],1,5,0);code=self.lib.hms_step(x['s'])
        self.assertFalse(x['callback_errors']);return code
    def sticky(self,x,completed=0,retired=0):
        self.assertFalse(x['callback_errors']);self.assertEqual(self.info(x,0,1,2,4,6),(5,6,4,completed,retired));self.assertEqual(x['aborts'],1)
        before=(self.trace(x),len(x['events']))
        for name in ['hms_arm','hms_step','hms_stop']:self.assertLess(getattr(self.lib,name)(x['s']),0)
        self.assertEqual((self.trace(x),len(x['events'])),before);self.assertEqual(x['aborts'],1)

    def test_mixed_replies_and_no_reply_keep_three_sequences_separate(self):
        x=self.fresh();rows=[]
        for n,data in enumerate([b'readReg 6\n',x['payload'][3],b'readReg 6\n',b'writeReg 4 7\n',b'readReg 6\n'],1):
            code=self.request(x,data)
            if n==4:self.assertEqual(code,2);rows.append([n,0,0]);continue
            self.assertEqual(code,0);row=x['prepared'];self.assertEqual(self.done(x),1);rows.append([row[1],row[2],row[3]])
            if n==2:self.assertEqual(row[5],x['payload'][4])
        self.assertEqual(rows,[[1,1,0],[2,2,1],[3,3,0],[4,0,0],[5,4,0]])
        self.assertEqual(self.info(x,4,5,6,7,8,9,10,11),(4,1,4,5,5,4,4,0))
        self.assertEqual(x['payload'][1][0],x['payload'][5]);self.assertFalse(x['payload'][2])
        if os.environ.get('HELIX_MIXED_SUPERVISOR_TEST_ROOT'):
            atomic_json(self.root/'MIXED_OWNER_QA.json',dict(status='PASS_MIXED_OWNER_THREE_DISTINCT_SEQUENCES_HOST_FAKES',rows=rows,final=list(self.info(x,4,5,6,7,8,9,10,11)),
                tests=descriptor(Path(__file__)),wire_events_constructed=True,dma_cache_device_hooks_constructed=True,hardware_accessed=False))

    def test_ioc_alone_keeps_hpr_and_tx_storage_owned(self):
        x=self.fresh();self.assertEqual(self.request(x),0);self.lib.hmp_completion(x['f'],1,5,0)
        self.assertEqual(self.lib.hms_step(x['s']),0);self.assertEqual(self.info(x,1,4,10),(4,0,0))
        x['ready']=True;self.assertEqual(self.lib.hms_step(x['s']),1);self.assertEqual(self.info(x,4,10),(1,1))

    def test_wire_first_still_waits_for_dma_cache_completion(self):
        x=self.fresh();self.assertEqual(self.request(x,b'readReg 6\n'),0);x['ready']=True
        self.assertEqual(self.lib.hms_step(x['s']),0);self.assertEqual(self.info(x,1,4),(3,0))
        self.assertEqual(self.done(x),1);self.assertEqual(self.info(x,4),(1,))

    def test_wrong_lifetime_rx_ticket_or_tx_sequence_faults_without_ack(self):
        for n in range(3):
            x=self.fresh();self.assertEqual(self.request(x),0);x['wrong']=n;self.assertLess(self.done(x),0)
            self.assertNotIn('ack',x['events']);self.sticky(x);self.assertEqual(self.info(x,11),(1,))

    def test_error_plus_ioc_has_priority_over_exact_mac_event(self):
        x=self.fresh();self.assertEqual(self.request(x),0);x['ready']=True;self.lib.hmp_completion(x['f'],1,7,0)
        self.assertLess(self.lib.hms_step(x['s']),0);self.assertNotIn('ack',x['events']);self.sticky(x)

    def test_exact_deadline_expiry_performs_no_new_io(self):
        x=self.fresh();self.assertEqual(self.request(x),0);before=self.trace(x);events=len(x['events'])
        self.lib.hmp_now(x['f'],25000);self.assertLess(self.lib.hms_step(x['s']),0)
        self.assertEqual(self.trace(x),before);self.assertEqual(len(x['events']),events);self.sticky(x)

    def test_deadline_includes_hpr_handler_and_prevents_tx_submission(self):
        x=self.fresh(custom_clock=lambda pos,total:25000 if pos[0]==total else 0)
        self.assertLess(self.request(x),0);self.assertEqual(x['payload'][1][0],x['payload'][5])
        self.assertNotIn(21,self.trace(x));self.assertNotIn('prepare',x['events']);self.sticky(x)

    def test_slow_tx_start_is_uncertain_and_never_retried(self):
        x=self.fresh();self.lib.hmp_advance(x['f'],22,25000);self.assertLess(self.request(x),0)
        self.assertIn(22,self.trace(x));self.sticky(x)

    def test_empty_command_consumes_no_tx_ticket(self):
        x=self.fresh();self.assertEqual(self.request(x,b' \t,\r\n'),2)
        self.assertEqual(self.info(x,4,5,7,8,9),(0,1,1,1,0));self.assertNotIn('prepare',x['events'])
        self.assertEqual(self.request(x,b'readReg 6\n'),0);self.assertEqual(x['prepared'][1:3],(2,1));self.assertEqual(self.done(x),1)

    def test_receive_errors_and_short_stale_tail_never_dispatch(self):
        for flags,length in [(7,96),(5,95),(5,0),(5,128)]:
            x=self.fresh();self.assertLess(self.request(x,actual=length,flags=flags),0)
            self.assertEqual(x['payload'][1][0],26);self.assertNotIn(21,self.trace(x));self.sticky(x)

    def test_all_dma_callback_failure_stages_stop_without_reexecution(self):
        for side in [0,1]:
            for stage in range(1,5):
                x=self.fresh();self.lib.hmp_fail(x['f'],side,stage)
                if side==0 and stage<=2:code=self.lib.hms_arm(x['s'])
                else:
                    code=self.request(x)
                    if side==1 and stage>2:self.assertEqual(code,0);code=self.done(x)
                self.assertLess(code,0);self.sticky(x)

    def test_wire_callback_reentry_is_sticky_before_mm2s(self):
        x=self.fresh();x['reenter']='prepare';self.assertLess(self.request(x),0)
        self.assertNotIn(22,self.trace(x));self.sticky(x)

    def test_each_wire_callback_failure_stops_and_ack_failure_keeps_uncertainty(self):
        for name in ['attest','prepare','poll','ack']:
            x=self.fresh(wire_fail=name)
            if name=='attest':self.sticky(x);continue
            code=self.request(x)
            if name!='prepare':self.assertEqual(code,0);code=self.done(x)
            self.assertLess(code,0);self.sticky(x,retired=int(name=='ack'))
            if name=='ack':self.assertEqual(self.info(x,10),(1,))

    def test_clock_regression_fails_without_control_or_tx(self):
        x=self.fresh();self.lib.hmp_now(x['f'],100);self.assertEqual(self.lib.hms_arm(x['s']),0)
        self.lib.hmp_now(x['f'],99);self.assertLess(self.lib.hms_step(x['s']),0);self.sticky(x)

    def test_alias_budget_and_missing_attestation_rejected(self):
        for alias in [1,2,4]:
            x=self.fresh(alias=alias,valid=False);self.assertEqual(self.trace(x),[])
        for budget in [0,25001]:
            x=self.fresh(budget=budget,valid=False);self.assertEqual(self.trace(x),[])
        x=self.fresh(attach=False);self.assertLess(self.lib.hms_arm(x['s']),0);self.assertEqual(self.trace(x),[])

    def test_completed_error_reply_is_acked_once_then_service_stays_faulted(self):
        x=self.fresh();q=load(checked(self.control_replay));bad=next(t for t in q['transactions'] if t['case']==5)
        self.assertEqual(self.request(x,checked(bad['envelope']).read_bytes()),0)
        self.assertNotEqual(rpc.WIRE.unpack(x['prepared'][5][32:])[10],0)
        self.assertLess(self.done(x),0);self.assertEqual(x['events'].count('ack'),1);self.sticky(x,completed=1,retired=1)

    def test_stop_rx_or_after_ioc_poisons_once_without_further_dma_io(self):
        for pending in [False,True]:
            x=self.fresh()
            if pending:self.assertEqual(self.request(x),0);self.lib.hmp_completion(x['f'],1,5,0);self.assertEqual(self.lib.hms_step(x['s']),0)
            else:self.assertEqual(self.lib.hms_arm(x['s']),0)
            before=self.trace(x);self.assertLess(self.lib.hms_stop(x['s']),0);self.assertEqual(self.trace(x),before);self.sticky(x)

    def test_late_ack_retirement_is_preserved_but_not_counted_as_success(self):
        x=self.fresh();self.assertEqual(self.request(x),0);x['ack_advance']=25000;self.assertLess(self.done(x),0)
        self.assertEqual(self.info(x,10),(1,));self.sticky(x,retired=1)

    def test_reinitialization_and_rearm_cannot_reuse_pending_allocations(self):
        x=self.fresh();self.assertEqual(self.request(x),0);before=self.trace(x)
        clock=NOW(lambda _:0);self.assertLess(self.lib.hms_init(x['s'],x['dispatch'],self.lib.hmp_object(x['f'],1),clock,None,25000),0)
        self.assertLess(self.lib.hms_arm(x['s']),0);self.assertEqual(self.trace(x),before);self.sticky(x)


class MixedWireReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):configure(cls)
    def source(self,fail_ack=False):
        n=load(checked(load(self.root/'NATIVE_INPUT.json')['mac_replay']))
        lib=self.lib;states=[C.create_string_buffer(lib.hmp_wire_size()),C.create_string_buffer(lib.hwe_size()),C.create_string_buffer(lib.hle_size())]
        contexts=[];callbacks=[]
        for kinds in [(1,2),(42,43)]:
            tape=[r for r in n['source_rows'] if r['kind'] in kinds];ctx=dict(tape=tape,pos=0,clock=0,ack=False,errors=[]);contexts.append(ctx)
            def take(kind,offset,value=0,ctx=ctx,kinds=kinds):
                row=ctx['tape'][ctx['pos']];ctx['pos']+=1
                assert (row['kind'],row['offset'])==(kind,offset)
                if kind==kinds[1]:assert row['value']==value
                for key in ['request','reply','model_observation']:checked(row[key])
                ctx['clock']=row['cycle'];return row
            def read(_,offset,deadline,data,ctx=ctx,take=take,kinds=kinds):
                try:
                    row=take(kinds[0],offset);data[0]=row['data']
                    return -1 if fail_ack and ctx['ack'] else 0
                except BaseException as e:ctx['errors'].append(repr(e));return -1
            def write(_,offset,value,deadline,ctx=ctx,take=take,kinds=kinds):
                try:
                    take(kinds[1],offset,value)
                    if (offset,value)==(32,5):ctx['ack']=True
                    return 0
                except BaseException as e:ctx['errors'].append(repr(e));return -1
            # Separate saved CSR tapes have their own monotonic model clocks;
            # this is component replay, not joint fresh timing or hardware.
            callbacks.extend([NOW(lambda _,ctx=ctx:ctx['clock']*64//10000),READ(read),WRITE(write)])
        self.addCleanup(lambda:(states,callbacks,contexts))
        self.assertEqual(lib.hmw_init(states[0],states[1],len(states[1]),states[2],len(states[2]),777,128,*callbacks[:3],None,*callbacks[3:],None),0)
        ops=WireOps();self.assertEqual(lib.hmw_ops(states[0],C.byref(ops)),0);self.addCleanup(lambda:ops)
        self.assertEqual(ops.attest(ops.context,777,1,1000000),0)
        return states,ops,contexts,n
    def reply(self,n,job):
        row=n['jobs'][job-1];data=checked(row['packed']).read_bytes();storage=C.create_string_buffer(data);self.addCleanup(lambda:storage)
        return Reply(C.addressof(storage),96,777,job if job<=5 else job+1,job,2)
    def poll(self,ops):
        values=[C.c_uint64(99) for _ in range(3)]
        for _ in range(16):
            code=ops.poll(ops.context,1000000,*[C.byref(v) for v in values])
            if code:break
        return code,[v.value for v in values]
    def test_nine_saved_exact_csr_transactions_translate_control_to_global_tx(self):
        states,ops,contexts,n=self.source();rows=[]
        for tx in range(1,10):
            if tx==6:
                storage=C.create_string_buffer(bytes.fromhex('0500feca'));self.addCleanup(lambda:storage);v=Reply(C.addressof(storage),4,777,6,0,1)
            else:v=self.reply(n,tx if tx<6 else tx-1)
            self.assertEqual(ops.prepare(ops.context,C.byref(v),tx,1000000),0)
            self.assertEqual(self.poll(ops),(1,[777,tx,tx]));self.assertEqual(ops.ack(ops.context,tx,tx,1000000),0)
            rows.append([v.transfer,v.control_sequence,tx])
        self.assertEqual(rows[6],[7,6,7])
        for ctx in contexts:self.assertEqual(ctx['pos'],len(ctx['tape']));self.assertFalse(ctx['errors'])
        if os.environ.get('HELIX_MIXED_SUPERVISOR_TEST_ROOT'):
            atomic_json(self.root/'MIXED_WIRE_REPLAY_QA.json',dict(status='PASS_NINE_SAVED_CSR_TUPLE_TRANSLATIONS_NOT_FRESH_EXECUTION',rows=rows,
                tape_positions=[ctx['pos'] for ctx in contexts],independent_saved_csr_clocks=True,original_saved_mac_replay=load(self.root/'NATIVE_INPUT.json')['mac_replay'],hardware_accessed=False))
    def test_wrong_global_sequence_or_control_payload_is_rejected_before_new_io(self):
        for variant in ['global','control','kind','length','life']:
            states,ops,contexts,n=self.source();v=self.reply(n,1);before=[ctx['pos'] for ctx in contexts]
            if variant=='control':v.control_sequence=2
            elif variant=='kind':v.kind=1
            elif variant=='length':v.length=95
            elif variant=='life':v.lifetime=778
            self.assertLess(ops.prepare(ops.context,C.byref(v),2 if variant=='global' else 1,1000000),0)
            self.assertEqual([ctx['pos'] for ctx in contexts],before)
    def test_ack_readback_failure_cannot_be_replayed_or_rebound(self):
        states,ops,contexts,n=self.source(fail_ack=True);v=self.reply(n,1)
        self.assertEqual(ops.prepare(ops.context,C.byref(v),1,1000000),0);self.assertEqual(self.poll(ops),(1,[777,1,1]))
        self.assertLess(ops.ack(ops.context,1,1,1000000),0);before=[ctx['pos'] for ctx in contexts]
        self.assertLess(ops.ack(ops.context,1,1,1000000),0);self.assertLess(ops.attest(ops.context,777,1,1000000),0)
        self.assertEqual([ctx['pos'] for ctx in contexts],before)
