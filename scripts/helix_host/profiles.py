"""One resolver over the repository waveform catalog, never a radio object."""
from __future__ import annotations
import shutil
import sys
from pathlib import Path
from .common import *

CATALOG = REPO / 'experiments/waveform_catalog.json'
sys.path.insert(0, str(REPO/'experiments'))
from build_waveform_catalog import helix_rx6_model

SPLITS = {'7.2x':'SPLIT7_2x', '7.2':'SPLIT7_2', '7.3':'SPLIT7_3', '6':'SPLIT6', '8':'SPLIT8'}

def split(value):
    if value in SPLITS.values(): return value
    require(value in SPLITS, 'UNKNOWN_SPLIT', value)
    return SPLITS[value]

def catalog(): return load(CATALOG)

def candidates():
    c = catalog(); out=[]
    for p in c['profiles']:
        if p.get('code_rate_x1024') != 490 or not p.get('normal_mat_reference'): continue
        out.append(dict(modulation=p['modulation'], n_re=p['n_re'],
            waveform='catalog normal artifact',
            acquisition='only baseline 1+1 has scoped live evidence; new approvals always required',
            decoder='RX7.2x parameterized; RX6 existing offline analyzer',
            offline_validation=c['host_operations'].get('offline_checks',{}).get(f"{p['modulation']}/n{p['n_re']}", {'status':'NOT_TESTED','reason':'catalog artifact presence is not decode or live proof'}),
            live_scope=c['host_operations']['presets']['exact4900_bwlow']['live_scope'] if p['modulation']=='QPSK' and p['n_re']==145 else None,
            experimental_reason=None if p['modulation']=='QPSK' and p['n_re']==145 else 'LOW public PHY derived from HIGH source; RF timing/SSB/priming not qualified'))
    return dict(presets=c['host_operations']['presets'], candidates=out, backends=c['host_operations']['backends'])

def source_path(desc):
    p = REPO/desc['path']
    require(p.is_file() and sha(p)==desc['sha256'], 'CATALOG_HASH', p)
    return p.resolve()

