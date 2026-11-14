"""Generate and inspect formatter vectors using the pinned I/Q contract."""
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from .lbm_samples import profile,pairs,vector_storage

def prepare_units(root,inputs):
    sizes=[2,4,6,8,10,12,14,16,1008,65536];cases=[]
    for case,n in enumerate(sizes):
        raw=vector_storage(n);p=profile(len(raw),n);expected=pairs(raw,p)
        inp=root/f'FORMAT_SOURCE_{case}.bin';atomic_bytes(inp,raw)
        atomic_bytes(root/'work'/f'FORMAT_SPEC_{case}.hex',f'{p.control:08x}\n{p.storage_bytes:08x}\n{p.samples:08x}\n'.encode())
        atomic_bytes(root/'work'/f'FORMAT_INPUT_{case}.hex',''.join(f'{int.from_bytes(raw[i:i+32],"little"):064x}\n' for i in range(0,len(raw),32)).encode())
        atomic_bytes(root/'work'/f'FORMAT_EXPECTED_{case}.hex',''.join(f'{int.from_bytes(v,"little"):016x}\n' for v in expected).encode())
        expected_bin=root/f'FORMAT_EXPECTED_{case}.bin';atomic_bytes(expected_bin,b''.join(expected))
        files=[inp,expected_bin,*[root/'work'/f'FORMAT_{name}_{case}.hex' for name in ['SPEC','INPUT','EXPECTED']]];inputs.extend(descriptor(p) for p in files)
        cases.append(dict(case=case,storage_bytes=p.storage_bytes,samples=n,control=p.control,source=descriptor(inp),expected=descriptor(expected_bin)))
    atomic_json(root/'FORMAT_INPUT.json',dict(cases=cases,layout='VECTOR8_REVERSED_I16_THEN_Q16_OUTPUT_I0_I1_Q0_Q1',physical_qualified=False));inputs.append(descriptor(root/'FORMAT_INPUT.json'))

