"""Compose same SDK/MAC primary grid ingress with pinned original TX DSP."""
from pathlib import Path
import difflib,re
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_bytes,atomic_json
from .legacy_duplex import replace_once as rep
from .tx_chain_model import P3,LIBRARIES,copy_reference


def changed_copy(root,origin,changes,name):
    original=origin.read_text();text=original
    for before,after in changes:text=rep(text,before,after)
    restored=text
    for before,after in reversed(changes):restored=rep(restored,after,before)
    assert restored==original
    target=root/name;atomic_bytes(target,text.encode())
    diff=root/(name+'.diff');atomic_bytes(diff,''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile=str(origin),tofile=str(target))).encode())
    return target,dict(original=descriptor(origin),generated=descriptor(target),diff=descriptor(diff),exact_restore=True,changes=[dict(before=a,after=b)for a,b in changes])


def references(root,pins,inputs):
    prj=P3/'tests/integrated_S3/project/tx_prefix.sim/sim_1/behav/xsim/prefix_tb_vhdl.prj';pins.append(descriptor(prj))
    names=re.findall(r'"[^"\n]*/inputs/rtl/([^"/]+\.vhd)"',prj.read_text());assert names and len(set(names))==len(names)
    final_pin=descriptor(P3/'receipts/ACTUAL_FINAL_SYNTHESIS_SOURCE.json');pins.append(final_pin);final=load(checked(final_pin))
    base=REPO/'fpga/IP_REPO/5G_TESTBED/OFDM_MOD_5G_IP/src';vhdl=[];reviews=[]
    for name in names:
        origin=base/name
        if name in ['TxUpsampleIFS_top.vhd','TxUpsampleIFS_top_wrp.vhd','TxUpsampleIFS_AXI_LITE.vhd','vt_single_sync.vhd']:
            origin=P3/'src'/name;assert descriptor(origin)['sha256']==final[str(origin)]
        if name=='OFDM_mod_top_wrp.vhd':
            origin=P3/'tests/integrated_S3/inputs/rtl'/name
            text=(base/name).read_text();assert origin.read_text()==text.replace('Port (  clk : in std_logic;','Port (  clk : in std_logic;\n        sendPacketIn : in std_logic;').replace('Port map(   clk => aclk,',"Port map(   clk => aclk,\n            sendPacketIn => '0',")
            pins.append(descriptor(base/name))
        target=copy_reference(root,origin,pins)
        if name=='TxUpsampleIFS_top.vhd':
            # Reuse only the sealed relative-path observer code, not its data.
            old=load(PROJECT/'results/tx_chain_020/P3_PASSIVE_OBSERVER.json');observed=checked(old['observed']).read_text()
            assert checked(old['original']).read_bytes()==origin.read_bytes()
            imports='use STD.TEXTIO.ALL;\nuse IEEE.STD_LOGIC_TEXTIO.ALL;\n'
            observer=re.search(r'\n-- HELIX passive simulation observer;.*?end process;\n',observed,re.S);assert observer
            assert observed.replace(observer.group(0),'',1).replace('\n'+imports,'',1)==origin.read_text()
            pins.extend([descriptor(PROJECT/'results/tx_chain_020/P3_PASSIVE_OBSERVER.json'),old['observed']])
            target=root/'TxUpsampleIFS_top_observed.vhd';atomic_bytes(target,observed.encode())
            atomic_json(root/'P3_PASSIVE_OBSERVER.json',dict(original=descriptor(origin),observed=descriptor(target),functional_source_exact=True,drives_dut_signals=False,relative_output_files=True))
            inputs.append(descriptor(root/'P3_PASSIVE_OBSERVER.json'))
        if name=='TxUpsampleIFS_top_wrp.vhd':
            top_ports='    p3_status_rf_export : out std_logic_vector(31 downto 0);\n    p3_start_event_export, p3_complete_event_export : out std_logic;\n'
            target,review=changed_copy(root,target,[
                ('entity TxUpsampleIFS_top_wrp is','entity TxUpsampleIFS_top_wrp_exported is'),
                ('end TxUpsampleIFS_top_wrp;','end TxUpsampleIFS_top_wrp_exported;'),
                ('architecture Behavioral of TxUpsampleIFS_top_wrp is','architecture Behavioral of TxUpsampleIFS_top_wrp_exported is'),
                ('component p3_event_bridge is','component p3_event_bridge_exported is'),
                ('p3_events: p3_event_bridge\n','p3_events: p3_event_bridge_exported\n'),
                ('Port (\n','Port (\n'+top_ports),
                ('      status_axi : out std_logic_vector(31 downto 0));','      status_rf_export : out std_logic_vector(31 downto 0);\n      start_event_export, complete_event_export : out std_logic;\n      status_axi : out std_logic_vector(31 downto 0));'),
                ('busy => busyOut, status_axi => p3_status_axi);','busy => busyOut, status_axi => p3_status_axi,\n status_rf_export => p3_status_rf_export, start_event_export => p3_start_event_export, complete_event_export => p3_complete_event_export);')
            ],'TxUpsampleIFS_top_wrp_exported.vhd');reviews.append(review)
        vhdl.append(target)
    gen=P3/'tests/integrated_S3/generated';sv=[]
    vhdl.insert(0,copy_reference(root,gen/'FIR_UPSAMPLE_X8/sim/FIR_UPSAMPLE_X8.vhd',pins))
    coeff=copy_reference(root,gen/'FIR_UPSAMPLE_X8/FIR_UPSAMPLE_X8.mif',pins);atomic_bytes(root/'work/FIR_UPSAMPLE_X8.mif',coeff.read_bytes());inputs.append(descriptor(root/'work/FIR_UPSAMPLE_X8.mif'))
    for name in ['TxFIFOin','OFDMmod_OutFIFO','FIFO_postFFT','FIFO_CP','FIFO_preFFT','axis_data_fifo_0']:
        sv.append(copy_reference(root,gen/name/'sim'/(name+'.v'),pins))
    for name in ['tx_buffer_top.v','p3_event_bridge.sv']:
        origin=P3/'src'/name;assert descriptor(origin)['sha256']==final[str(origin)];target=copy_reference(root,origin,pins)
        if name=='p3_event_bridge.sv':
            exports=(' assign status_rf_export=status_rf;\n'
                     ' assign start_event_export=rf_resetn && out_valid && !streaming;\n'
                     ' assign complete_event_export=rf_resetn && expect_idle && !out_valid && cp_finished && !sticky_fault;\n')
            target,review=changed_copy(root,target,[
                ('module p3_event_bridge (','module p3_event_bridge_exported ('),
                (' output wire [31:0] status_axi',' output wire [31:0] status_rf_export,\n output wire start_event_export, complete_event_export,\n output wire [31:0] status_axi'),
                (' always @(posedge rf_clk) begin\n  if (!rf_resetn)',exports+' always @(posedge rf_clk) begin\n  if (!rf_resetn)')
            ],'p3_event_bridge_exported.sv');reviews.append(review)
        sv.append(target)
    for lib in LIBRARIES[1:]:
        folder=Path('/home/lab609/Xilinx/Vivado/2022.2/data/xsim/ip')/lib
        if folder.is_dir():pins.extend(descriptor(f)for f in folder.rglob('*')if f.is_file())
    atomic_json(root/'P3_RF_EVENT_EXPORT_BINDING.json',dict(status='SOURCE_DERIVED_ORIGINAL_RF_MONITOR_EXPORTS',changes=reviews,
        original_functional_logic_restores_exact=True,platform_event_inputs_driven_by_actual_exports=True,
        status_is_rf_domain_not_axi_snapshot=True,start_is_original_counter_increment_predicate=True,
        completion_is_original_qualified_increment_predicate=True,passive_observer_only=False,
        no_original_source_written=True,physical_or_rf_qualified=False))
    inputs.extend([descriptor(root/'P3_RF_EVENT_EXPORT_BINDING.json'),*[descriptor(f)for f in vhdl+sv]])
    return [('helix_txref',vhdl)],[('helix_txref',sv)]


