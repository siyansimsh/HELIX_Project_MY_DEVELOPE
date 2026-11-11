from pathlib import Path
import importlib.util,json,sys,uuid
from types import SimpleNamespace
from unittest.mock import patch
T=Path(__file__).resolve().parents[1];version=sys.argv[1];V=T/version
sys.path[:0]=[str(V),str(T.parents[1]/'scripts')]
import entry as e
import e1_policy as p
import entry_binding as b
root=T/'tests'/('launcher_'+version+'_001');root.mkdir()
rows=[]
def case(name,fn):
 fn();rows.append(dict(case=name,passed=True));print('PASS',version,name,flush=True)
def reject(fn,contains=None):
 try:fn()
 except (ValueError,OSError,KeyError) as ex:
  if contains:assert contains in str(ex),(contains,str(ex))
 else:raise AssertionError('expected refusal')
def fixture(name):
 pair=root/name;pair.mkdir();c=pair/(version+'_campaign');other=pair/('p3_campaign' if version=='e81' else 'e81_campaign')
 pairfile=pair/'COMPARISON.json';p.durable_create(pairfile,dict(contract='HELIX_P3_SEPARATE_VERSION_COMPARISON_V1',campaigns={version:str(c),('p3' if version=='e81' else 'e81'):str(other)},evidence_kind='OFFLINE_MOCK_NOT_RF_AUTHORITY'))
 e.prepare(c,pairfile);p.durable_create(c/'SESSION.json',dict(session_id='MOCK_'+version+'_'+name,boot=version,boot_sha256=b.identity()['boot_image']['sha256']))
 return c,p.load(c/'SESSION.json')
def write_capture(capture,runid,session):
 capture.mkdir(parents=True)
 raw=dict(run_id=runid,session_id=session,eligible_for_live_result=True,offline=False,
   classification='TRANSPORT_FAIL',reason='timeout_no_data',control={k:True for k in ('barrier_ok','cleanup_ok','trigger_tx_ok','trigger_rx_ok')},evidence_kind='OFFLINE_MOCK')
 p.durable_create(capture/'RUN_RESULT.json',raw)
 p.durable_create(capture/'E1_STATUS_SUMMARY.json',dict(offline_mock=True));(capture/'E1_RFDC_FIRST_READ.jsonl').write_text('OFFLINE_MOCK\n')
 p.durable_create(capture/'P3_ADAPTER_DISPATCH.json',dict(adapter='p3_application::Hardware',runner_sha256=b.identity()['binary']['sha256'],sealed_object_sha256=(b.identity().get('adapter_object') or {}).get('sha256')))
 status=[('POST_CONFIG_INTERFACE_CHECK',0xd3000000),('DISARMED_ZERO_BASELINE',0xd3000000),('ARMED_ZERO_BASELINE',0xd3010000),('BEFORE_TX',0xd3010000),('PRIMING_OUTPUT_COMPLETE_BEFORE_RX_ENABLE',0xd3011111),('BEFORE_TX',0xd3011111),('POST_RECEIVE_OUTPUT_COMPLETE',0xd3012222)]
 for n,(phase,val) in enumerate(status):p.durable_create(capture/f'p3_status_{n}.json',dict(phase=phase,raw=val,ordinal=n,monotonic_ns=n))
 return raw
