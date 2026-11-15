"""Same retained SDK/HSC/MAC into TCR1/TGP1/TCC1 and full original TX DSP."""
from pathlib import Path
import difflib,re
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_bytes,atomic_json
from .legacy_duplex import replace_once as rep
from .tx_continuous_bank import Bank

# Explicit bench-only C address tokens. No SoC/BOOT/MMIO mapping is inferred.
TGP_MODEL_ADDRESS=0x7e000000
TCR_MODEL_ADDRESS=0x7e001000


def wrapper_changes(source):
    original=source.read_text()
    component=re.search(r'component p3_event_bridge is\n.*?end component;\n',original,re.S)
    instance=re.search(r'p3_events: p3_event_bridge\n.*?status_axi => p3_status_axi\);\n',original,re.S)
    assert component and instance
    return [
        ('entity TxUpsampleIFS_top_wrp is','entity TxUpsampleIFS_tcc_wrp is'),
        ('end TxUpsampleIFS_top_wrp;','end TxUpsampleIFS_tcc_wrp;'),
        ('architecture Behavioral of TxUpsampleIFS_top_wrp is','architecture Behavioral of TxUpsampleIFS_tcc_wrp is'),
        ('    p3_collecting, p3_commit, p3_release, p3_frame_fault : in std_logic;\n    p3_fault_code : in std_logic_vector(2 downto 0);\n    p3_permit : out std_logic;\n',
         '    p3_starvation_export : out std_logic;\n    legacy_arm_export : out std_logic_vector(31 downto 0);\n'),
        ('    busyOut         : out std_logic;\n','    -- TCC1_EXTERNAL_BUSY_OWNER\n'),
        (component.group(0),'-- TCC1_LEGACY_COMPONENT_REMOVED\n'),(instance.group(0),'-- TCC1_LEGACY_OWNER_REMOVED\n'),
        ('begin\n\n-- Instantiation of Axi Bus Interface S00_AXI',
         "begin\np3_starvation_export <= p3_starvation_s;\nlegacy_arm_export <= R3;\n-- Legacy D3 status is unused; TCC1 owns control/status in its own window.\np3_status_axi <= (others => '0');\n\n-- Instantiation of Axi Bus Interface S00_AXI"),
    ]


