"""Fresh HPR/HMS/HDTX/HMW with one DMA pair, original FFT and MAC.

DMA/cache/device callbacks are Host fakes. Model MM2S is fed with the actual
HDTX-owned bytes after its start callback, and IOC is explicitly substituted.
HWE/LWE CSR callbacks and the MAC completion banks are fresh in this run.
"""
import ctypes as C,os,sys
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.transport.control_rx_ingress import frame,xgmii
from ps_dma_native_checks import DmaBridge
from ps_island_integrated_checks import backend_diagnostic
from test_ps_mixed_supervisor import configure as configure_mixed,WireOps
from wire_event_checks import READ,WRITE,configure as configure_hwe,diagnostic
import register_rpc_checks as rpc


def legacy_diagnostic(lib,state):
    f=C.c_uint32();p=C.c_uint32();d=C.c_uint32();r=C.c_uint64();bank=(C.c_uint32*32)()
    assert lib.hle_diagnostics(state,C.byref(f),C.byref(p),C.byref(d),C.byref(r),bank)==0
    return dict(fault=f.value,pending=p.value,delivered=d.value,retired=r.value,bank=list(bank))


class MixedBridge(DmaBridge):
    def access(self,kind,offset=0,value=0):
        before=None
        if self.fixture is not None:
            before=[self.lib.hmp_info(self.fixture,i) for i in [1,2,4,6]]
            phase=self.lib.hpr_host_info(self.adapter,0)
            self.control_completed=self.lib.hpr_host_info(self.adapter,9)-int(phase==4 and self.pending_kind==2)
            if (kind,offset,value)==(43,32,5):self.legacy_before_ack=legacy_diagnostic(self.lib,self.legacy_state)
        result=super().access(kind,offset,value)
        self.rows[-1]['mixed_owner_before_access']=before
        return result
    def legacy_read(self,_,offset,deadline,data):
        try:data[0],response=self.access(42,offset);return 0 if response==0 else -1
        except BaseException as error:self.errors.append(repr(error));return -1
    def legacy_write(self,_,offset,value,deadline):
        try:return 0 if self.access(43,offset,value)[1]==0 else -1
        except BaseException as error:self.errors.append(repr(error));return -1