DSP_DECL=r'''
 wire [63:0] dsp_grid_words,dsp_ofdm_words,dsp_dac_words;
 tx72_dsp_path dsp(.clk(rf_clk),.ctrl_clk(ctrl_clk),.resetn(rf_local_resetn),.ctrl_resetn(ctrl_resetn),.observe_clock(dsp_on),
  .s_data(rf_upload_data),.s_valid(rf_upload_valid),.s_last(rf_upload_last),.s_ready(rf_upload_ready),
  .commit_event(commit_event),.release_event(release_event),.start_event(start_event),.complete_event(complete_event),
  .status_rf(p3_status_rf),.grid_words(dsp_grid_words),.ofdm_words(dsp_ofdm_words),.dac_words(dsp_dac_words));
 integer tx_load_file;
 initial tx_load_file=$fopen("TX_LOAD.tsv","w");
 always @(posedge lbm_dclk)if(lbm_svalid&&lbm_sready)$fdisplay(tx_load_file,"%064h",lbm_sdata);
'''
DSP_OPS=r'''
   124:begin
    if(offset<4096)dsp.ofdm_bus.read_reg(offset,2,reply_data,reply_response);
    else dsp.up_bus.read_reg(offset-4096,2,reply_data,reply_response);
   end
   125:begin
    if(offset<4096)dsp.ofdm_bus.write_reg(offset,data,15,0,2,reply_response);
    else dsp.up_bus.write_reg(offset-4096,data,15,0,2,reply_response);
   end
   126:begin
    check(offset<2&&data==(offset+1)*123776,"DSP drain expected identity");tx72_wait=0;
    while((dsp_dac_words<data||p3_status_rf[3:0]!=offset+1)&&tx72_wait<800000)begin @(negedge rf_clk);tx72_wait=tx72_wait+1;end
    check(dsp_dac_words==data&&p3_status_rf[3:0]==offset+1&&p3_status_rf[23:17]==0,"original P3 qualified completion, not DAC LAST");
    repeat(1000)@(negedge rf_clk);reply_data=dsp_dac_words;dsp.flush();
    file=$fopen($sformatf("TX72_DSP_DRAIN_%0d.json",offset),"w");
    $fdisplay(file,"{\"slot\":%0d,\"dac_words\":%0d,\"status_rf\":%0d}",offset,dsp_dac_words,p3_status_rf);$fclose(file);
   end
   127:begin check(data==1&&!dsp_on,"start one uninterrupted model clock epoch");dsp_on=1;end
'''
DSP_FINAL=r'''
     check(dsp_grid_words==24360&&dsp_ofdm_words==30944&&dsp_dac_words==247552&&p3_status_rf==32'hd3012222,"same SDK MAC to complete original DSP");
     dsp.flush();$fflush(tx_load_file);
     file=$fopen("TX72_DSP_FINAL.json","w");
     $fdisplay(file,"{\"grid_words\":%0d,\"ofdm_words\":%0d,\"dac_words\":%0d,\"status_rf\":%0d}",dsp_grid_words,dsp_ofdm_words,dsp_dac_words,p3_status_rf);$fclose(file);
'''