OPERATIONS=r'''
 task tx72_operation;begin
  case(kind)
   120:sm_bus.read_reg(offset,2,reply_data,reply_response);
   121:sm_bus.write_reg(offset,data,15,0,2,reply_response);
   122:begin check(data>0&&data<=20,"bounded original handler delay");#(data*1000);end
   124:dsp.profile_bus.read_reg(offset,2,reply_data,reply_response);
   125:dsp.profile_bus.write_reg(offset,data,15,0,2,reply_response);
   128:dsp.command_bus.read_reg(offset,2,reply_data,reply_response);
   129:dsp.command_bus.write_reg(offset,data,15,0,2,reply_response);
   130:begin $fflush(wire_file);$fflush(axis_file);end
   127:begin check(data==1&&!dsp_on,"start one uninterrupted model clock epoch");dsp_on=1;end
   126:begin
    check(offset==1&&data==247552,"two-frame continuous drain identity");tx72_wait=0;
    while(!dsp.tx_owner.owner.owner.core.finished&&tx72_wait<1200000)begin @(negedge rf_clk);tx72_wait++;end
    check(dsp.tx_owner.owner.owner.core.finished&&dsp_dac_words==data,"continuous END completed in actual RF core");
    repeat(4)@(negedge rf_clk);dsp.flush();reply_data=dsp_dac_words;
   end
   123:begin
    tx72_wait=0;
    while(tx72_words<data&&tx72_wait<1048576)begin @(negedge rf_clk);tx72_wait++;end
    check(tx72_words==data&&!pf_irq_ps&&!fault_irq_ps&&!legacy_faults,"actual SDK/MAC grid ingress");
    $fflush(tx72_file);reply_data=tx72_words;
    if(offset==1)begin
     check(tx72_words==24360&&tx72_lasts==2&&rf_admitted==24&&rf_delivered==24&&rf_dropped==0,"two distinct grids via24 actual UDP fragments");
     check(inputs==0&&selected==0&&dut.core.core.event_source.retired==1,"RX FFT idle, same C/HSC/MAC prefix retained");
     check(dsp_grid_words==24360&&dsp_ofdm_words==30944&&dsp_dac_words==247552&&dsp.tx_owner.owner.owner.core.finished,"full original IFFT/CP/FIR with TCC1 END");
     file=$fopen("TX72_FINAL.json","w");
     $fdisplay(file,"{\"grid_words\":%0d,\"grid_lasts\":%0d,\"rf_admitted\":%0d,\"rf_delivered\":%0d,\"rf_dropped\":%0d,\"lwe_retired\":%0d,\"hrt_retired\":%0d,\"input_fft_beats\":%0d}",tx72_words,tx72_lasts,rf_admitted,rf_delivered,rf_dropped,dut.lwe.retired,dut.core.core.event_source.retired,inputs);$fclose(file);
     dsp.flush();$fflush(tx_load_file);file=$fopen("TX_CONTINUOUS_DSP_FINAL.json","w");
     $fdisplay(file,"{\"grid_words\":%0d,\"ofdm_words\":%0d,\"dac_words\":%0d,\"core_faults\":%0d,\"frontend_faults\":%0d,\"legacy_arm\":%0d,\"epoch\":%0d}",dsp_grid_words,dsp_ofdm_words,dsp_dac_words,dsp.tx_owner.owner.owner.core.faults,dsp.frontend_faults,dsp.legacy_arm,dsp.tx_owner.owner.owner.core.epoch);$fclose(file);
     $fflush(wire_file);$fflush(tap_file);finished=1;
    end
   end
  endcase
 end endtask
'''


