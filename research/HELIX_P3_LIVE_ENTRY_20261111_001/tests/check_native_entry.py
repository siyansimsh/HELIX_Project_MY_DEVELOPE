from pathlib import Path
import json,subprocess,hashlib,sys
T=Path(__file__).resolve().parents[1]
root=T/'tests/native_entry_001';root.mkdir()
rows=[]
def run(name,cmd,expected=0,contains=None):
 p=subprocess.run(list(map(str,cmd)),cwd=T,capture_output=True,text=True)
 (root/(name+'.stdout')).write_text(p.stdout);(root/(name+'.stderr')).write_text(p.stderr)
 assert (p.returncode==0)==(expected==0),(name,p.returncode,p.stdout[-500:],p.stderr[-1000:])
 assert p.returncode>=0,(name,'blocked syscall or crash',p.returncode)
 if contains:assert contains in p.stdout+p.stderr,(name,p.stdout,p.stderr)
 rows.append(dict(case=name,argv=list(map(str,cmd)),exit_code=p.returncode,passed=True))
for v in ('e81','p3'):
 V=T/v;A=V/'acquisition_001';b=json.loads((A/'BINDING.json').read_text());ident=json.loads((V/'VERSION.json').read_text())
 if v=='p3':run('p3_identity',[A/'build/mp4_runner','--entry-identity'],contains='sealed-object')
 session=root/(v+'_session.json');session.write_text(json.dumps({'boot_sha256':ident['boot_image']['sha256']}))
 run(v+'_matching_boot',[A/'build/mp4_runner','--offline-boot-check',b['children'][0]['plan']['path'],session])
 wrong=root/(v+'_wrong.json');wrong.write_text(json.dumps({'boot_sha256':json.loads((T/('p3' if v=='e81' else 'e81')/'VERSION.json').read_text())['boot_image']['sha256']}))
 run(v+'_wrong_boot',[A/'build/mp4_runner','--offline-boot-check',b['children'][0]['plan']['path'],wrong],expected=1,contains='SESSION_BOOT_MISMATCH')
 for c in b['children']:
  i=c['wire_index'];out=root/f'{v}_C{i}';out.mkdir();rid=out.name;p=json.loads(Path(c['plan']['path']).read_text())
  rb=dict(case_id=p['case_id'],run_id=rid,output_root=str(out),plan_sha256=c['plan']['sha256'],offline=True)
  bind=out/'RUN_BINDING.json';bind.write_text(json.dumps(rb))
  run(f'{v}_layout_C{i}',[A/'build/mp4_runner','--offline-layout',c['plan']['path'],out,bind,rid])
  audit=json.loads((out/'ACQUISITION_CONFIG.json').read_text());assert int(audit['actual_TX'])==0
 run(v+'_no_authority',[A/'build/mp4_runner','--execute-reviewed'],expected=1,contains='invalid MP4 arguments')
result=dict(status='NATIVE_ENTRY_OFFLINE_PASS',cases=rows,passed=len(rows),network_guard='Linux seccomp KILL socket/socketpair/connect/send/recv/io_uring; inherited by all children',board_access=0,RF=0)
(T/'receipts/NATIVE_ENTRY_TESTS.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS',len(rows),'native entry cases')
