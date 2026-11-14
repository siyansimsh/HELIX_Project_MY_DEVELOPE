"""Bounded fresh RTL integration of the original DMA0 SDK submission paths."""
import difflib
from ..storage import PROJECT,load,checked,descriptor,atomic_bytes,atomic_json
from ..checkpoint import source_identity
from .legacy_duplex import replace_once as rep


NORMAL_FINAL=r'''
   77:begin
    repeat(16)@(negedge ps_clk);
    check(inputs==0 && selected==0 && dma_packets==data && !rx_permit,"SDK idle FFT and exact RX tickets");
    check(!bm_fatal && !bm_bulk && bm_lifetime==777 && bm_upload==9 && bm_remaining_in==0 && bm_remaining_out==0,"SDK final bulk session");
    check(!pf_irq_ps && !fault_irq_ps && dma_udp_faults==0 && dma_ps_faults==0 && bm_path_faults==0 && bm_local_faults==0,"SDK normal path faults");
    check(rx_committed==data && rx_delivered==data && ps_dropped==0 && ps_admitted==data-1 && ps_delivered==data-1,"SDK receive denominators");
    check(tx_committed==3 && tx_delivered==3 && hrt_routed==1 && reply_routed==2,"SDK MM2S frame denominators");
    check(owner_completed=={64'd0,64'd2,64'd1} && dut.lwe.retired==2 && dut.core.core.event_source.retired==1,"SDK same-frame wire retirement");
    file=$fopen("SDK_RTL_FINAL.json","w");
    $fdisplay(file,"{\"packets\":%0d,\"rx_delivered\":%0d,\"tx_delivered\":%0d,\"ps_admitted\":%0d,\"ps_delivered\":%0d,\"ps_dropped\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"inputs\":%0d,\"selected\":%0d}",dma_packets,rx_delivered,tx_delivered,ps_admitted,ps_delivered,ps_dropped,dut.lwe.retired,dut.core.core.event_source.retired,inputs,selected);$fclose(file);
    $fflush(wire_file);$fflush(tap_file);$fflush(bulk_fd);finished=1;
   end
'''


def prepare(root,pins,inputs,case):
    from .ssb_bulk_fault_model import prepare_fault
    from .ps_bulk_validation import synthetic
    assert case in range(3)
    original,_=prepare_fault(root,pins,inputs,1 if case==2 else 0)
    text=original.read_text().replace('ssb_bulk_fault_tb','dma0_sdk_tb')
    text=rep(text,'   67:begin',NORMAL_FINAL+'   67:begin')
    text=rep(text,'check(dmq_tx_sr[0] && dmq_rx_sr[0],"both modeled DMA engines halted");','// Halt is checked in the sole SDK register image by the C actor.')
    text=rep(text,'50,51:dma_stop_access();','50,51:$fatal(1,"independent DMA stop register image forbidden");')
    text=rep(text,'68,69,70,71,72,73,76:bulk_operation();','68,69,70,71,72,73,76,77:bulk_operation();')
    fixture=root/'dma0_sdk_tb.sv';atomic_bytes(fixture,text.encode())
    pub=load(PROJECT/'results/dma0_rtl_validation_001/ACCEPTED_LIBRARY.json');native=load(checked(pub['input']));checked(pub['receipt']);checked(native['binary'])
    current=source_identity();prior=native['source_sha256']
    differences=sorted(n for n,h in prior.items() if current.get(n)!=h)
    # Consumers/fixtures may evolve; every compiled production backend and
    # fixture input in this retained SDK binary must still match exact bytes.
    assert native['wire_sources_included']
    for n,h in prior.items():
        if '/native/' in n:assert current[n]==h,n
    pins.extend([pub['input'],pub['receipt'],native['binary'],*native['compile_inputs']])
    data=synthetic(16400) if case==1 else checked(native['canonical_binary']).read_bytes()
    payload=root/'SDK_SOURCE.bin';atomic_bytes(payload,data)
    atomic_json(root/'DMA0_RTL_INPUT.json',dict(case=case,scenario=['CANONICAL4032_NEXT_COMMAND','MULTIPART16400_NEXT_COMMAND','UDP_STOP_EARLY_PS_IRQ_DUAL_STOP'][case],native_input=pub['input'],native_vs_actor_source_differences=differences,native_core_sources_unchanged=True,payload=descriptor(payload),single_dma_register_image='C_HJD_SDK_MODEL',unused_rtl_stop_image_disabled=True,full_top_instantiated=True,fft_data_idle=True,loader_is_model=True,physical_qualified=False))
    diff=root/'SDK_FIXTURE.diff';atomic_bytes(diff,''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True))).encode())
    actor=root/'source_archive/tests/dma0_rtl_checks.py'
    inputs.extend(descriptor(p) for p in [fixture,actor,payload,diff,root/'DMA0_RTL_INPUT.json'])
    return fixture,actor