calls=[]
def batch(args):
 c=Path(args.e1_campaign['path']).parent;campaign=p.load(c/'CAMPAIGN.json');slot=campaign['slots'][args.e1_slot]
 out=c/f'mock_batch_{args.e1_slot}';out.mkdir();items=[]
 for i in (0,1,2):
  p.assert_no_stop(c,campaign);runid=slot['batch_id']+'_C'+str(i);capture=out/runid
  write_capture(capture,runid,args.session);calls.append((args.e1_slot,i))
  items.append(dict(wire_index=i,continue_next=True,e1_status_gate=dict(ok=True,reason='MOCK',summary=p.descriptor(capture/'E1_STATUS_SUMMARY.json'),raw=p.descriptor(capture/'E1_RFDC_FIRST_READ.jsonl')),
     usage=dict(processes=1,tx_reservations=2,triggerTX=2,triggerRX=1),result=p.descriptor(capture/'RUN_RESULT.json'),classification='TRANSPORT_FAIL',reason='timeout_no_data'))
 result=dict(status='BATCH_COMPLETED_WITH_FAILURES',batch_id=slot['batch_id'],error=None,planned_chunks=3,attempted_chunks=3,not_started=[],chunks=items,decode=None)
 p.durable_create(out/'BATCH_RESULT.json',result);p.durable_create(c/'operators'/slot['batch_id']/'OPERATOR_RUN.json',dict(output_root=str(out)))
 return 2

def full():
 c,s=fixture('full');calls.clear()
 with patch.object(p,'rfdc_status_gate',return_value=(True,'SEALED_UNCHANGED_RFDC_GATE_FIXTURE')):assert e.run_batches(c,s,batch)==0
 assert calls==[(r,i) for r in (0,1) for i in (0,1,2)]
 result=p.load(c/'COMPLETE.json');assert (result['actual_acquisitions'],result['actual_TX'],result['actual_RX'])==(6,12,6)
 assert result['counts']['TIMEOUT_NO_DATA']==6
 reject(lambda:e.run_batches(c,s,batch),'RECEIVE_ALREADY_CONSUMED');assert len(calls)==6
case('two_batches_six_acquisitions_and_no_reentry',full)

def stop_now():
 c,s=fixture('fault');calls.clear()
 def fail(args):
  calls.append((0,0));p.durable_create(c/'P3_STOP.json',dict(reason='P3_TX_FAULT_STOP_CAMPAIGN'));return 2
 assert e.run_batches(c,s,fail)==2;assert len(calls)==1 and not p.claim_path(c,1).exists()
 assert p.load(c/'STOP.json')['reason']=='P3_TX_FAULT_STOP_CAMPAIGN'
 reject(lambda:e.run_batches(c,s,batch),'STOP_LATCHED')
case('P3_STOP_blocks_next_batch_and_preserves_first_reason',stop_now)

def interrupted():
 c,s=fixture('interrupt')
 def fail(args):raise OSError('SYNTHETIC_CHILD_INTERRUPTION')
 reject(lambda:e.run_batches(c,s,fail),'SYNTHETIC_CHILD_INTERRUPTION')
 assert p.claim_path(c,0).exists() and not p.claim_path(c,1).exists()
 reject(lambda:e.run_batches(c,s,batch),'STOP_LATCHED')
case('interrupted_claim_is_consumed_no_retry',interrupted)

def budget():
 c,s=fixture('badbudget');d=p.load(c/'CAMPAIGN.json');d['budget']['acquisition_processes']=7
 (c/'CAMPAIGN.json').write_text(json.dumps(d));(c/'CAMPAIGN.json.sha256').write_text(p.digest(c/'CAMPAIGN.json')+'\n')
 reject(lambda:e.run_batches(c,s,batch),'CAMPAIGN_CONTRACT');assert not (c/'RECEIVE_CLAIM.json').exists()
case('budget_seven_rejected_before_claim',budget)

def wrongversion():
 c,s=fixture('wrongversion');d=p.load(c/'CAMPAIGN.json');d['version']='e81' if version=='p3' else 'p3'
 (c/'CAMPAIGN.json').write_text(json.dumps(d));(c/'CAMPAIGN.json.sha256').write_text(p.digest(c/'CAMPAIGN.json')+'\n')
 reject(lambda:e.check(c),'CAMPAIGN_VERSION')
case('cross_version_campaign_rejected',wrongversion)

