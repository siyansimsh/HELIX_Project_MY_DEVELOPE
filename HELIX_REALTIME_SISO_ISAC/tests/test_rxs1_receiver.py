"""Frozen-bank evidence plus explicit Host models for bounded socket failures."""
from collections import deque
import socket,struct,unittest
from helix_isac.storage import PROJECT,checked,load
from helix_isac.transport.rxs1 import Binding,Status,RxsError
from helix_isac.transport.rxm1 import Packet,Context,MAX64
from helix_isac.transport.rxm_socket import Receiver,PreparedSocket,ReceiverError,RXQ_OVFL

ROOT=PROJECT/'results/rxs1_session_003'


def raw_bank(name):return (ROOT/'banks'/f'{name}.bin').read_bytes()


def binding():
    return Binding.from_banks(raw_bank('PREPARE_01'),raw_bank('START_02'),expected_nonce=0x123456789abcdef0,
        prepare_cookie=1,start_cookie=2,source_kind='RTL_COMPONENT_SIMULATION',command_fault=False)


def mutate(name,words):
    row=list(struct.unpack('<32I',raw_bank(name)))
    for index,value in words.items():row[index]=value
    return struct.pack('<32I',*row)


class SocketModel:
    """recvmsg model only; real Host socket observations have separate receipts."""
    def __init__(self,entries=()):self.entries=deque(entries);self.closed=False;self.calls=0
    def recvmsg_into(self,buffers,ancillary_bytes,flags):
        self.calls+=1
        if not self.entries:raise BlockingIOError()
        item=self.entries.popleft()
        if isinstance(item,BaseException):raise item
        if isinstance(item,bytes):item=(item,[],0,('127.0.0.1',10001))
        wire,ancillary,received_flags,peer=item;n=min(len(wire),len(buffers[0]));buffers[0][:n]=wire[:n]
        if len(wire)>n:received_flags|=socket.MSG_TRUNC
        return len(wire),ancillary,received_flags,peer
    def close(self):self.closed=True


class ReceiverModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wires=[checked(pin).read_bytes() for pin in load(ROOT/'CROSS_LANGUAGE.json')['datagrams']]

    def owner(self,entries=(),**kwargs):
        fake=SocketModel(entries);owner=Receiver(PreparedSocket(fake,dict(overflow_reporting_enabled=True)),('127.0.0.1',10001),binding(),**kwargs)
        return owner,fake

    def test_prepare_ticket_requires_fence_and_explicit_frontend_fault_observation(self):
        args=dict(expected_nonce=0x123456789abcdef0,prepare_cookie=1,start_cookie=2,source_kind='RTL_COMPONENT_SIMULATION')
        with self.assertRaisesRegex(RxsError,'CONTROL_FAULT_OBSERVATION_REQUIRED'):Binding.from_banks(raw_bank('PREPARE_01'),raw_bank('START_02'),command_fault=None,**args)
        with self.assertRaisesRegex(RxsError,'CONTROL_COMMAND_FAULT'):Binding.from_banks(b'bad',b'bad',command_fault=True,**args)
        with self.assertRaisesRegex(RxsError,'QUIESCENT_FENCE_REQUIRED'):Binding.from_banks(mutate('PREPARE_01',{3:0x23}),raw_bank('START_02'),command_fault=False,**args)

    def test_start_cannot_adopt_another_ticket_or_changed_epoch(self):
        args=dict(expected_nonce=0x123456789abcdef0,prepare_cookie=1,start_cookie=2,source_kind='RTL_COMPONENT_SIMULATION',command_fault=False)
        with self.assertRaisesRegex(RxsError,'STALE_OR_WRONG_START_COOKIE'):Binding.from_banks(raw_bank('PREPARE_01'),mutate('START_02',{30:99}),**args)
        with self.assertRaisesRegex(RxsError,'RESERVED_RX_IDENTITY_CHANGED'):Binding.from_banks(raw_bank('PREPARE_01'),mutate('START_02',{6:2}),**args)

    def test_bank_schema_and_magic_never_grant_rf_or_boot_qualification(self):
        for content in [raw_bank('PREPARE_01')[:-1],bytes(128),mutate('PREPARE_01',{3:1<<20})]:
            with self.assertRaises(RxsError):Status.decode(content)
        q=binding().qualification();self.assertFalse(q['physical_transport_qualified']);self.assertFalse(q['rf_time_qualified']);self.assertFalse(q['phase_coherence_qualified']);self.assertEqual(q['boot_identity'],'UNKNOWN')

    def test_closed_fence_checks_actual_domain_counts(self):
        with self.assertRaisesRegex(RxsError,'UNDRAINED_RX_PATH'):Status.decode(mutate('PREPARE_01',{20:1})).require_quiescent()
        with self.assertRaisesRegex(RxsError,'RX_STATUS_FAULT'):Status.decode(raw_bank('FAULT_14')).healthy()
        with self.assertRaisesRegex(RxsError,'CONTROL_COMMAND_FAULT'):Status.decode(raw_bank('FAULT_3')).healthy(command_fault=True)

    def test_prepare_cannot_reserve_beyond_lifetime_packet_capacity(self):
        limit=MAX64//12;changes={}
        for index,value in [(14,limit),(16,limit),(18,12*limit),(20,12*limit),(22,12*limit)]:
            changes[index]=value&0xffffffff;changes[index+1]=value>>32
        with self.assertRaisesRegex(RxsError,'PREPARE_COUNTER_EXHAUSTED'):
            Binding.from_banks(mutate('PREPARE_01',changes),raw_bank('START_02'),expected_nonce=0x123456789abcdef0,
                prepare_cookie=1,start_cookie=2,source_kind='RTL_COMPONENT_SIMULATION',command_fault=False)

    def test_pending_complete_events_require_exact_durable_ack_prefix(self):
        owner,fake=self.owner(reversed(self.wires[:24]));owner.poll(now_us=1)
        events=owner.peek();self.assertEqual([x.event.sequence for x in events],[1,2]);self.assertEqual(owner.assembler.retained_bytes,0)
        with self.assertRaisesRegex(ReceiverError,'ACKNOWLEDGEMENT_PREFIX_MISMATCH'):owner.acknowledge([events[1].identifier])
        self.assertEqual(owner.peek(),events);self.assertTrue(fake.closed)
        owner.acknowledge([x.identifier for x in events]);self.assertEqual(owner.peek(),())
        with self.assertRaisesRegex(ReceiverError,'ACKNOWLEDGEMENT_PREFIX_MISMATCH'):owner.poll(now_us=2)

    def test_expired_partial_survives_a_later_invalid_datagram(self):
        owner,fake=self.owner([self.wires[0]],timeout_us=10);owner.poll(max_datagrams=1,now_us=1)
        fake.entries.append(b'x')
        with self.assertRaisesRegex(ReceiverError,'DATAGRAM_LENGTH'):owner.poll(now_us=11)
        event=owner.peek()[0].event;self.assertEqual(event.status,'PARTIAL_GRID_GAP');self.assertEqual(event.partial_packets,((0,Packet.decode(self.wires[0]).payload),))
        self.assertEqual(owner.last_rejected,b'x');self.assertFalse(owner.finish(now_us=12))

    def test_output_backpressure_stops_reads_before_a_fifth_completed_grid(self):
        template=[Packet.decode(x).payload for x in self.wires[:12]];wire=[]
        for seq in range(1,10):wire += [Packet(Context(binding().nonce,1,seq),i,payload).encode() for i,payload in enumerate(template)]
        owner,fake=self.owner(wire);owner.poll(now_us=1)
        self.assertEqual((owner.wire_datagrams,len(owner.peek())),(48,4));self.assertEqual(owner.peak_pending_payload_bytes,4*97440)
        calls=fake.calls;self.assertEqual(owner.poll(now_us=2),0);self.assertEqual(fake.calls,calls)
        owner.acknowledge([x.identifier for x in owner.peek()[:2]]);owner.poll(now_us=3)
        self.assertEqual((owner.wire_datagrams,len(owner.peek())),(72,4));owner.stop()

    def test_batch_expiration_keeps_all_seven_pending_events_and_defers_finish(self):
        # A model creates three complete future grids, one partial predecessor,
        # and three duplicate notices. Expire can retire four slots at once.
        template=[Packet.decode(x).payload for x in self.wires[:12]]
        seq=lambda n:[Packet(Context(binding().nonce,1,n),i,p).encode() for i,p in enumerate(template)]
        wire=[seq(1)[0]]+seq(2)+seq(3)+seq(4)+[seq(2)[0]]*3
        owner,_=self.owner(wire,timeout_us=10);owner.poll(now_us=1);self.assertEqual(len(owner.peek()),3)
        owner.poll(now_us=11);self.assertEqual(len(owner.peek()),7);self.assertLessEqual(owner.peak_pending_payload_bytes,8*97440)
        self.assertFalse(owner.finish(now_us=12));self.assertFalse(owner.finalized)
        owner.acknowledge([x.identifier for x in owner.peek()]);self.assertTrue(owner.finish(now_us=12))

    def test_missing_fragment_and_unobserved_tail_are_not_crc_failures(self):
        owner,_=self.owner([x for i,x in enumerate(self.wires[:12]) if i!=5]);owner.poll(now_us=1)
        owner.observe_status(raw_bank('STOP_04'),expected_cookie=4,command_fault=False);self.assertTrue(owner.finish(now_us=2))
        event=owner.peek()[0].event;self.assertEqual((event.status,event.missing_packets),('PARTIAL_GRID_GAP',(5,)))
        self.assertEqual(owner.unobserved_tail,(2,2));self.assertEqual(owner.assembler.counts['complete_grids'],0)

    def test_zero_datagrams_needs_source_stop_to_declare_an_unobserved_tail(self):
        owner,_=self.owner();owner.observe_status(raw_bank('STOP_04'),expected_cookie=4,command_fault=False);owner.finish(now_us=1)
        self.assertEqual(owner.unobserved_tail,(1,2));self.assertEqual(owner.peek(),());self.assertEqual(owner.wire_datagrams,0)
        other,_=self.owner();other.finish(now_us=1);self.assertIsNone(other.unobserved_tail)

    def test_active_local_status_can_precede_already_received_data(self):
        owner,_=self.owner(self.wires[:24]);owner.poll(now_us=1)
        self.assertEqual(owner.assembler.base,3)
        s=owner.observe_status(raw_bank('ACTIVE_03'),expected_cookie=3,command_fault=False)
        self.assertEqual(s.issued_sequence,1);self.assertIsNone(owner.first_error)
        owner.observe_status(raw_bank('STOP_04'),expected_cookie=4,command_fault=False);owner.stop()

    def test_fenced_stop_cannot_contradict_received_data(self):
        owner,_=self.owner(self.wires[:24]);owner.poll(now_us=1)
        with self.assertRaisesRegex(ReceiverError,'STATUS_DATA_SEQUENCE_CONFLICT'):owner.observe_status(mutate('STOP_04',{12:1}),expected_cookie=4,command_fault=False)
        self.assertEqual(len(owner.peek()),2)

    def test_status_or_packet_epoch_change_never_adopts_new_owner(self):
        owner,_=self.owner([self.wires[36]])
        with self.assertRaisesRegex(ReceiverError,'RX_INSTANCE_OR_EPOCH_CHANGED'):owner.poll(now_us=1)
        other,_=self.owner([self.wires[0]]);other.poll(now_us=1)
        with self.assertRaisesRegex(ReceiverError,'RX_STATUS_IDENTITY_CHANGED'):other.observe_status(raw_bank('STOP_10'),expected_cookie=10,command_fault=False)
        self.assertEqual(other.assembler.retained_bytes,8192)

    def test_source_fault_wins_over_wrong_status_cookie(self):
        owner,_=self.owner()
        with self.assertRaisesRegex(ReceiverError,'RX_STATUS_FAULT'):owner.observe_status(raw_bank('FAULT_9'),expected_cookie=999,command_fault=False)
        self.assertEqual(owner.last_status,raw_bank('FAULT_9'))

    def test_model_rxq_overflow_and_ancillary_truncation_preserve_captured_wire(self):
        overflow=(self.wires[0],[(socket.SOL_SOCKET,RXQ_OVFL,struct.pack('=I',7))],0,('127.0.0.1',10001))
        owner,_=self.owner([overflow])
        with self.assertRaisesRegex(ReceiverError,'KERNEL_RX_QUEUE_OVERFLOW'):owner.poll(now_us=1)
        self.assertEqual(owner.last_rejected,self.wires[0]);self.assertEqual(owner.wire_datagrams,1)
        other,_=self.owner([(self.wires[0],[],socket.MSG_CTRUNC,('127.0.0.1',10001))])
        with self.assertRaisesRegex(ReceiverError,'ANCILLARY_TRUNCATED'):other.poll(now_us=1)

    def test_model_oversize_reports_wire_length_and_retains_only_received_prefix(self):
        owner,_=self.owner([self.wires[0]+b'x'])
        with self.assertRaisesRegex(ReceiverError,'TRUNCATED_DATAGRAM'):owner.poll(now_us=1)
        self.assertEqual(owner.wire_bytes,8321);self.assertEqual(owner.last_rejected,self.wires[0]);self.assertEqual(owner.log[-1]['captured_bytes'],8320)

    def test_event_and_wire_counter_exhaustion_stops_before_recvmsg(self):
        for field,value,reason in [('next_identifier',MAX64-2,'EVENT_IDENTIFIER_EXHAUSTED'),('wire_bytes',MAX64-65534,'WIRE_COUNTER_EXHAUSTED')]:
            owner,fake=self.owner([self.wires[0]]);setattr(owner,field,value)
            with self.assertRaisesRegex(ReceiverError,reason):owner.poll(now_us=1)
            self.assertEqual(fake.calls,0);self.assertEqual(owner.wire_datagrams,0)

    def test_ack_counter_cannot_wrap_or_delete_pending_events(self):
        owner,_=self.owner(self.wires[:24]);owner.poll(now_us=1);items=owner.peek();owner.acknowledged_events=MAX64-1
        with self.assertRaisesRegex(ReceiverError,'ACK_COUNTER_EXHAUSTED'):owner.acknowledge([x.identifier for x in items])
        self.assertEqual(owner.peek(),items)

    def test_acknowledgement_iterable_is_bounded_before_retiring_any_event(self):
        owner,_=self.owner(self.wires[:24]);owner.poll(now_us=1);items=owner.peek();observed=[]
        def unlimited():
            n=0
            while True:observed.append(n);yield n;n+=1
        with self.assertRaisesRegex(ReceiverError,'ACK_BATCH_LIMIT'):owner.acknowledge(unlimited())
        self.assertEqual(len(observed),9);self.assertEqual(owner.peek(),items);self.assertEqual(owner.acknowledged_events,0)

    def test_socket_error_is_not_no_data_or_crc_fail(self):
        owner,fake=self.owner([PermissionError(1,'model permission error')])
        with self.assertRaisesRegex(ReceiverError,'SOCKET_ERROR_1'):owner.poll(now_us=1)
        self.assertTrue(fake.closed);self.assertEqual(owner.wire_datagrams,0)

    def test_poll_budget_and_missing_control_observation_fail_closed(self):
        owner,fake=self.owner([self.wires[0]])
        with self.assertRaisesRegex(ReceiverError,'POLL_BUDGET_LIMIT'):owner.poll(max_datagrams=65,now_us=1)
        self.assertEqual(fake.calls,0)
        other,_=self.owner()
        with self.assertRaisesRegex(ReceiverError,'CONTROL_FAULT_OBSERVATION_REQUIRED'):other.observe_status(raw_bank('STOP_04'),expected_cookie=4,command_fault=None)