def prepare(root,pins,inputs,case):
    assert case==0
    from .tx72_dsp_model import prepare as parent,changed_copy
    from .tx_chain_model import P3
    original,_,_,libraries,vhdl_groups,sv_groups=parent(root,pins,inputs,0)
    source=P3/'src/TxUpsampleIFS_top_wrp.vhd';pins.append(descriptor(source))
    wrapper,review=changed_copy(root,source,wrapper_changes(source),'TxUpsampleIFS_tcc_wrp.vhd')
    vhdl_groups=[(lib,[wrapper if p.name=='TxUpsampleIFS_top_wrp_exported.vhd'else p for p in paths])for lib,paths in vhdl_groups]
    sv_groups=[(lib,[p for p in paths if p.name!='p3_event_bridge_exported.sv'])for lib,paths in sv_groups]
    text=original.read_text().replace('tx72_dsp_tb','tx_continuous_dsp_tb').replace('tx72_dsp_path dsp(','tx_continuous_dsp_path dsp(')
    text=rep(text,'module tx_continuous_dsp_tb;','module tx_continuous_dsp_tb;\n reg tcc_wire_frame_active=0;integer tcc_lane;')
    text=text.replace('same SDK MAC primary grid original IFFT CP P3 FIR','same SDK MAC TCR1 TCC1 original IFFT CP FIR')
    start=text.index(' task tx72_operation;');end=text.index(' task sample_operation;',start)
    text=text[:start]+OPERATIONS+'\n'+text[end:]
    text=rep(text,'    120,121,122,123,124,125,126,127:tx72_operation();','    120,121,122,123,124,125,126,127,128,129,130:tx72_operation();')
    # Keep invalid idle controls inside an active frame too, so compression
    # cannot hide a MAC protocol error from the independent decoder.
    marker='$fdisplay(wire_file,"%0d %016h %02h",udp_cycles,xgmii_data,xgmii_ctrl);'
    monitor="if(tcc_wire_frame_active||xgmii_ctrl!=8'hff||xgmii_data!=64'h0707070707070707)"+marker+'''\n
   for(tcc_lane=0;tcc_lane<8;tcc_lane++)if(xgmii_ctrl[tcc_lane])begin
    if(xgmii_data[tcc_lane*8+:8]==8'hfb)tcc_wire_frame_active=1;
    if(xgmii_data[tcc_lane*8+:8]==8'hfd)tcc_wire_frame_active=0;
   end'''
    text=rep(text,marker,monitor)
    fixture=root/'tx_continuous_dsp_tb.sv';atomic_bytes(fixture,text.encode())
    diff=''.join(difflib.unified_diff(original.read_text().splitlines(True),text.splitlines(True),fromfile='finite_parent/tx72_dsp_tb.sv',tofile='tx_continuous_dsp_tb.sv'))
    atomic_bytes(root/'TX_CONTINUOUS_DSP_FIXTURE.diff',diff.encode())
    old=root/'TX72_DSP_INPUT.json';parent_recipe=root/'FINITE_PARENT_TX72_DSP_INPUT.json';atomic_bytes(parent_recipe,old.read_bytes())
    cfg=load(parent_recipe);cfg.update(register_configuration=[],control_regions=[dict(name='sm',base=cfg['control_regions'][0]['base'],bytes=28),dict(name='profile',base=TGP_MODEL_ADDRESS,bytes=0x214),dict(name='command',base=TCR_MODEL_ADDRESS,bytes=0x1b0)],
        register_address_scope='explicit bench-only C tokens/static BFM routing; not actual SoC base addresses',
        finite_parent_recipe=descriptor(parent_recipe),legacy_p3_arm_used=False,legacy_owner_instantiated=False,
        wrapper_review=review,actual_dsp_slaves_supply_tgp_readback=True,arithmetic_and_fir_unmodified=True,
        tcc_dimensions=dict(grid=12180,cp=15472,dac=123776),control_clock='sampled model UDP cycle count; not wall/BOOT time',
        frontend_nonce=0x4453500000000001,wall_group_budget_seconds=14400,continuous_qualified=False,physical_or_rf_qualified=False)
    native=load(checked(load(root/'TX72_INPUT.json')['native_input']))
    limits=native.get('fixture_trace_limits')or{}
    if limits.get('tx_handler_events',0)<4096 or limits.get('dma_device_events',0)<65536:
        raise ValueError('continuous SDK model requires reviewed Host fixture trace budgets')
    cfg['fixture_trace_limits']=limits
    atomic_json(old,cfg)
    atomic_json(root/'TX_CONTINUOUS_DSP_BINDING.json',dict(schema='HELIX_TX_CONTINUOUS_DSP_BINDING_V1',
        parent_recipe=descriptor(parent_recipe),wrapper_review=review,active_vhdl=[descriptor(p)for _,paths in vhdl_groups for p in paths],
        original_upsample_monitor_exports_used=False,actual_profile_registers_inside_dsp=True,
        actual_starvation_export=True,original_arithmetic_and_dsp_fifo_ip_retained=True,
        original_single_grid_fifo_instantiated=False,
        continuous_grid_storage=dict(banks=2,words_per_bank=12180,whole_grid_publication=True,
            rtl=descriptor(root/'source_archive/src/helix_isac/transport/rtl/tx_continuous_grid_buffer.sv')),
        control_path='actual received MAC command -> HSC -> retained original C handler -> symbolic route -> TGP1/TCR1 -> original DSP slaves/TCC1',
        physical_or_rf_qualified=False,full_numeric_or_continuous_not_yet_qualified=True))
    rtl=root/'source_archive/src/helix_isac/transport/rtl'
    sv=[root/'source_archive/tests/rtl/tx_continuous_dsp_path.sv']+[rtl/n for n in ['tx_continuous_grid_buffer.sv','tx_profile_guard.sv','tx_profile_bridge.sv','helix_tx_continuous_owner.sv','tx_continuous_command_port.sv','tx_continuous_control.sv','tx_profiled_owner.sv','tx_register_frontend.sv','tx_register_candidate.sv']]
    actor=root/'source_archive/tests/tx_continuous_dsp_checks.py'
    inputs.extend(descriptor(p)for p in [fixture,*sv,actor,root/'TX72_DSP_INPUT.json',root/'TX_CONTINUOUS_DSP_BINDING.json',root/'TX_CONTINUOUS_DSP_FIXTURE.diff'])
    # Parent inputs pointed to a file just superseded in this new root. Retain
    # the exact finite recipe under its own immutable path, not a stale pin.
    inputs[:]=[descriptor(old)if i['path']==str(old.resolve())else i for i in inputs]
    return fixture,actor,sv,libraries,vhdl_groups,sv_groups


