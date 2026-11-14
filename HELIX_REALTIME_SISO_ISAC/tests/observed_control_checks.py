"""Current HDS owns BEGIN/readback -> MM2S -> event -> retire -> ACK.

DMA/cache and the HDS clock remain explicit fakes; AXM uses saved replies.
HWE accesses and original MAC events are fresh, in this execution.
"""
import ctypes as C
import os
import sys
import unittest
from pathlib import Path
from helix_isac.storage import atomic_bytes,atomic_json,descriptor
import test_dma_duplex as duplex
from wire_event_checks import WireBridge,configure,diagnostic


class ObservedBridge(WireBridge):
    def __init__(self,root,case,test,fixture):
        super().__init__(root,case);self.test=test;self.fixture=fixture
    def access(self,kind,offset=0,value=0):
        trace=self.test.trace(self.fixture)
        ack=self.test.info(self.fixture,1,4,11) if (kind,offset,value)==(2,32,5) else None
        result=super().access(kind,offset,value)
        self.rows[-1].update(tx_cache_prepare_seen=21 in trace,dma_start_seen=22 in trace,ack_owner_state=ack)
        return result


def main(root):
    os.environ['HELIX_DMA_DUPLEX_TEST_ROOT']=str(root)
    duplex.DmaDuplexTests.setUpClass();lib=duplex.DmaDuplexTests.lib;configure(lib)
    lib.hds_attach_hwe.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64]
    cases=[]
    try:
        for case in range(3):
            test=duplex.DmaDuplexTests();f,s,p=test.fixture();bridge=ObservedBridge(root,case,test,f)
            bridge.wait(bridge.work/f'WE_READY_{case}')
            source=C.create_string_buffer(lib.hwe_size())
            assert lib.hwe_init(source,len(source),777,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.hwe_bind(source,1000000)==0
            assert lib.hds_attach_hwe(s,source,25000)==0
            assert test.request(f,s,p)==0 and p[1][0]==p[5] and not p[2]
            packed=C.string_at(lib.hdd_buffer(f,1),96);assert packed==p[4]
            committed=[r for r in bridge.rows if r['kind']==1 and 512<=r['offset']<608]
            assert len(committed)==24 and all(not r['tx_cache_prepare_seen'] and not r['dma_start_seen'] for r in committed)
            assert [r['offset'] for r in committed]==list(range(512,608,4))
            assert test.trace(f)[-2:]==[21,22]
            target=root/f'FRESH_HRT_{case}.bin';atomic_bytes(target,packed)
            atomic_bytes(bridge.work/f'WE_HRT_{case}.hex',''.join(f'{int.from_bytes(packed[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
            assert bridge.access(3)==(0 if case==2 else 1,0)
            before=None
            if case<2:
                assert test.tx_dma_done(f,s)==0 and test.info(f,4,11)==(0,1)
                before=diagnostic(lib,source)
                assert before['bank'][2]==19 and before['bank'][24]==0
                bridge.access(4)
            code=lib.hds_step(s)
            if case==0:
                for _ in range(8):
                    if code:break
                    code=lib.hds_step(s)
                assert code==1 and test.info(f,4,5,10,11)==(1,0,0,0)
                acks=[r for r in bridge.rows if (r['kind'],r['offset'],r['value'])==(2,32,5)]
                assert len(acks)==1 and acks[0]['ack_owner_state']==(1,0,0)
                final=diagnostic(lib,source)
                assert (final['fault'],final['pending'],final['delivered'],final['retired'])==(0,0,0,1)
            else:
                assert code<0;test.assert_fault_locked(f,s)
                final=diagnostic(lib,source)
                assert (final['fault'],final['pending'],final['delivered'],final['retired'])==(1,1,0,0)
                assert not any((r['kind'],r['offset'],r['value'])==(2,32,5) for r in bridge.rows)
            assert not bridge.errors
            bridge.access(5)
            cases.append(dict(case=case,packed=descriptor(target),sequence=1,early=before,final=final,source_rows=bridge.rows,
                supervisor=dict(completed=lib.hdd_info(f,4),failed_pending=lib.hdd_info(f,5),hct_fault=lib.hdd_info(f,10),hct_pending=lib.hdd_info(f,11)),
                dma_ioc_substitute_provided=case<2,all24_readbacks_before_cache_prepare_and_dma_start=True,
                csr_poll_and_retire_ack_owned_by_hds=True))
            test.doCleanups()
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(duplex.DmaDuplexTests)
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        assert result.wasSuccessful() and result.testsRun==15
        atomic_json(root/'LEGACY_HDS_CURRENT_QA.json',dict(status='PASS_CURRENT_HDS_15_LEGACY_FAKE_HOOK_CASES',tests_run=result.testsRun,
            dma_cache_clock_and_manual_wire_hooks_are_fakes=True,source_archive=descriptor(root/'SOURCE_ARCHIVE.json')))
        atomic_json(root/'WIRE_EVENT_NATIVE_QA.json',dict(schema='HELIX_OBSERVED_CONTROL_NATIVE_QA_V1',status='PASS_HDS_COMMIT_BEFORE_DMA_AND_SAME_MAC_RETIRE_ACK',cases=cases,
            accepted_wire_events=1,expected_faults=2,current_legacy_hds_fake_hook_cases=15,
            rx_mm2s_cache_and_clock_are_host_fakes=True,axi_target_responses_are_saved_replay=True,
            csr_axi_reads_and_hrt_mac_events_are_same_run=True,full_lifetime_assembly_integrated=False,
            hardware_accessed=False,rf_operations=0,physical_25ms_or_rf_stop_qualified=False))
        print('PASS HDS immutable readback before fake MM2S, actual MAC event then HCT/TX retire and exact ACK; 15 legacy current-C cases')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'observed actor ended\n')


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
