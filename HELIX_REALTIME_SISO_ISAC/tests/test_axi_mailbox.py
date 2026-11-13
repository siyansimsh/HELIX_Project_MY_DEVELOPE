"""Fresh request evidence and native failure handling on a saved PS transcript."""
import ctypes as C
import unittest
from helix_isac.storage import PROJECT,load,checked
from axi_mailbox_checks import READ,WRITE
import register_rpc_checks as rpc


class AxiMailboxEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/axi_mailbox_002'

    def test_current_inputs_and_six_matching_command_terminals(self):
        receipt=load(self.root/'AXI_MAILBOX_RECEIPT.json')
        self.assertEqual(receipt['status'],'PASS');self.assertEqual(len(receipt['commands']),6)
        for row in receipt['commands']:
            self.assertEqual(row['returncode'],0)
            self.assertEqual(load(checked(row['process']))['process_identity'],load(checked(row['terminal']))['process_identity'])
        for pin in receipt['compile_inputs']:
            path=checked(pin)
            if path.is_relative_to(self.root/'source_archive'):
                self.assertEqual(path.read_bytes(),(PROJECT/path.relative_to(self.root/'source_archive')).read_bytes())
        prior=load(PROJECT/'results/axi_mailbox_001/AXI_MAILBOX_RECEIPT.json')
        self.assertEqual(prior['status'],'PASS')
        self.assertNotEqual(receipt['source_archive']['sha256'],prior['source_archive']['sha256'])

    def test_negative_frontend_counters_and_retained_ps_reset(self):
        qa=load(self.root/'AXI_MAILBOX_QA.json')
        self.assertEqual(len(qa['rtl_scenarios']),15)
        for index in [1,2,3,4,5,7,10,11,13,14]:
            self.assertTrue(all(qa['unit_counts'][index][key]==0 for key in ['aw','w','ar','b','r']))
        self.assertEqual((qa['unit_counts'][8]['front_faults'],qa['unit_counts'][8]['engine_faults'],qa['unit_counts'][8]['b']),(16,0,1))
        self.assertEqual((qa['counts'][2]['front_faults'],qa['counts'][2]['engine_faults']),(16,0))
        for pin in qa['unit_count_files']:checked(pin)

    def test_fresh_requests_match_staged_words_banks_and_c_replies(self):
        analysis=load(PROJECT/'results/AXI_MAILBOX_ANALYSIS_001.json')
        self.assertEqual((analysis['fresh_c_hrc_requests'],analysis['successful_backend_responses'],analysis['backend_rejections']),(15,10,5))
        self.assertEqual(analysis['actual_ps_fixture_requests'],1229)
        self.assertTrue(analysis['saved_completed_write_after_lost_submit_reply'])
        self.assertTrue(analysis['timeout_bank_preserved_after_actual_late_slverr'])
        for row in analysis['observations']:checked(row['request']);checked(row['reply'])
        self.assertFalse(analysis['live_network_rpc_proven'])

    def test_native_bound_and_poisoned_contexts_are_not_replayed_or_adopted(self):
        qa=load(self.root/'NATIVE_MAILBOX_QA.json');rows=qa['transactions']
        bounded=next(row for row in rows if row['case']==6)
        self.assertEqual((bounded['diagnostics']['io_calls'],bounded['diagnostics']['words_read']),(128,0))
        precommit=next(row for row in rows if row['case']==4)
        self.assertFalse(precommit['diagnostics']['submit_attempted'])
        orphan=next(row for row in rows if row['case']==5)
        self.assertEqual(orphan['scope'],'NO_ADOPTION_OR_REBIND')
        self.assertEqual(orphan['new_target_requests'],0)
        self.assertFalse(qa['physical_mmio_hooks_integrated'])
        self.assertFalse(qa['host_wall_time_or_25ms_qualified'])

    def test_mailbox_and_engine_ooc_keep_targets_and_physical_timing_external(self):
        root=PROJECT/'results/axi_mailbox_synth_001';r=load(root/'AXI_MAILBOX_RECEIPT.json');q=load(checked(r['oracle']))
        self.assertEqual(r['status'],'PASS')
        self.assertEqual((q['clb_luts'],q['logic_luts'],q['memory_luts'],q['registers']),(1345,1345,0,1946))
        self.assertEqual((q['block_ram_tiles'],q['dsp'],q['blackboxes']),(0,0,0))
        self.assertTrue(q['ps_register_frontend_synthesized'])
        self.assertFalse(q['downstream_targets_synthesized'])
        self.assertFalse(q['physical_reset_or_timing_qualified'])
        for key in ['dcp','utilization','timing','cell_inventory']:checked(q[key])

    def test_saved_ps_transcript_lost_release_keeps_known_completion_and_poison(self):
        # A new native execution over a saved literal transcript. No new RTL,
        # bus/network access or same-run fresh request qualification is claimed.
        receipt=load(self.root/'AXI_MAILBOX_RECEIPT.json');lib=C.CDLL(str(checked(receipt['binary'])))
        lib.axm_backend_size.restype=C.c_size_t
        lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
        lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
        lib.axm_exchange.argtypes=[C.c_void_p,*([C.c_uint32]*5),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
        lib.axm_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*6)]
        qa=load(self.root/'NATIVE_MAILBOX_QA.json');first=qa['transactions'][0]
        tape=qa['bridges'][0]['requests'][:first['ps_last']];position=0;cycles=0;errors=[]
        def take(kind,offset,value=0):
            nonlocal position,cycles
            row=tape[position];position+=1
            assert (row['kind'],row['offset'])==(kind,offset)
            if kind==2:assert row['value']==value
            checked(row['request']);checked(row['reply']);cycles=row['cycles'];return row
        def read(_,offset,deadline,data,response):
            try:
                row=take(1,offset);data[0]=row['data'];response[0]=row['response'];return 0
            except BaseException as error:errors.append(str(error));return -1
        def write(_,offset,value,deadline,response):
            try:
                row=take(2,offset,value);response[0]=row['response']
                return -1 if (offset,value)==(32,4) else 0
            except BaseException as error:errors.append(str(error));return -1
        now=rpc.NOW(lambda _:cycles//100);rd=READ(read);wr=WRITE(write)
        state=C.create_string_buffer(lib.axm_backend_size())
        self.assertEqual(lib.axm_init(state,len(state),100,128,128,now,rd,wr,None),0)
        self.assertEqual(lib.axm_bind(state,25000),0)
        data=C.c_uint32(0xdeadbeef);response=C.c_uint32(0xfeedface)
        self.assertNotEqual(lib.axm_exchange(state,1,1,20,0,0,25000,C.byref(data),C.byref(response)),0)
        self.assertEqual((data.value,response.value),(0xdeadbeef,0xfeedface))
        tag=C.c_uint64();sequence=C.c_uint64();fields=[C.c_uint32() for _ in range(4)];bank=(C.c_uint32*24)();calls=C.c_uint32()
        self.assertEqual(lib.axm_diagnostics(state,C.byref(tag),C.byref(sequence),*[C.byref(x) for x in fields],bank,C.byref(calls)),0)
        self.assertEqual([x.value for x in fields],[1,1,1,24])
        self.assertEqual((bank[2],bank[15],bank[16]),(0,0,0x46434731))
        before=position
        self.assertNotEqual(lib.axm_exchange(state,1,1,20,0,0,25000,C.byref(data),C.byref(response)),0)
        self.assertEqual(position,before);self.assertFalse(errors)
