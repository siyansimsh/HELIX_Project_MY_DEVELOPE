"""Fresh same-SDK HSC/MAC plus candidate DMA1/LBM load/loop path."""
import difflib
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_bytes,atomic_json
from .legacy_duplex import replace_once as rep

DECL=r'''
 reg lbm_on=0,lbm_dclk=0,lbm_lclk=0;reg [94:0] lbm_gpio=0;
 always begin #5;if(lbm_on && io_clock)lbm_dclk=~lbm_dclk;else lbm_dclk=0;end
 always begin #8.138020833;if(lbm_on && io_clock)lbm_lclk=~lbm_lclk;else lbm_lclk=0;end
 reg [255:0] lbm_sdata=0;reg [31:0] lbm_skeep=0;reg lbm_slast=0,lbm_svalid=0;
 wire lbm_sready;wire [255:0] lbm_mdata;wire [31:0] lbm_mkeep;wire lbm_mlast,lbm_mvalid;
 reg lbm_mready=0,lbm_capture=0,lbm_unit=0;wire lbm_ld,lbm_lp,lbm_st,lbm_dr,lbm_lr;
 integer lbm_input_file,lbm_output_file,lbm_in_words=0,lbm_in_bytes=0,lbm_out_words=0,lbm_out_bytes=0,lbm_stalls=0,lbm_lcycles=0;
 reg lbm_held=0;reg [288:0] lbm_held_word;reg [288:0] lbm_words[0:255];
 initial begin lbm_input_file=$fopen("LBM_INPUT.hex","w");lbm_output_file=$fopen("LBM_OUTPUT.hex","w");end
 helix_lbm_load_path lbm_path(.dma_clk(lbm_dclk),.loop_clk(lbm_lclk),.dma_resetn(1'b1),.loop_resetn(1'b1),.gpio(lbm_gpio),
 .s_data(lbm_sdata),.s_keep(lbm_skeep),.s_last(lbm_slast),.s_valid(lbm_svalid),.s_ready(lbm_sready),
 .m_data(lbm_mdata),.m_keep(lbm_mkeep),.m_last(lbm_mlast),.m_valid(lbm_mvalid),.m_ready(lbm_mready),
 .load_sync(lbm_ld),.loop_sync(lbm_lp),.start_sync(lbm_st),.dma_run_resetn(lbm_dr),.loop_run_resetn(lbm_lr));
 always @(posedge lbm_dclk)begin
  if(lbm_held && !lbm_unit)check(lbm_svalid && {lbm_slast,lbm_skeep,lbm_sdata}===lbm_held_word,"LBM held input");
  lbm_held=lbm_svalid && !lbm_sready;lbm_held_word={lbm_slast,lbm_skeep,lbm_sdata};
  if(lbm_svalid && !lbm_sready)lbm_stalls=lbm_stalls+1;
  if(lbm_svalid && lbm_sready)begin
   check(lbm_ld && lbm_dr,"LBM READY/VALID share LOAD/reset gate");lbm_in_words=lbm_in_words+1;lbm_in_bytes=lbm_in_bytes+$countones(lbm_skeep);
   $fdisplay(lbm_input_file,"%064h %08h %1h",lbm_sdata,lbm_skeep,lbm_slast);
  end
 end
 always @(negedge lbm_lclk)lbm_mready=lbm_capture && lbm_lcycles%7!=0;
 always @(posedge lbm_lclk)begin
  lbm_lcycles=lbm_lcycles+1;
  if(lbm_mvalid && lbm_mready)begin
   check(lbm_st && lbm_lr,"LBM synchronized START gate");lbm_out_words=lbm_out_words+1;lbm_out_bytes=lbm_out_bytes+$countones(lbm_mkeep);
   $fdisplay(lbm_output_file,"%064h %08h %1h",lbm_mdata,lbm_mkeep,lbm_mlast);
  end
 end
 task lbm_operation;integer n,limit,waits,before_words,fd;begin
  case(kind)
   90:begin check(offset>=80 && offset<=83 && data<2,"LBM GPIO from C callback");lbm_gpio[offset-78]=data[0];end
   91:begin check(data>0 && data<=2000,"LBM bounded clock advance");lbm_on=1;repeat(data*100)@(negedge lbm_dclk);lbm_on=0;end
   92,96:begin
    check(data>0 && data<=256,"LBM SDK BTT stream bound");$readmemh($sformatf("LBM_TX_%0d.hex",offset),lbm_words,0,data-1);
    limit=kind==96 && data>32?32:data;lbm_on=1;before_words=lbm_in_words;
    for(n=0;n<limit;n=n+1)begin
     lbm_sdata=lbm_words[n][255:0];lbm_skeep=lbm_words[n][287:256];lbm_slast=lbm_words[n][288];lbm_svalid=1;
     waits=0;do begin @(posedge lbm_dclk);waits=waits+1;check(waits<131072,"bounded LBM DMA acceptance");end while(!lbm_sready);
     @(negedge lbm_dclk);
    end
    lbm_svalid=0;lbm_on=0;check(lbm_in_words-before_words==limit,"exact LBM SDK accepted beats");reply_data=limit;$fflush(lbm_input_file);
   end
   93:begin
    check(data>0 && data<=16384,"bounded loop capture");lbm_capture=1;lbm_on=1;waits=0;
    while(lbm_out_words<data && waits<8*data+1024)begin @(negedge lbm_lclk);waits=waits+1;end
    check(lbm_out_words==data,"LBM two full loop epochs");lbm_capture=0;lbm_mready=0;lbm_on=0;reply_data=lbm_out_words;$fflush(lbm_output_file);
   end
   94:begin
    lbm_unit=1;lbm_on=1;repeat(64)@(negedge lbm_dclk);check(!lbm_ld && lbm_dr,"constructed LOAD0 while reset released");
    lbm_svalid=1;lbm_sdata=256'h1234;lbm_skeep='1;lbm_slast=1;repeat(8)begin @(negedge lbm_dclk);check(!lbm_sready && lbm_in_words==0,"LOAD0 must backpressure upstream");end
    lbm_svalid=0;lbm_held=0;lbm_unit=0;lbm_on=0;
   end
   97:begin
    lbm_on=1;repeat(64)@(negedge lbm_dclk);lbm_on=0;
    check(inputs==0 && selected==0 && dut.core.core.event_source.retired==1,"LBM joint prefix and FFT idle");
    if(offset==3)begin check(lbm_in_bytes==9216 && lbm_out_words==0 && !lbm_ld && !lbm_lp && !lbm_st,"cancel retains incomplete LBM prefix with gates closed");check(dut.lwe.retired==1,"no invented cancel ACK");end
    else begin check(lbm_in_bytes==data && lbm_out_bytes==2*data && dut.lwe.retired==2,"complete load and two exact loop byte denominators");end
    fd=$fopen("LBM_FINAL.json","w");
    $fdisplay(fd,"{\"case\":%0d,\"input_words\":%0d,\"input_bytes\":%0d,\"output_words\":%0d,\"output_bytes\":%0d,\"stalls\":%0d,\"load\":%0d,\"loop\":%0d,\"start\":%0d,\"packets\":%0d,\"tx_delivered\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"inputs\":%0d,\"selected\":%0d}",offset,lbm_in_words,lbm_in_bytes,lbm_out_words,lbm_out_bytes,lbm_stalls,lbm_ld,lbm_lp,lbm_st,dma_packets,tx_delivered,dut.lwe.retired,dut.core.core.event_source.retired,inputs,selected);$fclose(fd);
    $fflush(wire_file);$fflush(tap_file);$fflush(lbm_input_file);$fflush(lbm_output_file);finished=1;
   end
  endcase
 end endtask
'''

