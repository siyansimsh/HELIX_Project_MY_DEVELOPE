"""File-only version binding; no socket or board API."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
VERSION='e81'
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
