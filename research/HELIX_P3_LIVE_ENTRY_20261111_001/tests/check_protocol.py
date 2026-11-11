from pathlib import Path
import sys,json,importlib.util
from types import SimpleNamespace
from unittest.mock import patch
T=Path(__file__).resolve().parents[1];v=sys.argv[1];V=T/v
sys.path[:0]=[str(V),str(T.parents[1]/'scripts')]
import entry as e,e1_policy as p,entry_binding as b,fast_cli as f
root=T/'tests'/('protocol_'+v+'_001');root.mkdir();c=root/(v+'_campaign');pair=root/'COMPARISON.json'
p.durable_create(pair,dict(campaigns={v:str(c),('p3' if v=='e81' else 'e81'):str(root/'other')},evidence_kind='OFFLINE_PROTOCOL_FIXTURE'))
e.prepare(c,pair);session='MOCK_PROTOCOL_'+v
p.durable_create(c/'SESSION.json',dict(session_id=session,boot=v,boot_sha256=b.identity()['boot_image']['sha256']))
cam=p.load(c/'CAMPAIGN.json');slot=cam['slots'][0]
p.durable_create(p.claim_path(c,0),dict(slot=0,phase='A10',replicate=1,batch_id=slot['batch_id'],campaign=p.descriptor(c/'CAMPAIGN.json'),e1_setup=p.setup_for('A10'),session_id=session,consumed_before_board_access=True))
args=SimpleNamespace(package=V/'fast_3',boot=v,conducted=True,session=session,e1_setup=p.setup_for('A10'),e1_campaign=p.descriptor(c/'CAMPAIGN.json'),e1_slot=0,e1_slot_claim=p.descriptor(p.claim_path(c,0)))
called=[]
def no_native(cmd,**kwargs):
 assert cmd[0]=='bash' and Path(cmd[1])==V/'fast_native.sh'
 op=Path(cmd[2]);called.append(list(map(str,cmd)))
 # Synthetic UART text only. No UART descriptor/device is opened.
 (op/'UART_CURRENT_SESSION.log').write_text('OFFLINE_PROTOCOL_FIXTURE_NOT_BOARD_EVIDENCE\n')
 import parent as q
 a,proposal,binding=q.check_authorization(op/'proposal/PROPOSAL.json',op/'AUTHORIZATION_APPROVED.json')
 assert a['boot_sha256']==b.identity()['boot_image']['sha256']
 assert a['candidate']==b.identity()['candidate']
 assert proposal['budget']['acquisition_processes']==3 and proposal['budget']['triggerTX']==6
 assert binding['binary']==b.identity()['binary']
 assert a['e1_slot']==0 and a['e1_campaign']==args.e1_campaign
 for chunk in proposal['chunks']:
  assert Path(binding['child_entry']['path'])==V/'acquisition_001/child/run_chunk.py'
  assert Path(chunk['plan']['path']).is_file()
 p.durable_create(op/'AUTHORIZATION_APPROVED.json.consumed',dict(offline_test=True,rf_execution_prohibited=True))
 return 0
with patch.object(f.sys.stdin,'isatty',return_value=True),patch.object(f.subprocess,'call',side_effect=no_native):
 assert f.stage_run(args)==0
assert len(called)==1
p.durable_create(c/'STOP.json',dict(status='OFFLINE_FIXTURE_PERMANENTLY_CLOSED',reason='NOT_RF_AUTHORITY'))
(T/'receipts'/('PROTOCOL_TEST_'+v+'.json')).write_text(json.dumps(dict(status='ENTRY_TO_PARENT_AUTHORITY_BINDING_PASS',version=v,native_invocations_intercepted=called,board_access=0,RF=0,scope='Actual proposal and authority validation; native shell intercepted, synthetic UART text, fixture permanently consumed and stopped'),indent=2)+'\n')
print('PASS protocol',v)