def prepare(root,pins,inputs,case):
    from .dma0_rtl_model import prepare as parent
    from .ps_bulk_validation import synthetic
    assert case in range(4)
    original,_=parent(root,pins,inputs,int(case in [1,3]));text=original.read_text().replace('dma0_sdk_tb','lbm_sdk_tb')
    text=rep(text,' ps_bulk_platform_island #',DECL+'\n ps_bulk_platform_island #')
    text=rep(text,'    50,51:$fatal', '    90,91,92,93,94,96,97:lbm_operation();\n    50,51:$fatal')
    fixture=root/'lbm_sdk_tb.sv';atomic_bytes(fixture,text.encode())
    binding=load(root/'DMA0_RTL_INPUT.json');lib=load(PROJECT/'results/lbm_loader_validation_001/ACCEPTED_NATIVE.json');li=load(checked(lib['input']));checked(li['binary'])
    for k,h in li['source_sha256'].items():
        if '/native/' in k:assert (PROJECT.parent/k).is_file() and descriptor(PROJECT.parent/k)['sha256']==h
    pins.extend([lib['input'],lib['receipt'],li['binary']])
    total=[4032,16400,262144,16400][case];payload=root/'LBM_SOURCE.bin';atomic_bytes(payload,checked(binding['payload']).read_bytes() if case==0 else synthetic(total))
    atomic_json(root/'LBM_RTL_INPUT.json',dict(case=case,native_input=binding['native_input'],loader_input=lib['input'],payload=descriptor(payload),actual_sdk0_and_sdk1=True,raw_lbm_stream_only=True,physical_qualified=False))
    actor=root/'source_archive/tests/lbm_rtl_checks.py';inputs.extend(descriptor(p) for p in [fixture,actor,payload,root/'LBM_RTL_INPUT.json'])
    return fixture,actor