def validate_profile(phy):
    fields=('modulation','n_re','active_subcarriers','symbols_per_slot','subcarrier_spacing_khz','tx_scale','tx_split','bandwidth_mode','layers')
    expected=('QPSK',145,1740,14,30,16384,'SPLIT7_2x','BW_MODE_LOW',1)
    if tuple(phy.get(field) for field in fields)!=expected:
        raise ValueError('original P3 fixed TX72 profile required before ARM recipe')


def prepare(root,pins,inputs,case):
    assert case==0
    from .tx72_sdk_model import prepare as parent,OPERATIONS
    original,_=parent(root,pins,inputs,case)
    cfg=load(root/'TX72_INPUT.json');profile_contracts=[]
    for job_pin in cfg['encoded_jobs']:
        job=load(checked(job_pin));worker=load(checked(job['worker_config']))
        for pin in worker['profile_artifacts']:checked(pin)
        pins.extend(worker['profile_artifacts'])
        contract=descriptor(Path(worker['profile_dir'])/'phy_contract.json')
        assert contract in worker['profile_artifacts']
        validate_profile(load(checked(contract)));profile_contracts.append(contract)
    vhdl_groups,sv_groups=references(root,pins,inputs)
    text=original.read_text().replace('tx72_sdk_tb','tx72_dsp_tb')
    text=rep(text,'reg io_clock=1,stream_clock=0;wire clock_on=io_clock || stream_clock;',
        'reg dsp_on=0;reg io_clock=1,stream_clock=0;wire clock_on=io_clock || stream_clock || dsp_on;')
    text=rep(text,'always #2.034505208 if(clock_on && rf_on)rf_clk=~rf_clk;',
        'always begin #2.034;if(clock_on && rf_on)rf_clk=1;#2.035;if(clock_on && rf_on)rf_clk=0;end ')
    for name in ['commit_event','release_event','start_event','complete_event']:
        text,count=re.subn(r'\breg\s+'+name+r';','wire '+name+';',text);assert count==1
        text=rep(text,name+'=0;','')
    text=rep(text,'reg [31:0] p3_status_rf;','wire [31:0] p3_status_rf;');text=rep(text,'p3_status_rf=0;','')
    text=rep(text,'reg rf_upload_ready=0;','wire rf_upload_ready;')
    text=rep(text,' always @(negedge rf_clk)rf_upload_ready=udp_cycles%7!=0;','')
    ops=rep(OPERATIONS,'  case(kind)','  case(kind)'+DSP_OPS)
    ops=rep(ops,'dut.lwe.retired==7','dut.lwe.retired==14')
    ops=rep(ops,'$fflush(wire_file);$fflush(tap_file);finished=1;',DSP_FINAL+'\n     $fflush(wire_file);$fflush(tap_file);finished=1;')
    text=rep(text,OPERATIONS,DSP_DECL+'\n'+ops)
    text=rep(text,'    120,121,122,123:tx72_operation();','    120,121,122,123,124,125,126,127:tx72_operation();')
    text=rep(text,'  $display("RESULT PASS tx72_dsp_tb retainedC/fullFFT/oneMAC");$finish;',
        '  file=$fopen("TX_SIM_DONE.txt","w");$fdisplay(file,"same SDK primary TX DSP completed");$fclose(file);\n  $display("RESULT PASS tx72_dsp_tb same SDK MAC primary grid original IFFT CP P3 FIR");$finish;')
    text=rep(text,'task check(input ok,input string why);begin if(ok!==1\'b1)$fatal(1,"PS data MAC: %s",why);end endtask',
        'task check(input ok,input string why);integer helix_failure_file;begin if(ok!==1\'b1)begin helix_failure_file=$fopen("TX_SIM_FAILED.txt","w");$fdisplay(helix_failure_file,"%s",why);$fclose(helix_failure_file);$fatal(1,"PS data MAC: %s",why);end end endtask')
    fixture=root/'tx72_dsp_tb.sv';atomic_bytes(fixture,text.encode())
    diff=root/'TX72_DSP_FIXTURE.diff';atomic_bytes(diff,''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True))).encode())
    # Historical header and reference Tcl agree; this remains a model address map.
    header=PROJECT/'results/tx72_native_004/host_include/xparameters.h';tcl=REPO/'fpga/HELIX.tcl'
    ofdm=int(re.search(r'#define XPAR_OFDM_MOD_0_BASEADDR (0x[0-9A-F]+)',header.read_text())[1],16)
    up=int(re.search(r'#define XPAR_TXUPSAMPLEIFS_5G_IP_0_BASEADDR (0x[0-9A-F]+)',header.read_text())[1],16)
    for address,endpoint in [(ofdm,'tx_blocks/OFDM_MOD_0/s00_axi/reg0'),(up,'tx_blocks/TxUpsampleIFS_5G_IP_0/s00_axi/reg0')]:
        assert re.search(r'assign_bd_address -offset 0x'+f'{address:X}'+r'[^\n]*'+re.escape(endpoint),tcl.read_text())
    pins.extend([descriptor(header),descriptor(tcl)])
    cfg=load(root/'TX72_INPUT.json')
    regions=[dict(name='sm',base=cfg['sm_base'],bytes=28,selector=0),dict(name='ofdm',base=ofdm,bytes=16,selector=0),dict(name='upsample',base=up,bytes=16,selector=4096)]
    register_cfg=[dict(address=base+offset,value=value)for base,offset,value in [(ofdm,0,0x003890c8),(ofdm,4,0x00026b66),(up,0,0),(up,4,1),(up,8,0x50330001)]]
    dsp_cfg=dict(profile_contracts=profile_contracts,fixed_profile_checked_before_arm_recipe=True,control_regions=regions,register_configuration=register_cfg,radio_source=descriptor(root/'TX72_INPUT.json'),canonical_grids=cfg['canonical_grids'],actual_sdk_hsc_mac=True,full_dsp_connected=True,static_routes_not_vendor_crossbar=True,physical_or_rf_qualified=False,rf_clock_period_ps=4069,wall_group_budget_seconds=3600,loader_and_drain_reply_budget_seconds=1800,tcl_model_window_ns=100000000,clocks_run_uninterrupted_after_operation127=True,rf_upload_user_scope='unassigned legacy output; P3 input has no USER port; not qualified as an error signal')
    atomic_json(root/'TX72_DSP_INPUT.json',dsp_cfg)
    atomic_json(root/'TX_INPUT.json',dict(case=0,canonical_grids=cfg['canonical_grids'],slots=2,cp_lengths=[400]+[144]*13,tx_fft_output_shift=7,bw_low=1,actual_sdk_hsc_mac=True,full_dsp_connected=True,physical_or_rf_qualified=False))
    actor=root/'source_archive/tests/tx72_dsp_checks.py'
    sv=[fixture,root/'source_archive/tests/rtl/tx72_dsp_path.sv',root/'source_archive/src/helix_isac/transport/rtl/helix_p3_grid_admission.sv']
    inputs.extend(descriptor(f)for f in [*sv,actor,diff,root/'TX_INPUT.json',root/'TX72_DSP_INPUT.json'])
    return fixture,actor,sv[1:],list(LIBRARIES),vhdl_groups,sv_groups


