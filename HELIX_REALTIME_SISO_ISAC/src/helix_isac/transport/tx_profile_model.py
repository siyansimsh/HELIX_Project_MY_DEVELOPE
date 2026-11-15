"""Original TX register readback/seal, vendor converter and actual TCC1 owner."""
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_bytes,atomic_json
from .tx_continuous_bank import Bank,BankError

TOKEN=0x00026b66003890c8
WORDS=((0,0x003890c8),(4,0x00026b66),(0x100,0),(0x104,1))


def prepare(root,pins,inputs):
    audit=PROJECT/'results/tx_profile_validation_001/PROFILE_SOURCE_AUDIT_001.json';pins.append(descriptor(audit));binding=load(audit)
    hdl=[]
    for row in binding['compiled_slaves']:
        pins.append(row);target=root/'reference_copy'/Path(row['path']).name;atomic_bytes(target,checked(row).read_bytes());hdl.append(target)
    locator=descriptor(PROJECT/'results/fcg1_host_002/FCG1_REFERENCE_BINDING.json');pins.append(locator)
    converter=load(checked(locator))['converter_receipt']
    cc=load(checked(converter));assert cc['status']=='PASS'and cc['generation_root_guard']and len(cc['simulation_sources'])==1
    pins.extend([converter,cc['simulation_sources'][0],cc['parameters']])
    staged=root/'reference_copy/helix_fft_cfg_cc.v';atomic_bytes(staged,checked(cc['simulation_sources'][0]).read_bytes())
    tool=Path('/home/lab609/Xilinx/Vivado/2022.2');libs=['fifo_generator_v13_2_7','axi_clock_converter_v2_1_26','axi_register_slice_v2_1_27','axi_infrastructure_v1_1_0','generic_baseblocks_v2_1_0','xpm']
    for lib in libs:pins.extend(descriptor(f)for f in sorted((tool/'data/xsim/ip'/lib).rglob('*'))if f.is_file())
    pins.append(descriptor(tool/'data/xsim/xsim.ini'))
    vendor=descriptor(PROJECT/'results/legacy_lifetime_cdc_003/vendor_archive/xpm_cdc.sv');pins.append(vendor)
    copy=root/'reference_copy/xpm_cdc.sv';atomic_bytes(copy,checked(vendor).read_bytes())
    glbl=descriptor(tool/'data/verilog/src/glbl.v');pins.append(glbl);gcopy=root/'reference_copy/glbl.v';atomic_bytes(gcopy,checked(glbl).read_bytes())
    rtl=root/'source_archive/src/helix_isac/transport/rtl';tb=root/'source_archive/tests/rtl'
    sv=[staged,copy,gcopy,*[rtl/n for n in ['tx_profile_guard.sv','tx_profile_bridge.sv','helix_tx_continuous_owner.sv','tx_continuous_command_port.sv','tx_continuous_control.sv','tx_profiled_owner.sv']],tb/'isq_register_bfm.sv',tb/'tx_profile_tb.sv']
    atomic_json(root/'TX_PROFILE_INPUT.json',dict(status='PINNED_TX_ORIGINAL_SLAVES_AND_TCC1_COMPONENT',source_audit=descriptor(audit),converter=converter,slaves=[descriptor(f)for f in hdl],profile_words=WORDS,token=TOKEN,physical_or_rf_qualified=False,full_dsp_connected=False,hardware_accessed=False))
    inputs.append(descriptor(root/'TX_PROFILE_INPUT.json'))
    return hdl,sv,libs


def analyze(root,*,output_root=None):
    work=root/'work';cases=load(work/'TX_PROFILE_CASES.json');banks=load(work/'TX_PROFILE_BANKS.json')
    assert len(cases)==16 and [r['case']for r in cases]==list(range(16))
    expected_faults=[16,4,2,8,1,128,64,32,32,16,0,1,8,1,4,0]
    for row,fault in zip(cases,expected_faults):
        assert row['faults']==fault and row['profile_ready']==(row['case']==10)
        assert row['ups_arm_word']==0
        if row['case']in [1,2,3,4,11,12,13,15]:assert row['writes']==0
    assert len(banks)==14
    result=[]
    for row in banks:
        path=work/row['file'];bank=Bank(tuple(int(s,16)for s in path.read_text().splitlines()))
        args=dict(cookie=row['cookie'],nonce=row['nonce'],epoch=row['epoch'],operation=row['op'],transport_fault=False,profile=TOKEN if row['op']in [1,2]else None)
        rejected=row['label']in ['corrupt_profile_arm','unsealed_arm']
        try:
            disposition=bank.verify(**args);assert not rejected
        except BankError:
            assert rejected;disposition='REJECTED'
        result.append(dict(**row,bank=descriptor(path),disposition=disposition,device_epoch=bank.epoch,bridge_faults=bank.bridge_fault))
    lookup={r['label']:r for r in result}
    assert lookup['normal_arm']['disposition']=='ARM_APPLIED'and lookup['normal_end']['disposition']=='END_APPLIED'
    normal=Bank(tuple(int(s,16)for s in checked(lookup['normal_final']['bank']).read_text().splitlines()));assert normal.stages==(2,2,2,2,2,2)
    for label in ['locked_profile_fault','rf_reset_profile_fault','ctrl_reset_profile_fault','postseal_profile_fault']:assert lookup[label]['disposition']=='FAULT_SNAPSHOT'and lookup[label]['bridge_faults']&4
    atomic_json((output_root or root)/'QA.json',dict(status='PASS_ORIGINAL_TX_PROFILE_READBACK_SEAL_AND_TCC1_COMPOSITION',input=descriptor(root/'TX_PROFILE_INPUT.json'),cases=cases,banks=result,profile_token=TOKEN,instances=16,actual_original_tx_slaves=True,actual_vendor_converter=True,actual_tcc1_owner=True,actual_composed_top=True,profile_token_constructed=False,token_scope='fixed TX digital register contents only, not BOOT/carrier/sample-time/phase identity',full_sdk_or_dsp_continuous_qualified=False,physical_or_rf_qualified=False,hardware_accessed=False,rf_operations=0,new_fft_runs=0))
