"""Pinned canonical SSB/grid -> original IFFT -> actual P3 upsampler (offline)."""
from pathlib import Path
import difflib,re
import numpy as np
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_bytes,atomic_json
from .fft_numeric import pack_pairs,unpack_grid

STAGE=PROJECT/'results/tx_chain_validation_001'
P3=REPO/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001'
LIBRARIES=['helix_txref','xbip_utils_v3_0_10','axi_utils_v2_0_6','fir_compiler_v7_2_18','fifo_generator_v13_2_7','axis_infrastructure_v1_1_0','axis_data_fifo_v2_0_9','unisims_ver','unimacro_ver','secureip','xpm']

def copy_reference(root,origin,pins):
    pin=descriptor(origin);pins.append(pin);target=root/'reference_copy'/origin.relative_to(REPO)
    atomic_bytes(target,checked(pin).read_bytes());return target

def prepare(root,pins,inputs,case=0):
    assert case in range(11)
    from .lbm_rtl_model import add_ip
    job_path=PROJECT/'results/rolling_runtime_https_001/encoder/ENCODE_JOB_000.json'
    from ..communication.encoder_session import validate_encoded_job
    job=validate_encoded_job(job_path);wave=job['job']['waveforms'][0];raw=checked(wave).read_bytes();assert len(raw)==97440
    cfg=load(checked(job['worker_config']));phy=load(Path(cfg['profile_dir'])/'phy_contract.json')
    assert (phy['active_subcarriers'],phy['symbols_per_slot'],phy['subcarrier_spacing_khz'],phy['tx_scale'])==(1740,14,30,16384)
    resources=STAGE/'profile_resources';summary=load(resources/'RESOURCE_PROFILE.json');assert (summary['pdsch_count'],summary['dmrs_count'],summary['ptrs_count'])==(21867,580,905)
    pins.extend([descriptor(job_path),job['worker_config'],wave,descriptor(resources/'RECEIPT.json'),descriptor(resources/'RESOURCE_PROFILE.json'),*cfg['profile_artifacts']])
    # Preserve saved canonical values. No encoder, modulator substitute, or
    # observed-output-dependent data selection is used to build these inputs.
    second_path=PROJECT/'results/rolling_runtime_https_001/encoder/ENCODE_JOB_001.json'
    second=validate_encoded_job(second_path);wave2=second['job']['waveforms'][0];raw2=checked(wave2).read_bytes()
    assert len(raw2)==97440 and raw2!=raw
    assert load(checked(second['worker_config']))['profile_artifacts']==cfg['profile_artifacts']
    pins.extend([descriptor(second_path),second['worker_config'],wave2])
    expected_grids=[wave,wave2]
    if case==10:
        targets=[]
        for ordinal,(content,i,q) in enumerate([(raw,-321,4321),(raw2,1234,-2345)]):
            changed=np.frombuffer(content,dtype='<i2').copy().reshape(-1,4);changed[-1,1]=i;changed[-1,3]=q;content=changed.tobytes()
            target=root/f'SYNTHETIC_TAIL_GRID_{ordinal}.bin';atomic_bytes(target,content);targets.append((content,descriptor(target)))
        raw,raw2=targets[0][0],targets[1][0];expected_grids=[v[1] for v in targets];inputs.extend(expected_grids)
    words=np.frombuffer(raw,dtype='<i2').reshape(-1,4);reals=words[:,:2].reshape(-1);imags=words[:,2:].reshape(-1)
    index={}
    for name in ['pdsch','dmrs','ptrs']:
        pin=descriptor(resources/(name+'_indices.u32'));pins.append(pin);index[name]=np.frombuffer(checked(pin).read_bytes(),dtype='<u4').astype(np.int64)-1
    assert len(set(np.concatenate(list(index.values()))))==sum(map(len,index.values()))
    assert np.array_equal(index['pdsch'][-2:],np.array([24358,24359]))
    ssb_indices=np.array([s*1740+k for s in range(8,12) for k in range(744,996)])
    assert set(ssb_indices).isdisjoint(np.concatenate(list(index.values())))
    ssb=load(PROJECT/'results/ssb_upload_validation_001/CONTRACT_AUDIT.json')['canonical_binary'];ssb_raw=checked(ssb).read_bytes();assert len(ssb_raw)==4032;pins.append(ssb)
    from .lbm_samples import profile,pairs
    selected=b''.join(pairs(ssb_raw,profile(4032)));expected_ssb=pack_pairs(reals[ssb_indices],imags[ssb_indices])
    legacy_different=int(np.count_nonzero(np.frombuffer(selected,dtype='<i2').reshape(-1,4)!=np.frombuffer(expected_ssb,dtype='<i2').reshape(-1,4)))
    # SSB data must belong to this canonical TX batch. The older saved SSB
    # is retained as a different input, never silently treated as identical.
    legacy_ssb=ssb
    ssb_raw=np.column_stack((reals[ssb_indices].reshape(-1,8)[:,::-1],imags[ssb_indices].reshape(-1,8)[:,::-1])).astype('<i2').tobytes()
    assert b''.join(pairs(ssb_raw,profile(4032)))==expected_ssb
    second_words=np.frombuffer(raw2,dtype='<i2').reshape(-1,4);r2=second_words[:,:2].reshape(-1);i2=second_words[:,2:].reshape(-1)
    assert pack_pairs(r2[ssb_indices],i2[ssb_indices])==expected_ssb
    pdsch=b''.join(pack_pairs(np.r_[r[index['pdsch']],0],np.r_[i[index['pdsch']],0]) for r,i in [(reals,imags),(r2,i2)])
    atomic_bytes(root/'PDSCH_INPUT.bin',pdsch);atomic_bytes(root/'SSB_INPUT.bin',ssb_raw);atomic_bytes(root/'EXPECTED_GRID.bin',raw+raw2)
    for name,content,width in [('PDSCH_INPUT',pdsch,8),('SSB_INPUT',ssb_raw,32)]:
        lines=[f'{int.from_bytes(content[i:i+width],"little"):0{width*2}x}' for i in range(0,len(content),width)]
        if case==10 and name=='PDSCH_INPUT':
            for ordinal in [10933,21867]:lines[ordinal]='xxxx'+lines[ordinal][4:8]+'xxxx'+lines[ordinal][12:16]
        atomic_bytes(root/'work'/(name+'.hex'),('\n'.join(lines)+'\n').encode())
    # Follow the historical compilation order, using clean uninstrumented
    # reference sources. Never reuse TEXTIO observers with historical paths.
    prj=P3/'tests/integrated_S3/project/tx_prefix.sim/sim_1/behav/xsim/prefix_tb_vhdl.prj';pins.append(descriptor(prj));ref_base=REPO/'fpga/IP_REPO/5G_TESTBED/OFDM_MOD_5G_IP/src'
    names=re.findall(r'"[^"\n]*/inputs/rtl/([^"/]+\.vhd)"',prj.read_text());vhdl=[]
    final_pin=descriptor(P3/'receipts/ACTUAL_FINAL_SYNTHESIS_SOURCE.json');pins.append(final_pin);final=load(checked(final_pin))
    for name in names:
        origin=ref_base/name
        if name in ['TxUpsampleIFS_top.vhd','TxUpsampleIFS_top_wrp.vhd','TxUpsampleIFS_AXI_LITE.vhd','vt_single_sync.vhd']:
            origin=P3/'src'/name;assert descriptor(origin)['sha256']==final[str(origin)]
        if name=='OFDM_mod_top_wrp.vhd':
            origin=P3/'tests/integrated_S3/inputs/rtl'/name
            base=(ref_base/name).read_text();text=origin.read_text();assert text==base.replace('Port (  clk : in std_logic;','Port (  clk : in std_logic;\n        sendPacketIn : in std_logic;').replace('Port map(   clk => aclk,',"Port map(   clk => aclk,\n            sendPacketIn => '0',")
            pins.append(descriptor(ref_base/name))
        target=copy_reference(root,origin,pins)
        if name=='TxUpsampleIFS_top.vhd':
            original=target.read_text();extra_import='use STD.TEXTIO.ALL;\nuse IEEE.STD_LOGIC_TEXTIO.ALL;\n'
            observer='''
-- HELIX passive simulation observer; relative outputs in fresh results workdir.
helix_fir_observer: process(clk)
 file fi: text open write_mode is "TX_FIR_INPUT.tsv";
 file fo: text open write_mode is "TX_FIR_OUTPUT.tsv";
 variable l: line;
begin
 if rising_edge(clk) and rstn='1' then
  if b1_validL='1' and b1_ready1='1' and b1_ready2='1' then
   hwrite(l,b1_dataL_re);write(l,string'(" "));hwrite(l,b1_dataL_im);writeline(fi,l);
  end if;
  if b2_valid_re='1' then
   hwrite(l,b2_data_re);write(l,string'(" "));hwrite(l,b2_data_im);writeline(fo,l);
  end if;
 end if;
end process;
'''
            assert '<=' not in observer and 'TX_FIR_' not in original
            observed=original.replace('use IEEE.NUMERIC_STD.ALL;','use IEEE.NUMERIC_STD.ALL;\n'+extra_import)
            offset=observed.lower().rindex('end behavioral;');observed=observed[:offset]+observer+observed[offset:]
            assert observed.replace(observer,'').replace('\n'+extra_import,'')==original
            target=root/'TxUpsampleIFS_top_observed.vhd';atomic_bytes(target,observed.encode())
            atomic_json(root/'P3_PASSIVE_OBSERVER.json',dict(original=descriptor(origin),observed=descriptor(target),only_additions='two TEXTIO imports and read-only rising-edge process with relative output files',functional_source_exact=True,drives_dut_signals=False))
        vhdl.append(target)
    assert names and len(names)==len(set(names))
    # Actual saved 2022.2 generated models; not regenerated and not DCP-opened.
    gen=P3/'tests/integrated_S3/generated';sv=[]
    vhdl.insert(0,copy_reference(root,gen/'FIR_UPSAMPLE_X8/sim/FIR_UPSAMPLE_X8.vhd',pins))
    coeff=copy_reference(root,gen/'FIR_UPSAMPLE_X8/FIR_UPSAMPLE_X8.mif',pins);atomic_bytes(root/'work/FIR_UPSAMPLE_X8.mif',coeff.read_bytes())
    for name in ['TxFIFOin','OFDMmod_OutFIFO','FIFO_postFFT','FIFO_CP','FIFO_preFFT','axis_data_fifo_0']:
        sv.append(copy_reference(root,gen/name/'sim'/(name+'.v'),pins))
    for name in ['tx_buffer_top.v','p3_event_bridge.sv']:
        origin=P3/'src'/name;assert descriptor(origin)['sha256']==final[str(origin)];sv.append(copy_reference(root,origin,pins))
    grid=REPO/'fpga/IP_REPO/5G_TESTBED/txBuildGrid_wrp_v2_5G_IP/src';gcore=grid/'txBuildGrid_0/ip/hdl/vhdl'
    for f in sorted(gcore.glob('*.vhd'),key=lambda x:(x.name=='txBuildGrid.vhd',x.name)):vhdl.append(copy_reference(root,f,pins))
    origin=grid/'txBuildGrid_wrp.vhd';copy=copy_reference(root,origin,pins);text=copy.read_text();assert text.count('txBuildGrid_0')==2
    target=root/'txBuildGrid_wrp_binding.vhd';atomic_bytes(target,text.replace('txBuildGrid_0','txBuildGrid').encode());vhdl.append(target)
    diff=root/'GRID_BINDING.diff';atomic_bytes(diff,''.join(difflib.unified_diff(text.splitlines(True),target.read_text().splitlines(True))).encode())
    for lib in LIBRARIES[1:]:
        folder=Path('/home/lab609/Xilinx/Vivado/2022.2/data/xsim/ip')/lib
        if folder.is_dir():pins.extend(descriptor(f) for f in folder.rglob('*') if f.is_file())
    default_sv=[];default_vhdl=[];libraries=list(LIBRARIES);add_ip(root,pins,default_sv,default_vhdl,libraries)
    archive=root/'source_archive';default_sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['lbm_sample_formatter.sv','helix_lbm_sample_path.sv'])
    default_sv.extend([archive/'src/helix_isac/transport/rtl/helix_tx_grid_frontend.sv',archive/'src/helix_isac/transport/rtl/helix_p3_grid_admission.sv',archive/'tests/rtl/tx_chain_tb.sv'])
    atomic_bytes(root/'work/TX_CASE.hex',f'{case:08x}\n'.encode())
    glbl=Path('/home/lab609/Xilinx/Vivado/2022.2/data/verilog/src/glbl.v')
    pins.append(descriptor(glbl));default_sv.append(glbl)
    binding=dict(schema='HELIX_TX_REFERENCE_CHAIN_INPUT_V1',case=case,grid_only=bool(case),encoded_job=descriptor(job_path),canonical_grid=wave,canonical_grids=[wave,wave2],expected_grids=expected_grids,synthetic_tail_markers=case==10,unused_pdsch_padding_lanes_x=case==10,encoded_jobs=[descriptor(job_path),descriptor(second_path)],ssb=descriptor(root/'SSB_INPUT.bin'),legacy_ssb=legacy_ssb,legacy_ssb_different_shorts=legacy_different,pdsch=descriptor(root/'PDSCH_INPUT.bin'),resource_profile=descriptor(resources/'RESOURCE_PROFILE.json'),ssb_source_matches_saved_grid=True,pdsch_complex_elements=21867,pdsch_padding_elements=1,pdsch_words=10934,pdsch_total_words=len(pdsch)//8,ssb_bytes=4032,ssb_elements=1008,slots=2,grid_words_per_slot=12180,ofdm_complex_per_slot=30944,ofdm_words_per_slot=15472,dac_words_per_slot=123776,cp_lengths=[400]+[144]*13,tx_fft_output_shift=7,bw_low=1,grid_binding_patch=descriptor(diff),static_routes_not_vendor_crossbar=True,dma_input_is_testbench_not_sdk=True,physical_or_rf_qualified=False,encoder_rerun=False,decoder_runs=0,crc_evaluations=0)
    atomic_json(root/'TX_INPUT.json',binding)
    inputs.extend(descriptor(f) for f in [root/'PDSCH_INPUT.bin',root/'SSB_INPUT.bin',root/'EXPECTED_GRID.bin',root/'work/PDSCH_INPUT.hex',root/'work/SSB_INPUT.hex',root/'work/TX_CASE.hex',root/'work/FIR_UPSAMPLE_X8.mif',root/'TX_INPUT.json',root/'P3_PASSIVE_OBSERVER.json',diff,*vhdl,*sv])
    return default_vhdl,default_sv,libraries,[('helix_txref',vhdl)],[('helix_txref',sv)]

def analyze(root):
    cfg=load(root/'TX_INPUT.json');q=load(root/'work/TX_FINAL.json');case=cfg['case']
    def rows(name):return [line.split() for line in (root/'work'/name).read_text().splitlines()]
    def raw(name):return b''.join(int(row[0],16).to_bytes(8,'little') for row in rows(name))
    if case in [2,3,4,5,7,8,9]:
        assert q['guard_frames']==0 and q['ofdm_words']==q['dac_words']==0 and q['p3_fault']==0
        assert q['grid_faults']==(4 if case in [4,9] else 8 if case in [7,8] else 1)
        atomic_json(root/'QA.json',dict(status='PASS_GRID_FRONTEND_FAIL_CLOSED_DEVICE_MODEL',case=case,rtl=q,input=descriptor(root/'TX_INPUT.json'),actual_sdk_in_this_run=False,new_fft_runs=0,new_crc_evaluations=0,hardware_accessed=False,physical_or_rf_qualified=False))
        return
    grid=raw('TX_GRID.tsv');expected=b''.join(checked(pin).read_bytes() for pin in cfg['expected_grids']);assert grid==expected,'canonical grid mismatch'
    assert q['grid_words']==24360 and q['ssb_pairs']==1008 and q['ssb_frames']==2 and q['sample_faults']==q['grid_faults']==0 and q['guard_frames']==2
    source=checked(cfg['pdsch']).read_bytes();pdsch_rows=rows('TX_PDSCH.tsv');assert len(pdsch_rows)==21868
    assert [i for i,x in enumerate(pdsch_rows) if int(x[1],16)]==[10933,21867]
    for ordinal,row in enumerate(pdsch_rows):
        want=source[ordinal*8:(ordinal+1)*8]
        if int(row[1],16):assert int(row[0][12:16],16).to_bytes(2,'little')==want[:2] and int(row[0][4:8],16).to_bytes(2,'little')==want[4:6]
        else:assert int(row[0],16).to_bytes(8,'little')==want
    r=rows('TX_GRID.tsv');assert len(r)==24360 and all(int(x[1],16)==255 for x in r) and [i for i,x in enumerate(r) if int(x[2],16)]==[12179,24359]
    if case==0:
        assert q['ofdm_words']==30944 and q['dac_words']==247552 and q['p3_fault']==0
        assert q['p3_status']>>24==0xd3 and q['p3_status']&0xffff==0x2222
        r=rows('TX_OFDM.tsv');assert len(r)==30944 and all(int(x[1],16)==255 for x in r) and [i for i,x in enumerate(r) if int(x[2],16)]==[15471,30943]
    else:assert q['ofdm_words']==q['dac_words']==0
    atomic_json(root/'QA.json',dict(status='PASS_TWO_SYNTHETIC_UNIQUE_TAIL_GRIDS_UNUSED_LANES_X' if case==10 else 'PASS_TWO_DISTINCT_CANONICAL_GRIDS_FRONTEND_DEVICE_MODEL' if case else 'PASS_TWO_DISTINCT_CANONICAL_GRIDS_ORIGINAL_IFFT_P3_UPSAMPLE_DEVICE_MODEL',case=case,rtl=q,input=descriptor(root/'TX_INPUT.json'),grid=descriptor(root/'work/TX_GRID.tsv'),ofdm=descriptor(root/'work/TX_OFDM.tsv'),dac=descriptor(root/'work/TX_DAC.tsv'),actual_pinned_p3_upsampler_functional_source=True,passive_observer=descriptor(root/'P3_PASSIVE_OBSERVER.json'),actual_sdk_in_this_run=False,static_selected_routes=True,physical_or_rf_qualified=False,hardware_accessed=False,rf_operations=0,new_crc_evaluations=0))
