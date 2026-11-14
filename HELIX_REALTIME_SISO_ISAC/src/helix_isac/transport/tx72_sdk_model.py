"""Same SDK/HSC real handlers and two complete TX7.2x grids through the MAC."""
from pathlib import Path
import difflib
from ..storage import PROJECT, load, checked, descriptor, atomic_bytes, atomic_json
from .legacy_duplex import replace_once as rep

OPERATIONS=r'''
 integer tx72_file,tx72_words=0,tx72_lasts=0,tx72_wait;
 initial tx72_file=$fopen("TX72_UPLOAD.tsv","w");
 always @(posedge rf_clk)if(rf_local_resetn&&rf_upload_valid&&rf_upload_ready)begin
  check(rf_upload_last==(tx72_words%12180==12179),"TX72 radio MSS grid LAST");
  $fdisplay(tx72_file,"%016h %1h %0d",rf_upload_data,rf_upload_last,tx72_words);
  tx72_words=tx72_words+1;if(rf_upload_last)tx72_lasts=tx72_lasts+1;
 end
 task tx72_operation;begin
  case(kind)
   120:sm_bus.read_reg(offset,2,reply_data,reply_response);
   121:sm_bus.write_reg(offset,data,15,0,2,reply_response);
   122:begin check(data>0&&data<=20,"bounded original handler delay");#(data*1000);end
   123:begin
    tx72_wait=0;
    while(tx72_words<data&&tx72_wait<1048576)begin @(negedge rf_clk);tx72_wait=tx72_wait+1;end
    check(tx72_words==data&&!pf_irq_ps&&!fault_irq_ps&&!legacy_faults,"bounded TX72 upload completion");
    $fflush(tx72_file);reply_data=tx72_words;
    if(offset==1)begin
     check(tx72_words==24360&&tx72_lasts==2&&rf_admitted==24&&rf_delivered==24&&rf_dropped==0,"two complete grids and24 UDP fragments");
     check(inputs==0&&selected==0&&dut.core.core.event_source.retired==1&&dut.lwe.retired==7,"same SDK control replies with RX FFT idle");
     file=$fopen("TX72_FINAL.json","w");
     $fdisplay(file,"{\"grid_words\":%0d,\"grid_lasts\":%0d,\"rf_admitted\":%0d,\"rf_delivered\":%0d,\"rf_dropped\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"input_fft_beats\":%0d}",tx72_words,tx72_lasts,rf_admitted,rf_delivered,rf_dropped,dut.lwe.retired,dut.core.core.event_source.retired,inputs);$fclose(file);
     $fflush(wire_file);$fflush(tap_file);finished=1;
    end
   end
  endcase
 end endtask
'''