def analyze(root):
    from .platform_mac import decode_xgmii
    import zlib
    cfg=load(root/'DMA0_RTL_INPUT.json');q=load(root/'DMA0_RTL_C_QA.json');case=cfg['case']
    expected=checked(cfg['payload']).read_bytes();actual=checked(q['received']).read_bytes()
    assert q['single_register_image'] and not q['callback_errors']
    for p in q['dma_packets']+q['wire_inputs']+[q['runtime_library']]:checked(p)
    assert not any(row['kind'] in [50,51] for row in q['source_rows'])
    frames,_,_=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines())
    assert len(frames)==(2 if case==2 else 3)
    for raw in frames:assert raw[-4:]==zlib.crc32(raw[:-4]).to_bytes(4,'little')
    assert frames[1][42:46]==bytes.fromhex('10000000')
    events=q['events'];assert [e[3] for e in events if e[:2]==[2,0x28]]==([96,4] if case==2 else [96,4,4])
    assert all(e[3]==8192 for e in events if e[:2]==[2,0x58])
    # Every received device packet must flow through actual length, IOC W1C,
    # full RX-capacity cache invalidation before the next device packet.
    devices=[i for i,e in enumerate(events) if e[0]==3 and e[1]==0x100000]
    for j,start in enumerate(devices):
        stop=devices[j+1] if j+1<len(devices) else len(events)
        length=next(i for i in range(start+1,stop) if events[i][:2]==[1,0x58])
        ack=next(i for i in range(length+1,stop) if events[i]==[2,0x34,0,0x1000])
        invalid=next(i for i in range(ack+1,stop) if events[i][0]==5)
        assert events[length][3]==events[start][2] and events[invalid][2]==8192
    if case==2:
        r=load(root/'work/BULK_FAULT_FINAL.json');assert actual==b'\xa5'*len(expected)
        assert q['controller']['phase']==q['upload']['phase']==6 and q['mode']['phase']==4
        assert q['result']['early_ps_only_stop'] and q['result']['dma']['phase']==3 and q['result']['dma']['stop_calls']==1
        assert r['packets']==2 and r['irq']==r['bank']==1 and r['udp_run']==r['rf_run']==0
        assert [e[3] for e in events if e[0]==2 and e[1] in [0,0x30]][-2:]==[0x10000,0x20000]
    else:
        n=(len(expected)+8191)//8192;r=load(root/'work/SDK_RTL_FINAL.json')
        assert actual==expected and q['controller']['ready']==1 and q['upload']['phase']==5
        assert q['result']['datagram_lengths']==[len(expected[i:i+8192]) for i in range(0,len(expected),8192)]
        assert r==dict(packets=n+3,rx_delivered=n+3,tx_delivered=3,ps_admitted=n+2,ps_delivered=n+2,ps_dropped=0,lwe_retired=2,hrt_retired=1,inputs=0,selected=0)
        assert frames[2][42:46]==bytes.fromhex('0600feca')
    assert (root/'work/TAP.hex').stat().st_size==0
    atomic_json(root/'QA.json',dict(status='PASS_SDK_DMA0_BACKEND_FRESH_RTL_MAC_CSR_DEVICE_MODEL',case=case,c=descriptor(root/'DMA0_RTL_C_QA.json'),rtl=r,actual_wire_csr_completion=True,single_sdk_register_image=True,rx_length_w1c_cache_order_verified=True,actual_sdk_submission=True,physical_dma_cache_or_loader=False,physical_or_rf_qualified=False,new_fft_runs=0,hardware_accessed=False,rf_operations=0))
