"""Exercise actual K1 selection without persisting authorization or starting a session."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

out = Path(__file__).resolve().parent
project = out.parents[1]
entry = project / 'scripts/p3-session'
with patch.object(argparse.ArgumentParser, 'parse_args', return_value=SimpleNamespace(fn=lambda args: None)):
    module = runpy.run_path(str(entry))
state = module['authorize'].__globals__
registry = project / 'runbooks/p3_p0/images.json'
images = json.loads(registry.read_text())
prior = json.loads(subprocess.check_output(['git', 'show', '87d073732:HELIX_REALTIME_SISO_ISAC/runbooks/p3_p0/images.json']))
assert images == dict(prior, P3PDU=images['P3PDU'])
builddir = project / 'results/p3pdu_host_001'
build = json.loads((builddir / 'BUILD_RECEIPT.json').read_text())
w = project / 'results/p3_replay_test_003/inputs/frame101_Waveform_0.bin'
k1_path = out / 'memory_only_k1'
auth_path = out / 'memory_only_auth'
seen = {}
class ConfigReached(Exception):
    pass

def compile_probe():
    src = out / 'profiles.cpp'
    obj = out / 'profiles.o'
    exe = out / 'profiles'
    native = Path(build['main']['path']).read_text()
    assert native.count('int main(int argc,char** argv)') == 1
    native = native.replace('int main(int argc,char** argv)', 'int unused_session_main(int argc,char** argv)')
    src.write_text(native + '\nint main(int n,char** a) { if(n!=4) return 2;\n'
                   '  return (int(p3c::qualified_image(a[1],a[2])) + 2*int(p3c::has_burst_drain(a[2]))) == std::stoi(a[3]) ? 0 : 1; }\n')
    cc = build['steps'][0]['command'].copy()
    cc[cc.index('-c') + 1] = str(src)
    cc[cc.index('-o') + 1] = str(obj)
    ld = [str(obj) if arg == str(builddir / 'p3_session_main.o') else arg for arg in build['steps'][1]['command']]
    ld = [x for x in ld if not x.startswith('-Wl,-Map=')]
    ld[ld.index('-o') + 1] = str(exe)
    with (out / 'compile.log').open('w') as log:
        for cmd in (cc, ld):
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
    return exe

probe = compile_probe()
cases = {}
for name, image in images.items():
    sha = image['sha256']
    can_drain = name in ('P3PD', 'P3PDU')
    subprocess.run([probe, name, sha, str(1 + 2 * can_drain)], check=True)
    for other in images.keys() - {name}:
        subprocess.run([probe, other, sha, str(2 * can_drain)], check=True)
    for copies, bursts in [(0,0),(16,0),(16,2)]:
        expected = not copies or name == 'P3P' and not bursts or can_drain
        auth = {}
        k1 = dict(image=name, boot_sha256=sha, status='PASS', method='O_DIRECT', action='put', verified_files=12, uuid='15FA-1B2F')
        def read(p):
            return {registry:images,k1_path:k1,auth_path:auth,builddir/'BUILD_RECEIPT.json':build}[p]
        def config(*args,**kwargs):
            assert kwargs['burst_drain'] == bool(copies and can_drain)
            assert kwargs['rd_bursts'] == bursts
            raise ConfigReached
        count = copies * (bursts or 1) or 1
        args = SimpleNamespace(output=auth_path, card_readback=k1_path, rd_bursts=bursts, replay_copies=copies,
                               max_grids=count, run_id='SIM', session_id='SIM', operator='SIM', max_seconds=30,
                               run_dir=out, build=builddir, waveform=[str(w)], authorization=auth_path, grids=count,
                               priming='SESSION_ONCE',no_rx_flush=False,no_fragmenter_wait=False)
        with patch.dict(state,load=read,atomic_json=lambda _p,v:auth.update(v),descriptor=lambda p:{'path':str(p)},
                        preflight_host=lambda:[],write_config=config), patch('builtins.input',return_value='yes'), contextlib.redirect_stdout(io.StringIO()):
            try:
                state['authorize'](args)
            except SystemExit:
                assert not expected and not auth
            else:
                assert expected and auth['boot_sha256'] == sha
                try:
                    state['run'](args)
                except ConfigReached:
                    pass
                else:
                    raise AssertionError('mock config not reached')
        cases[f'{name}/{copies}/{bursts}'] = 'ACCEPT' if expected else 'REJECT'
subprocess.run([probe,'P3PDU','0'*64,'0'],check=True)
assert not auth_path.exists() and not k1_path.exists()
r = dict(status='PASS',scope='OFFLINE_MEMORY_ONLY_OPERATOR_AND_NATIVE_IDENTITY_HELPERS',
         historical_registry_preserved=True, binary=build['binary'], cases=cases,
         native='all 4 registered identities, 12 crossed labels, 1 unknown digest')
(out/'RECEIPT.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['native'],len(cases),'operator cases')
