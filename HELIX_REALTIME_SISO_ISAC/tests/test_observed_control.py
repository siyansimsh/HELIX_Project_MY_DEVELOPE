"""Fresh observed-HDS artifacts and Host-only saved CSR fault injections."""
import ctypes as C
import os
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
from helix_isac.transport.dma_duplex_validation import live_undefined
import test_dma_duplex as duplex
import wire_event_checks as wire


def execution():
    binding=load(PROJECT/'results/observed_control_validation_001/ACCEPTED_EXECUTION.json')
    return binding,Path(checked(binding['receipt'])).parent


class ObservedControlEvidenceTests(unittest.TestCase):
    def test_immutable_readback_precedes_cache_prepare_and_mm2s_in_same_execution(self):
        binding,root=execution();qa=load(checked(binding['native']))
        self.assertEqual(qa['status'],'PASS_HDS_COMMIT_BEFORE_DMA_AND_SAME_MAC_RETIRE_ACK')
        for case in qa['cases']:
            rows=case['source_rows'];readback=[r for r in rows if r['kind']==1 and 512<=r['offset']<608]
            self.assertEqual([r['offset'] for r in readback],list(range(512,608,4)))
            self.assertTrue(all(not r['tx_cache_prepare_seen'] and not r['dma_start_seen'] for r in readback))
            acks=[r for r in rows if (r['kind'],r['offset'],r['value'])==(2,32,5)]
            self.assertEqual(len(acks),int(case['case']==0))
            if acks:self.assertEqual(acks[0]['ack_owner_state'],[1,0,0])
        self.assertFalse(qa['full_lifetime_assembly_integrated'])
        self.assertTrue(qa['rx_mm2s_cache_and_clock_are_host_fakes'])

    def test_same_original_mac_faults_cannot_be_healthy_completions(self):
        binding,root=execution();q=load(checked(binding['qa']));n=load(checked(binding['native']))
        self.assertEqual(q['units'],[]) # Prior 14 units were not rerun.
        self.assertEqual((q['normal_wire_frames'],q['fault_wire_frames'],q['payload_fault_wire_frames']),(2,1,0))
        self.assertEqual((n['accepted_wire_events'],n['expected_faults']),(1,2))
        for case in n['cases']:
            i=case['case'];packet=checked(case['packed']).read_bytes()
            self.assertEqual(checked(q['cases'][i]['accepted_hrt']).read_bytes(),packet if i<2 else packet[:88])
            self.assertEqual(case['supervisor']['completed'],int(i==0))
            self.assertEqual(case['supervisor']['failed_pending'],int(i!=0))
        self.assertFalse(n['cases'][2]['dma_ioc_substitute_provided'])
        self.assertTrue(q['background_term_observed_without_hrt_credit'])

    def test_current_supervisor_and_all_prior_a53_globals_are_retained(self):
        binding,root=execution();q=load(checked(binding['a53']));symbols=load(root/'A53_OBSERVED_SYMBOLS.json')
        self.assertEqual(len(q['objects']),4)
        for row in q['objects']:
            source=checked(row['source']);self.assertEqual(source.read_bytes(),(PROJECT/'src/helix_isac/transport/native'/source.name).read_bytes())
            self.assertEqual(int.from_bytes(checked(row['object']).read_bytes()[18:20],'little'),183)
        self.assertEqual((len(symbols['expected']),len(symbols['defined'])),(87,87))
        self.assertEqual(set(symbols['expected']),set(symbols['defined']))
        r=load(checked(binding['receipt']));reloc=next(c for c in r['commands'] if c['name']=='a53_relocations')
        self.assertEqual(live_undefined(checked(reloc['stdout']).read_text(),q['raw_unused_undefined']),([],126))
        self.assertEqual(set(q['raw_unused_undefined']),{'_sbrk','xil_printf'})
        self.assertFalse(q['firmware_linked']);self.assertFalse(q['actual_mmio_accessed'])

    def test_current_c_legacy_cases_and_matching_process_waits_are_preserved(self):
        binding,root=execution();q=load(root/'LEGACY_HDS_CURRENT_QA.json')
        self.assertEqual(q['tests_run'],15)
        r=load(checked(binding['receipt']));self.assertEqual(r['status'],'PASS')
        for cmd in r['commands']:
            self.assertEqual(cmd['returncode'],0)
            self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])
        for key in ['hardware_accessed','p3_dcp_opened']:self.assertFalse(r[key])
        a53=load(checked(binding['a53']))
        for key in ['firmware_linked','actual_mmio_accessed']:self.assertFalse(a53[key])


class ObservedControlNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.root=execution()
        previous=os.environ.get('HELIX_DMA_DUPLEX_TEST_ROOT')
        try:
            os.environ['HELIX_DMA_DUPLEX_TEST_ROOT']=str(cls.root)
            duplex.DmaDuplexTests.setUpClass()
        finally:
            if previous is None:os.environ.pop('HELIX_DMA_DUPLEX_TEST_ROOT',None)
            else:os.environ['HELIX_DMA_DUPLEX_TEST_ROOT']=previous
        cls.lib=duplex.DmaDuplexTests.lib;wire.configure(cls.lib)
        cls.lib.hds_attach_hwe.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64]
        cls.case=load(cls.root/'WIRE_EVENT_NATIVE_QA.json')['cases'][0]

    def actor(self,mutation=None,fail_write=None,action=None,attach_ok=True):
        test=duplex.DmaDuplexTests();f,s,p=test.fixture();self.addCleanup(test.doCleanups)
        tape=[r for r in self.case['source_rows'] if r['kind'] in [1,2]]
        ctx=dict(test=test,f=f,s=s,p=p,position=0,errors=[],seen=[],phase='bind',clock=0,extra=[])
        def take(kind,offset,value=0):
            if kind==1 and ctx['extra']:
                expected,data=ctx['extra'].pop(0);assert offset==expected
                row=next(r for r in tape if r['kind']==1 and r['offset']==offset and r['data']==data)
            else:
                row=tape[ctx['position']];ctx['position']+=1
                assert (row['kind'],row['offset'])==(kind,offset)
                if kind==2:assert row['value']==value
            checked(row['request']);checked(row['reply']);ctx['seen'].append(row)
            if action:action(ctx,kind,offset,value)
            return row
        def read(_,offset,deadline,value):
            try:
                row=take(1,offset);value[0]=mutation(ctx,offset,row['data']) if mutation else row['data'];return 0
            except BaseException as e:ctx['errors'].append(repr(e));return -1
        def write(_,offset,value,deadline):
            try:take(2,offset,value);return -1 if fail_write==(offset,value) else 0
            except BaseException as e:ctx['errors'].append(repr(e));return -1
        now=wire.NOW(lambda _:ctx['clock']);rd=wire.READ(read);wr=wire.WRITE(write)
        source=C.create_string_buffer(self.lib.hwe_size());ctx['source']=source
        self.addCleanup(lambda:(source,now,rd,wr))
        self.assertEqual(self.lib.hwe_init(source,len(source),777,128,now,rd,wr,None),0)
        self.assertEqual(self.lib.hwe_bind(source,1000000),0)
        ctx['phase']='attach';self.assertEqual(self.lib.hds_attach_hwe(s,source,25000)==0,attach_ok)
        ctx['phase']='prepare';return ctx

    def request(self,c):return c['test'].request(c['f'],c['s'],c['p'])
    def first_ioc(self,c):return c['test'].tx_dma_done(c['f'],c['s'])
    def locked(self,c,*,failed=1):
        self.assertFalse(c['errors']);before=c['position'];trace=c['test'].trace(c['f'])
        self.assertLess(self.lib.hds_arm(c['s']),0);self.assertLess(self.lib.hds_step(c['s']),0)
        self.assertEqual(c['position'],before);self.assertEqual(c['test'].trace(c['f']),trace)
        self.assertEqual(c['test'].info(c['f'],0,1,2,4,5,10,11),(5,6,4,0,failed,1,0))

    def test_valid_saved_event_auto_retires_and_acks_once(self):
        c=self.actor();self.assertEqual(self.request(c),0);self.assertEqual(self.first_ioc(c),0)
        self.assertEqual(self.lib.hds_step(c['s']),1)
        self.assertEqual(c['test'].info(c['f'],4,5,10,11),(1,0,0,0));self.assertFalse(c['errors'])
        self.assertEqual(wire.diagnostic(self.lib,c['source'])['retired'],1)

    def test_commit_corruption_or_lost_begin_response_prevents_all_tx_hooks(self):
        for lost in [False,True]:
            with self.subTest(lost_response=lost):
                mutation=lambda c,offset,value:value^1 if offset==600 else value
                c=self.actor(fail_write=(32,2) if lost else None,mutation=None if lost else mutation)
                self.assertLess(self.request(c),0);self.assertNotIn(21,c['test'].trace(c['f']))
                self.assertNotIn(22,c['test'].trace(c['f']));self.locked(c)

    def test_deadline_or_reentrant_stop_during_readback_never_starts_dma(self):
        for stop in [False,True]:
            with self.subTest(stop=stop):
                def action(c,kind,offset,value):
                    if kind==1 and offset==604:
                        if stop:self.assertLess(self.lib.hds_stop(c['s']),0)
                        else:c['clock']=25000;self.lib.hdd_now(c['f'],25000)
                c=self.actor(action=action);self.assertLess(self.request(c),0)
                self.assertNotIn(21,c['test'].trace(c['f']));self.assertNotIn(22,c['test'].trace(c['f']));self.locked(c)

    def test_lost_ack_after_retirement_is_sticky_without_healthy_credit(self):
        c=self.actor(fail_write=(32,5));self.assertEqual(self.request(c),0);self.assertEqual(self.first_ioc(c),0)
        self.assertLess(self.lib.hds_step(c['s']),0);self.locked(c,failed=0)
        d=wire.diagnostic(self.lib,c['source']);self.assertEqual((d['fault'],d['pending'],d['delivered'],d['retired']),(1,1,1,0))

    def test_manual_event_injection_is_forbidden_with_attached_source(self):
        c=self.actor();self.assertEqual(self.request(c),0);before=c['position']
        self.assertLess(self.lib.hds_wire_event(c['s'],777,1,1),0);self.assertEqual(c['position'],before);self.locked(c)

    def test_wrong_live_nonce_fails_attachment_before_control_or_dma(self):
        def mutation(c,offset,value):return value^1 if c['phase']=='attach' and offset==40 else value
        c=self.actor(mutation=mutation,attach_ok=False);self.assertEqual(c['test'].trace(c['f']),[]);self.locked(c,failed=0)

    def test_wire_event_before_ioc_stays_pending_until_memory_completion(self):
        c=self.actor();self.assertEqual(self.request(c),0)
        self.assertEqual(self.lib.hds_step(c['s']),0) # saved incomplete bank
        self.assertEqual(self.lib.hds_step(c['s']),0) # saved complete bank, no IOC
        self.assertEqual(c['test'].info(c['f'],4,11),(0,1))
        # These extra live-header reads reuse pinned saved values, not new RTL.
        c['extra']=[(12,0),(16,0),(40,777),(44,0),(8,5)]
        self.assertEqual(self.lib.hds_step(c['s']),0)
        c['extra']=[(12,0),(16,0),(40,777),(44,0),(8,5)]
        self.assertEqual(self.first_ioc(c),1);self.assertFalse(c['errors'])
        self.assertEqual(c['test'].info(c['f'],4,11),(1,0))
