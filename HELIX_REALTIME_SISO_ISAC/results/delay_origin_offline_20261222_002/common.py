"""Only source archives named in 001's SHA manifest, plus read-only RTL provenance."""
import sys,os,json,csv,hashlib,io
from pathlib import Path as P
assert os.nice(0)==19 and __debug__ and sys.dont_write_bytecode
for n in ('OPENBLAS','OMP','MKL','NUMEXPR','BLIS','VECLIB_MAXIMUM'):
    os.environ[n+'_NUM_THREADS']='1'
import numpy as np
D=P(__file__).resolve().parent
R=D.parent
B=R.parents[1]
A=R/'delay_origin_offline_20261222_001'
M=A/'measured'
assert len(sys.argv)==2 and P(sys.argv[1]).name==sys.argv[1]
out=D/sys.argv[1]
assert out.resolve().parent==D
out.mkdir(exist_ok=True)
assert len(os.listdir('/proc/self/task'))==1
used={}
def digest(data):return hashlib.sha256(data).hexdigest()
def identity(p,expected=None):
    b=p.read_bytes();h=digest(b)
    assert not expected or expected==h,p
    used[p.relative_to(B).as_posix()]=h
    return b
def parse(p,root):
    return {root/k:v for v,k in (s.split('  ',1) for s in identity(p).decode().splitlines())}
pins=parse(A/'SHA256SUMS.txt',A)
pins.update(parse(M/'inputs.sha256',B))
def archive(p):
    assert p in pins,p
    return identity(p,pins[p])
def tsv(name):return list(csv.DictReader(io.StringIO(archive(M/name).decode()),delimiter='\t'))
def write(name,rows):
    with (out/name).open('x') as f:
        w=csv.DictWriter(f,list(rows[0]),delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)
def seal(name):
    for m in list(sys.modules.values()):
        v=getattr(m,'__file__',None)
        if v and P(v).resolve().is_relative_to(B) and v.endswith('.py'):
            p=P(v).resolve()
            if not p.is_relative_to(D):archive(p)
    (out/name).write_text(''.join(f'{v}  {k}\n' for k,v in sorted(used.items())))
    print(name,len(used),'nice',os.nice(0),'threads',len(os.listdir('/proc/self/task')))

