"""Fresh full-lifetime RTL with retained current C binary and saved AXM replies."""
import ctypes as C
import os
import sys
from pathlib import Path
from helix_isac.storage import atomic_bytes,atomic_json,descriptor
import test_dma_duplex as duplex
from wire_event_checks import configure,diagnostic
from observed_control_checks import ObservedBridge


def main(root):
    os.environ['HELIX_DMA_DUPLEX_TEST_ROOT']=str(root)
    duplex.DmaDuplexTests.setUpClass();lib=duplex.DmaDuplexTests.lib;configure(lib)
    lib.hds_attach_hwe.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64]
    lib.hwe_ready.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64]
    cases=[]
    try:
        for case in range(6):
            test=duplex.DmaDuplexTests();bridge=ObservedBridge(root,case,test,None)
            # One shared model-time hook for HDS and HWE; file-IPC pauses all
            # clocks and is not physical time or a Host end-to-end deadline.
            f,s,p=test.fixture(custom_clock=lambda position,total:bridge.cycle*64//10000)
            bridge.fixture=f;bridge.wait(bridge.work/f'WE_READY_{case}')
            source=C.create_string_buffer(lib.hwe_size())
            assert lib.hwe_init(source,len(source),777,128,bridge.now,bridge.read,bridge.write,None)==0
            assert lib.hwe_bind(source,1000000)==0
            now=bridge.cycle*64//10000
            assert lib.hds_attach_hwe(s,source,now+25000)==0
            if case==0:bridge.access(6)
            if case==4:bridge.access(7)
            code=test.request(f,s,p)
            packed=C.string_at(lib.hdd_buffer(f,1),96);assert packed==p[4]
            target=root/f'FRESH_HRT_{case}.bin';atomic_bytes(target,packed)
            atomic_bytes(bridge.work/f'WE_HRT_{case}.hex',''.join(f'{int.from_bytes(packed[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
            if case==4:
                assert code<0 and 21 not in test.trace(f) and 22 not in test.trace(f)
                test.assert_fault_locked(f,s)
            else:
                assert code==0 and test.trace(f)[-2:]==[21,22]
                committed=[r for r in bridge.rows if r['kind']==1 and 512<=r['offset']<608]
                assert len(committed)==24 and all(not r['tx_cache_prepare_seen'] and not r['dma_start_seen'] for r in committed)
                assert bridge.access(3)[0]==(3 if case in [1,2,3] else 12)
                if case in [1,2,3]:
                    assert lib.hds_step(s)<0;test.assert_fault_locked(f,s)
                else:
                    # No artificial MAC gate: observe the actual event first,
                    # while the fake DMA IOC is deliberately still absent.
                    for _ in range(8):
                        assert lib.hds_step(s)==0
                        if diagnostic(lib,source)['delivered']:break
                    assert diagnostic(lib,source)['delivered']==1 and test.info(f,4,11)==(0,1)
                    assert test.tx_dma_done(f,s)==1 and test.info(f,4,11)==(1,0)
                    assert diagnostic(lib,source)['retired']==1
                    if case==5:
                        bridge.access(4)
                        assert lib.hwe_ready(source,777,2,bridge.cycle*64//10000+25000)<0
                        # Explicit idle fault probe -> stop. A real deferred
                        # IRQ/idle poll service is still a platform task.
                        assert lib.hds_stop(s)<0;test.assert_fault_locked(f,s,completed=1,failed=0)
            assert not bridge.errors
            final=diagnostic(lib,source);bridge.access(5)
            cases.append(dict(case=case,packed=descriptor(target),source_rows=bridge.rows,final=final,
                supervisor=dict(completed=lib.hdd_info(f,4),failed_pending=lib.hdd_info(f,5),hct_fault=lib.hdd_info(f,10),hct_pending=lib.hdd_info(f,11)),
                dma_ioc_substitute_provided=case in [0,5],event_observed_before_ioc=case in [0,5],
                idle_fault_delivery='EXPLICIT_HWE_READY_PROBE_THEN_HDS_STOP_NOT_IRQ' if case==5 else None))
            test.doCleanups()
        atomic_json(root/'LIFETIME_OBSERVED_NATIVE_QA.json',dict(status='PASS_FULL_LIFETIME_CSR_AND_RETAINED_HDS_C',cases=cases,
            fresh_full_lifetime_mac_csr=True,current_c_binary_retained=True,runtime_shared_model_clock=True,
            rx_dma_cache_are_fakes=True,control_request_and_axi_target_responses_are_saved=True,
            current_full_hre_to_c_rx_dma_path_integrated=False,actual_mmio_irq_or_firmware_integrated=False,
            hardware_accessed=False,rf_operations=0,physical_25ms_or_rf_stop_qualified=False))
        print('PASS full lifetime: two MAC events before IOC, three stopped-domain resets, raw preoffer rejection, postACK reset retention')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'lifetime actor ended\n')


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