def analyze_units(root):
    cfg=load(root/'FORMAT_INPUT.json');cases=[]
    for c in cfg['cases']:
        n=c['case'];q=load(root/'work'/f'FORMAT_UNIT_{n}.json');lines=(root/'work'/f'FORMAT_OUTPUT_{n}.tsv').read_text().splitlines();values=[]
        for i,line in enumerate(lines):
            d,k,last,trigger=line.split();assert int(k,16)==255 and int(last,16)==int(i%(c['samples']//2)==c['samples']//2-1) and int(trigger,16)==int(i%(c['samples']//2)==0)
            values.append(int(d,16).to_bytes(8,'little'))
        assert b''.join(values)==checked(c['expected']).read_bytes()*2
        assert q==dict(case=n,vectors=c['storage_bytes']//16,pairs=c['samples'],samples=c['samples']*2,frames=2,faults=0)
        cases.append(dict(case=n,counts=q,output=descriptor(root/'work'/f'FORMAT_OUTPUT_{n}.tsv')))
    bad=load(root/'work/FORMAT_NEGATIVE.json');assert bad==dict(configuration_rejections=6,bad_keep=1,cancel_held=1,reset_mid_frame=1)
    atomic_json(root/'QA.json',dict(status='PASS_FORMATTER_TEN_PROFILES_NINE_NEGATIVE_RTL_UNITS',cases=cases,negative=bad,actual_sdk_or_mac=False,raw_to_iq_pair_contract=True,physical_qualified=False,hardware_accessed=False,new_fft_runs=0))

# Same native HSC and SDK0/SDK1 actor as raw LBM qualification. Only the
# loop consumer and explicit loop-domain profile port differ.
SAMPLE_DECL=r'''
 reg sample_resetn=0,sample_cfg_valid=0,sample_capture=0,sample_ready=0;
 reg [31:0] sample_control=0,sample_storage=0;
 wire sample_cfg_ready,sample_configured,sample_valid,sample_last,sample_trigger,sample_stopped,sample_wait;
 wire [63:0] sample_data,sample_vectors,sample_count,sample_frames,sample_dma_lasts;
 wire [7:0] sample_keep;wire [3:0] sample_faults;
 integer sample_file,sample_pairs=0,sample_cycles=0;reg sample_held=0;reg [72:0] sample_held_word;
 initial sample_file=$fopen("SAMPLE_OUTPUT.tsv","w");
 always @(negedge lbm_lclk)sample_ready=sample_capture && sample_cycles%7!=0 && sample_cycles%11!=1;
 always @(posedge lbm_lclk)begin
  sample_cycles=sample_cycles+1;
  if(sample_held)check(sample_valid && {sample_last,sample_keep,sample_data}===sample_held_word,"sample held pair stable");
  sample_held=sample_valid && !sample_ready;sample_held_word={sample_last,sample_keep,sample_data};
  if(sample_valid && sample_ready)begin
   check(sample_keep==255 && lbm_st && !sample_faults,"sample accepted only with complete pair and synchronized START");
   sample_pairs=sample_pairs+1;$fdisplay(sample_file,"%016h %02h %1h %1h",sample_data,sample_keep,sample_last,sample_trigger);
  end
 end
 task sample_operation;integer waits,fd;begin
  case(kind)
   100:begin
    lbm_on=1;repeat(8)@(negedge lbm_lclk);sample_resetn=1;repeat(8)@(negedge lbm_lclk);
    check(sample_cfg_ready && !lbm_st,"profile bound before start");sample_control=offset;sample_storage=data;sample_cfg_valid=1;
    @(negedge lbm_lclk);sample_cfg_valid=0;@(negedge lbm_lclk);
    check(sample_configured && !sample_faults,"sample profile accepted");lbm_on=0;
   end
   101:begin
    check(data>0 && data<=65536,"bounded two-frame sample pair count");sample_capture=1;lbm_on=1;waits=0;
    while(sample_pairs<data && waits<12*data+2048)begin @(negedge lbm_lclk);waits=waits+1;end
    check(sample_pairs==data && sample_frames==2 && sample_count==2*data && !sample_faults,"two exact logical sample frames");
    sample_capture=0;sample_ready=0;lbm_on=0;reply_data=sample_pairs;$fflush(sample_file);$fflush(lbm_output_file);
   end
   102:begin
    lbm_on=1;repeat(64)@(negedge lbm_dclk);lbm_on=0;
    check(inputs==0 && selected==0 && dut.core.core.event_source.retired==1 && dut.lwe.retired==2,"same HSC SDK MAC completion with FFT idle");
    check(lbm_in_bytes==data && sample_frames==2 && !sample_faults && lbm_st && sample_configured,"sample final upload and profile identity");
    fd=$fopen("SAMPLE_FINAL.json","w");
    $fdisplay(fd,"{\"case\":%0d,\"input_words\":%0d,\"input_bytes\":%0d,\"raw_words\":%0d,\"raw_bytes\":%0d,\"pairs\":%0d,\"samples\":%0d,\"frames\":%0d,\"vectors\":%0d,\"dma_lasts\":%0d,\"faults\":%0d,\"stalls\":%0d,\"packets\":%0d,\"tx_delivered\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"inputs\":%0d,\"selected\":%0d}",offset,lbm_in_words,lbm_in_bytes,lbm_out_words,lbm_out_bytes,sample_pairs,sample_count,sample_frames,sample_vectors,sample_dma_lasts,sample_faults,lbm_stalls,dma_packets,tx_delivered,dut.lwe.retired,dut.core.core.event_source.retired,inputs,selected);$fclose(fd);
    $fflush(wire_file);$fflush(tap_file);$fflush(lbm_input_file);$fflush(lbm_output_file);$fflush(sample_file);finished=1;
   end
  endcase
 end endtask
'''

def prepare_samples(root,pins,inputs,case):
    import difflib,re
    from .dma0_rtl_model import prepare as parent
    from .lbm_rtl_model import DECL
    from .legacy_duplex import replace_once as rep
    assert case in range(3)
    original,_=parent(root,pins,inputs,int(case==2))
    binding=load(root/'DMA0_RTL_INPUT.json');lib=load(PROJECT/'results/lbm_loader_validation_001/ACCEPTED_NATIVE.json');li=load(checked(lib['input']));checked(li['binary'])
    for name,h in li['source_sha256'].items():
        if '/native/' in name:assert descriptor(PROJECT.parent/name)['sha256']==h
    pins.extend([lib['input'],lib['receipt'],li['binary']])
    raw=checked(binding['payload']).read_bytes() if case<2 else vector_storage(4100)
    p=profile(len(raw),[1008,1004,4100][case]);payload=root/'SAMPLE_SOURCE.bin';atomic_bytes(payload,raw)
    expected=root/'SAMPLE_EXPECTED.bin';atomic_bytes(expected,b''.join(pairs(raw,p)))
    cfg=dict(case=case,native_input=binding['native_input'],loader_input=lib['input'],payload=descriptor(payload),expected=descriptor(expected),storage_bytes=p.storage_bytes,samples=p.samples,control=p.control,actual_sdk0_and_sdk1=True,profile_port_is_loop_domain_model=True,physical_qualified=False)
    atomic_json(root/'LBM_RTL_INPUT.json',cfg)
    decl=DECL
    for operation in [93,97]:
        pattern=rf'   {operation}:begin\n.*?\n   end\n'
        decl,count=re.subn(pattern,'',decl,count=1,flags=re.S);assert count==1
    decl=rep(decl,'reg lbm_mready=0,lbm_capture=0,lbm_unit=0;','wire lbm_mready;reg lbm_unit=0;')
    decl=rep(decl,' always @(negedge lbm_lclk)lbm_mready=lbm_capture && lbm_lcycles%7!=0;','')
    decl=rep(decl,' helix_lbm_load_path lbm_path(',SAMPLE_DECL+'\n helix_lbm_sample_path lbm_path(')
    decl=rep(decl,".loop_resetn(1'b1)",'.loop_resetn(sample_resetn)')
    decl=rep(decl,'.m_data(lbm_mdata),.m_keep(lbm_mkeep),.m_last(lbm_mlast),.m_valid(lbm_mvalid),.m_ready(lbm_mready),',
      '.cfg_valid(sample_cfg_valid),.cfg_control(sample_control),.cfg_storage_bytes(sample_storage),.cfg_ready(sample_cfg_ready),.configured(sample_configured),\n .m_data(sample_data),.m_keep(sample_keep),.m_last(sample_last),.m_valid(sample_valid),.m_ready(sample_ready),.trigger(sample_trigger),\n .faults(sample_faults),.stopped(sample_stopped),.wait_input(sample_wait),.vector_count(sample_vectors),.sample_count(sample_count),.frame_count(sample_frames),.dma_last_count(sample_dma_lasts),')
    decl+='\n assign lbm_mdata=lbm_path.raw_data;assign lbm_mkeep=lbm_path.raw_keep;assign lbm_mlast=lbm_path.raw_last;assign lbm_mvalid=lbm_path.raw_valid;assign lbm_mready=lbm_path.raw_ready;\n'
    text=original.read_text().replace('dma0_sdk_tb','lbm_samples_sdk_tb')
    text=rep(text,' ps_bulk_platform_island #',decl+'\n ps_bulk_platform_island #')
    text=rep(text,'    50,51:$fatal','    90,91,92,94,96:lbm_operation();\n    100,101,102:sample_operation();\n    50,51:$fatal')
    fixture=root/'lbm_samples_sdk_tb.sv';atomic_bytes(fixture,text.encode())
    diff=root/'SAMPLE_FIXTURE.diff';atomic_bytes(diff,''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True))).encode())
    actor=root/'source_archive/tests/lbm_sample_checks.py'
    inputs.extend(descriptor(path) for path in [fixture,actor,payload,expected,diff,root/'LBM_RTL_INPUT.json'])
    return fixture,actor