def confirm_checks():
 c,s=fixture('confirmchecks');(c/'SESSION.json').rename(c/'MOCK_UNUSED_SESSION.json')
 a=SimpleNamespace(campaign=c,session='MOCK_NEW_SESSION',boot_sha='0'*64,conducted=True,tx_pad_db=10,rx_added_pad_db=0,total_attenuation_db=10,physical_confirmed=True,tx_stopped=True,exclusive_board=True,network_uart_ready=True)
 reject(lambda:e.confirm(a),'VERSION_BOOT_MISMATCH');a.boot_sha=b.identity()['boot_image']['sha256'];a.total_attenuation_db=20
 reject(lambda:e.confirm(a),'CONDUCTED_TX10_RX0_TOTAL10_REQUIRED');a.total_attenuation_db=10
 pair=p.load(p.checked(p.load(c/'CAMPAIGN.json')['comparison']));other=Path(pair['campaigns']['e81' if version=='p3' else 'p3'])
 p.durable_create(other/'SESSION.json',dict(session_id=a.session))
 reject(lambda:e.confirm(a),'DIFFERENT_SESSIONS');assert not (c/'SESSION.json').exists()
case('wrong_boot_pad_and_shared_session_rejected',confirm_checks)

def preexistingstop():
 c,s=fixture('prestop');p.durable_create(c/'P3_STOP.json',dict(reason='FIRST_FAULT'))
 reject(lambda:e.run_batches(c,s,batch),'STOP_LATCHED');assert not (c/'RECEIVE_CLAIM.json').exists()
case('preexisting_stop_prevents_any_child',preexistingstop)

def chunk_stop():
 import fast_coordinator as f
 c,s=fixture('chunkstop');started=[]
 def attempt(chunk):
  p.assert_no_stop(c);started.append(chunk)
  p.durable_create(c/'P3_STOP.json',dict(reason='P3_FIRST_CHILD_FAULT'))
  return dict(continue_next=False)
 result=f.run_sequence([0,1,2],attempt);assert started==[0] and len(result)==1
case('child_fault_stops_C1_C2_creation',chunk_stop)

if version=='p3':
 def completion_cases():
  for name,change in [('missing',lambda pth:(pth/'p3_status_6.json').unlink()),('fault',lambda pth:(pth/'P3_STOP.json').write_text(json.dumps(dict(reason='STARVATION')))),('wrongcounter',lambda pth:(pth/'p3_status_6.json').write_text(json.dumps(dict(phase='POST_RECEIVE_OUTPUT_COMPLETE',raw=0xd3011111,ordinal=6,monotonic_ns=6))))]:
   cap=root/('status_'+name);write_capture(cap,'MOCK_C0','MOCK_SESSION');assert p.p3_status_gate(cap)[0];change(cap);assert not p.p3_status_gate(cap)[0]
  cap=root/'status_exception';write_capture(cap,'MOCK_C0','MOCK_SESSION');d=p.load(cap/'p3_status_6.json');d['phase']='POST_RECEIVE_EXCEPTION_OUTPUT_COMPLETE';(cap/'p3_status_6.json').write_text(json.dumps(d));assert p.p3_status_gate(cap)[0]
 case('normal_timeout_exception_complete_required_and_fault_dominates',completion_cases)
 def binarymix():
  i=b.identity();wrong=json.loads((T/'e81/VERSION.json').read_text())
  with patch.object(b,'identity',return_value={**i,'binary':wrong['binary']}):reject(lambda:b.validate_binding(V/'acquisition_001/BINDING.json'),'VERSION_BOOT_BINARY_MIX')
 case('old_binary_not_accepted_as_P3',binarymix)

(T/'receipts'/('LAUNCHER_TESTS_'+version+'.json')).write_text(json.dumps(dict(status='LAUNCHER_OFFLINE_PASS',version=version,cases=rows,passed=len(rows),real_sockets=0,RF=0,fixture_scope='Synthetic receipts and injected batch subprocess; original RFDC gate referenced, not rerun'),indent=2)+'\n')
