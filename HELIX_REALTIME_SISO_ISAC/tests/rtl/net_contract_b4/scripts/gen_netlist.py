#!/usr/bin/env python3
"""Generate SV net declarations + instantiations for a subset of BD cells from a hwh.
usage: gen_netlist.py <hwh> <outdir> <inst=module[:#(params)]> ...
Nets driven by included cells are wires; nets driven by xlconstant become constants;
all other nets that reach an included cell are TB-driven (logic) and reported."""
import re,sys,os
hwh,out=sys.argv[1],sys.argv[2]
spec={}
for a in sys.argv[3:]:
    inst,mod=a.split('=',1); spec[inst]=mod
t=open(hwh,errors='replace').read()
mods={}
for m in re.finditer(r'<MODULE ([^>]*)>',t):
    a=m.group(1); i=re.search(r'INSTANCE="([^"]+)"',a)
    if not i: continue
    e=t.find('</MODULE>',m.start()); blk=t[m.start():e]
    ty=re.search(r'MODTYPE="([^"]+)"',a).group(1)
    params=dict(re.findall(r'<PARAMETER NAME="([^"]+)" VALUE="([^"]*)"',blk[:blk.find('<PORTS>')]))
    ports=[]
    ps=blk[blk.find('<PORTS>'):blk.find('</PORTS>')]
    for pm in re.finditer(r'<PORT\b([^>]*?)(/>|>)',ps):
        pa=pm.group(1)
        g=lambda k:(re.search(r'\b%s="([^"]*)"'%k,pa) or [None,None])[1]
        name=g('NAME'); d=g('DIR'); l=g('LEFT'); r=g('RIGHT'); s=g('SIGNAME')
        w=abs(int(l)-int(r))+1 if l is not None and r is not None else 1
        ports.append(dict(name=name,dir=d,width=w,vec=l is not None,sig=s if s and s!='__NOC__' else None))
    mods[i.group(1)]=dict(type=ty,params=params,ports=ports)
for k in spec: assert k in mods,k
# net driver map over the whole design
drv={};loads={}
for inst,mm in mods.items():
    for p in mm['ports']:
        if not p['sig']: continue
        if p['dir']=='O': drv.setdefault(p['sig'],[]).append((inst,p['name'],p['width']))
        else: loads.setdefault(p['sig'],[]).append((inst,p['name'],p['width']))
decl={};tbd=[];consts={}
for inst in spec:
    for p in mods[inst]['ports']:
        s=p['sig']
        if not s: continue
        w=max([p['width']]+[x[2] for x in drv.get(s,[])+loads.get(s,[])])
        decl[s]=max(decl.get(s,0),w)
for s,w in decl.items():
    ds=drv.get(s,[])
    if any(d[0] in spec for d in ds): kind='wire'
    elif ds and mods[ds[0][0]]['type']=='xlconstant':
        kind='const'; pv=mods[ds[0][0]]['params']; consts[s]=(pv.get('CONST_VAL','0'),pv.get('CONST_WIDTH',str(w)))
    else: kind='tb'; tbd.append((s,w,ds,[l for l in loads.get(s,[]) if l[0] in spec]))
    decl[s]=(w,kind)
with open(os.path.join(out,'nets.svh'),'w') as f:
    for s,(w,k) in sorted(decl.items()):
        rng='' if w==1 else '[%d:0] '%(w-1)
        if k=='tb': f.write('logic %s%s = 0;\n'%(rng,s))
        elif k=='const':
            v,cw=consts[s]; v=v.strip(); 
            if v.lower().startswith('0x'): v="%d'h%s"%(w,v[2:])
            else: v="%d'd%s"%(w,v)
            f.write('wire %s%s = %s;\n'%(rng,s,v))
        else: f.write('wire %s%s;\n'%(rng,s))
with open(os.path.join(out,'insts.svh'),'w') as f:
    for inst,mod in spec.items():
        f.write('%s %s (\n'%(mod,inst))
        lines=[]
        for p in mods[inst]['ports']:
            if p['sig']: lines.append('  .%s(%s)'%(p['name'],p['sig']))
            elif p['dir']=='I': lines.append("  .%s(%d'd0)"%(p['name'],p['width']))
            else: lines.append('  .%s()'%p['name'])
        f.write(',\n'.join(lines)+'\n);\n\n')
with open(os.path.join(out,'tb_driven.tsv'),'w') as f:
    f.write('net\twidth\toriginal_driver\tloads_in_tb\n')
    for s,w,ds,ls in sorted(tbd):
        f.write('%s\t%d\t%s\t%s\n'%(s,w,';'.join('%s.%s'%(a,b) for a,b,_ in ds) or 'NONE',';'.join('%s.%s'%(a,b) for a,b,_ in ls)))
print('nets',len(decl),'tb_driven',len(tbd),'consts',len(consts))