def analyze_samples(root):
    from .lbm_rtl_model import decode
    from .platform_mac import decode_xgmii
    import zlib
    cfg=load(root/'LBM_RTL_INPUT.json');c=load(root/'DMA0_RTL_C_QA.json');q=c['result'];r=load(root/'work/SAMPLE_FINAL.json');p=profile(cfg['storage_bytes'],cfg['samples'])
    expected=checked(cfg['payload']).read_bytes();sample_expected=checked(cfg['expected']).read_bytes();assert p.control==cfg['control']
    assert checked(c['received']).read_bytes()==expected and not c['callback_errors'] and c['single_register_image']
    incoming,flags=decode((root/'work/LBM_INPUT.hex').read_text().splitlines());raw,rawflags=decode((root/'work/LBM_OUTPUT.hex').read_text().splitlines())
    assert incoming==expected and 2*len(expected)<=len(raw)<=2*len(expected)+64
    assert raw==(expected*3)[:len(raw)] and rawflags==(flags*3)[:len(rawflags)]
    assert [i for i,(k,l) in enumerate(flags) if l]==[(min(offset+8192,len(expected))//32)-1 for offset in range(0,len(expected),8192)]
    rows=[line.split() for line in (root/'work/SAMPLE_OUTPUT.tsv').read_text().splitlines()]
    assert b''.join(int(d,16).to_bytes(8,'little') for d,k,l,t in rows)==sample_expected*2
    assert all(int(k,16)==255 and int(l,16)==int(i%(p.samples//2)==p.samples//2-1) and int(t,16)==int(i%(p.samples//2)==0) for i,(d,k,l,t) in enumerate(rows))
    assert len(rows)==p.samples and r['pairs']==p.samples and r['samples']==2*p.samples and r['frames']==2 and r['faults']==0
    assert r['input_bytes']==len(expected) and r['input_words']==len(expected)//32 and r['raw_bytes']==len(raw) and r['vectors']==len(rawflags) and r['stalls']>=8
    assert r['inputs']==r['selected']==0 and r['hrt_retired']==1 and r['lwe_retired']==2 and r['tx_delivered']==3 and r['packets']==(len(expected)+8191)//8192+3
    assert q['loader']['phase']==6 and q['loader']['completed']==len(expected) and c['controller']['ready']==1 and q['next_command_waited_for_loader']
    assert not any(row['kind'] in [50,51] for row in c['source_rows'])
    frames,_,_=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());assert len(frames)==3
    for rawframe in frames:assert rawframe[-4:]==zlib.crc32(rawframe[:-4]).to_bytes(4,'little')
    assert frames[1][42:46]==bytes.fromhex('10000000') and frames[2][42:46]==bytes.fromhex('0600feca')
    assert frames[0][42:-4]==(root/'fresh/HRT_1.bin').read_bytes()[32:]
    for pin in c['dma_packets']+c['wire_inputs']+[c['runtime_library'],q['loader_runtime'],q['loader_input']]:checked(pin)
    atomic_json(root/'QA.json',dict(status='PASS_SAME_HSC_SDK0_SDK1_LBM_IQ_SAMPLE_PATH_DEVICE_MODELS',case=cfg['case'],profile=dict(storage_bytes=p.storage_bytes,samples=p.samples,control=p.control),rtl=r,c=descriptor(root/'DMA0_RTL_C_QA.json'),output=descriptor(root/'work/SAMPLE_OUTPUT.tsv'),raw=descriptor(root/'work/LBM_OUTPUT.hex'),expected=cfg['expected'],same_run_wire_fcs_frames=len(frames),actual_sdk_mac_fifo_formatter=True,profile_port_is_symbolic_loop_domain=True,downstream_modulator_or_rf_qualified=False,device_ioc_cache_and_gpio_transport_are_models=True,hardware_accessed=False,rf_operations=0,new_fft_runs=0))
