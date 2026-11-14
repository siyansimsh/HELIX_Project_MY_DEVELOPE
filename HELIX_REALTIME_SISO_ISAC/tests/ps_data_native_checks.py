"""Retained C/HDS/AXM/HWE with fresh actual HRE and concurrent full FFT."""
import ctypes as C
import os,sys,time
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.transport.control_rx_ingress import frame,xgmii
from ps_island_integrated_checks import IslandBridge,backend_diagnostic
from wire_event_checks import configure,diagnostic
import register_rpc_checks as rpc
import test_dma_duplex as duplex


class NativeBridge(IslandBridge):
    def wait(self,path):
        deadline=time.monotonic()+(180 if getattr(self,'waiting_kind',None)==15 else 30)
        while not path.exists():
            if (self.work/'BRIDGE_EXIT').exists() or (self.root/'STOP_REQUEST.json').exists():raise InterruptedError('native data model stop')
            if time.monotonic()>=deadline:raise TimeoutError(str(path))
            time.sleep(.0005)
    def access(self,kind,offset=0,value=0):
        self.waiting_kind=kind;result=super().access(kind,offset,value)
        pin=descriptor(self.work/f'NATIVE_STATUS_{self.serial:06d}.json');status=load(checked(pin));assert status['serial']==self.serial
        self.rows[-1].update(model_observation=pin,model_status=status)
        return result


