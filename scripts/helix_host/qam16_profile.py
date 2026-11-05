"""Explicit versioned 16QAM Host profile; no canonical or live substitution.

Reuse the hash-pinned, exact-golden-gated candidate encoder and the unchanged
production decoder. All-grid gain precedes the original rounding and packing.
"""
from __future__ import annotations

import array
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .common import REPO, MATLAB, SCOPE, checked, descriptor, load, put, require, seal, sealed, sha

PROFILE_ID = 'HELIX_RX72X_16QAM_GRID_GAIN_V1'
CONTRACT = 'HELIX_RX72X_16QAM_PROFILE_CONTRACT_V1'
OLD = REPO/'research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16'
WRAPPER = REPO/'matlab/helix_qam16_profile_generate.m'
PINNED = {
    'catalog': ('experiments/waveform_catalog.json', 'ef6b95b82f0c2ddb18f7f5193fcee04564bcba707336a4a6bffe01530443d892'),
    'canonical_backend': ('matlab/helix_host_backend.m', '7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30'),
    'candidate_backend': ('research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/candidate_001/qam16_candidate_backend.m', 'e61af91483f6f7fb68c735c7ef9066c0b17c111c6e249420096179ce75cf07a0'),
    'template': ('matlab/TX_data/16QAM/N_RE_145_RATE_490/slotFR2_CH1.mat', 'e91189a0174dea0a9d9006147f83f363f18145c87b37cbbf4e51d4e2f54ddcac'),
    'golden_grid_text': ('matlab/TX_data/16QAM/N_RE_145_RATE_490/slotFR2_CH1_7.2x_TX1.txt', '52109b9d465532bfda79bc9a54993bd74650df0fd3eff22914d1ffed4c0830e4'),
    'ssb': ('matlab/TX_data/16QAM/N_RE_145_RATE_490/slotFR2_CH1_SSB_TX1.txt', '2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175'),
}
PHY = dict(modulation='16QAM', n_re=145, subcarrier_spacing_khz=30,
    bandwidth_mode='BW_MODE_LOW', tx_split='SPLIT7_2x', rx_split='SPLIT7_2x',
    code_rate_x1024=490, tbs_bits=43032, tbs_bytes=5379, code_blocks=6,
    ldpc_K=7744, grid_dimensions=[1740,14], active_subcarriers=1740,
    symbols_per_slot=14, expected_rx_bytes=97440, grid_bytes=97440,
    rx_scale=1024, tx_scale=16384, profile_grid_gain=math.sqrt(5)/3,
    rx_format='LE_int16_I0_I1_Q0_Q1', grid_format='LE_int16_I0_I1_Q0_Q1',
    layers=1, rnti=1, ncellid=225,dmrs_re_count=580,ptrs_re_count=905,
    canonical_generation_gate='PASS',candidate_scope='OFFLINE_ONLY_UNQUALIFIED_SSB')
DERIVED = dict(tbs_bits=43032,tbs_bytes=5379,G=87468,BGN=1,C=6,K=7744,
    Zc=352,N=23232,F=544,L=24,Lcb=24,pdsch_re_count=21867,
    nre_per_prb=164,xoverhead=6,rv=0,application_header_bytes=64,
    application_payload_capacity=5315,CRC='24A')
CAPABILITY = dict(host_only=True,live_ready=False,ssb_sync10392='UNQUALIFIED',
    production_catalog_gate='BLOCKED_UNCHANGED',source_scs_khz=240,
    derived_scs_khz=30,low_timing_and_rf='NOT_QUALIFIED')
QUANTIZATION = dict(base_scale=16384,grid_gain_expression='sqrt(5)/3',
    grid_gain=math.sqrt(5)/3,
    order='components * 16384.0 * (sqrt(5)/3), then rounding, then saturation, then int16 packing',
    gain_scope='Entire frequency grid, including PDSCH, DMRS, PTRS and fixed RE; standalone SSB text unchanged',
    rounding='sign(x)*floor(abs(x)+0.5)',saturation=[-32768,32767],
    wire_format='LE_int16_I0_I1_Q0_Q1')


def _absolute(item):
    path=Path(item['path'])
    require(path.is_absolute() and path.is_file() and not path.is_symlink(), 'QAM16_SOURCE_PATH',path)
    require(descriptor(path)==item,'QAM16_SOURCE_HASH',path)
    return path


