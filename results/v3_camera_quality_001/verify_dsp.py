import re,hashlib,json,difflib
from pathlib import Path
r=Path('/home/lab609/HELIX_Project_My_Develope'); w=Path(__file__).resolve().parent
can=r/'matlab/helix_host_backend.m';roll=r/'HELIX_REALTIME_SISO_ISAC/results/tdm3_phone_role_20261208_150124/decoder/timed_worker/helix_isac_rolling_worker.m'
def func(p,name):
 t=p.read_text();blocks=re.split(r'(?m)(?=^function )',t); matches=[b for b in blocks if b.startswith('function') and name in b.splitlines()[0]]
 return [line.strip() for line in matches[0].splitlines() if line.strip() and not line.strip().startswith(('%','helix_persistent_mark('))]
results={}
for name in ('build_decoder(','decode_received_grid('):
 a=func(can,name);b=func(roll,name)
 diff=list(difflib.unified_diff(a,b,n=1));print(name,len(a),len(b),'diff count',len(diff),'\n'.join(diff[:38]))
 results[name]={'identical_excluding_comments_blank_lines_and_timing_marks':a==b,'canonical_lines':len(a),'worker_lines':len(b),'canonical_normalized_sha256':hashlib.sha256('\n'.join(a).encode()).hexdigest(),'worker_normalized_sha256':hashlib.sha256('\n'.join(b).encode()).hexdigest(),'diff':diff}
(w/'decoder_equivalence.json').write_text(json.dumps(results,indent=2))