def analyze(root):
    cfg=load(root/'TX_INPUT.json');host=load(root/'HOST_TCC1_QA.json');r=load(root/'work/TX72_FINAL.json');d=load(root/'work/TX_CONTINUOUS_DSP_FINAL.json')
    assert d==dict(grid_words=24360,ofdm_words=30944,dac_words=247552,core_faults=0,frontend_faults=0,legacy_arm=0,epoch=1)
    assert r['rf_admitted']==r['rf_delivered']==24 and r['rf_dropped']==0 and r['grid_lasts']==2
    assert r['hrt_retired']==1 and r['input_fft_beats']==0 and r['lwe_retired']==7+sum(x['kind']=='R'for x in host['io'])
    canonical=b''.join(checked(pin).read_bytes()for pin in cfg['canonical_grids'])
    for name in ['TX_GRID.tsv','TX72_UPLOAD.tsv']:
        rows=[line.split()for line in(root/'work'/name).read_text().splitlines()]
        assert len(rows)==24360 and b''.join(int(row[0],16).to_bytes(8,'little')for row in rows)==canonical
    assert host['status']=='PASS_SAME_SDK_MAC_TCR1_TCC1_FULL_DSP_CONTROL'and host['first_error']is None
    for pin,op,cookie in zip(host['banks'],[4,1,2,4],range(1,5)):
        b=Bank(tuple(int(s,16)for s in checked(pin).read_text().splitlines()))
        b.verify(cookie=cookie,nonce=host['nonce'],epoch=0 if cookie==1 else 1,operation=op,transport_fault=False,profile=0x00026b66003890c8 if op in [1,2]else None,context_epoch=1)
    assert b.stages==(2,2,2,2,2,2)and b.flags&8
    cycles=[int(line.split()[-1])for line in(root/'work/TX_DAC.tsv').read_text().splitlines()]
    assert len(cycles)==247552 and all(b-a==1 for a,b in zip(cycles,cycles[1:])), 'DAC valid hole is not continuous'
    atomic_json(root/'QA.json',dict(status='PASS_SAME_SDK_MAC_TCR1_TCC1_FULL_DSP_TWO_FRAME_CADENCE_MODEL',
        input=descriptor(root/'TX_INPUT.json'),dsp_input=descriptor(root/'TX72_DSP_INPUT.json'),binding=descriptor(root/'TX_CONTINUOUS_DSP_BINDING.json'),
        c=descriptor(root/'DMA0_RTL_C_QA.json'),host=descriptor(root/'HOST_TCC1_QA.json'),rtl=d,ingress=r,
        grid=descriptor(root/'work/TX_GRID.tsv'),ofdm=descriptor(root/'work/TX_OFDM.tsv'),dac=descriptor(root/'work/TX_DAC.tsv'),
        actual_retained_sdk_hsc_mac=True,actual_tgp_dsp_slaves=True,full_dsp_connected=True,two_frame_dac_cadence_qualified=True,
        numerical_qualification_pending=True,long_running_or_physical_or_25ms_qualified=False,physical_or_rf_qualified=False,hardware_accessed=False,rf_operations=0))