def analyze(root):
    from .platform_mac import decode_xgmii
    import zlib
    cfg=load(root/'TX72_INPUT.json');r=load(root/'work/TX72_FINAL.json');d=load(root/'work/TX72_DSP_FINAL.json');c=load(root/'DMA0_RTL_C_QA.json')
    assert r==dict(grid_words=24360,grid_lasts=2,rf_admitted=24,rf_delivered=24,rf_dropped=0,lwe_retired=14,hrt_retired=1,input_fft_beats=0)
    assert d==dict(grid_words=24360,ofdm_words=30944,dac_words=247552,status_rf=0xd3012222)
    rows=[line.split()for line in (root/'work/TX_GRID.tsv').read_text().splitlines()]
    assert len(rows)==24360 and [i for i,row in enumerate(rows)if int(row[2],16)]==[12179,24359]
    assert b''.join(int(row[0],16).to_bytes(8,'little')for row in rows)==b''.join(checked(pin).read_bytes()for pin in cfg['canonical_grids'])
    frames,_,_=decode_xgmii((root/'work/XGMII.hex').read_text().splitlines());assert len(frames)==15
    for frame in frames:assert frame[-4:]==zlib.crc32(frame[:-4]).to_bytes(4,'little')
    actual=[int.from_bytes(frame[42:46],'little')for frame in frames[1:]]
    assert actual==[16,0,0x003890c8,0x00026b66,0,1,0x50330001,12180,8,16,24360,0xd3011111,0xd3012222,0x40000001]
    assert not c['callback_errors'] and c['single_register_image'] and c['result']['actual_hjt_attach']
    assert c['result']['handler_info']==[1,0,0,20,12,10,1,1,36]
    atomic_json(root/'QA.json',dict(status='PASS_SAME_SDK_HSC_MAC_PRIMARY_TX72_ORIGINAL_IFFT_CP_P3_FIR_MODEL',input=descriptor(root/'TX_INPUT.json'),dsp_input=descriptor(root/'TX72_DSP_INPUT.json'),c=descriptor(root/'DMA0_RTL_C_QA.json'),rtl=d,ingress=r,actual_reply_values=actual,grid=descriptor(root/'work/TX_GRID.tsv'),ofdm=descriptor(root/'work/TX_OFDM.tsv'),dac=descriptor(root/'work/TX_DAC.tsv'),rf_event_exports=descriptor(root/'P3_RF_EVENT_EXPORT_BINDING.json'),same_run_sdk_hsc_mac_tx_dsp=True,physical_or_rf_qualified=False,gapless_continuous_qualified=False,hardware_accessed=False,rf_operations=0,new_crc_evaluations=0))