def main(root):
    binding=load(root/'MIXED_NATIVE_INPUT.json');os.environ['HELIX_MIXED_SUPERVISOR_TEST_ROOT']=str(Path(binding['receipt']['path']).parent)
    class Native:pass
    configure_mixed(Native);lib=Native.lib;assert descriptor(Path(load(Native.root/'NATIVE_INPUT.json')['binary']['path']))==binding['binary']
    configure_hwe(lib)
    lib.hle_diagnostics.argtypes=[C.c_void_p,*([C.POINTER(C.c_uint32)]*3),C.POINTER(C.c_uint64),C.POINTER(C.c_uint32)]
    lib.axm_exchange.argtypes=[C.c_void_p,*([C.c_uint32]*5),C.c_uint64,C.POINTER(C.c_uint32),C.POINTER(C.c_uint32)]
    lib.axm_diagnostics.argtypes=[C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*6)]
    bridge=MixedBridge(root,0,lib);bridge.wait(bridge.work/'WE_READY_0');bridge.pending_kind=0;bridge.tx_started=False
    backing=C.create_string_buffer(lib.hmp_size()+63);f=(C.addressof(backing)+63)&~63;assert lib.hmp_init(f,0)==0
    adapter=C.create_string_buffer(lib.hpr_host_size());d=lib.hpr_host_dispatch(adapter);s=lib.hmp_object(f,2)
    backend=C.create_string_buffer(lib.axm_backend_size());service=C.create_string_buffer(lib.hrc_service_size());dispatch=C.create_string_buffer(lib.hrd_size());transaction=C.create_string_buffer(lib.hct_size())
    control=C.create_string_buffer(lib.hwe_size());legacy=C.create_string_buffer(lib.hle_size());mixed=C.create_string_buffer(lib.hmp_wire_size());ops=WireOps()
    lread=READ(bridge.legacy_read);lwrite=WRITE(bridge.legacy_write)
    jobs=[];direct_ops=[];banks=[];transfers=[];owner_prefixes=[]
    try:
        assert lib.axm_init(backend,len(backend),100,128,128,bridge.now,bridge.axm_read,bridge.axm_write,None)==0
        assert lib.axm_bind(backend,bridge.cycle*64//10000+25000)==0
        assert lib.hct_init(transaction,len(transaction),backend,service,len(service),dispatch,len(dispatch),100,202,1,0xc0000201,42000,10000)==0
        assert lib.hpr_host_init(adapter,lib.hmp_object(f,0),transaction,0)==0
        assert lib.hms_init(s,d,lib.hmp_object(f,1),bridge.now,None,25000)==0
        bridge.adapter=adapter;bridge.fixture=f;bridge.legacy_state=legacy
        assert lib.hmw_init(mixed,control,len(control),legacy,len(legacy),777,128,bridge.now,bridge.read,bridge.write,None,bridge.now,lread,lwrite,None)==0
        assert lib.hmw_ops(mixed,C.byref(ops))==0 and lib.hms_attach_wire(s,C.byref(ops),bridge.cycle*64//10000+25000)==0

        def receive(packet_id,kind):
            hp=descriptor(bridge.work/f'PS_DMA_RX_{packet_id}.hex');words=[tuple(int(v,16) for v in line.split()) for line in checked(hp).read_text().splitlines()]
            assert words and [v[2] for v in words]==[0]*(len(words)-1)+[1]
            payload=b''.join(data.to_bytes(8,'little')[:keep.bit_count()] for data,keep,last in words)
            rp=root/f'fresh/DMA_RECEIVED_{packet_id}.bin';atomic_bytes(rp,payload)
            rx=lib.hmp_buffer(f,0);C.memset(rx,0xa5,512);C.memmove(rx,payload,len(payload));lib.hmp_completion(f,0,5,len(payload))
            bridge.pending_kind=kind;bridge.tx_started=False;assert lib.hms_step(s)==0 and lib.hmp_info(f,2)==3
            length=lib.hmp_info(f,12);output=C.string_at(lib.hmp_buffer(f,1),length)
            assert length==(96 if kind==2 else 4) and lib.hmp_info(f,8)==packet_id
            op=root/f'fresh/DMA_REPLY_{packet_id}.bin';atomic_bytes(op,output)
            transfers.append(dict(rx_transfer=packet_id,actual_length=len(payload),kind=kind,control_sequence=lib.hpr_host_info(adapter,9) if kind==2 else 0,
                tx_sequence=lib.hmp_info(f,7),received=descriptor(rp),reply=descriptor(op),ps_dma_words=hp))
            return payload,output

        def complete(packet_id):
            lib.hmp_completion(f,1,5,0)
            for _ in range(16):
                code=lib.hms_step(s);assert code>=0
                if code:break
            assert code==1 and lib.hmp_info(f,4)==lib.hmp_info(f,6)==packet_id
            owner_prefixes.append([lib.hmp_info(f,i) for i in [4,6,7,8,9,10]])

        def direct(op,window,offset,value=0):
            first=len(bridge.rows);data=C.c_uint32();response=C.c_uint32()
            assert lib.axm_exchange(backend,op,window,offset,value,15 if op==2 else 0,bridge.cycle*64//10000+25000,C.byref(data),C.byref(response))==0 and response.value==0
            diag=backend_diagnostic(lib,backend);direct_ops.append(dict(op=op,window=window,offset=offset,value=value,data=data.value,response=response.value,tag=diag['tag'],first_row=first+1,last_row=len(bridge.rows)))
            return data.value

        def control_job(op,window,offset,value=0,expected=None):
            job=len(jobs)+1;first=len(bridge.rows)
            request=rpc.request(instance=100,session=202,transaction=job,op=op,window=window,offset=offset,value=value,strobe=15 if op==2 else 0)
            raw=frame(request,identification=job);words=xgmii(raw);rp=root/f'fresh/HRC_{job}.bin';wp=root/f'fresh/ETHERNET_{job}.bin'
            atomic_bytes(rp,request);atomic_bytes(wp,raw);atomic_bytes(bridge.work/f'NATIVE_RX_{job}.hex',''.join(f'{ctrl:02x}{data:016x}\n' for data,ctrl in words).encode())
            assert lib.hms_arm(s)==0;packet_id,response=bridge.access(6,job,len(words));assert response==0
            envelope,packed=receive(packet_id,2);assert len(envelope)==96 and envelope[32:]==request
            hp=bridge.work/f'NATIVE_HRE_{job}.hex';atomic_bytes(hp,''.join(f'{int.from_bytes(envelope[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
            ep=root/f'fresh/HRE_{job}.bin';pp=root/f'fresh/HRT_{job}.bin';atomic_bytes(ep,envelope);atomic_bytes(pp,packed)
            hra=rpc.WIRE.unpack(packed[32:]);diag=backend_diagnostic(lib,backend)
            assert hra[2:8]==rpc.WIRE.unpack(request)[2:8] and hra[9:12]==(0,0,3) and hra[8]==diag['bank'][16] and (expected is None or hra[8]==expected)
            atomic_bytes(bridge.work/f'NATIVE_HRT_{job}.hex',''.join(f'{int.from_bytes(packed[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
            bridge.tx_started=True;bridge.access(3,job);complete(packet_id)
            assert diagnostic(lib,control)['retired']==job
            jobs.append(dict(job=job,op=op,window=window,offset=offset,value=value,request=descriptor(rp),ethernet=descriptor(wp),actual_hre_words=descriptor(hp),envelope=descriptor(ep),packed=descriptor(pp),backend=diag,hra_data=hra[8],first_row=first+1,last_row=len(bridge.rows),expected_data=expected,wire_event_observed_before_fake_ioc=False))
            return hra[8]

        def receiver_command(cookie,operation,ticket=0,before_release=None):
            for offset,value in [(16,cookie),(20,0),(24,0x00000202),(28,0x55667788),(32,ticket),(36,0),(40,operation)]:direct(2,2,offset,value)
            for _ in range(512):
                if direct(1,2,8)&2:break
            else:raise AssertionError('RXR poll bound')
            bank=[direct(1,2,256+4*i) for i in range(32)];assert bank[4:6]==[0x202,0x55667788] and bank[8:10]==[cookie,0] and not bank[3]&64
            path=root/f'RX_BANK_{cookie}.bin';atomic_bytes(path,b''.join(v.to_bytes(4,'little') for v in bank));banks.append(dict(cookie=cookie,operation=operation,bank=descriptor(path),words=bank))
            if before_release:before_release(bank)
            for offset,value in [(16,cookie),(20,0),(40,5)]:direct(2,2,offset,value)

        cp=176|(144<<9)|(14<<18);bins=153|(1894<<12)
        control_job(1,1,20,expected=0x46434731);control_job(2,1,0,cp,0);control_job(2,1,4,bins,0);control_job(2,1,8,1,0)
        bridge.access(13);receiver_command(1,1);receiver_command(2,2,1);control_job(1,2,4,expected=0x10000)
        bridge.access(14);legacy_input=load(root/'LEGACY_INPUT.json');bridge.access(16);assert lib.hms_arm(s)==0
        for row in legacy_input['frames']:bridge.access(17,row['index'],row['words'])
        first=len(bridge.rows);payload,output=receive(6,1);assert payload.hex()==legacy_input['ps_payload_hex'] and output==bytes.fromhex('0500feca')
        bridge.tx_started=True;bridge.access(18,0,int.from_bytes(output,'little'));bridge.access(19);complete(6)
        final=legacy_diagnostic(lib,legacy);segment=bridge.rows[first:];reads=[v for v in segment if v['kind']==42 and 96<=v['offset']<=112]
        assert bridge.legacy_before_ack['retired']==0 and bridge.legacy_before_ack['delivered']==1 and final['retired']==1
        atomic_json(root/'LEGACY_WIRE_C_QA.json',dict(status='PASS_FRESH_LWE_ORIGIN_TICKET_BANK_BEFORE_HPR_ACK',binary=binding['binary'],ticket=6,tx_sequence=6,
            bank_before_ack=bridge.legacy_before_ack,source_final=final,source_rows=segment,immutable_commit_reads=reads,actual_csr_bfm=True,actual_mac_owner_counter=True,timestamps_used_to_join=False,physical_mmio_or_gic=False,hardware_accessed=False))
        atomic_json(root/'LEGACY_C_QA.json',dict(status='PASS_FRESH_PS_BYTES_TO_ORIGINAL_C_PARSER',payload_hex=payload.hex(),binary=binding['binary'],address=5,value=0xcafe0005,reads=1,replies=1,device_access_is_host_stub=True,actual_ps_words=descriptor(bridge.work/'PS_DMA_RX_6.hex'),saved_ps_reply_used=False))
        control_job(1,3,0,expected=0x49535152);control_job(1,1,12,expected=31);bridge.access(15)
        receiver_command(3,3,before_release=lambda bank:control_job(1,2,256+22*4,expected=12));bridge.access(5)
        assert len(jobs)==8 and not bridge.errors and banks[-1]['words'][22:24]==[12,0]
        overlap=[j['job'] for j in jobs if any(0<r['model_status']['inputs']<15360 and 0<r['model_status']['selected']<12180 for r in bridge.rows[j['first_row']-1:j['last_row']])];assert overlap
        atomic_json(root/'NATIVE_QA.json',dict(status='PASS_ACTUAL_C_HRC_HRE_HRT_WITH_FULL_FFT_SAME_TOP',jobs=jobs,direct_operations=direct_ops,banks=banks,source_rows=bridge.rows,
            source_final=diagnostic(lib,control),backend_final=backend_diagnostic(lib,backend),overlapping_control_jobs=overlap,dispatcher_control_summary=dict(completed=8,failed_pending=0,hct_fault=0,hct_pending=0),native_binary=binding['binary'],
            current_c_binary_retained=True,saved_requests_used=False,saved_axi_responses_used=False,prebuilt_hrt_used=False,rx_tx_dma_cache_are_fakes=True,hds_supervisor_used=False,mixed_supervisor_used=True,physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
        atomic_json(root/'DMA_C_QA.json',dict(status='PASS_SINGLE_RX_C_AND_REAL_HWE_MAC_EVENTS',transfers=transfers,single_rx_owner=True,reply_completed=lib.hmp_info(f,10),control_completed=8,ascii_completed=1,hpr_binary=binding['binary'],hwe_binary=binding['binary'],rx_tx_dma_cache_are_fakes=True,mac_events_are_fresh=True,hds_supervisor_used=False,mixed_supervisor_used=True,hardware_accessed=False))
        atomic_json(root/'MIXED_C_QA.json',dict(status='PASS_FRESH_MIXED_HMS_HPR_HDTX_HMW_HWE_LWE_FULL_TOP',binary=binding['binary'],owner_prefixes=owner_prefixes,
            final=[lib.hmp_info(f,i) for i in range(14)],legacy_before_ack=bridge.legacy_before_ack,legacy_final=final,
            single_actor=True,actual_hms_hpr_hdtx_hmw_hwe_hle_c=True,dma_cache_device_hooks_are_fakes=True,mac_events_and_csr_are_fresh=True,hardware_dma_quiescence_or_physical_deadline_qualified=False,hardware_accessed=False))
        print('PASS fresh mixed supervisor:9HPR/HMS/HDTX/HMW,8HWE+1LWE,one full FFT/one MAC')
    finally:atomic_bytes(root/'work/BRIDGE_EXIT',b'mixed supervisor actor ended\n')


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
