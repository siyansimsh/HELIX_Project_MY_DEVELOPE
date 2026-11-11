from pathlib import Path
import sys,json
from types import SimpleNamespace
from unittest.mock import patch
T=Path(__file__).resolve().parents[1];V=T/'p3';sys.path[:0]=[str(V),str(T.parents[1]/'scripts')]
import entry as e,e1_policy as p,entry_binding as b
root=T/'tests/version_boundary_001';root.mkdir();campaign=root/'p3_campaign';old=root/'e81_campaign';pair=root/'COMPARISON.json'
p.durable_create(pair,dict(campaigns=dict(e81=str(old),p3=str(campaign)),evidence_kind='OFFLINE_MOCK'))
e.prepare(campaign,pair);s=dict(session_id='MOCK_P3_NEW_BOOT',boot='p3',boot_sha256=b.identity()['boot_image']['sha256'],physical_confirmed=True,tx_stopped=True,exclusive_board=True,network_uart_ready=True)
p.durable_create(campaign/'SESSION.json',s);args=SimpleNamespace(campaign=campaign,session=s['session_id'],authorize_rf=True)
with patch.object(e.sys.stdin,'isatty',return_value=True),patch.object(e,'run_batches',side_effect=AssertionError('must not dispatch')):
 try:e.receive(args)
 except ValueError as ex:assert 'ORIGINAL_E81_SIX_NOT_COMPLETE' in str(ex)
 else:raise AssertionError('P3 bypassed original version boundary')
 p.durable_create(old/'COMPLETE.json',dict(status='OFFLINE_MOCK'))
 p.durable_create(old/'SESSION.json',dict(session_id=s['session_id']))
 try:e.receive(args)
 except ValueError as ex:assert 'SEPARATE_BOOT_SESSION_REQUIRED' in str(ex)
 else:raise AssertionError('P3 reused original session')
assert not (campaign/'RECEIVE_CLAIM.json').exists()
p.durable_create(campaign/'STOP.json',dict(reason='OFFLINE_FIXTURE_CLOSED'))
(T/'receipts/VERSION_BOUNDARY_TEST.json').write_text(json.dumps(dict(status='VERSION_BOUNDARY_PASS',cases=2,board_access=0,RF=0,actual_children=0),indent=2)+'\n')
print('PASS 2 version/deployment boundary cases')
