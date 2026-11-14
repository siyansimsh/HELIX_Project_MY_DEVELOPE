"""Same-run digital MAC event CSR plus adversarial saved-response C checks."""
import ctypes as C
from pathlib import Path
import unittest
from helix_isac.storage import PROJECT,load,checked
import wire_event_checks as checks


def execution():
    b=load(PROJECT/'results/wire_event_validation_001/ACCEPTED_EXECUTION.json')
    return b,Path(checked(b['receipt'])).parent


class WireEventEvidenceTests(unittest.TestCase):
    def test_actual_bsp_mmio_backend_is_aarch64_only_and_has_no_guessed_base(self):
        b,root=execution();q=load(checked(b['a53']))
        self.assertEqual(q['status'],'PASS_REAL_BSP_EVENT_SOURCE_MMIO_OBJECTS_PARTIAL_ONLY')
        self.assertEqual(len(q['objects']),2);self.assertEqual(q['live_undefined'],[])
        for row in q['objects']:
            data=checked(row['object']).read_bytes();self.assertEqual(int.from_bytes(data[18:20],'little'),183)
            for pin in row['dependencies']:checked(pin)
        for key in ['actual_mmio_accessed','physical_base_selected','firmware_linked']:self.assertFalse(q[key])

    def test_exact_accepted_hrt_to_csr_to_original_mac_to_c_supervisor(self):
        b,root=execution();q=load(checked(b['qa']));n=load(root/'WIRE_EVENT_NATIVE_QA.json')
        self.assertEqual(q['status'],'PASS_SAME_RUN_HRT_CSR_ORIGINAL_MAC_C_EVENT')
        self.assertEqual((q['normal_wire_frames'],q['fault_wire_frames'],q['control_fcs_frames']),(2,1,2))
        self.assertEqual((n['accepted_wire_events'],n['expected_faults']),(1,2))
        for case in n['cases']:
            data=checked(case['packed']).read_bytes();observed=checked(q['cases'][case['case']]['accepted_hrt']).read_bytes()
            self.assertEqual(data if case['case']<2 else data[:88],observed)
            if case['case']<2:self.assertEqual(case['early']['bank'][2],19);self.assertEqual(case['early']['bank'][24],0)
        self.assertEqual(n['cases'][0]['supervisor'],dict(completed=1,failed_pending=0,hct_fault=0,hct_pending=0))
        self.assertEqual(n['cases'][1]['supervisor'],dict(completed=0,failed_pending=1,hct_fault=1,hct_pending=0))
        self.assertEqual(n['cases'][2]['supervisor'],dict(completed=0,failed_pending=1,hct_fault=1,hct_pending=0))
        self.assertFalse(n['cases'][2]['dma_ioc_substitute_provided'])
        self.assertEqual(q['payload_fault_wire_frames'],0)
        self.assertTrue(q['background_term_observed_without_hrt_credit'])
        for key in ['hardware_accessed','physical_25ms_or_rf_stop_qualified','actual_dma_integrated','physical_mac_or_peer_qualified']:
            self.assertFalse(q[key])

    def test_fourteen_units_cover_atomic_snapshot_fault_precedence_and_no_adoption(self):
        b,root=execution();q=load(checked(b['qa']));self.assertEqual(len(q['units']),14)
        self.assertEqual(q['units'][0]['retired'],1);self.assertEqual(q['units'][0]['fatal'],0)
        for u in q['units'][1:]:self.assertGreater(u['fatal'],0)
        self.assertTrue(q['units'][7]['fatal']&16)
        self.assertTrue(q['units'][8]['fatal']&256)
        self.assertEqual(q['units'][6]['completed_event_published'],False)
        self.assertEqual(q['units'][10]['retired'],0)
        for i in [11,12]:self.assertGreater(q['units'][i]['fatal'],0)
        self.assertEqual(q['units'][13]['words'],11)

    def test_tools_waits_and_current_c_candidate_are_bound(self):
        b,root=execution();r=load(checked(b['receipt']));self.assertEqual(r['status'],'PASS')
        for cmd in r['commands']:
            self.assertEqual(cmd['returncode'],0)
            self.assertEqual(load(checked(cmd['process']))['process_identity'],load(checked(cmd['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            p=checked(pin)
            if p.is_relative_to(root/'source_archive') and p.suffix in ['.c','.h','.sv']:
                self.assertEqual(p.read_bytes(),(PROJECT/p.relative_to(root/'source_archive')).read_bytes())
        self.assertFalse(r['p3_dcp_opened']);self.assertFalse(r['hardware_accessed'])


class WireSourceNativeRejectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b,cls.root=execution();r=load(checked(b['receipt']));cls.lib=C.CDLL(str(checked(r['binary'])));checks.configure(cls.lib)
        cls.case=load(cls.root/'WIRE_EVENT_NATIVE_QA.json')['cases'][0]
        cls.packet=checked(cls.case['packed']).read_bytes()

    def source(self,mutation=None,fail_write=None):
        tape=[r for r in self.case['source_rows'] if r['kind'] in [1,2]];position=[0];cycle=[0];errors=[];seen=[]
        def take(kind,offset,value=0):
            row=tape[position[0]];position[0]+=1
            assert (row['kind'],row['offset'])==(kind,offset)
            if kind==2:assert row['value']==value
            checked(row['request']);checked(row['reply']);cycle[0]=row['cycle'];seen.append(row)
            return row
        def read(_,offset,deadline,value):
            try:
                row=take(1,offset);value[0]=mutation(offset,row['data'],seen) if mutation else row['data'];return 0
            except BaseException as error:errors.append(repr(error));return -1
        def write(_,offset,value,deadline):
            try:take(2,offset,value);return -1 if fail_write==(offset,value) else 0
            except BaseException as error:errors.append(repr(error));return -1
        now=checks.NOW(lambda _:cycle[0]*64//10000);rd=checks.READ(read);wr=checks.WRITE(write)
        state=C.create_string_buffer(self.lib.hwe_size());self.addCleanup(lambda:(now,rd,wr,state))
        self.assertEqual(self.lib.hwe_init(state,len(state),777,128,now,rd,wr,None),0)
        return state,position,errors,seen

    def started(self,**kwargs):
        state,position,errors,seen=self.source(**kwargs)
        self.assertEqual(self.lib.hwe_bind(state,1000000),0);self.assertEqual(self.lib.hwe_begin(state,self.packet,96,1000000),0)
        return state,position,errors,seen

    def assert_sticky(self,state,position):
        before=position[0];life=C.c_uint64(99);seq=C.c_uint64(99)
        self.assertLess(self.lib.hwe_poll(state,1000000,C.byref(life),C.byref(seq)),0)
        self.assertLess(self.lib.hwe_bind(state,1000000),0)
        self.assertEqual((position[0],life.value,seq.value),(before,99,99))

    def test_corrupt_identity_counter_fault_or_geometry_never_delivers_an_event(self):
        for index in [0,3,4,6,8,10,12,16,20,26,29,30]:
            with self.subTest(word=index):
                def mutation(offset,value,seen):
                    if offset==256+4*index:return value^2 if index in [16,20] else value^1
                    return value
                state,pos,errors,_=self.started(mutation=mutation);life=C.c_uint64(99);seq=C.c_uint64(99)
                self.assertLess(self.lib.hwe_poll(state,1000000,C.byref(life),C.byref(seq)),0)
                self.assertEqual((life.value,seq.value),(99,99));self.assertFalse(errors);self.assert_sticky(state,pos)

    def test_lost_begin_response_is_uncertain_and_never_retried(self):
        state,pos,errors,_=self.source(fail_write=(32,2))
        self.assertEqual(self.lib.hwe_bind(state,1000000),0)
        self.assertLess(self.lib.hwe_begin(state,self.packet,96,1000000),0)
        self.assertFalse(errors);self.assert_sticky(state,pos)

    def test_ack_requires_exact_delivered_sequence_and_rebind_is_forbidden(self):
        state,pos,errors,_=self.started();life=C.c_uint64();seq=C.c_uint64()
        self.assertEqual(self.lib.hwe_poll(state,1000000,C.byref(life),C.byref(seq)),0)
        for _ in range(8):
            code=self.lib.hwe_poll(state,1000000,C.byref(life),C.byref(seq))
            if code:break
        self.assertEqual((code,life.value,seq.value),(1,777,1));before=pos[0]
        self.assertLess(self.lib.hwe_ack(state,2,1000000),0)
        self.assertEqual(pos[0],before);self.assertFalse(errors);self.assert_sticky(state,pos)

    def test_deadline_and_wrong_sequence_fail_before_any_new_io(self):
        for timeout in [False,True]:
            state,pos,errors,_=self.source();self.assertEqual(self.lib.hwe_bind(state,1000000),0);before=pos[0]
            packet=self.packet if timeout else self.packet[:8]+(2).to_bytes(8,'little')+self.packet[16:]
            self.assertLess(self.lib.hwe_begin(state,packet,96,0 if timeout else 1000000),0)
            self.assertEqual(pos[0],before);self.assertFalse(errors);self.assert_sticky(state,pos)

    def test_committed_packet_readback_corruption_prevents_dma_admission(self):
        def mutation(offset,value,seen):return value^1 if offset==512+88 else value
        state,pos,errors,_=self.source(mutation=mutation);self.assertEqual(self.lib.hwe_bind(state,1000000),0)
        self.assertLess(self.lib.hwe_begin(state,self.packet,96,1000000),0)
        self.assertFalse(errors);self.assert_sticky(state,pos)
