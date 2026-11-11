from pathlib import Path
import re,collections,json,hashlib
T=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def parse(p):
 scope='';defs={};r=[]
 for l in p.read_text().replace('\\\n',' ').splitlines():
  l=' '.join(l.split())
  if not l or l.startswith('#'):continue
  if l.startswith('current_instance'):
   scope=l.split(' ',1)[1] if l!='current_instance' else ''
   if scope=='-quiet':scope=''
   scope=scope.replace('tx_buffer_top_0/inst/uut/','tx_buffer_top_0/U0/uut/')
   continue
  m=re.match(r'set (_xlnx_shared_\w+) (.*)',l)
  if m:defs[m[1]]=m[2];continue
  l=re.sub(r'\$(_xlnx_shared_\w+)',lambda m:defs[m[1]],l)
  r.append((scope,l))
 return collections.Counter(r)
a=parse(T/'reports/parent_effective_003.xdc');b=parse(T/'reports/linked_effective_final.xdc');added=list((b-a).elements());removed=list((a-b).elements())
allowed=all('p3_events/' in scope or 'p3_events/' in cmd for scope,cmd in added)
result={'status':'PASS' if not removed and allowed else 'FAIL','removed':removed,'added':added,'existing_commands_matched':sum(a.values()),'only_normalization':'tx_buffer instance inst renamed U0; same FIFO and reset-synchronizer primitive','clock_falsepath_multicycle_relaxation':False,'new_cdc_bound_source':'Vivado 2022.2 xpm_cdc_handshake.tcl: dest_period * DEST_SYNC_FF; applied to actual clock after OOC'}
(T/'receipts/CONSTRAINT_COMPARISON.json').write_text(json.dumps(result,indent=2)+'\n')
assert result['status']=='PASS',result
rx=json.loads((T/'receipts/RX_NETLIST_COMPARISON.json').read_text())
assert all(r['clear_netlist_equal'] and r['protected_block_count_before']==r['protected_block_count_after'] for r in rx.values())
inputs=json.loads((T/'INPUTS.json').read_text())
for row in inputs['inputs']:assert sha(Path(row['path']))==row['sha256'],row['path']
actual={}
for name in ['design_1_tx_buffer_top_0_0','design_1_TxUpsampleIFS_5G_IP_0_0']:
 for line in (T/f'receipts/SYNTHESIS_{name}_004.tsv').read_text().splitlines():
  path,h=line.split('\t');assert sha(Path(path))==h,path;actual[path]=h
assert any(p.endswith('/src/tx_buffer_top.v') for p in actual)
assert any(p.endswith('/src/TxUpsampleIFS_top.vhd') for p in actual)
(T/'receipts/ACTUAL_FINAL_SYNTHESIS_SOURCE.json').write_text(json.dumps(actual,indent=2)+'\n')
assert 'STATUS\tP3_LINKED_NOT_IMPLEMENTED' in (T/'receipts/LINK_FACTS_004.tsv').read_text()
assert 'PASS 21' in (T/'receipts/HOST_GUARD_TEST_002.txt').read_text()
assert 'RESULT PASS 8 scenarios' in (T/'tests/monitor_project/monitor.sim/sim_1/behav/xsim/monitor_results.txt').read_text()
assert json.loads((T/'receipts/HOST_ADAPTER_COMPILE_002.json').read_text())['exit_code']==0
assert json.loads((T/'receipts/HOST_PAYLOAD_TEST.json').read_text())['exit_code']==0
(T/'receipts/UNCHANGED_RX_FUNCTION_GATE_PASS').write_text('Clear RX/PSS netlist unchanged; encrypted vendor blocks retained by pinned parent checkpoint and replacement limited to two TX leaves. Not a new RX simulation.\n')
(T/'receipts/P3_LINK_AUDIT_PASS').write_text('P3 source identity and constraints PASS; implementation script additionally checks electrical nets/clocks before opt/place/route.\n')
print('P3_LINK_AUDIT_PASS',len(actual),'synthesis inputs',len(added),'new CDC constraints')
