"""Callback fault models and actual Host/RTL evidence remain separate."""
from dataclasses import asdict
from pathlib import Path
import struct,tempfile,unittest
from helix_isac.storage import PROJECT,load,checked,atomic_bytes,atomic_json,descriptor
from helix_isac.transport.rxr1_control import *
from helix_isac.transport.rxs1 import Status


class Clock:
    def __init__(self):self.now=0
    def __call__(self):return self.now


class SocketModel:
    def __init__(self,wires=()):self.wires=list(wires);self.closed=False
    def close(self):self.closed=True
    def recvmsg_into(self,buffers,ancillary,flags):
        if not self.wires:raise BlockingIOError()
        wire=self.wires.pop(0);buffers[0][:len(wire)]=wire
        return len(wire),[],0,('127.0.0.1',1234)


class BusModel:
    """Explicit register callback model, not a new RTL/hardware observation."""
    def __init__(self,clock):
        self.clock=clock;self.stage={};self.mask=0;self.held=False;self.pending=False;self.info=False
        self.cookie=0;self.last_op=0;self.generation=0;self.fault=0;self.bank=[];self.calls=[];self.hook=None
        self.no_bank=False;self.info_words=[]
    def state(self):return (0 if self.pending else 64)|(1 if not (self.pending or self.info or self.fault) else 0)|(2 if self.held else 0)|(4 if self.fault else 0)|(8 if self.info else 0)|(16 if self.pending else 0)
    def __call__(self,kind,offset,value,deadline):
        self.clock.now+=1;self.calls.append((kind,offset,value));reply=self.access(kind,offset,value)
        if self.hook:return self.hook(kind,offset,value,reply) or reply
        return reply
    def access(self,kind,offset,value):
        data=0
        if kind=='W':
            if offset==CANCEL:self.fault|=32
            elif offset in range(COOKIE,TICKET+8,4):
                self.stage[offset]=value;self.mask|=1<<((offset-COOKIE)//4)
            elif offset==COMMAND:
                u64=lambda i:self.stage.get(i,0)|self.stage.get(i+4,0)<<32
                if value==INFO_LATCH:
                    self.generation+=1;s=self.state();self.info=True
                    self.info_words=[0x31495852,0x10010,s,self.fault,self.generation,0,self.cookie&0xffffffff,self.cookie>>32,0,0,1,0,15,32,self.last_op,0]
                elif value==INFO_RELEASE:self.info=False;self.mask=0
                elif value==RELEASE:self.held=False;self.pending=False;self.mask=0
                else:
                    self.cookie=u64(COOKIE);self.last_op=value;self.pending=True;self.held=not self.no_bank;self.mask=0
                    self.bank=[0]*32;self.bank[:4]=[0x31535852,1,32,{1:51,2:645,3:305,4:513}[value]]
                    nonce=u64(NONCE);ticket=u64(TICKET) if value==START else (self.cookie if value==PREPARE else 1)
                    for i,x in [(4,nonce),(6,1),(8,self.cookie),(10,1),(30,ticket)]:self.bank[i:i+2]=[x&0xffffffff,x>>32]
                    self.bank[29]=value
        else:
            data={ID:MAP_ID,VER:VERSION,STATE:self.state(),FAULTS:self.fault,MASKS:self.mask}.get(offset,0)
            if INFO<=offset<INFO+64:data=self.info_words[(offset-INFO)//4]
            if BANK<=offset<BANK+128:data=self.bank[(offset-BANK)//4]
        return Reply(kind,offset,0,data)


class ControlModelTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name);self.clock=Clock();self.bus=BusModel(self.clock);self.records=[]
        self.owner=RegisterOwner(self.bus,self.sink,clock=self.clock)
    def tearDown(self):self.temp.cleanup()
    def sink(self,record,blobs):
        bucket=self.root/f'{record["ordinal"]}_{record["phase"]}';pins={}
        for name,data in blobs.items():p=bucket/name;atomic_bytes(p,data);pins[name]=descriptor(p)
        p=bucket/'RECORD.json';atomic_json(p,dict(record,blobs=pins));self.records.append(descriptor(p));return descriptor(p)
    def opened(self):self.owner.open();return self.owner
    def test_clean_bootstrap_and_command_staging_have_durable_bank_barrier(self):
        self.opened();raw=self.owner.transact(PREPARE,0x123456789abcdef0);self.assertEqual(Status.decode(raw).cookie,1)
        phases=[load(p and checked(p))['phase'] for p in self.records]
        self.assertIn('frozen_info_before_release',phases);self.assertIn('frozen_bank_before_release',phases)
        self.assertFalse(self.bus.held);self.assertEqual(self.owner.attempt['bank_mask'],0xffffffff)
    def test_each_partial_bank_failure_preserves_prefix_and_issues_only_cancel(self):
        for failed_word in range(32):
            with self.subTest(word=failed_word):
                clock=Clock();bus=BusModel(clock);owner=RegisterOwner(bus,self.sink,clock=clock);owner.open()
                def hook(kind,offset,value,reply):
                    if kind=='R' and offset==BANK+4*failed_word:raise OSError('read failed')
                bus.hook=hook
                with self.assertRaisesRegex(ControlError,'read failed'):owner.transact(PREPARE,1)
                self.assertEqual(owner.attempt['bank_mask'],(1<<failed_word)-1)
                self.assertEqual(len(owner.attempt['bank_words']),failed_word)
                self.assertTrue(bus.held);self.assertEqual(bus.calls[-1],('W',CANCEL,1))
    def test_each_info_word_failure_retains_context_and_does_not_release(self):
        for word in range(16):
            with self.subTest(word=word):
                clock=Clock();bus=BusModel(clock);owner=RegisterOwner(bus,self.sink,clock=clock)
                def hook(kind,offset,value,reply):
                    if kind=='R' and offset==INFO+4*word:raise OSError('info failed')
                bus.hook=hook
                with self.assertRaisesRegex(ControlError,'info failed'):owner.open()
                self.assertEqual(owner.attempt['info_mask'],(1<<word)-1);self.assertTrue(bus.info)
    def test_each_command_stage_failure_cannot_auto_rearm(self):
        for stage in range(6):
            with self.subTest(stage=stage):
                clock=Clock();bus=BusModel(clock);owner=RegisterOwner(bus,self.sink,clock=clock);owner.open()
                def hook(kind,offset,value,reply):
                    if kind=='W' and offset==COOKIE+stage*4:raise OSError('stage failed')
                bus.hook=hook
                with self.assertRaisesRegex(ControlError,'stage failed'):owner.transact(PREPARE,1)
                calls=len(bus.calls)
                with self.assertRaises(ControlError):owner.transact(PREPARE,1)
                self.assertEqual(len(bus.calls),calls)
    def test_frozen_clock_missing_bank_has_finite_poll_budget(self):
        self.opened();self.bus.no_bank=True;self.clock.now=0
        with self.assertRaisesRegex(ControlError,'CONTROL_(POLL_LIMIT|IO_BUDGET)'):self.owner.transact(PREPARE,1)
        self.assertLessEqual(len(self.owner.attempt['io']),1024)
    def test_one_absolute_deadline_is_shared_by_all_callbacks(self):
        self.opened();seen=[]
        def hook(kind,offset,value,reply):
            seen.append(self.owner.deadline);self.clock.now+=1000
        self.bus.hook=hook
        with self.assertRaisesRegex(ControlError,'CONTROL_DEADLINE'):self.owner.transact(PREPARE,1)
        self.assertEqual(len(set(seen)),1)
    def test_fault_in_complete_late_bank_has_priority_and_is_saved(self):
        self.opened()
        def hook(kind,offset,value,reply):
            if kind=='R' and offset==BANK+24*4:return Reply(kind,offset,0,128)
            if kind=='R' and offset==BANK+31*4:self.clock.now=self.owner.deadline+1
        self.bus.hook=hook
        with self.assertRaisesRegex(ControlError,'RX_STATUS_FAULT'):self.owner.transact(PREPARE,1)
        self.assertEqual(self.owner.attempt['bank_mask'],0xffffffff);self.assertTrue(self.bus.held)
        self.assertTrue(any(load(checked(p))['phase']=='frozen_bank_before_release' for p in self.records))
    def test_healthy_complete_late_bank_is_rejected_without_release(self):
        self.opened()
        def hook(kind,offset,value,reply):
            if kind=='R' and offset==BANK+31*4:self.clock.now=self.owner.deadline+1
        self.bus.hook=hook
        with self.assertRaisesRegex(ControlError,'CONTROL_DEADLINE'):self.owner.transact(PREPARE,1)
        self.assertTrue(self.bus.held)
    def test_sink_failure_before_release_preserves_bank_and_cancels(self):
        self.opened();original=self.owner.sink
        def sink(record,blobs):
            if record['phase']=='frozen_bank_before_release':raise OSError('fsync failed')
            return original(record,blobs)
        self.owner.sink=sink
        with self.assertRaisesRegex(ControlError,'fsync failed'):self.owner.transact(PREPARE,1)
        self.assertTrue(self.bus.held);self.assertIsNotNone(self.owner.cancel_attempt)
    def test_dirty_or_orphan_context_is_rejected_without_adoption(self):
        for field,value in [('mask',1),('held',True),('info',True),('pending',True),('last_op',START)]:
            with self.subTest(field=field):
                clock=Clock();bus=BusModel(clock);setattr(bus,field,value);owner=RegisterOwner(bus,self.sink,clock=clock)
                with self.assertRaises(ControlError):owner.open()
                self.assertFalse(owner.opened)
    def test_reply_association_and_axi_error_do_not_release(self):
        for code in [0,2]:
            clock=Clock();bus=BusModel(clock);owner=RegisterOwner(bus,self.sink,clock=clock);owner.open()
            def hook(kind,offset,value,reply):
                if kind=='R' and offset==BANK:return Reply(kind,offset+4 if code==0 else offset,code,reply.value)
            bus.hook=hook
            with self.assertRaises(ControlError):owner.transact(PREPARE,1)
            self.assertEqual(owner.attempt['bank_mask'],0);self.assertTrue(bus.held)
    def test_invalid_reservation_is_rejected_before_start(self):
        self.opened()
        def hook(kind,offset,value,reply):
            if kind=='R' and offset==BANK+30*4:return Reply(kind,offset,0,9)
        self.bus.hook=hook
        with self.assertRaisesRegex(ControlError,'INVALID_PREPARE_RESERVATION'):self.owner.transact(PREPARE,1)
        self.assertEqual(self.bus.last_op,PREPARE)
    def test_reentry_poison_survives_caught_callback(self):
        self.opened();attempted=False
        def hook(kind,offset,value,reply):
            nonlocal attempted
            if not attempted:
                attempted=True
                try:self.owner.transact(PREPARE,1)
                except ControlError:pass
        self.bus.hook=hook
        with self.assertRaisesRegex(ControlError,'CONTROL_REENTRY'):self.owner.transact(PREPARE,1)
        self.assertEqual(self.owner.first_error,'CONTROL_REENTRY')
    def test_cancel_is_attempted_once_and_does_not_claim_rf_stop(self):
        self.owner.cancel('first');self.owner.cancel('second')
        self.assertEqual(self.owner.first_error,'first');self.assertEqual(len(self.bus.calls),1)
        self.assertEqual(self.owner.cancel_attempt['status'],'FRONTEND_WRITE_ACCEPTED_RF_STOP_UNKNOWN')
    def test_cookie_exhaustion_never_wraps_or_sends_new_command(self):
        self.opened();self.owner.last_cookie=MAX64
        with self.assertRaisesRegex(ControlError,'COMMAND_COOKIE_EXHAUSTED'):self.owner.transact(PREPARE,1)
        self.assertEqual(self.bus.last_op,0)
    def test_socket_setup_failure_cancels_prepared_ticket(self):
        self.opened()
        def bad_socket():raise OSError('socket setup failed')
        controller=SessionController(self.owner,expected_nonce=1,source_kind='RTL_COMPONENT_SIMULATION',socket_factory=bad_socket,event_sink=None,failure_sink=lambda r,b:self.sink(dict(r,ordinal=99,phase="failure"),b))
        with self.assertRaisesRegex(ControlError,'socket setup failed'):controller.start(('127.0.0.1',1234))
        self.assertEqual(controller.state,'FAILED');self.assertEqual(self.bus.last_op,PREPARE)
    def test_missing_nonce_or_source_kind_rejected_before_io(self):
        for nonce,kind in [(True,'RTL_COMPONENT_SIMULATION'),(0,'RTL_COMPONENT_SIMULATION'),(1,'GUESSED')]:
            with self.assertRaises(ControlError):SessionController(self.owner,expected_nonce=nonce,source_kind=kind,socket_factory=None,event_sink=None,failure_sink=None)
        self.assertEqual(self.bus.calls,[])

    def controller(self,wires,event_sink=None):
        from helix_isac.transport.rxm_socket import PreparedSocket
        self.opened();sock=SocketModel(wires)
        def failure_sink(record,blobs):return self.sink(dict(record,ordinal=99,phase='failure'),blobs)
        controller=SessionController(self.owner,expected_nonce=0x123456789abcdef0,source_kind='RTL_COMPONENT_SIMULATION',
            socket_factory=lambda:PreparedSocket(sock,{}),event_sink=event_sink,failure_sink=failure_sink)
        controller.start(('127.0.0.1',1234));return controller,sock

    def test_data_fault_durably_preserves_partial_and_rejected_bytes(self):
        source=load(PROJECT/'results/rxs1_session_003/CROSS_LANGUAGE.json');wire=checked(source['datagrams'][0]).read_bytes()
        changed=wire[:-1]+bytes([wire[-1]^1]);controller,sock=self.controller([wire,changed])
        with self.assertRaisesRegex(ControlError,'CONFLICTING_DUPLICATE'):controller.poll()
        self.assertTrue(sock.closed);evidence=load(checked(controller.failure_barrier))
        self.assertEqual(evidence['receiver']['acknowledged_events'],0);self.assertEqual(len(evidence['receiver']['wire_log']),2)
        self.assertEqual(checked(evidence['blobs']['rejected_prefix.bin']).read_bytes(),changed)
        name=evidence['receiver']['partial'][0]['packets'][0]['blob']
        self.assertEqual(checked(evidence['blobs'][name]).read_bytes(),wire[128:])

    def test_event_sink_failure_never_acks_or_erases_received_grid(self):
        source=load(PROJECT/'results/rxs1_session_003/CROSS_LANGUAGE.json');wires=[checked(x).read_bytes() for x in source['datagrams'][:12]]
        def fail(pending,binding):raise OSError('event fsync failed')
        controller,sock=self.controller(wires,fail)
        with self.assertRaisesRegex(ControlError,'event fsync failed'):controller.poll()
        self.assertTrue(sock.closed);self.assertEqual(len(controller.receiver.peek()),1)
        evidence=load(checked(controller.failure_barrier));name=evidence['receiver']['pending'][0]['raw']
        self.assertEqual(checked(evidence['blobs'][name]).read_bytes(),checked(source['grids'][0]['raw']).read_bytes())

    def test_resume_start_failure_closes_new_socket(self):
        from helix_isac.transport.rxm_socket import PreparedSocket
        controller,old=self.controller([]);controller.stop();controller.finish();self.assertTrue(old.closed)
        new=SocketModel();controller.socket_factory=lambda:PreparedSocket(new,{})
        def hook(kind,offset,value,reply):
            if kind=='W' and offset==COMMAND and value==START:return Reply(kind,offset,2)
        self.bus.hook=hook
        with self.assertRaisesRegex(ControlError,'AXI_RESPONSE_2'):controller.start(('127.0.0.1',1234))
        self.assertTrue(new.closed);self.assertIsNone(controller.receiver)

    def test_failure_sink_error_preserves_original_first_error(self):
        source=load(PROJECT/'results/rxs1_session_003/CROSS_LANGUAGE.json');wire=checked(source['datagrams'][0]).read_bytes()
        controller,sock=self.controller([wire,wire[:-1]+bytes([wire[-1]^1])])
        def fail(record,blobs):raise OSError('failure sink unavailable')
        controller.failure_sink=fail
        with self.assertRaisesRegex(ControlError,'CONFLICTING_DUPLICATE'):controller.poll()
        self.assertTrue(sock.closed);self.assertEqual(controller.failure_sink_error,'failure sink unavailable')


class ControlEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/rxr1_control_008'
    def test_real_axi_and_udp_outputs_have_exact_source_identity(self):
        j=load(self.root/'CONTROL_QA.json');self.assertEqual(j['status'],'PASS');self.assertTrue(j['host_to_actual_axi']);self.assertFalse(j['control_model_used'])
        self.assertEqual(len(j['events']),3)
        expected=load(self.root/'INPUTS.json')['raw']
        for row,pin in zip(j['events'],expected):self.assertEqual(checked(row['raw']).read_bytes(),checked(pin).read_bytes())
        self.assertEqual(j['counts']['packets'],36);self.assertFalse(j['crc_evaluated'])
    def test_cancelled_late_start_did_not_admit_any_new_tokens(self):
        j=load(self.root/'CONTROL_QA.json');self.assertEqual(j['counts']['ever_after_mark'],0);self.assertEqual(j['counts']['new_accepted_after_mark'],0)
        self.assertTrue(j['stopped_rf_start_issued'])
        self.assertEqual(j['cancelled_attempt']['bank_mask'],0);self.assertTrue(j['cancelled_attempt']['error'])
        self.assertEqual(j['cancel']['status'],'FRONTEND_WRITE_ACCEPTED_RF_STOP_UNKNOWN')

    def test_failed_single_mailbox_version_keeps_completed_prefix_and_unknown_cancel(self):
        root=PROJECT/'results/rxr1_control_007'
        r=load(root/'RXR1_CONTROL_RECEIPT.json');self.assertEqual(r['status'],'FAILED');self.assertIsNone(r['oracle'])
        terminal=load(root/'control/103/terminal/RECORD.json');self.assertEqual(terminal['bank_mask'],0)
        self.assertEqual(terminal['cancel']['status'],'ATTEMPTED_NOT_CONFIRMED');self.assertEqual(terminal['cancel']['error'],'FILE_BRIDGE_DEADLINE')
        rows=load(root/'FILE_TRANSPORT.json')['rows'];self.assertTrue(all(x['response'] is None for x in rows[-3:]))
        self.assertEqual([(x['kind'],x['offset']) for x in rows[-3:]],[(1,44),(2,48),(2,48)])
        raw=[checked(load(p)['raw']) for p in sorted((root/'received').glob('*/EVENT.json'))]
        expected=[checked(p) for p in load(root/'INPUTS.json')['raw']]
        self.assertEqual(sorted(p.read_bytes() for p in raw),sorted(p.read_bytes() for p in expected))

    def test_managed_actual_rtl_and_worker_have_matching_terminal_witnesses(self):
        j=load(self.root/'RXR1_CONTROL_RECEIPT.json');self.assertEqual(j['status'],'PASS');self.assertEqual(len(j['commands']),6)
        self.assertEqual(len(j['simulations'][0]['scenarios']),10);self.assertEqual(j['owned_processes_after'],[])
        for row in j['commands']:
            process=load(checked(row['process']));terminal=load(checked(row['terminal']))
            self.assertEqual(process['process_identity'],terminal['process_identity']);self.assertTrue(terminal['observed_terminal']);self.assertEqual(terminal['returncode'],0)
        for key in ['physical_register_map_assigned','physical_transport_qualified','full_cdc_qualified','routed_timing_qualified','rf_time_qualified','phase_coherence_qualified','production_25ms_transport_qualified']:self.assertFalse(j[key])