def prepare(root,pins,inputs,case):
    assert case==0
    from .lbm_sample_model import prepare_samples
    from ..communication.encoder_session import validate_encoded_job
    original,_=prepare_samples(root,pins,inputs,0)
    publication=load(PROJECT/'results/tx72_sdk_validation_001/ACCEPTED_NATIVE.json')
    native=load(checked(publication['input']));assert native['controlled_tx_handlers']
    checked(publication['receipt']);checked(native['binary'])
    for name,value in native['source_sha256'].items():
        if '/native/' in name:assert descriptor(PROJECT.parent/name)['sha256']==value
    pins.extend([publication['receipt'],publication['input'],native['binary'],native['handler_body_review'],*native['compile_inputs']])
    jobs=[];grids=[]
    for n in range(2):
        path=PROJECT/f'results/rolling_runtime_https_001/encoder/ENCODE_JOB_{n:03d}.json'
        job=validate_encoded_job(path);wave=job['job']['waveforms'][0]
        assert len(checked(wave).read_bytes())==97440
        pins.extend([descriptor(path),job['worker_config'],wave]);jobs.append(descriptor(path));grids.append(wave)
    assert grids[0]['sha256']!=grids[1]['sha256']
    assert load(checked(load(checked(jobs[0]))['worker_config']))['profile_artifacts']==load(checked(load(checked(jobs[1]))['worker_config']))['profile_artifacts']
    binding=load(root/'LBM_RTL_INPUT.json');binding['native_input']=publication['input'];atomic_json(root/'TX72_LBM_INPUT.json',binding)
    cfg=dict(case=case,native_input=publication['input'],canonical_grids=grids,encoded_jobs=jobs,
             sm_base=0xb000a000,radio_mss_words=12180,transfer_words=24360,radio_ifg=8,
             max_udp_bytes=8192,udp_fragments_per_grid=[8192]*11+[7328],
             expected_hjt_commands=8,expected_wire_frames=8,full_dsp_connected=False,
             physical_or_rf_qualified=False,encoder_runs=0,decoder_runs=0)
    atomic_json(root/'TX72_INPUT.json',cfg)
    text=original.read_text().replace('lbm_samples_sdk_tb','tx72_sdk_tb')
    # Preserve the completed LBM prefix, then continue in the same actor.
    text=rep(text,'$fflush(wire_file);$fflush(tap_file);$fflush(lbm_input_file);$fflush(lbm_output_file);$fflush(sample_file);finished=1;',
                  '$fflush(wire_file);$fflush(tap_file);$fflush(lbm_input_file);$fflush(lbm_output_file);$fflush(sample_file);')
    text=rep(text,' task sample_operation;integer waits,fd;begin',OPERATIONS+'\n task sample_operation;integer waits,fd;begin')
    text=rep(text,'    100,101,102:sample_operation();','    100,101,102:sample_operation();\n    120,121,122,123:tx72_operation();')
    fixture=root/'tx72_sdk_tb.sv';atomic_bytes(fixture,text.encode())
    diff=root/'TX72_FIXTURE.diff';atomic_bytes(diff,''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True))).encode())
    actor=root/'source_archive/tests/tx72_sdk_checks.py'
    inputs.extend(descriptor(path) for path in [fixture,actor,diff,root/'TX72_INPUT.json',root/'TX72_LBM_INPUT.json'])
    return fixture,actor

def analyze(root):
    import zlib
    from .platform_mac import decode_xgmii
    cfg=load(root/'TX72_INPUT.json');q=load(root/'DMA0_RTL_C_QA.json');r=load(root/'work/TX72_FINAL.json')
    assert r==dict(grid_words=24360,grid_lasts=2,rf_admitted=24,rf_delivered=24,rf_dropped=0,lwe_retired=7,hrt_retired=1,input_fft_beats=0)
    rows=[line.split() for line in (root/'work/TX72_UPLOAD.tsv').read_text().splitlines()]
    assert len(rows)==24360 and [int(x[2]) for x in rows]==list(range(24360))
    assert [i for i,x in enumerate(rows) if int(x[1],16)]==[12179,24359]
    assert b''.join(int(x[0],16).to_bytes(8,'little') for x in rows)==b''.join(checked(pin).read_bytes() for pin in cfg['canonical_grids'])
    frames,_,_=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());assert len(frames)==8
    for frame in frames:assert frame[-4:]==zlib.crc32(frame[:-4]).to_bytes(4,'little')
    actual=[int.from_bytes(frame[42:46],'little') for frame in frames[1:]]
    assert actual==[16,0,12180,8,16,24360,0x40000001]
    assert not q['callback_errors'] and q['single_register_image'] and q['result']['actual_hjt_attach']
    assert q['result']['handler_info'][3]==8 and q['result']['handler_info'][2]==0
    atomic_json(root/'QA.json',dict(status='PASS_SAME_SDK_HSC_REAL_HANDLERS_MAC_TX72_TWO_FULL_GRIDS_MODEL',
        input=descriptor(root/'TX72_INPUT.json'),c=descriptor(root/'DMA0_RTL_C_QA.json'),rtl=r,
        output=descriptor(root/'work/TX72_UPLOAD.tsv'),actual_reply_values=actual,
        sdk_cache_ioc_gpio_are_models=True,full_dsp_connected=False,
        new_fft_runs=0,hardware_accessed=False,physical_or_rf_qualified=False))