def source_contract():
    """Read-only preflight. Artifact availability does not mark generation PASS."""
    result={}
    for role,(relative,digest) in PINNED.items():
        path=REPO/relative
        require(path.is_file() and sha(path)==digest,'QAM16_SOURCE_HASH',path)
        result[role]=descriptor(path)
    result['wrapper']=descriptor(WRAPPER)
    result['profile_module']=descriptor(__file__)
    return result


def _request(requested):
    from .profiles import split
    require(requested['profile']==PROFILE_ID,'QAM16_EXPLICIT_PROFILE_REQUIRED',requested['profile'])
    require(requested['modulation']=='16QAM' and requested['n_re']==145 and
            split(requested['tx_split'])==split(requested['rx_split'])=='SPLIT7_2x',
            'QAM16_PROFILE_REQUEST',requested)


def _invoke(root,phase,backend_job,pins,generator,profile_contract=None):
    root=Path(root).resolve();logs=root/'logs';logs.mkdir(exist_ok=True)
    backend_path=logs/(phase+'_backend_job.json')
    put(backend_path,dict(contract='HELIX_HOST_JOB_V1',**backend_job))
    envelope=dict(contract='HELIX_QAM16_GENERATION_JOB_V1',profile_id=PROFILE_ID,
        execution_authorized=False,live_ready=False,source_identities=pins,
        generator=descriptor(generator),backend_job=descriptor(backend_path),
        profile_contract=profile_contract)
    path=logs/(phase+'_job.json');put(path,envelope)
    quote=lambda value:str(value).replace("'","''")
    expression=f"addpath('{quote(REPO/'matlab')}'); helix_qam16_profile_generate('{quote(path)}');"
    argv=[MATLAB,'-batch',expression]
    env=os.environ.copy();env['MATLAB_PREFDIR']=str(root/'matlab_preferences')
    Path(env['MATLAB_PREFDIR']).mkdir(exist_ok=True)
    put(logs/(phase+'_command.json'),dict(argv=argv,hardware_accessed=False,
        source_identities=pins,operation=backend_job['operation'],decoder_executed=False))
    with (logs/(phase+'.stdout')).open('x') as out,(logs/(phase+'.stderr')).open('x') as err:
        process=subprocess.Popen(argv,cwd=root,env=env,stdout=out,stderr=err)
        try:code=process.wait()
        except BaseException:
            process.terminate();process.wait();raise
    put(logs/(phase+'_exit.json'),dict(pid=process.pid,exit_code=code,hardware_accessed=False))
    require(code==0,'QAM16_GENERATION_FAILED',logs)
    for item in pins.values():_absolute(item)