class RxsEvidenceTests(unittest.TestCase):
    def test_22_actual_xpm_scenarios_and_same_instance_reservations(self):
        r=load(ROOT/'RXS1_SESSION_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        self.assertEqual([len(x['scenarios']) for x in r['simulations']],[17,5]);self.assertEqual(len(r['commands']),5)
        for c in r['commands']:
            p=load(checked(c['process']));t=load(checked(c['terminal']));self.assertEqual(p['process_identity'],t['process_identity']);self.assertEqual(t['returncode'],0)
        for pin in r['compile_inputs']+r['simulation_kernels']+r['trace_exports']:checked(pin)
        o=load(checked(r['oracle']));self.assertEqual([(x['binding']['epoch'],x['binding']['first_sequence']) for x in o['bindings']],[(1,1),(1,3),(2,1)])
        self.assertEqual((o['selected_grids'],o['packets'],o['counts']['accepted_words']),(4,48,48720))
        self.assertFalse(o['first_sequence_inferred_from_packets']);self.assertFalse(o['actual_register_transport'])
        cancelled=o['fault_cases'][16];self.assertTrue(cancelled['command_fault']);self.assertFalse(cancelled['ever_running']);self.assertEqual(cancelled['accepted_words'],0)

    def test_48_packets_keep_actual_reserved_identities_and_saved_payload_bytes(self):
        o=load(ROOT/'CROSS_LANGUAGE.json');packets=[Packet.decode(checked(pin).read_bytes()) for pin in o['datagrams']]
        self.assertEqual([(packets[i*12].context.epoch,packets[i*12].context.sequence) for i in range(4)],[(1,1),(1,2),(1,3),(2,1)])
        for i,row in enumerate(o['grids']):
            self.assertEqual(checked(row['raw']).read_bytes(),checked(row['source_raw']).read_bytes())
            self.assertEqual(checked(row['raw']).read_bytes(),b''.join(x.payload for x in packets[i*12:(i+1)*12]))
            self.assertEqual(row['new_acquisitions'],0);self.assertFalse(row['crc_evaluated'])

    def test_combined_ooc_keeps_three_async_events_and_bounded_banks(self):
        root=PROJECT/'results/rxs1_synth_002';r=load(root/'RXS1_SYNTH_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        for pin in r['compile_files']+r['outputs']:checked(pin)
        rows=[x.split() for x in (root/'ASYNC_EVENT_CELLS.tsv').read_text().splitlines()[1:]]
        self.assertEqual(len(rows),3);self.assertTrue(all(x[1:3]==['FDPE',"1'b0"] for x in rows))
        self.assertEqual((root/'RAM_COUNT.txt').read_text().strip(),'48')
        self.assertFalse(r['full_cdc_qualified']);self.assertFalse(r['routed_timing_qualified'])

    def test_real_loopback_reassembly_ack_prefix_and_missing_denominators(self):
        root=PROJECT/'results/rxs1_socket_004';r=load(root/'SOCKET_RECEIPT.json');self.assertEqual(r['status'],'PASS')
        runtime=load(checked(r['runtime']));self.assertEqual(runtime['socket_module'],dict(origin='built-in',builtin=True))
        o=load(checked(r['oracle']));self.assertEqual(len(o['cases']),9)
        first=o['cases'][0];self.assertEqual(first['receiver']['wire_datagrams'],25);self.assertEqual(first['receiver']['accepted_counts']['complete_grids'],2)
        self.assertEqual(first['receiver']['accepted_counts']['duplicates'],1)
        missing=next(x for x in o['cases'] if x['name'].startswith('missing_fragment'))
        self.assertEqual(missing['receiver']['unobserved_tail'],[2,2]);self.assertEqual(missing['events'][0]['missing_packets'],[5]);self.assertEqual(len(missing['events'][0]['partial_packet_payloads']),11)
        for case in o['cases']:
            for event in case.get('events',[]):
                checked(event['receipt'])
                if event.get('raw'):checked(event['raw'])
            self.assertLessEqual(case['receiver']['peak_pending_payload_bytes'],8*97440)
        self.assertFalse(o['physical_transport_qualified']);self.assertFalse(o['crc_evaluated'])

    def test_actual_kernel_overflow_is_separate_from_model_and_rf_loss(self):
        o=load(PROJECT/'results/rxs1_socket_004/SOCKET_QA.json')
        case=next(x for x in o['cases'] if x['name']=='real_host_socket_queue_overflow')
        self.assertEqual(case['peer_sent_datagrams'],65);self.assertGreater(case['observed_socket_drop_counter'],0)
        self.assertEqual(case['receiver']['first_error'],'KERNEL_RX_QUEUE_OVERFLOW');self.assertTrue(case['receiver']['stopped'])
        self.assertTrue(case['receiver']['socket_metadata']['overflow_reporting_enabled'])
        self.assertEqual(o['rf_operations'],0);self.assertFalse(case['receiver']['qualification']['rf_time_qualified'])

    def test_failed_fixture_and_builtin_socket_preflight_remain_failed(self):
        r=load(PROJECT/'results/rxs1_session_001/RXS1_SESSION_RECEIPT.json');self.assertEqual(r['status'],'FAILED')
        self.assertEqual([len(x['scenarios']) for x in r['simulations']],[16]);self.assertIsNone(r['oracle']);self.assertIn('bank timeout/fault',r['failure'])
        r=load(PROJECT/'results/rxs1_socket_001/SOCKET_RECEIPT.json');self.assertEqual(r['status'],'FAILED');self.assertEqual(r['commands'],[])
        self.assertIn("has no attribute '__file__'",r['failure'])