def prepare_profile(root, requested):
    c=catalog(); presets=c['host_operations']['presets']
    require(requested['profile'] in presets, 'UNKNOWN_PROFILE', requested['profile'])
    preset=presets[requested['profile']]
    mod=requested['modulation'].upper(); n=requested['n_re']
    tx=split(requested['tx_split']); rx=split(requested['rx_split'])
    matches=[p for p in c['profiles'] if p['modulation']==mod and p['n_re']==n and p.get('code_rate_x1024')==preset['code_rate_x1024'] and p.get('normal_mat_reference')]
    require(len(matches)==1,'PROFILE_ARTIFACT_UNAVAILABLE',f'{mod}/n{n}: need one catalog normal MAT, SSB and TX grid; no silent substitution')
    p=matches[0]; template=source_path(p['normal_mat_reference']); ssb=source_path(p['normal_ssb'])
    cells=[x for x in c['cells'] if x['modulation']==mod and x['n_re']==n and x.get('code_rate_x1024')==490 and x['tx_split']==tx and x.get('tx_waveform')]
    require(len(cells)==1, 'TX_ARTIFACT_UNAVAILABLE',f'{mod}/n{n}/{tx}')
    tx_artifact=source_path(cells[0]['tx_waveform'])
    grids=[x for x in c['cells'] if x['modulation']==mod and x['n_re']==n and x.get('code_rate_x1024')==490 and x['tx_split']=='SPLIT7_2x' and x.get('tx_waveform')]
    require(len(grids)==1,'GRID_TEMPLATE_UNAVAILABLE',f'{mod}/n{n}')
    grid_text=source_path(grids[0]['tx_waveform'])
    baseline=all((mod==preset['baseline']['modulation'], n==preset['baseline']['n_re'],tx==preset['baseline']['tx_split'],rx==preset['baseline']['rx_split']))
    canonical=load(REPO/preset['canonical_profile'])
    public=template
    if mod=='QPSK' and n==145:
        a=canonical['artifacts']['mat_reference'];public=(REPO/preset['canonical_profile']).parent/a['path']
        require(sha(public)==a['sha256'],'PUBLIC_PHY_HASH',public)
    profile_dir=root/'profile'; profile_dir.mkdir()
    matlab(dict(operation='resolve', template_mat=str(template),public_source_mat=str(public.resolve()),
        modulation=mod,n_re=n,scs=preset['subcarrier_spacing_khz'],rate=preset['code_rate_x1024'],
        tx_split=tx,rx_split=rx,golden_grid_text=str(grid_text),output=str(profile_dir)),root,'resolve')
    phy=load(profile_dir/'phy_contract.json');host=helix_rx6_model(mod,n,490)
    require((phy['tbs_bits'],phy['code_blocks'],phy['ldpc_K'])==(host['transport_block_bits'],host['ldpc_c'],host['ldpc_k']), 'DERIVATION_CONFLICT','MATLAB nrTBS/nrDLSCHInfo differs from existing Host parity model')
    require(rx in ('SPLIT7_2x','SPLIT6'), 'RX_CONTRACT_UNSUPPORTED', c['host_operations']['backends'][rx]['support'])
    if baseline:
        require(phy['expected_rx_bytes']==canonical['rx_grid_contract']['expected_bytes'],'DERIVATION_CONFLICT','canonical byte contract')
        require(sha(profile_dir/'canonical_waveform.bin')=='b16cfc06ad881b0ca3d8a4b3dcbd8dbd6c8c3afc1950669bb4297bd0e443e29b','PRIMING_IDENTITY','canonical waveform changed')
    mss=8192;size=phy['expected_rx_bytes'];full,tail=divmod(size,mss)
    shape=[mss]*full+([tail] if tail else [])
    artifacts={name:descriptor(profile_dir/name,root) for name in ('public_phy.mat','ptrs.mat','tx_model.mat','canonical.tb','canonical_waveform.bin','phy_contract.json')}
    (root/'provenance').mkdir();shutil.copyfile(CATALOG,root/'provenance/waveform_catalog.json')
    for key,path in [('ssb.txt',ssb),('tx_artifact.txt',tx_artifact)]:
        shutil.copyfile(path,root/'provenance'/key);artifacts[key]=descriptor(root/'provenance'/key,root)
    identities={str(path.relative_to(REPO)):sha(path) for path in [REPO/'matlab/helix_host_backend.m',REPO/'matlab/analyze_runner_split7_2x.m',REPO/'matlab/p0_decode_rx7_2x.m',REPO/'scripts/helix_p0_protocol.py']}
    return dict(phy=phy,rf=canonical['rf'],baseline=baseline,
        tx_contract=dict(split=tx,format='LE_int16_I0_I1_Q0_Q1' if tx=='SPLIT7_2x' else 'catalog int16 text artifact; split-specific LOW timing/packing not qualified',
            scale=16384 if tx=='SPLIT7_2x' else None,artifact=descriptor(tx_artifact),
            generated_grid_scale_applies_only_to='SPLIT7_2x'),
        rx_contract=dict(split=rx,format=phy['rx_format'],scale=phy['rx_scale'] or None,expected_bytes=phy['expected_rx_bytes']),
        hardware_identity=dict(historical_evidence_root=preset['hardware_identity_evidence'],current_session=None,current_boot=None),
        transport_contract=dict(expected_bytes=size,mss=mss,expected_datagrams=len(shape),expected_fragment_shape=shape),
        artifacts=artifacts,backend_identities=identities,
        source_identities=dict(template=descriptor(template),public_source=descriptor(public),ssb=descriptor(ssb),tx=descriptor(tx_artifact)),
        capability=dict(encoding='IMPLEMENTED' if tx=='SPLIT7_2x' else 'FIXED_ARTIFACT_ONLY',decoder=c['host_operations']['backends'][rx],
            offline_status='GENERATION_CONTRACT_PASS_DECODE_PENDING',live_scope=preset['live_scope'] if baseline else None,
            live_ready=False,reason='new session/observer/authorization/eligibility required; historical runner is campaign-bound',
            synchronization='baseline 10392 recipe only' if baseline else 'UNQUALIFIED_SSB_PRIMING_TIMING'),
        recipe=dict(id=preset['recipe_id'],schedule='independent per-attempt 1 priming + 1 measured; NOT one 1+N',
            runtime_ssb_sync=preset['runtime_ssb_sync_baseline_only'] if baseline else None,
            completion_barrier=preset['barrier'] if baseline else None,priming_rx_enabled=False,
            priming_capture=None,priming_assembler_eligible=False),
        live_prerequisites=['new explicit operator authorization and finite TX budget','new operator-attested boot/session identity and BOOT SHA','current UART/PCAP observers','original cold-boot/live eligibility or explicit revised gate','reviewed non-campaign-bound acquisition adapter for this plan'],
        catalog=descriptor(root/'provenance/waveform_catalog.json',root))

def plan(requested, output=None, measured=1):
    require(type(measured) is int and 1<=measured<=4096,'MEASURED_COUNT','must be 1..4096')
    root=new_root(output,'plan')
    try:
        resolved=prepare_profile(root,requested)
        result=plan_document(requested,resolved,measured)
        put(root/'plan.json',result);seal(root/'plan.json')
        return root
    except Exception as e:
        put(root/'FAILED.json',dict(error=str(e),actual_tx_reservations=0));raise

def validate_plan(path):
    path=Path(path).resolve();p=sealed(path)
    require(p['contract']=='HELIX_EXECUTION_PLAN_V1','PLAN_CONTRACT',path)
    r=p['resolved'];q=r['phy'];requested=p['requested']
    from . import qam16_profile
    if requested['profile']==qam16_profile.PROFILE_ID or r.get('profile_id')==qam16_profile.PROFILE_ID:
        qam16_profile.validate_plan_profile(p,path)
    require(q['modulation']==requested['modulation'].upper() and q['n_re']==requested['n_re'] and q['tx_split']==split(requested['tx_split']) and q['rx_split']==split(requested['rx_split']),'PROFILE_CONFLICT','requested/resolved mismatch')
    for a in r['artifacts'].values():checked(path.parent,a)
    checked(path.parent,r['catalog'])
    for name,h in r['backend_identities'].items():require(sha(REPO/name)==h,'BACKEND_CHANGED',name)
    s=p['schedule'];require(s['priming']==s['measured'] and s['planned_tx_reservations']==2*s['measured'],'RECIPE_BUDGET','per-attempt 1+1 budget mismatch')
    return p


def plan_document(requested,resolved,measured,application=None):
    return dict(contract='HELIX_EXECUTION_PLAN_V1',scope=SCOPE,requested=requested,resolved=resolved,
        schedule=dict(priming=measured,measured=measured,planned_tx_reservations=2*measured,actual_tx_reservations=0),
        execution_authorized=False,application=application)
