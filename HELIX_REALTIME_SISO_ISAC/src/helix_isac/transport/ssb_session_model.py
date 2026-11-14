"""One HSC C actor drives normal commands, real LWE ACK16 and bulk RX."""
import ast,difflib
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_bytes,atomic_json
from .legacy_duplex import replace_once as rep

def prepare_session_full(root,pins,inputs,case):
    from .ps_bulk_full_model import prepare_bulk_full
    from .ps_bulk_validation import synthetic
    assert case in [0,1]
    original,old_actor=prepare_bulk_full(root,pins,inputs,0)
    b=load(PROJECT/'results/ssb_session_validation_001/ACCEPTED_NATIVE.json');native=load(checked(b['input']));checked(native['binary'])
    for name in ['bulk_mode_backend.c','bulk_mode_backend.h','ssb_session_controller.c','ssb_session_controller.h']:
        rel='src/helix_isac/transport/native/'+name
        assert (root/'source_archive'/rel).read_bytes()==(Path(b['receipt']['path']).parent/'source_archive'/rel).read_bytes()
    rel='tests/native/ssb_session_host.c'
    assert (root/'source_archive'/rel).read_bytes()==(Path(b['receipt']['path']).parent/'source_archive'/rel).read_bytes()
    for key in ['binary','scheduler_binary','ssb_binary','retained_actor_binary','quarantine_binary','guard_binary']:pins.append(native[key])
    pins.extend([b['receipt'],b['input']])
    raw=checked(native['canonical_binary']).read_bytes() if case==0 else synthetic(16400)
    blob=root/'SESSION_SOURCE.bin';atomic_bytes(blob,raw)
    atomic_json(root/'SESSION_FULL_INPUT.json',dict(case=case,binary=native['binary'],native=b['receipt'],native_input=b['input'],canonical_binary=descriptor(blob),source_kind='PINNED_CANONICAL4032' if case==0 else 'CONSTRUCTED_MULTIPART16400',mode_and_wire_csr_fresh=True,actual_dma_cache_and_loader=False))
    binding=load(root/'SCHEDULER_NATIVE_INPUT.json');binding['binary']=native['binary'];binding['session_native']=b['receipt'];atomic_json(root/'SESSION_SCHEDULER_INPUT.json',binding)
    text=original.read_text().replace('ps_bulk_full_tb','ssb_session_tb')
    text=rep(text,'reg bulk_hold=0,bulk_capture=0;','reg bulk_hold=0,bulk_capture=0,rx_permit=0;integer rx_permit_file;\n initial rx_permit_file=$fopen("DMA_PERMITS.tsv","w");')
    text=rep(text,'dma_rx_ready=udp_resetn && !bulk_hold && ps_cycles%7!=0;','dma_rx_ready=udp_resetn && rx_permit && !bulk_hold && ps_cycles%7!=0;')
    text=rep(text,'$fclose(dma_file);dma_packets=dma_packets+1;dma_rx_words=0;','$fclose(dma_file);dma_packets=dma_packets+1;dma_rx_words=0;rx_permit=0;')
    text=rep(text,'   65:begin\n',r'''   68:begin
    check(!rx_permit && dma_rx_words==0 && offset==dma_packets+1 && data==8192,"same-owner one-packet S2MM permit");
    rx_permit=1;$fdisplay(rx_permit_file,"%0d %0d %0d",serial,offset,data);$fflush(rx_permit_file);reply_data=offset;
   end
   65:begin
''')
    start=text.index('    check(!bm_fatal && !bm_bulk && bm_lifetime==777 && bm_upload==11');end=text.index('    $fflush(bulk_fd);finished=1;',start)
    text=text[:start]+r'''    check(!bm_fatal && !bm_bulk && bm_lifetime==777 && bm_upload==9 && bm_remaining_in==0 && bm_remaining_out==0,"HSC final bulk identity");
    check(!pf_irq_ps && !fault_irq_ps && dma_udp_faults==0 && dma_ps_faults==0 && bm_path_faults==0 && bm_local_faults==0,"HSC final faults");
    check(dma_packets==data && rx_committed==rx_delivered && rx_delivered==data && ps_dropped==0 && ps_admitted==ps_delivered && tx_committed==11 && tx_delivered==11 && hrt_routed==8 && reply_routed==3,"HSC final one-DMA counts");
    check(owner_completed=={64'd12,64'd6,64'd8} && legacy_ps_completed==3 && dut.lwe.retired==3 && !rx_permit,"HSC exact ACK and next command retirement");
    file=$fopen("SESSION_FULL_COUNTS.json","w");
    $fdisplay(file,"{\"packets\":%0d,\"rx_delivered\":%0d,\"tx_delivered\":%0d,\"ps_admitted\":%0d,\"ps_delivered\":%0d,\"ps_dropped\":%0d,\"lwe_retired\":%0d,\"last_ticket\":%0d,\"owner_completed\":[%0d,%0d,%0d]}",dma_packets,rx_delivered,tx_delivered,ps_admitted,ps_delivered,ps_dropped,dut.lwe.retired,legacy_ps_completed_ticket,owner_completed[0+:64],owner_completed[64+:64],owner_completed[128+:64]);$fclose(file);
'''+text[end:]
    text=rep(text,'60,61,62,63,64,65,66:bulk_operation();','60,61,62,63,64,65,66,68:bulk_operation();')
    fixture=root/'ssb_session_tb.sv';atomic_bytes(fixture,text.encode())
    actor=old_actor.read_text().replace("root/'SCHEDULER_NATIVE_INPUT.json'","root/'SESSION_SCHEDULER_INPUT.json'")
    anchor="lib=Native.lib;assert descriptor(Path(load(Native.root/'NATIVE_INPUT.json')['binary']['path']))==binding['retained_actor_binary']"
    actor=rep(actor,anchor,anchor+"\n    from ssb_session_full_checks import session_library\n    lib=session_library(root,lib)")
    actor=rep(actor,'from fault_scheduler_checks import FaultScheduler as PlatformGuard','from ssb_session_full_checks import SessionActor as PlatformGuard')
    actor=rep(actor,"C.memset(rx,0xa5,512)","C.memset(rx,0xa5,8192)")
    actor=rep(actor,'        from ps_bulk_full_tail import run_bulk_tail\n        run_bulk_tail(root,bridge,guard)','        guard.run_tail()')
    ast.parse(actor);entry=root/'ssb_session_actor.py';atomic_bytes(entry,actor.encode())
    for name,before,after in [('SESSION_FIXTURE',original.read_text(),text),('SESSION_ACTOR',old_actor.read_text(),actor)]:
        path=root/(name+'.diff');atomic_bytes(path,''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True))).encode());inputs.append(descriptor(path))
    inputs.extend(descriptor(p) for p in [fixture,entry,blob,root/'SESSION_FULL_INPUT.json',root/'SESSION_SCHEDULER_INPUT.json',root/'source_archive/tests/ssb_session_full_checks.py'])
    return fixture,entry