def prepare_profile(root,requested):
    """Fresh exact-golden resolve via the pinned candidate, not legacy resolver."""
    _request(requested);root=Path(root).resolve();pins=source_contract()
    profile=root/'profile';profile.mkdir()
    provenance=root/'provenance';provenance.mkdir()
    generator_dir=provenance/'qam16_generator';generator_dir.mkdir()
    generator=generator_dir/'qam16_candidate_backend.m'
    shutil.copyfile(_absolute(pins['candidate_backend']),generator)
    for role,name in [('catalog','waveform_catalog.json'),('ssb','ssb.txt'),('golden_grid_text','tx_artifact.txt')]:
        shutil.copyfile(_absolute(pins[role]),provenance/name)
    _invoke(root,'qam16_resolve',dict(operation='resolve',
        template_mat=pins['template']['path'],public_source_mat=pins['template']['path'],
        modulation='16QAM',n_re=145,scs=30,rate=490,tx_split='SPLIT7_2x',
        rx_split='SPLIT7_2x',golden_grid_text=pins['golden_grid_text']['path'],output=str(profile)),pins,generator)
    q=load(profile/'phy_contract.json');derived=load(profile/'DERIVATION.json')
    require(all(q.get(k)==v for k,v in PHY.items()),'QAM16_PHY_CONFLICT',q)
    require(all(derived.get(k)==v for k,v in DERIVED.items()),'QAM16_DERIVATION_CONFLICT',derived)
    artifacts={name:descriptor(profile/name) for name in
        ('public_phy.mat','ptrs.mat','tx_model.mat','canonical.tb','canonical_waveform.bin','phy_contract.json','DERIVATION.json')}
    contract=dict(contract=CONTRACT,profile_id=PROFILE_ID,scope=SCOPE,phy=q,
        derived_phy=derived,quantization=QUANTIZATION,source_identities=pins,
        generator=descriptor(generator),artifacts=artifacts,
        exact_golden_gate=dict(status='PASS_EXACT_ORIGINAL_PINNED_TEXT',components=48720,
            golden_text=pins['golden_grid_text'],binary=artifacts['canonical_waveform.bin']),
        capability=CAPABILITY,
        execution_authorized=False,reference_use='POST_DECODE_ONLY')
    target=profile/'PROFILE_CONTRACT.json';put(target,contract);seal(target)
    c=load(pins['catalog']['path']);preset=c['host_operations']['presets']['exact4900_bwlow']
    canonical=load(REPO/preset['canonical_profile'])
    relative={name:descriptor(profile/name,root) for name in (*artifacts,'PROFILE_CONTRACT.json')}
    relative.update({name:descriptor(provenance/name,root) for name in ('ssb.txt','tx_artifact.txt')})
    resolved=dict(profile_id=PROFILE_ID,profile_contract=descriptor(target),phy=q,
        rf=canonical['rf'],baseline=False,artifacts=relative,
        source_identities=pins,backend_identities={
            str((REPO/PINNED['canonical_backend'][0]).relative_to(REPO)):PINNED['canonical_backend'][1],
            str(WRAPPER.relative_to(REPO)):sha(WRAPPER),str(Path(__file__).resolve().relative_to(REPO)):sha(__file__)},
        tx_contract=dict(split='SPLIT7_2x',format=q['grid_format'],scale=16384,
            profile_grid_gain=math.sqrt(5)/3,quantization=QUANTIZATION,
            artifact=pins['golden_grid_text'],generated_grid_scale_applies_only_to='SPLIT7_2x'),
        rx_contract=dict(split='SPLIT7_2x',format=q['rx_format'],scale=1024,expected_bytes=97440),
        hardware_identity=dict(current_session=None,current_boot=None),
        transport_contract=dict(expected_bytes=97440,mss=8192,expected_datagrams=12,
            expected_fragment_shape=[8192]*11+[7328]),
        capability=dict(encoding='EXPLICIT_GAIN_HOST_ONLY',decoder='UNCHANGED_PRODUCTION_RX72X_HOST',
            offline_status='GENERATION_CONTRACT_PASS_DECODE_PENDING',live_scope=None,
            live_ready=False,synchronization='UNQUALIFIED_SSB_PRIMING_TIMING'),
        recipe=dict(id=PROFILE_ID,schedule='offline finite list; no qualified live acquisition recipe',
            runtime_ssb_sync=None,completion_barrier=None,priming_rx_enabled=False,
            priming_capture=None,priming_assembler_eligible=False),
        live_prerequisites=['Separate LOW timing/SSB/priming/amplitude qualification',
            'Separate finite acquisition integration and explicit new live authority'],
        catalog=descriptor(provenance/'waveform_catalog.json',root))
    validate_resolved(resolved,root)
    return resolved