def main(root):
    os.environ['HELIX_DMA_DUPLEX_TEST_ROOT']=str(root)
    duplex.DmaDuplexTests.setUpClass();lib=duplex.DmaDuplexTests.lib;configure(lib);assert duplex.DmaDuplexTests.control_replay is None
    lib.hds_attach_hwe.argtypes=[C.c_void_p,C.c_void_p,C.c_uint64]
    lib.axm_exchange.argtypes=[C.c_void_p,*([C.c_uint32]*5),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    lib.axm_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*6)]
    bridge=NativeBridge(root,0,lib);bridge.wait(bridge.work/'WE_READY_0')
    storage=C.create_string_buffer(lib.hdd_size()+63);fixture=(C.addressof(storage)+63)&~63;bridge.fixture=fixture
    assert lib.hdd_init(fixture,None,0,25000)==0;supervisor=lib.hdd_object(fixture,2)
    backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size())
    dispatch=C.create_string_buffer(lib.hrd_size());transaction=C.create_string_buffer(lib.hct_size())
    jobs=[];direct_ops=[];banks=[]
    try:
        assert lib.axm_init(backend,len(backend),100,128,128,bridge.now,bridge.axm_read,bridge.axm_write,None)==0
        assert lib.axm_bind(backend,bridge.cycle*64//10000+25000)==0
        assert lib.hct_init(transaction,len(transaction),backend,service,len(service),dispatch,len(dispatch),100,202,1,0xc0000201,42000,10000)==0
        assert lib.hds_init(supervisor,lib.hdd_object(fixture,0),lib.hdd_object(fixture,1),transaction,bridge.now,None,25000)==0
        source=C.create_string_buffer(lib.hwe_size());assert lib.hwe_init(source,len(source),777,128,bridge.now,bridge.read,bridge.write,None)==0
        assert lib.hwe_bind(source,bridge.cycle*64//10000+25000)==0
        assert lib.hds_attach_hwe(supervisor,source,bridge.cycle*64//10000+25000)==0

        def direct(op,window,offset,value=0):
            start=len(bridge.rows);data=C.c_uint32();response=C.c_uint32()
            assert lib.axm_exchange(backend,op,window,offset,value,15 if op==2 else 0,bridge.cycle*64//10000+25000,C.byref(data),C.byref(response))==0
            assert response.value==0
            diag=backend_diagnostic(lib,backend)
            direct_ops.append(dict(op=op,window=window,offset=offset,value=value,data=data.value,response=response.value,tag=diag['tag'],first_row=start+1,last_row=len(bridge.rows)))
            return data.value

        def control(op,window,offset,value=0,expected=None):
            job=len(jobs)+1;first=len(bridge.rows)
            request=rpc.request(instance=100,session=202,transaction=job,op=op,window=window,offset=offset,value=value,strobe=15 if op==2 else 0)
            wire=frame(request,identification=job);words=xgmii(wire)
            rp=root/f'fresh/HRC_{job}.bin';wp=root/f'fresh/ETHERNET_{job}.bin';atomic_bytes(rp,request);atomic_bytes(wp,wire)
            atomic_bytes(bridge.work/f'NATIVE_RX_{job}.hex',''.join(f'{ctrl:02x}{data:016x}\n' for data,ctrl in words).encode())
            assert lib.hds_arm(supervisor)==0
            emitted,response=bridge.access(6,job,len(words));assert (emitted,response)==(12,0)
            hp=descriptor(bridge.work/f'NATIVE_HRE_{job}.hex');envelope=b''.join(int(line,16).to_bytes(8,'little') for line in checked(hp).read_text().split())
            assert len(envelope)==96 and envelope[:8]==b'HRE1\x01\x00\x01\x00' and envelope[32:]==request
            assert int.from_bytes(envelope[8:16],'little')==job
            ep=root/f'fresh/HRE_{job}.bin';atomic_bytes(ep,envelope)
            rxbuf=lib.hdd_buffer(fixture,0);C.memset(rxbuf,0xa5,512);C.memmove(rxbuf,envelope,96);lib.hdd_completion(fixture,0,5,96)
            assert lib.hds_step(supervisor)==0
            packed=C.string_at(lib.hdd_buffer(fixture,1),96);hra=rpc.WIRE.unpack(packed[32:]);diag=backend_diagnostic(lib,backend)
            assert packed[:8]==b'HRT1\x01\x00\x01\x00' and int.from_bytes(packed[8:16],'little')==job
            assert hra[2:8]==rpc.WIRE.unpack(request)[2:8] and hra[9:12]==(0,0,3)
            assert hra[8]==diag['bank'][16] and (expected is None or hra[8]==expected)
            pp=root/f'fresh/HRT_{job}.bin';atomic_bytes(pp,packed)
            atomic_bytes(bridge.work/f'NATIVE_HRT_{job}.hex',''.join(f'{int.from_bytes(packed[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
            bridge.access(3,job)
            for _ in range(8):
                assert lib.hds_step(supervisor)==0
                if diagnostic(lib,source)['delivered']:break
            assert diagnostic(lib,source)['delivered']==1 and lib.hdd_info(fixture,11)==1
            lib.hdd_completion(fixture,1,5,0);assert lib.hds_step(supervisor)==1
            assert diagnostic(lib,source)['retired']==job
            row=dict(job=job,op=op,window=window,offset=offset,value=value,request=descriptor(rp),ethernet=descriptor(wp),actual_hre_words=hp,envelope=descriptor(ep),packed=descriptor(pp),
                backend=diag,hra_data=hra[8],first_row=first+1,last_row=len(bridge.rows),expected_data=expected,wire_event_observed_before_fake_ioc=True)
            jobs.append(row);return hra[8]

        def receiver_command(cookie,operation,ticket=0,before_release=None):
            for offset,value in [(16,cookie),(20,0),(24,0x00000202),(28,0x55667788),(32,ticket),(36,0),(40,operation)]:direct(2,2,offset,value)
            for _ in range(512):
                if direct(1,2,8)&2:break
            else:raise AssertionError('RXR bank poll limit')
            bank=[direct(1,2,256+4*i) for i in range(32)];assert bank[4:6]==[0x202,0x55667788] and bank[8:10]==[cookie,0] and not bank[3]&64
            bp=root/f'RX_BANK_{cookie}.bin';atomic_bytes(bp,b''.join(word.to_bytes(4,'little') for word in bank));banks.append(dict(cookie=cookie,operation=operation,bank=descriptor(bp),words=bank))
            if before_release:before_release(bank)
            for offset,value in [(16,cookie),(20,0),(40,5)]:direct(2,2,offset,value)

        cp=176|(144<<9)|(14<<18);bins=153|(1894<<12)
        control(1,1,20,expected=0x46434731);control(2,1,0,cp,0);control(2,1,4,bins,0);control(2,1,8,1,0)
        bridge.access(13) # Release selected data only after actual C SEAL reply.
        receiver_command(1,1);receiver_command(2,2,1)
        control(1,2,4,expected=0x10000)
        bridge.access(14) # Background source and legacy frames; returns immediately.
        control(1,3,0,expected=0x49535152);control(1,1,12,expected=31)
        bridge.access(15) # Bounded wait for actual full FFT/12 RX MAC TERM.
        receiver_command(3,3,before_release=lambda bank:control(1,2,256+22*4,expected=12))
        assert banks[-1]['words'][22:24]==[12,0]
        assert not bridge.errors and len(jobs)==8
        bridge.access(5)
        overlap=[job['job'] for job in jobs if any(0<row['model_status']['inputs']<15360 and row['model_status']['selected']>0 for row in bridge.rows[job['first_row']-1:job['last_row']])]
        assert overlap,'no actual C job overlapped the new FFT source'
        atomic_json(root/'NATIVE_QA.json',dict(status='PASS_ACTUAL_C_HRC_HRE_HRT_WITH_FULL_FFT_SAME_TOP',jobs=jobs,direct_operations=direct_ops,banks=banks,source_rows=bridge.rows,
            source_final=diagnostic(lib,source),backend_final=backend_diagnostic(lib,backend),overlapping_control_jobs=overlap,
            supervisor=dict(completed=lib.hdd_info(fixture,4),failed_pending=lib.hdd_info(fixture,5),hct_fault=lib.hdd_info(fixture,10),hct_pending=lib.hdd_info(fixture,11)),
            native_binary=load(root/'NATIVE_INPUT.json')['binary'],current_c_binary_retained=True,saved_requests_used=False,saved_axi_responses_used=False,prebuilt_hrt_used=False,
            rx_tx_dma_cache_are_fakes=True,physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
        print('PASS retained C:8 fresh HRC/HRE/HRT,3actual RXR banks, concurrent full FFT; no saved request/reply')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'native data actor ended\n')


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
