"""Fresh one-DMA RX/TX, retained HPR/HCT/AXM/HWE, full FFT and original MAC."""
import ctypes as C,os,sys
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.transport.control_rx_ingress import frame,xgmii
from ps_island_integrated_checks import backend_diagnostic
from ps_data_native_checks import NativeBridge
from wire_event_checks import configure,diagnostic
from test_ps_rx_dispatch import Reply
from test_dma_rx_owner import NativeDmaRxOwnerTests
import register_rpc_checks as rpc


class DmaBridge(NativeBridge):
    def access(self,kind,offset=0,value=0):
        phase=0 if not hasattr(self,'adapter') else self.lib.hpr_host_info(self.adapter,0)
        # Own HPR observations; the older IslandBridge ACK observer assumes an
        # HDS fixture and cannot describe this single-RX dispatcher.
        self.waiting_kind=kind;self.serial+=1;n=self.serial
        request=self.work/f'WE_REQ_{self.case}_{n:06d}.hex';temporary=request.with_suffix('.pending')
        with temporary.open('xb') as stream:stream.write((' '.join(f'{v:08x}' for v in [n,kind,offset,value,15,n%3,n%4])+'\n').encode())
        os.replace(temporary,request);self.wait(self.work/f'WE_REPLY_{self.case}_{n:06d}.ready')
        reply=self.work/f'WE_REPLY_{self.case}_{n:06d}.hex';fields=[int(x,16) for x in reply.read_text().split()]
        assert len(fields)==5 and fields[:2]==[n,offset];self.cycle=fields[4]
        pin=descriptor(self.work/f'NATIVE_STATUS_{n:06d}.json');status=load(checked(pin));assert status['serial']==n
        self.rows.append(dict(serial=n,kind=kind,offset=offset,value=value,data=fields[3],response=fields[2],cycle=fields[4],request=descriptor(request),reply=descriptor(reply),
            model_observation=pin,model_status=status,dispatcher_phase=phase,tx_started=getattr(self,'tx_started',False),control_completed=getattr(self,'control_completed',0)))
        return fields[3],fields[2]


