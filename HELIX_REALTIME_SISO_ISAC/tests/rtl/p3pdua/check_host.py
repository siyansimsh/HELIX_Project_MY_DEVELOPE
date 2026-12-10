"""Check the newly registered image in the real dispatch and three localhost RF-path budgets."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SUB=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(SUB/'src'),str(SUB.parent)]
from helix_isac.capture.p3.session import run_offline, write_config
from helix_isac.capture.p3.emulator import P3BoardEmulator
from helix_isac.capture.p3.rd_loop import LiveRD
from helix_isac.storage import checked, descriptor, load


def test(build,out):
    images=json.loads((SUB/'runbooks/p3_p0/images.json').read_text())
    tree=ast.parse((SUB/'scripts/p3-session').read_text())
    names=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign)
               and any(isinstance(t,ast.Name) and t.id=='DRAIN_IMAGES' for t in node.targets))
    assert names==('P3PD','P3PDU','P3PDUA','P3PDUA_A2')
    # Judge each build by its own compiled registry and main source: a P3PDUA build must keep
    # rejecting images registered after it was built (P3PDUA_A2).
    own=build/'p3_session_main.cpp'
    cpp=(own if own.is_file() else SUB/'src/helix_isac/capture/p3/p3_session_main.cpp').read_text()
    fn=re.search(r'static bool has_burst_drain\(.*?\n}',cpp,re.S)[0]
    registered=set(re.findall(r'name == "([^"]+)" && sha == "([0-9a-f]{64})"',(build/'p3_boot_profiles.hpp').read_text()))
    drain_names=set(re.findall(r'qualified_image\("([^"]+)"',fn))
    # Offline mode intentionally skips the physical authorization parser. Test
    # its exact compiled image predicates separately, including wrong-SHA pairs.
    with tempfile.TemporaryDirectory(prefix='p3pdua-identity-') as temp:
        wd=Path(temp)
        source=wd/'image.cpp'
        source.write_text('#include <string>\n#include <iostream>\n#include "p3_boot_profiles.hpp"\n'+fn+
            '\nint main(int n,char** a){if(n!=3)return 2; std::cout<<qualified_image(a[1],a[2])<<has_burst_drain(a[2]);}\n')
        exe=wd/'id'
        subprocess.run(['g++','-std=c++17','-I',str(build),source,'-o',exe],check=True)
        for name,row in images.items():
            for other,key in images.items():
                value=subprocess.check_output([exe,name,key['sha256']],text=True)
                expected=str(int((name,key['sha256']) in registered))+str(int(any((n,key['sha256']) in registered for n in drain_names)))
                assert value==expected,(name,other,value,expected)
            assert subprocess.check_output([exe,name,'0'*64],text=True)=='00'
    wave=descriptor(SUB/'results/p3_replay_test_003/inputs/frame101_Waveform_0.bin')
    outcomes=[]
    for label,n,b in [('s4',16,0),('s5',64,0),('rdgui',16,3)]:
        total=n*(b or 1)
        folder=out/label
        config=write_config(folder,mode='OFFLINE_SHIM',run_id='AGC_'+label,max_seconds=60,
              max_grids=total,waveforms=[wave],replay_copies=n,burst_drain=True,rd_bursts=b)
        if b:
            viewer=LiveRD(config,headless=True)
            binaries=load(build/'BUILD_RECEIPT.json')
            with P3BoardEmulator(folder) as board, (folder/'session.stdout').open('x') as log:
                env=dict(os.environ,LD_PRELOAD=str(checked(binaries['shim'])),HELIX_P3_OFFLINE_SHIM_MAP=board.shim_map)
                proc=subprocess.Popen([str(checked(binaries['binary'])),'--offline-shim',str(config)],
                                      env=env,stdout=log,stderr=subprocess.STDOUT)
                code=viewer.follow(proc)
            display=load(folder/'RD_SESSION.json')
            assert display['valid_maps']==display['displayed']==b and not display['error']
            receipt=load(folder/'p3_run/P3_SESSION_RECEIPT.json')
        else:
            result=run_offline(build,config)
            code,receipt=result['returncode'],result['receipt']
        assert code==0 and receipt['status']=='COMPLETE' and int(receipt['completed_grids'])==total,receipt
        outcomes.append(dict(case=label,grids=total,receipt=descriptor(folder/'p3_run/P3_SESSION_RECEIPT.json')))
    (out/'HOST.json').write_text(json.dumps(dict(scope='LOCALHOST_SHIM_AND_COMPILED_IMAGE_PREDICATE',
        physical_authorization_exercised=False,build=descriptor(build/'BUILD_RECEIPT.json'),status='PASS',
        image_names=list(images),registered_in_build=sorted(n for n,_ in registered),
        drain_names_in_build=sorted(drain_names),unknown_sha_rejected=True,cases=outcomes),indent=2)+'\n')


if __name__=='__main__':test(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
