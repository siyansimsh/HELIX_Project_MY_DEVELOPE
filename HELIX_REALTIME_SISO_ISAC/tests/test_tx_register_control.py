"""Host fault injection is synthetic; separate tests inspect actual AXI runs."""
import copy,struct,tempfile,unittest
from pathlib import Path
from helix_isac.storage import PROJECT,atomic_json,checked,descriptor,load
from helix_isac.transport.rxr1_control import Reply,ControlError
from helix_isac.transport.tx_register_control import TxRegisterOwner,TOKEN,WORDS,MAX64,STAGE,ACTION,CANCEL,MASKS,INFO,BANK


class HostFixture:
    """Callback test double using explicitly mutated archived RF observations.

    This does not model AXI timing or prove hardware behavior. Those claims
    require the separately executed XSim/BFM receipts below.
    """
    def __init__(self,root):
        self.root=root;self.rows=[];self.saved=[];self.stage=[0]*12;self.mask=0
        self.configured=self.armed=self.pending=self.info_held=False;self.last=0;self.time=0
        self.values=dict(WORDS);self.bank=None;self.mutate=lambda w:w;self.inject=lambda row:None
        self.info_mutate=lambda w:w;self.persist_inject=lambda attempt:None
        pub=load(PROJECT/'results/tx_profile_validation_001/ACCEPTED_MODEL.json');q=load(checked(pub['qa']))
        self.reference={r['label']:checked(r['bank'])for r in q['banks']}
    def clock(self):self.time+=1;return self.time
    def sink(self,attempt,blobs):
        self.persist_inject(attempt);pin=self.root/f'{len(self.saved):04d}.json'
        atomic_json(pin,attempt);self.saved.append((copy.deepcopy(attempt),copy.deepcopy(blobs)));return descriptor(pin)
    def callback(self,lane):
        def exchange(kind,offset,value,deadline):
            row=dict(lane=lane,kind=kind,offset=offset,value=value,deadline=deadline);self.rows.append(row)
            replacement=self.inject(row)
            if replacement is not None:return replacement
            result=0
            if lane=='profile':
                if kind=='R':result={0x20c:0x31504754,0x210:1,0x204:127 if self.configured else 0,0x208:0,0x200:int(self.configured)}.get(offset,self.values.get(offset,0))
                elif offset==0x200:self.configured=True
                else:self.values[offset]=value
            elif kind=='W':
                if STAGE<=offset<STAGE+48:self.stage[(offset-STAGE)//4]=value;self.mask|=1<<((offset-STAGE)//4)
                elif offset==ACTION:
                    if value==3:self.info_held=True
                    elif value==4:self.info_held=False;self.mask=0
                    elif value==2:self.pending=False;self.bank=None;self.mask=0
                    elif value==1:
                        cookie=self.stage[0]|self.stage[1]<<32;nonce=self.stage[2]|self.stage[3]<<32;epoch=self.stage[4]|self.stage[5]<<32;op=self.stage[11]
                        label='normal_bootstrap'if op==4 and not self.armed else 'normal_final'if op==4 else 'normal_end'if op==2 else 'normal_arm'
                        words=[int(s,16)for s in self.reference[label].read_text().splitlines()]
                        for i,v in [(8,cookie),(38,nonce),(42,epoch)]:words[i]=v&0xffffffff;words[i+1]=v>>32
                        words[37]=op
                        if op!=4 or self.armed:words[4]=nonce&0xffffffff;words[5]=nonce>>32
                        if op==3:words[3]=256;words[22]=256
                        self.bank=self.mutate(words);self.last=cookie;self.pending=True;self.mask=0
                        if op==1:self.armed=True
            elif offset==0:result=0x31524354
            elif offset==4:result=0x10000
            elif offset==8:result=(16 if self.info_held else 0)|(10 if self.pending else 33)
            elif offset==12:result=0
            elif offset==MASKS:result=self.mask
            elif INFO<=offset<INFO+64:
                words=[0x31494354,0x10010,33,0,1,0,self.last&0xffffffff,self.last>>32,0,0,1,0,0,44,0,0]
                result=self.info_mutate(words)[(offset-INFO)//4]
            elif BANK<=offset<BANK+176:result=self.bank[(offset-BANK)//4]
            return Reply(kind,offset,0,result)
        return exchange
    def owner(self,**kw):return TxRegisterOwner(self.callback('profile'),self.callback('command'),self.sink,nonce=0x1122334400000099,clock=self.clock,**kw)
    def cancel_count(self):return sum(r['lane']=='command'and r['kind']=='W'and r['offset']==CANCEL for r in self.rows)
    def releases(self):return sum(r['lane']=='command'and r['kind']=='W'and(r['offset'],r['value'])==(ACTION,2)for r in self.rows)
    def submits(self):return sum(r['lane']=='command'and r['kind']=='W'and(r['offset'],r['value'])==(ACTION,1)for r in self.rows)


class TxRegisterHostTests(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def fixture(self,name='one'):
        folder=self.root/name;folder.mkdir();f=HostFixture(folder);return f,f.owner()
    def test_normal_ownership_and_durable_complete_bank_before_matching_release(self):
        f,o=self.fixture();o.configure();o.open();o.arm();o.snapshot();o.end(2);o.snapshot();result=o.fence()
        self.assertTrue(o.closed);self.assertIsNone(o.first_error);self.assertEqual(result.operation,3);self.assertEqual(f.cancel_count(),0)
        self.assertEqual(f.releases(),6)
        saved=[(a,b)for a,b in f.saved if a['phase']=='frozen_bank_before_release']
        self.assertEqual(len(saved),6)
        for a,b in saved:self.assertEqual(a['bank_mask'],(1<<44)-1);self.assertEqual(len(b['bank_prefix.bin']),176)
        self.assertTrue(any(a['phase']=='frozen_info_before_release'and a['info_mask']==65535 for a,b in f.saved))
        self.assertTrue(all(not a['boot_or_rf_stop_qualified']for a,b in f.saved))
    def test_every_partial_bank_read_failure_preserves_prefix_and_never_releases_or_retries(self):
        for word in range(44):
            with self.subTest(word=word):
                f,o=self.fixture(str(word));o.configure()
                f.inject=lambda r:Reply('R',r['offset'],2,0)if r['kind']=='R'and r['lane']=='command'and r['offset']==BANK+4*word else None
                with self.assertRaisesRegex(ControlError,'TX_AXI_RESPONSE_2'):o.open()
                self.assertEqual(len(o.attempt['bank_words']),word);self.assertEqual(o.attempt['bank_mask'],(1<<word)-1)
                self.assertEqual(f.cancel_count(),1);self.assertEqual(f.releases(),0)
                before=len(f.rows)
                with self.assertRaises(ControlError):o.open()
                self.assertEqual(len(f.rows),before)
    def test_bank_identity_header_epoch_and_profile_faults_are_saved_before_rejection(self):
        mutations=[(0,0),(8,999),(38,0),(42,2),(6,0),(40,0),(3,0x800)]
        for index,(field,value)in enumerate(mutations):
            with self.subTest(field=field):
                f,o=self.fixture(str(index));o.configure()
                def mutate(w,field=field,value=value):w[field]=value;return w
                f.mutate=mutate
                with self.assertRaises(ControlError):o.open()
                self.assertEqual(len(o.attempt['bank_words']),44);self.assertEqual(f.releases(),0);self.assertEqual(f.cancel_count(),1)
                self.assertTrue(any(a['phase']=='frozen_bank_before_release'for a,b in f.saved))
        f,o=self.fixture('known_epoch');o.configure();o.open();before=f.releases()
        def stale(w):w[6]=2;return w
        f.mutate=stale
        with self.assertRaisesRegex(ControlError,'stale RF epoch'):o.snapshot()
        self.assertEqual(f.releases(),before)
    def test_nonfresh_bootstrap_is_rejected_before_release(self):
        f,o=self.fixture();o.configure()
        def mutate(w):w[4]=99;return w
        f.mutate=mutate
        with self.assertRaisesRegex(ControlError,'TX_BOOTSTRAP_NOT_FRESH'):o.open()
        self.assertEqual(f.releases(),0)
    def test_healthy_flags_with_impossible_stage_order_are_fault_snapshot(self):
        f,o=self.fixture();o.configure()
        def mutate(w):w[12]=1;return w
        f.mutate=mutate
        with self.assertRaisesRegex(ControlError,'TX_RF_FAULT_BANK'):o.open()
        self.assertEqual(o.attempt['disposition'],'FAULT_SNAPSHOT');self.assertEqual(f.releases(),0)
    def test_each_arm_staging_or_submit_write_error_never_retries(self):
        for fail in range(13):
            with self.subTest(write=fail):
                f,o=self.fixture(str(fail));o.configure();o.open();count=0;releases=f.releases()
                def inject(r):
                    nonlocal count
                    if r['kind']=='W'and r['lane']=='command'and r['offset']!=CANCEL:
                        count+=1
                        if count==fail+1:return Reply('W',r['offset'],2,0)
                f.inject=inject
                with self.assertRaisesRegex(ControlError,'TX_AXI_RESPONSE_2'):o.arm()
                self.assertEqual(count,fail+1);self.assertEqual(f.releases(),releases);self.assertEqual(f.cancel_count(),1)
                self.assertEqual(o.last_cookie,2 if fail==12 else 1)
                self.assertTrue(o.attempt['write_may_have_executed'])
    def test_dirty_schema_or_prior_cookie_does_not_adopt_old_owner(self):
        for index,mutation in enumerate([lambda w:w[:6]+[1]+w[7:],lambda w:w[:10]+[0,0]+w[12:],lambda w:[0]+w[1:]]):
            f,o=self.fixture(str(index));o.configure();f.info_mutate=mutation
            with self.assertRaises(ControlError):o.open()
            self.assertEqual(f.releases(),0);self.assertFalse(o.opened);self.assertEqual(f.cancel_count(),1)
    def test_late_fault_bank_retains_known_fault_instead_of_becoming_only_timeout(self):
        f,o=self.fixture();o.configure();o.open();o.arm();before=f.releases()
        def mutate(w):w[22]=1;return w
        def persist(a):
            if a['phase']=='frozen_bank_before_release':f.time+=100000
        f.mutate=mutate;f.persist_inject=persist
        with self.assertRaisesRegex(ControlError,'TX_RF_FAULT_BANK'):o.snapshot()
        self.assertEqual(f.releases(),before);self.assertEqual(len(o.attempt['bank_words']),44)
    def test_callback_association_response_and_word_schema_fail_closed(self):
        for index,reply in enumerate([Reply('W',0,0,0),Reply('R',99,0,0),Reply('R',0x20c,2,0),Reply('R',0x20c,0,True),object()]):
            f,o=self.fixture(str(index));f.inject=lambda r,reply=reply:reply if r['lane']=='profile'else None
            with self.assertRaises(ControlError):o.configure()
            self.assertEqual(f.cancel_count(),1);self.assertFalse(o.configured)
    def test_reentry_keeps_first_error_and_performs_one_cleanup(self):
        f,o=self.fixture();entered=False
        def persist(a):
            nonlocal entered
            if not entered:entered=True;o.configure()
        f.persist_inject=persist
        with self.assertRaisesRegex(ControlError,'TX_REENTRY'):o.configure()
        self.assertEqual(o.first_error,'TX_REENTRY');self.assertEqual(f.cancel_count(),1)
    def test_empty_callback_exception_is_sticky_and_cannot_restart_io(self):
        for index,error in enumerate([AssertionError(),ControlError('')]):
            with self.subTest(error=type(error).__name__):
                f,o=self.fixture(str(index))
                def inject(row):
                    if row['lane']=='profile':raise error
                f.inject=inject
                with self.assertRaisesRegex(ControlError,type(error).__name__):o.configure()
                self.assertEqual(o.first_error,type(error).__name__)
                self.assertEqual(o.attempt['error'],type(error).__name__)
                self.assertEqual(f.cancel_count(),1)
                before=len(f.rows)
                with self.assertRaisesRegex(ControlError,type(error).__name__):o.configure()
                self.assertEqual(len(f.rows),before)
    def test_sink_failure_at_validated_bank_prevents_release(self):
        f,o=self.fixture();o.configure();o.open();before=f.releases()
        def persist(a):
            if a['phase']=='validated_bank_before_release':raise OSError('durable barrier failed')
        f.persist_inject=persist
        with self.assertRaisesRegex(ControlError,'durable barrier failed'):o.arm()
        self.assertEqual(f.releases(),before);self.assertEqual(f.cancel_count(),1)
        self.assertEqual(len(o.attempt['bank_words']),44)
    def test_nonadvancing_clock_still_has_finite_poll_budget(self):
        f,o=self.fixture();o.configure();o.clock=lambda:100000
        f.inject=lambda r:Reply('R',8,0,32)if(r['lane'],r['kind'],r['offset'])==('command','R',8)else None
        with self.assertRaisesRegex(ControlError,'TX_POLL_LIMIT'):o.open()
        self.assertLess(len(o.attempt['io']),300);self.assertEqual(f.cancel_count(),1)
    def test_cookie_exhaustion_does_not_wrap_and_high_words_are_sent(self):
        f,o=self.fixture();o.configure();o.open();o.last_cookie=MAX64-1
        b=o.arm();self.assertEqual(b.cookie,MAX64);self.assertEqual(o.attempt['request_words'][:2],[0xffffffff,0xffffffff])
        with self.assertRaisesRegex(ControlError,'TX_COOKIE_EXHAUSTED'):o.snapshot()
        self.assertEqual(o.last_cookie,MAX64);self.assertEqual(f.cancel_count(),1)
    def test_explicit_nonce_validation_copying_and_regressed_clock(self):
        f,o=self.fixture()
        for nonce in [0,-1,True,MAX64+1]:
            with self.assertRaises(ControlError):TxRegisterOwner(None,None,None,nonce=nonce)
        with self.assertRaises(ControlError):copy.copy(o)
        with self.assertRaises(ControlError):copy.deepcopy(o)
        o.last_time=100
        with self.assertRaisesRegex(ControlError,'TX_CLOCK_REGRESSED'):o.configure()
        self.assertEqual(o.first_error,'TX_CLOCK_REGRESSED');self.assertEqual(f.rows,[])
    def armed_fixture(self,name='prepared'):
        f,o=self.fixture(name);o.configure();o.open();o.arm();return f,o
    def test_prepared_end_stages_only_then_submits_first_and_keeps_original_deadline(self):
        f,o=self.armed_fixture();before=f.submits();start=len(f.rows)
        self.assertEqual(o.prepare_end(2),3)
        self.assertEqual(len(f.rows)-start,16);self.assertEqual(f.mask,4095)
        self.assertEqual(f.submits(),before);self.assertEqual(o.last_cookie,2);self.assertFalse(o.ended)
        self.assertEqual(o.attempt['disposition'],'END_STAGED_NOT_SUBMITTED')
        deadline=o.attempt['deadline_us'];f.time+=500;o.timeout_us*=2
        start=len(f.rows);b=o.end(2)
        self.assertEqual((f.rows[start]['kind'],f.rows[start]['offset'],f.rows[start]['value']),('W',ACTION,1))
        self.assertEqual(len(f.rows)-start,55);self.assertEqual(o.attempt['deadline_us'],deadline)
        self.assertEqual(b.operation,2);self.assertEqual(b.cookie,3);self.assertTrue(o.ended)
        self.assertIsNone(o._prepared_end);self.assertEqual(f.cancel_count(),0);self.assertEqual(f.mask,0)
    def test_prepared_end_expiry_cannot_renew_budget_or_submit(self):
        f,o=self.armed_fixture();o.prepare_end(2);deadline=o.deadline;before=f.submits();start=len(f.rows)
        f.time=deadline;o.timeout_us*=2
        with self.assertRaisesRegex(ControlError,'TX_DEADLINE'):o.end(2)
        self.assertEqual(o.attempt['deadline_us'],deadline);self.assertEqual(f.submits(),before)
        self.assertEqual(len(f.rows)-start,1);self.assertEqual(f.cancel_count(),1);self.assertEqual(o.last_cookie,2)
        self.assertIsNone(o._prepared_end);start=len(f.rows)
        with self.assertRaisesRegex(ControlError,'TX_DEADLINE'):o.end(2)
        self.assertEqual(len(f.rows),start)
    def test_prepared_end_other_operations_poison_lifetime_without_overwriting_stage(self):
        for name in ['snapshot','prepare','configure','open','arm','fence']:
            with self.subTest(operation=name):
                f,o=self.armed_fixture(name);o.prepare_end(2);before=f.submits();start=len(f.rows)
                call=(lambda:o.prepare_end(2))if name=='prepare'else getattr(o,name)
                with self.assertRaisesRegex(ControlError,'TX_END_PENDING'):call()
                self.assertEqual(len(f.rows)-start,1);self.assertEqual(f.submits(),before)
                self.assertEqual(f.cancel_count(),1);self.assertIsNone(o._prepared_end)
    def test_prepared_end_owner_identity_or_sequence_change_prevents_submit(self):
        changes=[('nonce',123),('epoch',2),('last_cookie',7),('bus_epoch',2),('ordinal',9),('opened',False),('configured',False)]
        for name,value in changes:
            with self.subTest(field=name):
                f,o=self.armed_fixture(name);o.prepare_end(2);before=f.submits();setattr(o,name,value)
                with self.assertRaisesRegex(ControlError,'TX_END_PREPARED_BINDING'):o.end(2)
                self.assertEqual(f.submits(),before);self.assertEqual(f.cancel_count(),1);self.assertIsNone(o._prepared_end)
        f,o=self.armed_fixture('sequence');o.prepare_end(2);before=f.submits()
        with self.assertRaisesRegex(ControlError,'TX_END_PREPARED_BINDING'):o.end(3)
        self.assertEqual(f.submits(),before);self.assertEqual(f.cancel_count(),1)
    def test_prepared_end_partial_staging_and_incomplete_mask_never_submit(self):
        for index in range(13):
            with self.subTest(staging_failure=index):
                f,o=self.armed_fixture(str(index));before=f.submits()
                def inject(r,index=index):
                    if r['lane']=='command'and r['kind']=='W'and r['offset']==STAGE+4*index and index<12:
                        return Reply('W',r['offset'],2,0)
                    if index==12 and r['kind']=='R'and r['offset']==MASKS and f.mask==4095:
                        return Reply('R',MASKS,0,4094)
                f.inject=inject
                with self.assertRaises(ControlError):o.prepare_end(2)
                self.assertEqual(f.submits(),before);self.assertEqual(f.cancel_count(),1)
                self.assertEqual(o.last_cookie,2);self.assertIsNone(o._prepared_end)
    def test_prepared_end_stop_reentry_and_sink_failure_do_not_submit(self):
        for mode in ['stop','prepare_reentry','commit_reentry','sink']:
            with self.subTest(mode=mode):
                f,o=self.armed_fixture(mode);before=f.submits()
                if mode=='prepare_reentry':
                    f.persist_inject=lambda a:o.end(2)if a['operation']=='PREPARE_END'and a['phase']=='terminal'else None
                    with self.assertRaisesRegex(ControlError,'TX_REENTRY'):o.prepare_end(2)
                else:
                    o.prepare_end(2)
                    if mode=='stop':o.stop=lambda:True
                    elif mode=='commit_reentry':
                        f.persist_inject=lambda a:o.snapshot()if a['operation']=='END'and a['phase']=='before_submit'else None
                    else:
                        def persist(a):
                            if a['operation']=='END'and a['phase']=='before_submit':raise OSError('prepared submit barrier failure')
                        f.persist_inject=persist
                    with self.assertRaises(ControlError):o.end(2)
                self.assertEqual(f.submits(),before);self.assertEqual(f.cancel_count(),1);self.assertIsNone(o._prepared_end)
    def test_prepared_end_changed_durable_barrier_prevents_submit(self):
        f,o=self.armed_fixture();o.prepare_end(2);before=f.submits()
        Path(o.barrier['path']).write_bytes(b'{}')
        with self.assertRaises(ControlError):o.end(2)
        self.assertEqual(f.submits(),before);self.assertEqual(f.cancel_count(),1);self.assertIsNone(o._prepared_end)
    def test_prepared_end_stale_or_faulted_bank_keeps_all_words_and_never_releases(self):
        for field,value in [(6,2),(22,32),(38,0),(40,0)]:
            with self.subTest(field=field):
                f,o=self.armed_fixture(str(field));o.prepare_end(2);before=f.releases()
                def mutate(w,field=field,value=value):w[field]=value;return w
                f.mutate=mutate
                with self.assertRaises(ControlError):o.end(2)
                self.assertEqual(len(o.attempt['bank_words']),44);self.assertEqual(f.releases(),before)
                self.assertEqual(f.cancel_count(),1);self.assertIsNone(o._prepared_end)
    def test_prepared_end_expiry_during_bank_does_not_release_or_refresh_deadline(self):
        f,o=self.armed_fixture();o.prepare_end(2);deadline=o.deadline;before=f.releases()
        def inject(r):
            if r['lane']=='command'and r['kind']=='R'and r['offset']==BANK+20:f.time=deadline+10
        f.inject=inject
        with self.assertRaisesRegex(ControlError,'TX_DEADLINE'):o.end(2)
        self.assertEqual(o.attempt['deadline_us'],deadline);self.assertEqual(len(o.attempt['bank_words']),6)
        self.assertEqual(f.releases(),before);self.assertEqual(f.cancel_count(),1)
    def test_prepared_end_failed_submit_burns_cookie_without_retry(self):
        f,o=self.armed_fixture();o.prepare_end(2);before=f.submits()
        f.inject=lambda r:Reply('W',ACTION,2,0)if(r['lane'],r['kind'],r['offset'],r['value'])==('command','W',ACTION,1)else None
        with self.assertRaisesRegex(ControlError,'TX_AXI_RESPONSE_2'):o.end(2)
        self.assertEqual(o.last_cookie,3);self.assertEqual(f.submits(),before+1);self.assertEqual(f.cancel_count(),1)
        start=len(f.rows)
        with self.assertRaisesRegex(ControlError,'TX_AXI_RESPONSE_2'):o.end(2)
        self.assertEqual(len(f.rows),start)
    def test_prepared_end_sequence_words_validation_and_counter_exhaustion(self):
        f,o=self.armed_fixture('high');o.prepare_end((1<<32)+9)
        self.assertEqual(f.stage[6:8],[9,1]);self.assertEqual(f.stage[11],2)
        for index,value in enumerate([True,-1,MAX64+1]):
            f,o=self.armed_fixture('invalid'+str(index));before=f.submits()
            with self.assertRaisesRegex(ControlError,'TX_END_STATE'):o.prepare_end(value)
            self.assertEqual(f.submits(),before);self.assertEqual(f.cancel_count(),1)
        for name,value in [('ordinal',MAX64-1),('last_cookie',MAX64)]:
            f,o=self.armed_fixture(name);setattr(o,name,value);before=f.submits()
            with self.assertRaisesRegex(ControlError,'TX_(ORDINAL|COOKIE)_EXHAUSTED'):o.prepare_end(2)
            self.assertEqual(f.submits(),before);self.assertEqual(f.cancel_count(),1);self.assertIsNone(o._prepared_end)


class TxRegisterEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pub=load(PROJECT/'results/tx_register_validation_001/ACCEPTED_MODEL.json')
        cls.r=load(checked(pub['receipt']));cls.q=load(checked(pub['qa']))
    def test_actual_host_and_new_frontend_were_executed_with_original_slaves(self):
        self.assertEqual(self.r['status'],'PASS');self.assertTrue(self.r['host_backend_invoked']);self.assertFalse(self.r['actual_c_dispatcher_used']);self.assertFalse(self.r['c_actor_invoked'])
        self.assertTrue(self.q['actual_host_backend']);self.assertTrue(self.q['actual_axi_frontend']);self.assertTrue(self.q['actual_original_slaves'])
        inp=load(checked(self.q['input']));checked(inp['extra_fixture']);checked(inp['generated_fixture']);checked(inp['fixture_diff'])
        for name in ['tx_register_frontend.sv','tx_register_candidate.sv']:
            pin=next(p for p in self.r['compile_inputs']if Path(p['path']).name==name)
            self.assertEqual(checked(pin).read_bytes(),(PROJECT/'src/helix_isac/transport/rtl'/name).read_bytes())
        host=load(checked(self.q['host_qa']));self.assertEqual(checked(host['backend']).read_bytes(),(PROJECT/'src/helix_isac/transport/tx_register_control.py').read_bytes())
        self.assertTrue(host['owner_barriers_durable']);self.assertFalse(host['transport_messages_power_loss_durable'])
        self.assertTrue(self.q['prepared_end_staging_and_submit_verified'])
        self.assertEqual(host['prepared_end']['staging_transactions'],16)
        self.assertTrue(host['prepared_end']['original_deadline_preserved'])
    def test_original_matrix_and_host_have_separate_exact_denominators(self):
        self.assertEqual((self.q['profile_cases'],self.q['profile_banks']),(16,14));self.assertEqual(len(self.q['frontend_cases']),10)
        self.assertEqual((self.q['original_tx_slave_writes'],self.q['original_tx_slave_reads']),(36,77))
        self.assertEqual((self.q['host_counts']['writes'],self.q['host_counts']['reads'],self.q['host_counts']['submitted']),(4,12,5))
    def test_reset_and_wrong_release_preserve_historical_bank_without_current_epoch_claim(self):
        self.assertTrue(self.q['historical_bank_cannot_prove_current_epoch'])
        for row in self.q['frozen_bank_comparisons']:self.assertEqual(checked(row['before']).read_bytes(),checked(row['after']).read_bytes())
        rows={r['case']:r for r in self.q['frontend_cases']};self.assertEqual(rows[22]['bus_epoch'],2);self.assertEqual(rows[26]['rf_epoch'],2)
    def test_no_full_sdk_timing_deadline_or_rf_claim_and_all_children_terminal(self):
        for field in ['full_sdk_or_dsp_continuous_qualified','new_composition_timing_qualified','physical_or_rf_qualified','hardware_accessed']:self.assertFalse(self.q[field])
        self.assertEqual(self.r['new_fft_runs'],0);self.assertEqual(self.r['new_synthesis_runs'],0);self.assertFalse(self.r['original_p3_opened'])
        for c in self.r['commands']:
            self.assertEqual(c['returncode'],0);a=load(checked(c['process']));b=load(checked(c['terminal']));self.assertEqual(a['process_identity'],b['process_identity']);self.assertTrue(b['observed_terminal'])