def validate_resolved(resolved,root=None):
    """Validate archived or plan resolved data; absolute pins work without root."""
    require(resolved.get('profile_id')==PROFILE_ID and resolved.get('baseline') is False,
        'QAM16_PROFILE_ID',resolved.get('profile_id'))
    path=_absolute(resolved['profile_contract']);contract=sealed(path)
    require(contract['contract']==CONTRACT and contract['profile_id']==PROFILE_ID,
        'QAM16_PROFILE_CONTRACT',path)
    q=resolved['phy'];require(q==contract['phy'] and all(q.get(k)==v for k,v in PHY.items()),
        'QAM16_PHY_CONFLICT',q)
    require(contract['quantization']==QUANTIZATION,'QAM16_QUANTIZATION_CONFLICT',path)
    require(all(contract['derived_phy'].get(k)==v for k,v in DERIVED.items()),
        'QAM16_DERIVATION_CONFLICT',path)
    require(contract['capability']==CAPABILITY and
        contract['execution_authorized'] is False and resolved['capability']['live_ready'] is False and
        resolved['capability']['live_scope'] is None and resolved['recipe']['runtime_ssb_sync'] is None,
        'QAM16_QUALIFICATION_CONFLICT',path)
    require(resolved['rf']['center_frequency_mhz']==4900,'QAM16_RF_DECLARATION',resolved['rf'])
    for role,(relative,digest) in PINNED.items():
        item=contract['source_identities'][role]
        require(item['path']==str(REPO/relative) and item['sha256']==digest,'QAM16_SOURCE_CONFLICT',role)
    require(contract['source_identities']==resolved['source_identities'],'QAM16_SOURCE_CONFLICT',path)
    require(contract['source_identities']['wrapper']==descriptor(WRAPPER) and
        contract['source_identities']['profile_module']==descriptor(__file__),
        'QAM16_PROFILE_IMPLEMENTATION_CHANGED',path)
    for item in contract['source_identities'].values():_absolute(item)
    generator=_absolute(contract['generator'])
    require(sha(generator)==PINNED['candidate_backend'][1],'QAM16_GENERATOR_HASH',generator)
    for item in contract['artifacts'].values():_absolute(item)
    require(load(contract['artifacts']['phy_contract.json']['path'])==q,'QAM16_PHY_CONFLICT',path)
    require(load(contract['artifacts']['DERIVATION.json']['path'])==contract['derived_phy'],
        'QAM16_DERIVATION_CONFLICT',path)
    gate=contract['exact_golden_gate']
    require(gate['status']=='PASS_EXACT_ORIGINAL_PINNED_TEXT' and gate['components']==48720 and
        gate['golden_text']==contract['source_identities']['golden_grid_text'] and
        gate['binary']==contract['artifacts']['canonical_waveform.bin'],'QAM16_GOLDEN_GATE',path)
    values=array.array('h',[int(value) for value in _absolute(gate['golden_text']).read_text().split()])
    if sys.byteorder!='little':values.byteswap()
    require(len(values)==48720 and values.tobytes()==_absolute(gate['binary']).read_bytes(),
        'QAM16_GOLDEN_MISMATCH',path)
    if root is not None:
        for item in resolved['artifacts'].values():checked(root,item)
        require(checked(root,resolved['artifacts']['PROFILE_CONTRACT.json'])==path,
            'QAM16_PROFILE_ASSOCIATION',path)
    return contract


def prepare_waveforms(root,inputs,output):
    """Generate each new TB using the already sealed explicit profile."""
    root=Path(root).resolve();output=Path(output).resolve()
    contract_path=root/'profile/PROFILE_CONTRACT.json';contract=sealed(contract_path)
    require(contract['contract']==CONTRACT,'QAM16_PROFILE_CONTRACT',contract_path)
    # Recheck the entire sealed generator contract even for a direct caller.
    validate_resolved(dict(profile_id=PROFILE_ID,baseline=False,phy=contract['phy'],
        profile_contract=descriptor(contract_path),source_identities=contract['source_identities'],
        rf=dict(center_frequency_mhz=4900),capability=dict(live_ready=False,live_scope=None),
        recipe=dict(runtime_ssb_sync=None)))
    require(not output.exists() or (output.is_dir() and not any(output.iterdir())),
        'REFUSE_OVERWRITE',output)
    output.mkdir(exist_ok=True)
    for item in inputs:
        require(Path(item['path']).stat().st_size==contract['phy']['tbs_bytes'],
            'QAM16_TB_SIZE',item['path'])
    require(1<=len(inputs)<=4096,'QAM16_WAVEFORM_COUNT',len(inputs))
    _invoke(root,'qam16_prepare',dict(operation='prepare',profile_dir=str(root/'profile'),
        inputs=inputs,output=str(output)),contract['source_identities'],
        _absolute(contract['generator']),descriptor(contract_path))
    result=load(output/'waveforms.json');require(len(result['items'])==len(inputs),'QAM16_WAVEFORM_COUNT',output)
    for i,item in enumerate(result['items']):
        require(item['index']==i,'QAM16_WAVEFORM_IDENTITY',item)
        checked(output,item,contract['phy']['grid_bytes'])
    return result


def validate_plan_profile(plan,path):
    _request(plan['requested'])
    require(plan.get('execution_authorized') is False,'QAM16_EXECUTION_AUTHORITY',path)
    return validate_resolved(plan['resolved'],Path(path).resolve().parent)