def main(root):
    os.environ['HELIX_DMA_RX_TEST_ROOT']=str(root/'c_input');NativeDmaRxOwnerTests.setUpClass();lib=NativeDmaRxOwnerTests.lib
    lib.hpr_host_size.restype=C.c_size_t
    for name in ['hpr_host_dispatch','hpr_host_output']:
        getattr(lib,name).argtypes=[C.c_void_p];getattr(lib,name).restype=C.c_void_p
    lib.hpr_host_init.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int]
    lib.hpr_host_info.argtypes=[C.c_void_p,C.c_uint32];lib.hpr_host_info.restype=C.c_uint64
    for name in ['hpr_arm','hpr_step']:getattr(lib,name).argtypes=[C.c_void_p]
    lib.hpr_take.argtypes=[C.c_void_p,C.POINTER(Reply)];lib.hpr_finish.argtypes=[C.c_void_p,C.POINTER(Reply),C.c_int]
    binding=load(root/'DMA_BINARIES.json');wire=C.CDLL(str(checked(binding['hwe'])));configure(wire)
    wire.hwe_ready.argtypes=[C.c_void_p,C.c_uint64,C.c_uint64,C.c_uint64]
    lib.axm_exchange.argtypes=[C.c_void_p,*([C.c_uint32]*5),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    lib.axm_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*6)]
    bridge=DmaBridge(root,0,lib);bridge.wait(bridge.work/'WE_READY_0')
    storage=C.create_string_buffer(lib.hdma_fixture_size()+63);fixture=(C.addressof(storage)+63)&~63
    assert lib.hdma_fixture_init(fixture,0,512,127,0x100000)==0;rx=lib.hdma_owner(fixture);rxbuf=lib.hdma_buffer(fixture)
    adapter=C.create_string_buffer(lib.hpr_host_size());bridge.adapter=adapter;actor=lib.hpr_host_dispatch(adapter)
    backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size())
    dispatch=C.create_string_buffer(lib.hrd_size());transaction=C.create_string_buffer(lib.hct_size())
    jobs=[];direct_ops=[];banks=[];transfers=[];bridge.control_completed=0;bridge.tx_started=False
    try:
        assert lib.axm_init(backend,len(backend),100,128,128,bridge.now,bridge.axm_read,bridge.axm_write,None)==0
        assert lib.axm_bind(backend,bridge.cycle*64//10000+25000)==0
        assert lib.hct_init(transaction,len(transaction),backend,service,len(service),dispatch,len(dispatch),100,202,1,0xc0000201,42000,10000)==0
        assert lib.hpr_host_init(adapter,rx,transaction,0)==0
        source=C.create_string_buffer(wire.hwe_size());assert wire.hwe_init(source,len(source),777,128,bridge.now,bridge.read,bridge.write,None)==0
        assert wire.hwe_bind(source,bridge.cycle*64//10000+25000)==0
        assert wire.hwe_ready(source,777,1,bridge.cycle*64//10000+25000)==0

        def receive(packet_id):
            hp=descriptor(bridge.work/f'PS_DMA_RX_{packet_id}.hex');words=[tuple(int(x,16) for x in line.split()) for line in checked(hp).read_text().splitlines()]
            assert words and all(last==int(i==len(words)-1) for i,(data,keep,last) in enumerate(words))
            payload=b''.join(data.to_bytes(8,'little')[:keep.bit_count()] for data,keep,last in words)
            rp=root/f'fresh/DMA_RECEIVED_{packet_id}.bin';atomic_bytes(rp,payload)
            C.memset(rxbuf,0xa5,512);C.memmove(rxbuf,payload,len(payload));lib.hdma_completion(fixture,0x5,len(payload),0x1002)
            assert lib.hpr_step(actor)==1
            lease=Reply();assert lib.hpr_take(actor,C.byref(lease))==0 and lease.transfer==packet_id
            output=C.string_at(lease.data,lease.length);op=root/f'fresh/DMA_REPLY_{packet_id}.bin';atomic_bytes(op,output)
            transfers.append(dict(rx_transfer=lease.transfer,actual_length=len(payload),kind=lease.kind,control_sequence=lease.control_sequence,received=descriptor(rp),reply=descriptor(op),ps_dma_words=hp))
            return payload,output,lease

        def direct(op,window,offset,value=0):
            start=len(bridge.rows);data=C.c_uint32();response=C.c_uint32()
            assert lib.axm_exchange(backend,op,window,offset,value,15 if op==2 else 0,bridge.cycle*64//10000+25000,C.byref(data),C.byref(response))==0 and response.value==0
            diag=backend_diagnostic(lib,backend);direct_ops.append(dict(op=op,window=window,offset=offset,value=value,data=data.value,response=response.value,tag=diag['tag'],first_row=start+1,last_row=len(bridge.rows)))
            return data.value

        def control(op,window,offset,value=0,expected=None):
            job=len(jobs)+1;first=len(bridge.rows);bridge.tx_started=False
            request=rpc.request(instance=100,session=202,transaction=job,op=op,window=window,offset=offset,value=value,strobe=15 if op==2 else 0)
            raw=frame(request,identification=job);words=xgmii(raw)
            rp=root/f'fresh/HRC_{job}.bin';wp=root/f'fresh/ETHERNET_{job}.bin';atomic_bytes(rp,request);atomic_bytes(wp,raw)
            atomic_bytes(bridge.work/f'NATIVE_RX_{job}.hex',''.join(f'{ctrl:02x}{data:016x}\n' for data,ctrl in words).encode())
            assert lib.hpr_arm(actor)==0;packet_id,response=bridge.access(6,job,len(words));assert response==0
            envelope,packed,lease=receive(packet_id);assert len(envelope)==len(packed)==96 and envelope[32:]==request and lease.control_sequence==job
            hp=bridge.work/f'NATIVE_HRE_{job}.hex';atomic_bytes(hp,''.join(f'{int.from_bytes(envelope[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
            ep=root/f'fresh/HRE_{job}.bin';pp=root/f'fresh/HRT_{job}.bin';atomic_bytes(ep,envelope);atomic_bytes(pp,packed)
            hra=rpc.WIRE.unpack(packed[32:]);diag=backend_diagnostic(lib,backend)
            assert hra[2:8]==rpc.WIRE.unpack(request)[2:8] and hra[9:12]==(0,0,3) and hra[8]==diag['bank'][16] and (expected is None or hra[8]==expected)
            assert wire.hwe_begin(source,packed,96,bridge.cycle*64//10000+25000)==0
            atomic_bytes(bridge.work/f'NATIVE_HRT_{job}.hex',''.join(f'{int.from_bytes(packed[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
            bridge.tx_started=True;bridge.access(3,job)
            life=C.c_uint64();seq=C.c_uint64()
            for _ in range(16):
                code=wire.hwe_poll(source,bridge.cycle*64//10000+25000,C.byref(life),C.byref(seq));assert code>=0
                if code:break
            assert code==1 and (life.value,seq.value)==(777,job)
            assert lib.hpr_finish(actor,C.byref(lease),1)==0;bridge.control_completed=job
            assert wire.hwe_ack(source,job,bridge.cycle*64//10000+25000)==0 and diagnostic(wire,source)['retired']==job
            jobs.append(dict(job=job,op=op,window=window,offset=offset,value=value,request=descriptor(rp),ethernet=descriptor(wp),actual_hre_words=descriptor(hp),envelope=descriptor(ep),packed=descriptor(pp),backend=diag,hra_data=hra[8],first_row=first+1,last_row=len(bridge.rows),expected_data=expected,wire_event_observed_before_fake_ioc=True))
            return hra[8]

        def receiver_command(cookie,operation,ticket=0,before_release=None):
            for offset,value in [(16,cookie),(20,0),(24,0x00000202),(28,0x55667788),(32,ticket),(36,0),(40,operation)]:direct(2,2,offset,value)
            for _ in range(512):
                if direct(1,2,8)&2:break
            else:raise AssertionError('RXR poll bound')
            bank=[direct(1,2,256+4*i) for i in range(32)];assert bank[4:6]==[0x202,0x55667788] and bank[8:10]==[cookie,0] and not bank[3]&64
            path=root/f'RX_BANK_{cookie}.bin';atomic_bytes(path,b''.join(word.to_bytes(4,'little') for word in bank));banks.append(dict(cookie=cookie,operation=operation,bank=descriptor(path),words=bank))
            if before_release:before_release(bank)
            for offset,value in [(16,cookie),(20,0),(40,5)]:direct(2,2,offset,value)

        cp=176|(144<<9)|(14<<18);bins=153|(1894<<12)
        control(1,1,20,expected=0x46434731);control(2,1,0,cp,0);control(2,1,4,bins,0);control(2,1,8,1,0)
        bridge.access(13);receiver_command(1,1);receiver_command(2,2,1);control(1,2,4,expected=0x10000)
        bridge.access(14);binding=load(root/'LEGACY_INPUT.json');bridge.access(16);assert lib.hpr_arm(actor)==0
        for row in binding['frames']:bridge.access(17,row['index'],row['words'])
        payload,output,lease=receive(6);assert payload.hex()==binding['ps_payload_hex'] and output==bytes.fromhex('0500feca') and lease.kind==1
        bridge.access(18,0,int.from_bytes(output,'little'));bridge.access(19);assert lib.hpr_finish(actor,C.byref(lease),1)==0
        atomic_json(root/'LEGACY_C_QA.json',dict(status='PASS_FRESH_PS_BYTES_TO_ORIGINAL_C_PARSER',payload_hex=payload.hex(),binary=load(root/'DMA_BINARIES.json')['hpr'],address=5,value=0xcafe0005,reads=1,replies=1,device_access_is_host_stub=True,actual_ps_words=descriptor(bridge.work/'PS_DMA_RX_6.hex'),saved_ps_reply_used=False))
        control(1,3,0,expected=0x49535152);control(1,1,12,expected=31);bridge.access(15)
        receiver_command(3,3,before_release=lambda bank:control(1,2,256+22*4,expected=12));bridge.access(5)
        assert len(jobs)==8 and not bridge.errors and banks[-1]['words'][22:24]==[12,0]
        overlap=[j['job'] for j in jobs if any(0<r['model_status']['inputs']<15360 and r['model_status']['selected']>0 for r in bridge.rows[j['first_row']-1:j['last_row']])];assert overlap
        atomic_json(root/'NATIVE_QA.json',dict(status='PASS_ACTUAL_C_HRC_HRE_HRT_WITH_FULL_FFT_SAME_TOP',jobs=jobs,direct_operations=direct_ops,banks=banks,source_rows=bridge.rows,source_final=diagnostic(wire,source),backend_final=backend_diagnostic(lib,backend),overlapping_control_jobs=overlap,
            dispatcher_control_summary=dict(completed=8,failed_pending=0,hct_fault=0,hct_pending=0),native_binary=load(root/'DMA_BINARIES.json')['hpr'],current_c_binary_retained=True,saved_requests_used=False,saved_axi_responses_used=False,prebuilt_hrt_used=False,rx_tx_dma_cache_are_fakes=True,hds_supervisor_used=False,physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
        atomic_json(root/'DMA_C_QA.json',dict(status='PASS_SINGLE_RX_C_AND_REAL_HWE_MAC_EVENTS',transfers=transfers,single_rx_owner=True,reply_completed=lib.hpr_host_info(adapter,10),control_completed=bridge.control_completed,ascii_completed=1,hpr_binary=load(root/'DMA_BINARIES.json')['hpr'],hwe_binary=load(root/'DMA_BINARIES.json')['hwe'],rx_tx_dma_cache_are_fakes=True,mac_events_are_fresh=True,hds_supervisor_used=False,hardware_accessed=False))
        print('PASS one PS DMA pair:9 mixed RX/TX frames,8fresh HRC/HRT,one full FFT/one MAC')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'one DMA actor ended\n')


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
