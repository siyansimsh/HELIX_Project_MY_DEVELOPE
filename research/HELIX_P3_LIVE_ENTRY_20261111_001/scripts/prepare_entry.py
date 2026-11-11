from pathlib import Path
import shutil,json,hashlib,difflib
T=Path(__file__).resolve().parents[1];R=T.parents[1];E=R/'research/HELIX_E1_ATTENUATION_ENTRY_20261108_001';P=R/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001'
def put(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def desc(p):return dict(path=str(p),size_bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
old=json.loads((E/'acquisition_001/BINDING.json').read_text()); oldspec=json.loads((E/'acquisition_001/RUNNER_SPEC.json').read_text())
for version in ['e81','p3']:
 V=T/version;A=V/'acquisition_001';A.mkdir(parents=True,exist_ok=True)
 for name in ['parent.py','fast_coordinator.py','fast_observer.py','manager_observer.py','observation_gate.py','resource_lease.py','fast_native.sh']:
  s=(E/name).read_text().replace('REPO = HERE.parents[1]',f'REPO = Path({str(R)!r})')
  if name=='parent.py':s=s.replace("import e1_policy","import e1_policy")
  if name=='fast_native.sh':s=s.replace('One predeclared E1 BW_LOW/QPSK three-chunk batch, e81.',f'One predeclared P3 comparison {version} BW_LOW/QPSK three-chunk batch.')
  (V/name).write_text(s)
 shutil.copytree(E/'acquisition_001/child',A/'child',ignore=shutil.ignore_patterns('__pycache__'))
 shutil.copy2(E/'acquisition_001/PENDING_LIVE_COMMAND.sh',A/'PENDING_LIVE_COMMAND.sh')
 (A/'build').mkdir();(A/'identities').mkdir()
 boot=old['boot_image'] if version=='e81' else desc(P/'artifacts/BOOT_HELIX_P3_GRID_PRELOAD_E81_001.bin')
 children=[]
 for c in old['children']:
  c=dict(c)
  if version=='p3':
   plan=json.loads(Path(c['plan']['path']).read_text());plan['boot_image']=boot;plan['boot_sha256']=boot['sha256'];plan['candidate']='HELIX_P3_GRID_PRELOAD_E81_001'
   path=A/'plans'/f"CHUNK_{c['wire_index']}_PLAN.json";put(path,plan);c['plan']=desc(path)
  children.append(c)
 spec=dict(oldspec)
 if version=='p3':
  spec['boot_image']=boot;spec['boot_build_manifest']=desc(P/'artifacts/BOOT_MANIFEST.json');spec['chunk_plan_sha256']={str(c['wire_index']):c['plan']['sha256'] for c in children};spec['scope']='P3_LIVE_ENTRY_SAME_SEALED_ADAPTER_OBJECT';spec['integrated_result']=desc(P/'FINAL_RESULT.json')
 put(A/'RUNNER_SPEC.json',spec)
 if version=='e81':shutil.copy2(E/'acquisition_001/RUNNER_SPEC.json',A/'RUNNER_SPEC.json');shutil.copy2(E/'acquisition_001/build/mp4_runner',A/'build/mp4_runner')
 put(V/'VERSION.json',dict(version=version,candidate='e81' if version=='e81' else 'HELIX_P3_GRID_PRELOAD_E81_001',boot_image=boot,original_binding=desc(E/'acquisition_001/BINDING.json'),children=children))
# Compile a new main which calls the existing explicit template in the sealed object.
# The original object is linked unchanged. It keeps the actual acquisition/control body.
src=(E/'acquisition_001/source/mp4_runner.cpp').read_text();main=src.split('#ifndef MP4_NO_MAIN\n',1)[1].rsplit('#endif',1)[0]
main=main.replace('const auto p=plan(argv[2]);','const auto p=entry_plan(argv[2]);').replace('validated_boot(p)','entry_boot(p)')
main=main.replace('campaign_a::kSpecPath','entry_spec_path').replace('campaign_a::kSpecSha256','entry_spec_sha')
main=main.replace('auto cfg=config(host,run_id,argc,argv);','auto cfg=config(host,run_id,argc,argv);\n        cfg.boot_image_sha256=entry_boot(p);')
main=main.replace('ApplicationHardware io(cfg,record,log,p);','p3_application::Hardware io(cfg,record,log,p);')
main=main.replace('campaign_a::acquire(io,ledger); record.capture_status=', 'p3_acquire_entry(io,ledger); record.capture_status=')
# Do not expose old generic --mock or hidden live CLI through the new main.
a=main.index('        if(mode=="--mock") {');b=main.index('        if(mode=="--offline-boot-check")',a);main=main[:a]+main[b:]
main=main.replace('        const std::string mode=argv[1];','''        const std::string mode=argv[1];
        if(mode=="--entry-identity") { std::cout<<"HELIX_P3_GRID_PRELOAD_E81_001 sealed-object acquire<p3_application::Hardware>\\n";return 0; }
''')
# Guard STOP immediately before creating board-capable Hardware.
main=main.replace('        p3_application::Hardware io(cfg,record,log,p);','''        require(!fs::exists(out/"P3_STOP.json"),"P3_STOP_ALREADY_PRESENT");
        const auto session_for_stop=campaign_a::read_json(argv[5]);
        const fs::path campaign_root=fs::path(session_for_stop.get<std::string>("e1_campaign.path")).parent_path();
        require(!fs::exists(campaign_root/"STOP.json"),"P3_CAMPAIGN_STOPPED");
        Json dispatch;dispatch.put("adapter","p3_application::Hardware");dispatch.put("sealed_object_sha256",sealed_adapter_sha);
        dispatch.put("entry","sealed acquire specialization");dispatch.put("runner_sha256",cfg.runner_sha256);
        campaign_a::exclusive_text(out/"P3_ADAPTER_DISPATCH.json",campaign_a::json_text(dispatch));
        p3_application::Hardware io(cfg,record,log,p);''')
# pin gate new spec without changing the old object/reference config identity.
bootfn=src[src.index('std::string validated_boot('):src.index('RunnerConfig config(')]
bootfn=bootfn.replace('validated_boot','entry_boot').replace('Json plan(','Json entry_plan(').replace('campaign_a::kSpecPath','entry_spec_path').replace('campaign_a::kSpecSha256','entry_spec_sha')
adapter=(P/'host/p3_application_adapter.cpp').read_text();body=adapter[adapter.index('namespace p3_application {'):adapter.index('// Force compile-time')]
header=f'''#define MP4_NO_MAIN
#include "{E}/acquisition_001/source/mp4_runner.cpp"
#include "{P}/host/p3_contract.hpp"
{body}
extern template void campaign_a::acquire<p3_application::Hardware>(p3_application::Hardware&,campaign_a::Ledger&);
namespace {{
constexpr const char* entry_spec_path="{T}/p3/acquisition_001/RUNNER_SPEC.json";
constexpr const char* entry_spec_sha="{desc(T/'p3/acquisition_001/RUNNER_SPEC.json')['sha256']}";
constexpr const char* sealed_adapter_sha="{desc(P/'host/p3_application_adapter.o')['sha256']}";
using namespace bracketed;
{bootfn}
// noinline trampoline has an unresolved relocation to the sealed specialization.
__attribute__((noinline)) void p3_acquire_entry(p3_application::Hardware& io,campaign_a::Ledger& ledger) {{
 campaign_a::acquire<p3_application::Hardware>(io,ledger);
}}
}}
'''
(T/'source/p3_main.cpp').write_text(header+main)
(T/'source/main_binding.patch').write_text(''.join(difflib.unified_diff(src.split('#ifndef MP4_NO_MAIN\n',1)[1].rsplit('#endif',1)[0].splitlines(True),main.splitlines(True),fromfile='sealed E1 main',tofile='P3 live main')))
put(T/'receipts/PREPARATION.json',dict(sealed_adapter=desc(P/'host/p3_application_adapter.o'),new_main=desc(T/'source/p3_main.cpp'),production_changed=False))
