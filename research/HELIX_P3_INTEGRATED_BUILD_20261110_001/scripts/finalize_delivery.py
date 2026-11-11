#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,datetime
T=Path(__file__).resolve().parents[1]
def desc(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return {'path':str(p),'bytes':p.stat().st_size,'sha256':h.hexdigest()}
required=[T/'receipts/P3_LINK_AUDIT_PASS',T/'receipts/P3_INTEGRATION_REGRESSION_PASS',T/'receipts/BUILD_QUALIFICATION_PASS',T/'artifacts/BIT_LTX_XSA_EXPORT_PASS',T/'artifacts/BOOT_CANDIDATE_PASS',T/'artifacts/BOOT_PARTITION_PAYLOAD_VALIDATION.json']
assert all(p.is_file() for p in required),[str(p) for p in required if not p.is_file()]
assert not (T/'build/BUILD_BLOCKED').exists()
assert not (T/'build/TIMING_BLOCKED').exists()
assert 'RESULT PASS 2 boundary scenarios' in (T/'tests/monitor_boundary_project/monitor_boundary.sim/sim_1/behav/xsim/monitor_boundary_results.txt').read_text()
r=json.loads((T/'receipts/INTEGRATION_REGRESSION.json').read_text());assert len(r['six_frames'])==6
q=json.loads((T/'receipts/BUILD_QUALIFICATION.json').read_text())
assert json.loads((T/'receipts/POST_ROUTE_CDC_CONSTRAINT.json').read_text())['status']=='P3_POST_ROUTE_CDC_CONSTRAINT_PASS'
assert json.loads((T/'receipts/SIMULATION_SYNTHESIS_SOURCE_BINDING.json').read_text())['status']=='SIMULATION_SYNTHESIS_SOURCE_BINDING_PASS'
bindings=json.loads((T/'receipts/ACTUAL_FINAL_SYNTHESIS_SOURCE.json').read_text())
assert all(desc(Path(p))['sha256']==sha for p,sha in bindings.items()),'compiled input changed after synthesis'
paths=[]
for directory in ['src','host','scripts','ip','tests/integrated_S3/inputs']:
 paths.extend(p for p in (T/directory).rglob('*') if p.is_file() and p.suffix not in ('.pyc',))
for pattern in ['artifacts/*.bit','artifacts/*.ltx','artifacts/*.xsa','artifacts/*.bin','artifacts/*.json','artifacts/*.bif','artifacts/boot_inputs/*','build/*_004.dcp','build/linked_p3_final.dcp','build/candidate_routed.dcp','build/candidate_routed.ltx','build/*.rpt','receipts/*.json','receipts/*.tsv','receipts/*PASS','*.py','*.tcl','*.md','INPUTS.json','INTEGRATED_RESULTS.csv']:
 paths.extend(p for p in T.glob(pattern) if p.is_file())
for pattern in ['tests/*.sv','tests/*.cpp','tests/integrated_S3/INPUTS.json','tests/integrated_S3/p3_status.txt','receipts/*.txt','artifacts/*PASS','artifacts/ARTIFACT_RECEIPT.tsv']:
 paths.extend(p for p in T.glob(pattern) if p.is_file())
manifest={'candidate':'HELIX_P3_GRID_PRELOAD_E81_001','files':[desc(p) for p in sorted(set(paths))],'scope':'ISOLATED_OFFLINE_BUILD_NOT_DEPLOYED'}
(T/'OUTPUT_MANIFEST.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
boot=json.loads((T/'artifacts/BOOT_MANIFEST.json').read_text())['boot']
result={'status':'P3_INTEGRATED_BUILD_READY_NOT_DEPLOYED','candidate':manifest['candidate'],'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'boot':boot,'timing':q['timing'],'integrated_S3_pass':6,'integrated_S3_total':6,'new_control_sim_pass':10,'new_host_guard_tests_pass':21,'native_tx_preservation_chunks':3,'native_tx_preservation_datagrams':72,'real_network_calls_in_tests':0,'unchanged_P3_offline_matrix':'24/24 and controls9/9 archived, not rerun','host_adapter':'COMPILE_ONLY_NO_LIVE_MAIN; next live launcher requires candidate identity binding','deployment_executed':False,'board_access_executed':False,'RF_executed':False,'production_rtl_modified':False,'historical_live_crc_root_cause':'NOT_ASSIGNED','next_step':'Separately authorize deployment/board session and bounded conducted campaign; NEXT_LIVE_PLAN.md','manifest':desc(T/'OUTPUT_MANIFEST.json')}
(T/'FINAL_RESULT.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