def analyze_session_full(root):
    from .fault_scheduler_model import analyze_scheduler
    from .platform_mac import decode_xgmii
    import zlib
    view=root/'session_prefix';analyze_scheduler(view)
    q=load(view/'QA.json');s=load(root/'SESSION_FULL_C_QA.json');cfg=load(root/'SESSION_FULL_INPUT.json');count=load(root/'work/SESSION_FULL_COUNTS.json')
    expected=checked(cfg['canonical_binary']).read_bytes();assert checked(s['received']).read_bytes()==expected
    n=(len(expected)+8191)//8192;assert (s['controller']['command_ticket'],s['controller']['ack_tx'],s['controller']['bulk_packets'])==(10,10,n)
    assert s['upload']['phase']==5 and s['controller']['ready']==1 and s['mode']['phase']==2
    assert s['final_owner_sequences']==[11,12,11+n,11] and s['load_ack_before_bulk_rx'] and s['next_command_waited_for_ready']
    assert count==dict(packets=11+n,rx_delivered=11+n,tx_delivered=11,ps_admitted=3+n,ps_delivered=3+n,ps_dropped=0,lwe_retired=3,last_ticket=11+n,owner_completed=[8,6,12])
    permits=[list(map(int,line.split())) for line in (root/'work/DMA_PERMITS.tsv').read_text().splitlines()]
    assert [v[1] for v in permits]==list(range(1,12+n)) and all(v[2]==8192 for v in permits)
    frames,_,_=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());assert len(frames)==26
    for raw in frames:assert raw[-4:]==zlib.crc32(raw[:-4]).to_bytes(4,'little')
    assert frames[-2][42:46]==b'\x10\0\0\0' and frames[-1][42:46]==bytes.fromhex('0600feca')
    assert not s['callback_errors']
    for pin in s['dma_packets']+[s['runtime_libraries']]:checked(pin)
    q.update(status='PASS_HSC_SINGLE_OWNER_REAL_PBM1_LWE_ACK16_FULL_FFT_MAC_MODEL',session=descriptor(root/'SESSION_FULL_C_QA.json'),prefix=descriptor(view/'QA.json'),session_counts=count,
        actual_hsc_hbm_hfs_hms_hpr_hdrx_hsu=True,ordinary_and_bulk_same_rx_owner=True,actual_fresh_lwe_ack16=True,
        logical_s2mm_permit_requires_actual_owner_dma=True,normal_rx_capacity=8192,concurrent_rtl_actor=True,
        csr_wire_completion_constructed=False,dma_ioc_cache_and_loader_are_models=True,physical_reserved_ddr_or_firmware=False,
        new_top_ooc_cdc_or_pnr_qualified=False,hardware_accessed=False,rf_operations=0)
    atomic_json(root/'QA.json',q)