def add_ip(root,pins,sv,vhdl,libraries):
    accepted=load(PROJECT/'results/lbm_rtl_validation_001/ACCEPTED_IP.json');q=load(checked(accepted['qa']));pins.extend([accepted['qa'],accepted['receipt'],*q['files']])
    generated=[checked(c['simulation']) for c in q['cores']]
    for c in q['cores']:
        folder=Path(c['xci']['path']).parent/'hdl'
        generated.extend(p for p in sorted(folder.glob('*.v')) if p.name.startswith(('top_helix_lbm_','tdata_helix_lbm_','tuser_helix_lbm_')))
    sv.extend(generated)
    rtl=root/'source_archive/src/helix_isac/transport/rtl';sv.append(rtl/'helix_lbm_mux.v');vhdl.extend(rtl/n for n in ['helix_lbm_bit_sync.vhd','helix_lbm_mem.vhd','helix_lbm_load_path.vhd'])
    # Pin shipped compiled libraries by their actual generated wrapper names.
    import re
    names=set()
    for p in generated:
        names.update(re.findall(r'\b(axis_(?:data_fifo|broadcaster|infrastructure)_v\d+_\d+_\d+)(?:_|\b)',p.read_text()))
    names.update(['xpm','fifo_generator_v13_2_7','axis_infrastructure_v1_1_0'])
    for name in sorted(names):
        path=Path('/home/lab609/Xilinx/Vivado/2022.2/data/xsim/ip')/name
        assert path.is_dir(),str(path)
        pins.extend(descriptor(p) for p in path.rglob('*') if p.is_file());libraries.append(name)

def decode(rows):
    values=[];lasts=[]
    for line in rows:
        d,k,l=line.split();keep=int(k,16);assert 0<keep<=0xffffffff and keep&(keep+1)==0
        values.extend(int(d[62-2*i:64-2*i],16) for i in range(keep.bit_count()));lasts.append((keep,int(l)))
    return bytes(values),lasts

def analyze(root):
    cfg=load(root/'LBM_RTL_INPUT.json');c=load(root/'DMA0_RTL_C_QA.json');q=c['result'];r=load(root/'work/LBM_FINAL.json');expected=checked(cfg['payload']).read_bytes();case=cfg['case']
    assert checked(c['received']).read_bytes()==expected and not c['callback_errors'] and c['single_register_image']
    incoming,flags=decode((root/'work/LBM_INPUT.hex').read_text().splitlines());out,oflags=decode((root/'work/LBM_OUTPUT.hex').read_text().splitlines())
    assert r['inputs']==r['selected']==0 and r['hrt_retired']==1 and r['stalls']>=8
    if case==3:
        assert incoming==expected[:9216] and not out and q['loader']['completed']==8192 and q['loader']['isolated']==1 and q['loader']['stop_calls']==1 and c['controller']['phase']==6
        assert q['owners_after_stop']==[5,6,4] and r['lwe_retired']==1 and r['packets']==5 and r['tx_delivered']==2
    else:
        assert incoming==expected and out==expected*2 and oflags==flags*2
        assert q['loader']['phase']==6 and q['loader']['completed']==len(expected) and c['controller']['ready']==1
        assert r['packets']==(len(expected)+8191)//8192+3 and r['tx_delivered']==3 and r['lwe_retired']==2
        assert len(flags)==(len(expected)+31)//32
        assert [i for i,(k,l) in enumerate(flags) if l]==[(min(offset+8192,len(expected))+31)//32-1 for offset in range(0,len(expected),8192)]
    for pin in c['dma_packets']+c['wire_inputs']+[q['loader_runtime'],q['loader_input']]:checked(pin)
    atomic_json(root/'QA.json',dict(status='PASS_SAME_HSC_SDK0_SDK1_FRESH_LBM_FIFO_MAC_DEVICE_MODEL',case=case,c=descriptor(root/'DMA0_RTL_C_QA.json'),rtl=descriptor(root/'work/LBM_FINAL.json'),input=descriptor(root/'work/LBM_INPUT.hex'),loop_output=descriptor(root/'work/LBM_OUTPUT.hex'),sdk_and_gpio_events=q['loader_events'],store_depth_bytes=262144,raw_lbm_stream_only=True,modulator_or_rf_qualified=False,device_ioc_cache_and_gpio_transport_are_models=True,hardware_accessed=False,rf_operations=0,new_fft_runs=0))
