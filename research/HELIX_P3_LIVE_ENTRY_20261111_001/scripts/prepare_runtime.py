from pathlib import Path
import json,shutil
T=Path(__file__).resolve().parents[1];R=T.parents[1];E=R/'research/HELIX_E1_ATTENUATION_ENTRY_20261108_001'
for version in ['e81','p3']:
 V=T/version
 # Preserve RFDC validation. Replace only the obsolete E1 18-acquisition schedule.
 s=(E/'e1_policy.py').read_text()
 s=s.replace("PHASES = ('A10', 'B20', 'APRIME10')","PHASES = ('A10',)")
 s=s.replace("CAMPAIGN_CONTRACT = 'HELIX_E1_FIXED_18_ACQUISITIONS_V1'","CAMPAIGN_CONTRACT = 'HELIX_P3_COMPARISON_FIXED_SIX_V1'")
 s=s.replace('acquisition_processes=18, tx_reservations=36, triggerTX=36,','acquisition_processes=6, tx_reservations=12, triggerTX=12,').replace('triggerRX=18,','triggerRX=6,')
 s=s.replace('0 <= slot < 6','0 <= slot < 2').replace('0 <= n < 6','0 <= n < 2').replace('range(slot, 6)','range(slot, 2)').replace('range(n + 1, 6)','range(n + 1, 2)')
 s=s.replace("session_record.get('boot') == 'e81'",f"session_record.get('boot') == {version!r}")
 s=s.replace("    checked(value['package'])\n    return value",'''    checked(value['package'])
    import entry_binding
    need(value.get('version') == entry_binding.VERSION, 'CAMPAIGN_VERSION')
    need(value.get('boot_sha256') == entry_binding.identity()['boot_image']['sha256'], 'CAMPAIGN_BOOT')
    need(value.get('binary') == entry_binding.identity()['binary'], 'CAMPAIGN_BINARY')
    return value''')
 s=s.replace("    need(not (cp.parent / 'STOP.json').exists(), 'CAMPAIGN_STOPPED')", "    assert_no_stop(cp.parent, c)")
 s=s.replace("    need(not (root / 'STOP.json').exists(), 'CAMPAIGN_STOPPED')", "    assert_no_stop(root, c)")
 s=s.replace('def status_gate(', 'def rfdc_status_gate(',1)
 s+='''

def find_stop(root, c=None):
    root=Path(root); c=c or load(root/'CAMPAIGN.json')
    paths=[root/'STOP.json',root/'P3_STOP.json']
    live=Path('/home/lab609/HELIX_Project_My_Develope/results/operator_campaigns/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001')
    for slot in c['slots']:
        for i in (0,1,2):
            capture=live/(slot['batch_id']+'_C'+str(i))
            paths.extend([capture/'P3_STOP.json',capture/'E1_STOP.json'])
    return next((p for p in paths if p.exists() or p.is_symlink()),None)


def assert_no_stop(root,c=None):
    found=find_stop(root,c)
    need(found is None,'CAMPAIGN_STOP_LATCHED: '+str(found))


def p3_status_gate(capture):
    p=Path(capture)
    if (p/'P3_STOP.json').exists():
        return False,'P3_STOP: '+str(load(p/'P3_STOP.json').get('reason','UNKNOWN'))
    try:
        dispatch=load(p/'P3_ADAPTER_DISPATCH.json')
        import entry_binding
        ident=entry_binding.identity()
        need(dispatch['adapter']=='p3_application::Hardware' and
             dispatch['runner_sha256']==ident['binary']['sha256'] and
             dispatch['sealed_object_sha256']==ident['adapter_object']['sha256'],'ADAPTER_DISPATCH')
        files=sorted(p.glob('p3_status_*.json'),key=lambda x:int(x.stem.rsplit('_',1)[1]))
        rows=[load(x) for x in files]
        need([int(x['ordinal']) for x in rows]==list(range(len(rows))) and rows,'P3_STATUS_ORDER')
        last_time=-1;seen=[]
        for row in rows:
            raw=int(row['raw']);time=int(row['monotonic_ns'])
            need(raw>>24==0xD3 and not raw&0x00fc0000 and time>=last_time,'P3_FAULT_OR_READBACK')
            last_time=time
            key=(row['phase'],raw)
            if key==('DISARMED_ZERO_BASELINE',0xD3000000) and not seen:seen.append('disarmed')
            elif key==('ARMED_ZERO_BASELINE',0xD3010000) and seen==['disarmed']:seen.append('armed')
            elif key==('PRIMING_OUTPUT_COMPLETE_BEFORE_RX_ENABLE',0xD3011111) and seen==['disarmed','armed']:seen.append('priming')
            elif row['phase'] in ('POST_RECEIVE_OUTPUT_COMPLETE','POST_RECEIVE_EXCEPTION_OUTPUT_COMPLETE') and raw==0xD3012222 and seen==['disarmed','armed','priming']:seen.append('measured')
        need(seen==['disarmed','armed','priming','measured'],'P3_COMPLETE_RECEIPTS_REQUIRED')
        return True,'P3_DISARM_ARM_PRIMING_MEASURED_COMPLETE'
    except (OSError,ValueError,KeyError,TypeError) as exc:return False,'P3_EVIDENCE_STOP: '+str(exc)


def status_gate(capture, expected_run_id=None, expected_session_id=None):
    import entry_binding
    if entry_binding.VERSION=='p3':
        ok,reason=p3_status_gate(capture)
        if not ok:return ok,reason
    return rfdc_status_gate(capture,expected_run_id,expected_session_id)
'''
 (V/'e1_policy.py').write_text(s)
 # Only new binding/identity gates; native acquisition and decoder code reused.
 s=(E/'fast_cli.py').read_text();a=s.index('def check_runtime(');b=s.index('\ndef prepare(',a)
 s=s[:a]+'''def check_runtime(root):
    import entry_binding
    f=sealed(Path(root)/'FAST_PACKAGE.json')
    require(f==load(HERE/'fast_3/FAST_PACKAGE.json'),'VERSION_PACKAGE',root)
    entry_binding.check_all()
    return f

def check_package(root):
    import entry_binding
    f=check_runtime(root)
    package=load(HERE/'package_3/PACKAGE.json')
    binding=entry_binding.validate_binding(HERE/'acquisition_001/BINDING.json')
    require(package['acquisition_binding']==descriptor(HERE/'acquisition_001/BINDING.json'),'PACKAGE_BINDING',root)
    return f,package,binding

'''+s[b:]
 s=s.replace("REPO=HERE.parents[1]",f"REPO=Path({str(R)!r})").replace('REPO = HERE.parents[1]',f'REPO = Path({str(R)!r})')
 s=s.replace("args.boot=='e81'",f"args.boot=={version!r}")
 s=s.replace("    import e1_policy as e1\n", "    import e1_policy as e1\n    import entry_binding\n")
 s=s.replace("    e1.validate_authority(a)\n", "    a['candidate']=entry_binding.identity()['candidate']\n    e1.validate_authority(a)\n")
 (V/'fast_cli.py').write_text(s)
 shutil.copy2(E/'demo_cli.py',V/'demo_cli.py') # import-only helpers; check_package replaced above
 s=(V/'fast_coordinator.py').read_text()
 # Presence of a STOP is tested before constructing each child, via current().
 s=s.replace("                capture=Path(c['capture_root'])\n", "                capture=Path(c['capture_root'])\n                e1.assert_no_stop(Path(authority['e1_campaign']['path']).parent)\n")
 (V/'fast_coordinator.py').write_text(s)
 (V/'acquisition.py').write_text('from entry_binding import validate_binding\n')
 (V/'entry_binding.py').write_text(f'''"""File-only version binding; no socket or board API."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
VERSION={version!r}
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def descriptor(p):
 p=Path(p).resolve();return dict(path=str(p),size_bytes=p.stat().st_size,sha256=sha(p))
def need(ok,why):
 if not ok:raise ValueError('P3_ENTRY_'+why)
def identity():return load(HERE/'VERSION.json')
def check_all():
 i=identity();need(i['version']==VERSION,'VERSION')
 pins=load(HERE/'acquisition_001/RUNTIME_PINS.json')
 for p,h in pins.items():need(sha(p)==h,'PIN_CHANGED '+p)
 need(descriptor(i['binary']['path'])==i['binary'],'BINARY_CHANGED')
 need(descriptor(i['boot_image']['path'])==i['boot_image'],'BOOT_CHANGED')
 return i
def validate_binding(path):
 path=Path(path).resolve();need(path==HERE/'acquisition_001/BINDING.json','WRONG_VERSION_BINDING_PATH')
 b=load(path);need(Path(str(path)+'.sha256').read_text().strip()==sha(path),'BINDING_SEAL')
 i=check_all()
 need(b['boot_image']==i['boot_image'] and b['binary']==i['binary'],'VERSION_BOOT_BINARY_MIX')
 need(b['total_chunks']==3 and b['order']==[0,1,2] and not b['execution_authorized'],'CHUNK_BUDGET')
 for key in ('spec','builder','build_receipt','application_plan','profile_contract','child_entry','capture_launcher','run_command','runtime_pins'):
  need(descriptor(b[key]['path'])==b[key],'DESCRIPTOR '+key)
 for c in b['children']:
  for key in ('plan','identity','waveform','expected_tb'):need(descriptor(c[key]['path'])==c[key],'CHILD '+key)
  p=load(c['plan']['path']);r=load(c['identity']['path'])
  need(p['boot_sha256']==i['boot_image']['sha256'] and r['new_runner_sha256']==i['binary']['sha256'],'CHILD_VERSION')
 return b
''')
