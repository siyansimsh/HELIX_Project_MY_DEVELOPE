from pathlib import Path
import json,subprocess,hashlib,shutil
T=Path(__file__).resolve().parents[1];R=T.parents[1];E=R/'research/HELIX_E1_ATTENUATION_ENTRY_20261108_001';P=R/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001'
def desc(p):return dict(path=str(p),size_bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def run(name,args):
 with (T/'logs'/f'{name}.stdout').open('w') as o,(T/'logs'/f'{name}.stderr').open('w') as e:p=subprocess.run(args,cwd=R,stdout=o,stderr=e)
 (T/'receipts'/f'{name}.json').write_text(json.dumps(dict(argv=list(map(str,args)),exit_code=p.returncode),indent=2)+'\n');assert p.returncode==0,name
cc=json.loads((P/'receipts/HOST_ADAPTER_COMPILE_002.json').read_text())['command']
cc=[s.replace(str(P/'host/p3_application_adapter.cpp'),str(T/'source/p3_main.cpp')).replace(str(P/'host/p3_application_adapter.o'),str(T/'build/main.raw.o')).replace(str(P/'host/p3_application_adapter.d'),str(T/'build/main.d')) for s in cc]
run('compile_main',cc)
# The declaration TU includes frozen .cpp type definitions. Localize ONLY duplicate
# strong helper functions in this new TU. Shared inline state remains coalesced.
# No modification, weakening or replacement of the archived adapter object.
def symbols(path):
 rows=subprocess.check_output(['nm','--defined-only','--extern-only',str(path)],text=True).splitlines()
 return {x.split()[2]:x.split()[1] for x in rows if len(x.split())==3}
original=P/'host/p3_application_adapter.o';a=symbols(original);b=symbols(T/'build/main.raw.o')
duplicates=[n for n in a.keys()&b.keys() if a[n].isupper() and a[n] not in 'WV']
assert all(a[n]==b[n]=='T' for n in duplicates),[(n,a[n],b[n]) for n in duplicates]
symbol='_ZN10campaign_a7acquireIN14p3_application8HardwareEEEvRT_RNS_6LedgerE'
# Find mangled specialization using demangler so no assumed mangling is trusted.
u=subprocess.check_output(['nm','-u',str(T/'build/main.raw.o')],text=True)
matching=[]
for line in u.splitlines():
 name=line.split()[-1];dem=subprocess.check_output(['c++filt',name],text=True).strip()
 if dem=='void campaign_a::acquire<p3_application::Hardware>(p3_application::Hardware&, campaign_a::Ledger&)':matching.append(name)
assert len(matching)==1,matching
symbol=matching[0];assert symbol not in b and symbol in a
(T/'build/localize_helpers.txt').write_text('\n'.join(sorted(duplicates))+'\n')
run('localize_main_helpers',['objcopy','--localize-symbols='+str(T/'build/localize_helpers.txt'),str(T/'build/main.raw.o'),str(T/'build/main.o')])
old=json.loads((E/'acquisition_001/BUILD_COMMANDS.json').read_text())['link']
objects=old[2:old.index('-pthread')]
cmd=['g++',str(original),str(T/'build/main.o'),*objects,'-pthread','-Wl,-Map='+str(T/'build/link.map'),'-Wl,--trace-symbol='+symbol,'-o',str(T/'p3/acquisition_001/build/mp4_runner')]
run('link_main',cmd)
link=(T/'logs/link_main.stderr').read_text();assert str(original)+': definition of '+symbol in link and str(T/'build/main.o')+': reference to '+symbol in link
receipt=dict(status='SEALED_ADAPTER_LINKED_TO_LIVE_MAIN_PASS',adapter=desc(original),main_source=desc(T/'source/p3_main.cpp'),main_object=desc(T/'build/main.o'),binary=desc(T/'p3/acquisition_001/build/mp4_runner'),specialization_symbol=symbol,main_specialization_undefined=True,adapter_specialization_definition=True,localized_duplicate_helpers=sorted(duplicates),shared_state_localized=False,linked_objects=[desc(Path(x)) for x in objects],no_execution=True)
(T/'receipts/BINARY_LINK.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:receipt[k] for k in ('status','binary','specialization_symbol')},indent=2))
