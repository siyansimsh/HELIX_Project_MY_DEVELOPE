#!/usr/bin/env python3
# No realignment: compare each RF cycle against the sealed P3 fixed S3 trace.
from pathlib import Path
import csv,json,hashlib,re
T=Path(__file__).resolve().parents[1];A=T.parent/'HELIX_P3_TX_REPLAY_20261110_001/fixed_drain/runs/S3';B=T/'tests/integrated_S3'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
log=(B/'project/tx_prefix.sim/sim_1/behav/xsim/simulate.log').read_text(errors='replace')
assert not re.search(r'(^|\n)(Fatal|Error):',log), 'simulation asserted'
status=(B/'p3_status.txt').read_text().strip().splitlines()
assert len(status)==7 and status[-1]=='PASS six actual AXI completion reads',status
status=status[:6]
parsed=[]
for i,line in enumerate(status,1):
 m=re.fullmatch(r'frame=(\d+|x),status=([0-9a-fA-F]{8}),response=0',line)
 assert m,line
 raw=int(m[2],16);assert raw==0xd3010000+i*0x1111,(i,line)
 parsed.append({'read_ordinal':i,'testbench_frame_label':None if m[1]=='x' else int(m[1]),'raw':f'{raw:08x}','response':0,'all_four_counters':i,'faults':0,'busy':0,'permit':1})
print('AXI_STATUS',parsed)
# All original data/valid/last/ready/trigger fields must be cycle-identical.
# up_busy changed deliberately: the old unconnected overflow counter is now real busy.
cols=None;rows=0;frames=[];current=None;first=None;seen_input=False;pre_arm_ready=[]
with (A/'rf.csv').open() as fa,(B/'rf.csv').open() as fb:
 ra=csv.DictReader(fa);rb=csv.DictReader(fb)
 assert ra.fieldnames==rb.fieldnames
 cols=[x for x in ra.fieldnames if x!='up_busy']
 for x,y in zip(ra,rb,strict=True):
  rows+=1
  differences={k:[x[k],y[k]] for k in cols if x[k]!=y[k]}
  # New arm gate deliberately holds input ready low before first input.
  # No input/output sample exists in this interval; no alignment is changed.
  if differences=={'cdc_ready':['1','0']} and not seen_input and x['cdc_valid']==y['cdc_valid']=='0' and x['dac_valid']==y['dac_valid']=='0':
   pre_arm_ready.append(int(y['cycle']));differences={}
  if x['cdc_valid']=='1' or y['cdc_valid']=='1':seen_input=True
  if differences:
   first={'row':rows,'cycle':x['cycle'],'fields':differences}
   break
  if y['dac_valid']=='1':
   if current is None:current={'first_cycle':int(y['cycle']),'beats':0,'tlast_cycles':[],'sha':hashlib.sha256()}
   current['beats']+=1;current['last_cycle']=int(y['cycle']);current['sha'].update(bytes.fromhex(y['dac_data']))
   if y['dac_last']=='1':current['tlast_cycles'].append(int(y['cycle']))
  elif current:
   current['sha256']=current.pop('sha').hexdigest();frames.append(current);current=None
assert first is None,first
if current:current['sha256']=current.pop('sha').hexdigest();frames.append(current)
assert len(frames)==6,frames
for i,f in enumerate(frames):
 assert f['beats']==123776 and f['last_cycle']-f['first_cycle']+1==123776,f
 assert len(f['tlast_cycles'])==1,f
 # prefix_tb asserts raw status == d301NNNN after each output tail.
 assert re.search(f'd301{(i+1)*0x1111:04x}',status[i],re.I),status[i]
# Follow existing FIFO empty-read/fault traces, rather than inferring from output alone.
for name in ['ofdm.csv','upsample.csv','udp.csv']:
 assert sha(A/name)==sha(B/name),f'{name}: changed internal/input trace'
reservation_pre_arm=[];seen=False
with (A/'reservation.csv').open() as fa,(B/'reservation.csv').open() as fb:
 for x,y in zip(csv.DictReader(fa),csv.DictReader(fb),strict=True):
  d={k:[x[k],y[k]] for k in x if x[k]!=y[k]}
  if d=={'input_ready':['1','0']} and not seen and x['input_valid']==y['input_valid']=='0' and y['collect_count']=='0' and y['output_valid']=='0':
   reservation_pre_arm.append(int(y['cycle']));d={}
  if x['input_valid']=='1' or y['input_valid']=='1':seen=True
  assert not d,(x['cycle'],d)
# The original E2 reservation observer numbers its same edge one higher than rf.csv.
assert reservation_pre_arm==[c+1 for c in pre_arm_ready],(reservation_pre_arm,pre_arm_ready)
result={'status':'P3_INTEGRATION_REGRESSION_PASS','six_frames':frames,'cycle_exact_rows':rows,
'compared_columns':cols,'pre_first_input_ready_held_low_by_arm_gate':{'cycles':pre_arm_ready,'input_valid_zero':True,'output_valid_zero':True},'excluded_field':{'up_busy':'replaced unused overflow counter with real monitor busy; not a data/timing signal'},
'axi_readbacks':parsed,'raw_axi_readback_lines':status,'testbench_frame_label_note':'XSim wrote frame=x; this display label is UNKNOWN and is not used. Independent checker requires exactly six known 32-bit replies D3011111 through D3016666, AXI response0 and unchanged full six-frame trace.','unchanged_internal_traces':['ofdm.csv','upsample.csv','udp.csv'],'reservation_all_other_fields_exact':True,'reservation_pre_arm_ready_cycles':reservation_pre_arm,
'baseline':str(A),'candidate':str(B),'baseline_rf_sha256':sha(A/'rf.csv'),'candidate_rf_sha256':sha(B/'rf.csv'),
'new_start_delay_clocks_vs_fixed_P3':[0]*6,'realignment_used':False,'golden_changed':False,'new_tail_window_change':False}
(T/'receipts/INTEGRATION_REGRESSION.json').write_text(json.dumps(result,indent=2)+'\n')
(T/'receipts/P3_INTEGRATION_REGRESSION_PASS').write_text(result['status']+'\n')
print(result['status'],rows,'cycles',len(frames),'frames')
