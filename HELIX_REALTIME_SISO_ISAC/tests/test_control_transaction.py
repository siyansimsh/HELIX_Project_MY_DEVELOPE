"""Fresh control identity, true error replies and no uncertain-write replay."""
import ctypes as C
import unittest
from helix_isac.storage import PROJECT,load,checked
from axi_mailbox_checks import READ,WRITE
import register_rpc_checks as rpc


class ControlTransactionEvidenceTests(unittest.TestCase):
    root=PROJECT/'results/control_transaction_001'

    def test_current_six_commands_and_original_reference_inputs(self):
        r=load(self.root/'CONTROL_TRANSACTION_RECEIPT.json')
        self.assertEqual(r['status'],'PASS');self.assertEqual(len(r['commands']),6)
        for item in r['commands']:
            self.assertEqual(item['returncode'],0)
            self.assertEqual(load(checked(item['process']))['process_identity'],load(checked(item['terminal']))['process_identity'])
        for pin in r['compile_inputs']:
            path=checked(pin)
            if path.is_relative_to(self.root/'source_archive'):
                self.assertEqual(path.read_bytes(),(PROJECT/path.relative_to(self.root/'source_archive')).read_bytes())
        self.assertEqual(r['new_synthesis_runs'],0)
        self.assertFalse(r['upstream_rx_mac_or_udp_parser_included'])

    def test_same_request_chain_preserves_all_identity_domains(self):
        q=load(PROJECT/'results/CONTROL_TRANSACTION_ANALYSIS_001.json')
        self.assertEqual((q['fresh_requests'],q['c_dispatches'],q['backend_transactions'],q['packed_replies'],q['wire_control_replies'],q['host_replies']),(13,12,11,12,11,11))
        self.assertEqual(q['actual_fixture_requests'],1018)
        self.assertTrue(q['input_to_envelope_to_bank_to_packed_to_dma_to_wire_to_host'])
        for row in q['observations']:
            checked(row['host_request'])
            if row['engine_tag'] is not None and row['case']!=5:self.assertEqual(row['engine_tag'],row['job'])
        self.assertFalse(q['physical_tuple_or_25ms_qualified'])

    def test_completed_write_without_host_reply_is_never_reexecuted(self):
        q=load(self.root/'CONTROL_TRANSACTION_NATIVE_QA.json');r=next(row for row in q['transactions'] if row['case']==3)
        self.assertEqual(r['host_receive'],'EXPECTED_TIMEOUT_NO_REPLY')
        self.assertEqual((r['backend']['completion_seen'],r['backend']['tag'],r['glue']['faulted']),(1,1,1))
        counts=load(self.root/'work/TXN_3_COUNTS.json')
        self.assertEqual((counts['original_writes'],counts['accepted'],counts['control_wire']),(1,1,0))
        rejected=[r for r in q['api_checks'] if r.get('name')=='FAULTED_REPLY_NOT_REEXECUTED']
        self.assertEqual(len(rejected),5)
        for row in rejected:self.assertEqual(row['ps_requests_before'],row['ps_requests_after'])

    def test_actual_slverr_and_timeout_have_distinct_wire_statuses(self):
        q=load(self.root/'CONTROL_TRANSACTION_NATIVE_QA.json')
        slverr=next(row for row in q['transactions'] if row['case']==1)
        timeout=next(row for row in q['transactions'] if row['case']==2)
        self.assertEqual((slverr['hra_status'],slverr['hra_response'],slverr['hra_effects']),(0,2,3))
        self.assertEqual((timeout['hra_status'],timeout['hra_effects']),(6,1))
        self.assertEqual(timeout['backend']['bank'][2],1)
        self.assertEqual(load(self.root/'work/TXN_2_COUNTS.json')['engine_faults'],96)
        self.assertTrue(slverr['reply_sent'] and timeout['reply_sent'])
        pending=next(row for row in q['transactions'] if row['case']==6)
        self.assertEqual((pending['glue']['faulted'],pending['glue']['pending'],pending['tx_completion_code']),(1,1,-1))

    def test_shared_mac_wire_and_background_remain_exact_and_separate(self):
        q=load(self.root/'CONTROL_TRANSACTION_QA.json')
        self.assertEqual((q['wire_frames_with_fcs'],q['wire_control_replies'],q['saved_background_frames']),(13,11,2))
        self.assertTrue(q['source_tag_never_changes_inside_frame'])
        self.assertTrue(q['wire_equals_selected_input_plus_fcs'])
        for row in q['wire_frames']:checked(row['wire'])
        for c in q['counts']:
            if c['control_wire']:self.assertGreater(c['last_control_term_cycle'],c['last_payload_cycle'])
        self.assertEqual(q['counts'][4]['rejected'],1)
        self.assertEqual((q['counts'][5]['accepted'],q['counts'][5]['control_wire']),(0,1))

    def test_saved_bootstrap_short_envelope_poison_has_no_backend_io(self):
        # New C-only failure injection on saved bootstrap responses; no new RTL
        # or network requests, and no physical MMIO primitive is supplied.
        r=load(self.root/'CONTROL_TRANSACTION_RECEIPT.json');lib=C.CDLL(str(checked(r['binary'])))
        for name in ['hct_size','hrc_service_size','hrd_size','axm_backend_size']:getattr(lib,name).restype=C.c_size_t
        lib.axm_init.argtypes=[C.c_void_p,C.c_size_t,C.c_uint64,C.c_uint32,C.c_uint32,rpc.NOW,READ,WRITE,C.c_void_p]
        lib.axm_bind.argtypes=[C.c_void_p,C.c_uint64]
        lib.hct_init.argtypes=[C.c_void_p,C.c_size_t,C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,
            C.c_uint64,C.c_uint64,C.c_uint64,C.c_uint32,C.c_uint16,C.c_uint16]
        lib.hct_handle.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t,C.c_void_p,C.c_size_t,C.POINTER(C.c_uint64)]
        lib.hct_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32),C.POINTER(C.c_uint64)]
        q=load(self.root/'CONTROL_TRANSACTION_NATIVE_QA.json');tape=q['bridges'][4]['requests'][:-1];position=0;cycles=0;errors=[]
        self.assertEqual(len(tape),26)
        def take(kind,offset,value=0):
            nonlocal position,cycles
            row=tape[position];position+=1
            assert (row['kind'],row['offset'])==(kind,offset)
            if kind==2:assert row['value']==value
            checked(row['request']);checked(row['reply']);cycles=row['cycles'];return row
        def read(_,offset,deadline,data,response):
            try:row=take(1,offset);data[0]=row['data'];response[0]=row['response'];return 0
            except BaseException as error:errors.append(repr(error));return -1
        def write(_,offset,value,deadline,response):
            try:row=take(2,offset,value);response[0]=row['response'];return 0
            except BaseException as error:errors.append(repr(error));return -1
        now=rpc.NOW(lambda _:cycles//100);rd=READ(read);wr=WRITE(write)
        backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size());dispatch=C.create_string_buffer(lib.hrd_size());state=C.create_string_buffer(lib.hct_size())
        self.assertEqual(lib.axm_init(backend,len(backend),104,128,128,now,rd,wr,None),0)
        self.assertEqual(lib.axm_bind(backend,25000),0)
        self.assertEqual(lib.hct_init(state,len(state),backend,service,len(service),dispatch,len(dispatch),104,202,1,0xc0000201,42000,10000),0)
        short=checked(q['transactions'][0]['envelope']).read_bytes()[:-1]
        output=C.create_string_buffer(b'\xa5'*96,96);sequence=C.c_uint64(0xfeedface);before=position
        self.assertLess(lib.hct_handle(state,short,len(short),output,96,C.byref(sequence)),0)
        self.assertEqual((output.raw,sequence.value),(b'\xa5'*96,0xfeedface))
        fault=C.c_uint32();pending=C.c_uint32();seq=C.c_uint64()
        self.assertEqual(lib.hct_diagnostics(state,C.byref(fault),C.byref(pending),C.byref(seq)),0)
        self.assertEqual((fault.value,pending.value,seq.value),(1,0,0))
        self.assertEqual(position,before);self.assertFalse(errors)
