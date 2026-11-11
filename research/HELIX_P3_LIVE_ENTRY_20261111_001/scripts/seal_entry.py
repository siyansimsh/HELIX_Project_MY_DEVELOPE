from pathlib import Path
import json,hashlib,copy
T=Path(__file__).resolve().parents[1];R=T.parents[1];E=R/'research/HELIX_E1_ATTENUATION_ENTRY_20261108_001';P=R/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001'
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def desc(p):return dict(path=str(p),size_bytes=p.stat().st_size,sha256=sha(p))
def put(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2)+'\n')
def seal(p):Path(str(p)+'.sha256').write_text(sha(p)+'\n')
old=load(E/'acquisition_001/BINDING.json');package=load(E/'package_3/PACKAGE.json')
for v in ('e81','p3'):
 V=T/v;A=V/'acquisition_001';ident=load(V/'VERSION.json');binary=desc(A/'build/mp4_runner');ident['binary']=binary
 ident['adapter_object']=None if v=='e81' else desc(P/'host/p3_application_adapter.o')
 put(V/'VERSION.json',ident)
 receipt=dict(status='SEALED_ORIGINAL_E81_BINARY_REUSED' if v=='e81' else 'SEALED_P3_ADAPTER_LIVE_MAIN_LINK_PASS',binary=binary,adapter_object=ident['adapter_object'],parent=desc(E/'acquisition_001/BUILD_RECEIPT.json') if v=='e81' else desc(T/'receipts/BINARY_LINK.json'))
 put(A/'BUILD_RECEIPT.json',receipt)
 children=[]
 for item in ident['children']:
  c=dict(item);p=A/'identities'/f"CHUNK_{c['wire_index']}_IDENTITY.json"
  put(p,dict(new_runner_sha256=binary['sha256'],canonical_plan_sha256=c['plan']['sha256'],successor_boot_sha256=ident['boot_image']['sha256'],boot_image=ident['boot_image'],task_id=old['task_id'],execution_authorized=False,live_qualification='NOT_RUN',observer=old['observer']))
  c['identity']=desc(p);children.append(c)
 b=copy.deepcopy(old)
 b.update(children=children,spec=desc(A/'RUNNER_SPEC.json'),binary=binary,boot_image=ident['boot_image'],build_receipt=desc(A/'BUILD_RECEIPT.json'),builder=desc(V/'acquisition.py'),child_entry=desc(A/'child/run_chunk.py'),capture_launcher=desc(A/'child/live_capture.sh'),run_command=desc(A/'PENDING_LIVE_COMMAND.sh'),live_entry_version=v,original_binding=desc(E/'acquisition_001/BINDING.json'))
 b['time_observer']['observation_entry']=desc(V/'observation_gate.py')
 paths=[T/'helix-p3-live',V/'VERSION.json',*V.glob('*.py'),*V.glob('*.sh'),*A.joinpath('child').glob('*.py'),*A.joinpath('child').glob('*.sh'),A/'PENDING_LIVE_COMMAND.sh',A/'RUNNER_SPEC.json',A/'BUILD_RECEIPT.json',A/'build/mp4_runner',*A.joinpath('identities').glob('*.json')]
 pins=dict(load(E/'acquisition_001/RUNTIME_PINS.json'))
 pins.update({str(p):sha(p) for p in paths});pins.update({d['path']:d['sha256'] for c in children for k,d in c.items() if isinstance(d,dict) and 'sha256' in d})
 for d in load(T/'INPUTS.json')['inputs']:pins[d['path']]=d['sha256']
 put(A/'RUNTIME_PINS.json',pins);b['runtime_pins']=desc(A/'RUNTIME_PINS.json');put(A/'BINDING.json',b);seal(A/'BINDING.json')
 pack=copy.deepcopy(package);pack['acquisition_binding']=desc(A/'BINDING.json');pack['layouts']=[];pack['live_entry_version']=v
 put(V/'package_3/PACKAGE.json',pack);seal(V/'package_3/PACKAGE.json')
 fast=dict(contract='HELIX_NO_ILA_OPERATOR_PACKAGE_V1',status='HOST_READY_LIVE_NOT_RUN',base_package=desc(V/'package_3/PACKAGE.json'),source_pins=[desc(p) for p in sorted(V.glob('*.py'))],binary=binary,chunks=3,observation_mode='NO_ILA',retry=0,live_qualification='NOT_RUN',version=v,boot_image=ident['boot_image'])
 put(V/'fast_3/FAST_PACKAGE.json',fast);seal(V/'fast_3/FAST_PACKAGE.json')
print('Both version bindings sealed; no execution')
