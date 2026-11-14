"""PBM1+large common-clock FIFO at decoded-PS/HRE boundary; no RF or full FFT."""
from pathlib import Path
import ctypes as C,hashlib,os,sys
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes

def prepare_bulk(root,pins,inputs):
    a=load(PROJECT/'results/ssb_upload_validation_001/CONTRACT_AUDIT.json');pin=a['canonical_binary'];raw=checked(pin).read_bytes();assert len(raw)==4032
    pins.extend([descriptor(PROJECT/'results/ssb_upload_validation_001/CONTRACT_AUDIT.json'),pin])
    path=root/'work/CANONICAL.hex';atomic_bytes(path,''.join(f'{b:02x}\n' for b in raw).encode());inputs.append(descriptor(path))
    atomic_json(root/'BULK_INPUT.json',dict(canonical_binary=pin,logical_bus_clock='UDP_REFERENCE_COMMON_STREAM_CLOCK',fifo_bytes=32768,normal_max_bytes=127,bulk_max_bytes=8192,mode_target_base_assigned=False,ps_axi_clock_crossing_integrated=False))
    inputs.append(descriptor(root/'BULK_INPUT.json'))

def frames(path):
    result=[];buf=bytearray();mode=None;upload=None
    for line in path.read_text().splitlines():
        d,k,last,bulk,tag=line.split();value=int(d,16);keep=int(k,16);end=int(last);b=int(bulk);u=int(tag)
        assert 0<keep<=255 and keep&(keep+1)==0
        if mode is None:mode,upload=b,u
        assert (b,u)==(mode,upload)
        buf.extend(value.to_bytes(8,'little')[:keep.bit_count()])
        if end:result.append(dict(data=bytes(buf),bulk=mode,upload=upload));buf.clear();mode=upload=None
    assert not buf
    return result

def synthetic(n,start=0):return bytes((i*73+i//256)%256 for i in range(start,start+n))

def analyze_bulk(root,pins,inputs):
    canonical=checked(load(root/'BULK_INPUT.json')['canonical_binary']).read_bytes();cases=[];parsed={}
    for i in range(16):
        path=root/f'work/BULK_{i}.json';d=load(path);assert d['case']==i
        assert d['fatal']==int(i not in [0,1,2,15])
        f=frames(root/f'work/DMA_{i}.hex');parsed[i]=f
        if i==0:assert [v['data'] for v in f]==[canonical,b'readReg 0x00000006\n',b'HRE1'+bytes((i+128)%256 for i in range(4,96))] and [v['bulk'] for v in f]==[1,0,0]
        elif i==1:assert [v['data'] for v in f]==[synthetic(8192),synthetic(8192,8192),synthetic(16,16384),b'readReg 0x00000006\n'] and [v['bulk'] for v in f]==[1,1,1,0]
        elif i==2:assert [v['data'] for v in f]==[synthetic(127),b'readReg 0x00000006\n'] and d['rejected']==1
        elif i==15:assert [v['data'] for v in f]==[synthetic(8192,j*8192) for j in range(7)]+[synthetic(16,57344)] and [v['upload'] for v in f]==[9]*7+[10] and d['stalled']>0
        elif i in [6,7]:assert len(f)==1 and f[0]['data']==synthetic(16)
        else:assert not f
        rows=[]
        for v in f:
            pin=root/'decoded'/f'{i}_{len(rows)}.bin';atomic_bytes(pin,v['data']);rows.append(dict(data=descriptor(pin),bulk=v['bulk'],upload=v['upload']))
        cases.append(dict(case=i,observed=d,qa=descriptor(path),stream=descriptor(root/f'work/DMA_{i}.hex'),csr=descriptor(root/f'work/CSR_{i}.tsv'),frames=rows))
    assert cases[12]['observed']['lifetime']==777 and cases[12]['observed']['bulk']==1 and cases[12]['observed']['local_faults']&1
    assert all(cases[i]['observed']['path_faults']&128 for i in [9,10,11]) and cases[14]['observed']['path_faults']&64
    # Retained actual C consumes saved RTL output here, after XSim completion.
    # Mode/ACK wire/loader callbacks are still test substitutes, not concurrent
    # firmware or physical RX ownership evidence.
    old=load(PROJECT/'results/ssb_upload_validation_001/ACCEPTED_NATIVE.json');nr=load(checked(old['receipt']));binding=load(checked(old['input']));pins.extend([old['receipt'],old['input'],binding['binary']])
    sys.path.insert(0,str(root/'source_archive/tests'));from test_ssb_upload import SsbUploadTests
    for name in ['ssb_upload.c','ssb_upload.h','legacy_ascii_candidate.c']:
        rel='src/helix_isac/transport/native/'+name
        assert (Path(old['receipt']['path']).parent/'source_archive'/rel).read_bytes()==(root/'source_archive'/rel).read_bytes()
    prior=os.environ.get('HELIX_SSB_UPLOAD_TEST_ROOT');os.environ['HELIX_SSB_UPLOAD_TEST_ROOT']=str(Path(old['receipt']['path']).parent)
    try:SsbUploadTests.setUpClass()
    finally:
        if prior is None:os.environ.pop('HELIX_SSB_UPLOAD_TEST_ROOT')
        else:os.environ['HELIX_SSB_UPLOAD_TEST_ROOT']=prior
    replays=[]
    for i,expected in [(0,canonical),(1,synthetic(16400))]:
        test=SsbUploadTests('test_canonical_single_packet_then_nonblocking_loader_and_mode_restore')
        try:
            x=test.fresh(expected);assert test.prepare(x)==0 and test.ack(x)==0
            for f in parsed[i]:
                if f['bulk']:assert test.packet(x,f['data'])==0
            assert test.lib.hsu_step(x['state'])==0 and x['loaded']==expected
            x['ready']=True;assert test.lib.hsu_step(x['state'])==1 and test.diag(x).phase==5
            actual=C.string_at(x['buffer'],len(expected));assert actual==expected
            replays.append(dict(case=i,length=len(actual),source_sha256=hashlib.sha256(expected).hexdigest(),received_sha256=hashlib.sha256(actual).hexdigest(),packets=test.diag(x).packets,events=x['events'],ready=True))
        finally:test.doCleanups()
    atomic_json(root/'BULK_HSU_REPLAY.json',dict(status='PASS_SAVED_RTL_FRAMES_TO_RETAINED_C_HSU',binary=binding['binary'],cases=replays,mode_and_ack_and_loader_callbacks_constructed=True,concurrent_c_rtl_actor=False,hardware_accessed=False))
    atomic_json(root/'QA.json',dict(status='PASS_PBM1_LARGE_FIFO_SIXTEEN_RTL_SCENARIOS_SAVED_C_REPLAY',cases=cases,retained_hsu=descriptor(root/'BULK_HSU_REPLAY.json'),canonical_binary=load(root/'BULK_INPUT.json')['canonical_binary'],fifo_bytes=32768,frame_admission_bytes=8192,normal_ascii_limit=127,
        deferred_header_replayed_after_leave=True,enter_requires_both_admission_and_fifo_drain=True,warm_reset_does_not_rebind=True,decoded_ps_and_constructed_hre_boundary=True,original_legacy_udp_parser_or_full_fft_top_integrated=False,physical_base_or_ps_bus_cdc_integrated=False,reserved_ddr_or_actual_dma_backend_integrated=False,actual_ram_mapping_or_pnr_qualified=False,rf_or_25ms_qualified=False,hardware_accessed=False,rf_operations=0))
