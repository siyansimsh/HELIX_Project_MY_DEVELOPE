"""Compile the thin baseline adapter from pinned existing Host acquisition code.

Build/mocks only. This command never constructs a radio or grants RF authority.
"""
from __future__ import annotations
import argparse
import re
import subprocess
from .common import *

BASE=REPO/'results/operator_campaigns/fresh016_live_rx_monitor_phase1p5_nonintrusive_validation_001/preflight/live_adapter_001'
PINS={'barrier_repro_runner.cpp':'d649f989930d012c5f75e96f7af29ed5762829e330f4e239b7afd95d50ac73ed',
      'barrier_repro_core.hpp':'f9a075b91edc0689b4669ca0d5de314299712f803de2788714a999227d17441e'}

def build(output):
    root=new_root(output,'acquisition_build')
    for name,h in PINS.items():require(sha(BASE/name)==h,'ACQUISITION_SOURCE_CHANGED',name)
    text=(BASE/'barrier_repro_runner.cpp').read_text()
    header=text.split('\nint main(',1)[0]+'\n'
    # The entire Hardware, Mock, barrier and acquire bodies are unchanged.
    (root/'frozen_acquisition.hpp').write_text(header)
    source=REPO/'scripts/helix_host/acquisition/operator_adapter.cpp'
    old=load(BASE/'build/commands.json')[1]
    command=[];skip=False
    for arg in old:
        if skip:skip=False;continue
        if arg=='-o':skip=True;continue
        if arg.startswith('-Wl,-Map='):continue
        if arg==str(BASE/'barrier_repro_runner.cpp'):
            command.append(str(source));continue
        command.append(arg)
    executable=root/'helix_operator_acquisition'
    command.extend(['-I'+str(root),'-Wl,-Map='+str(root/'link.map'),'-o',str(executable)])
    put(root/'build_command.json',dict(argv=command,hardware_accessed=False))
    with (root/'build.stdout').open('x') as out,(root/'build.stderr').open('x') as err:
        p=subprocess.run(command,cwd=REPO,stdout=out,stderr=err)
    require(p.returncode==0,'ACQUISITION_BUILD_FAILED',root/'build.stderr')
    results=[]
    for scenario,expected in [('transition',0),('stale_one',2),('always_zero_timeout',2),('partial_fragment',2),('counter_drop',2),('tx_fail_-1',2)]:
        target=root/scenario
        p=subprocess.run([str(executable),'--mock',str(target),scenario],capture_output=True,text=True)
        result=load(target/'MOCK_RESULT.json');require(p.returncode==expected,'MOCK_EXPECTATION',scenario)
        require(result['hardware_accessed'] is False and result['actual_tx_reservations']==0,'MOCK_HARDWARE_BOUNDARY',scenario)
        results.append(dict(scenario=scenario,exit_code=p.returncode,result=result))
    p=subprocess.run([str(executable)],capture_output=True,text=True)
    require(p.returncode!=0,'DEFAULT_NO_ACTION','adapter must refuse no arguments')
    put(root/'MOCK_TEST_RESULTS.json',dict(status='PASS',cases=results,default_no_action=True,actual_tx_reservations=0))
    pins=(BASE/'barrier_repro_core.hpp').read_text()
    boot=re.search(r'kFresh016BootSha256\s*=\s*"([a-f0-9]{64})"',pins).group(1)
    spec=dict(contract='HELIX_ACQUISITION_ADAPTER_V1',interface='--request-json-v1',campaign_bound=False,
        recipe_id='per_attempt_rx_disabled_priming_1plus1_barrier',max_tx_per_invocation=2,budget_enforced=True,
        executable=descriptor(executable,root),reviewed_by='Host compilation and six mock cases; NOT live/RF approval',
        review_evidence=descriptor(root/'MOCK_TEST_RESULTS.json',root),eligible_boot_sha256=boot,
        source=descriptor(source),dependencies={name:descriptor(BASE/name) for name in PINS},
        status='HOST_COMPILE_AND_MOCK_ONLY_NOT_RF_VALIDATED',supports_only='canonical baseline 1+1; supplied single measured waveform; no multi-attempt invocation',
        hardware_accessed=False,actual_tx_reservations=0)
    spec['link_inputs']=[descriptor(Path(arg) if Path(arg).is_absolute() else REPO/arg) for arg in command if not arg.startswith('-') and arg.endswith(('.a','.o','.cpp'))]
    spec['generated_header']=descriptor(root/'frozen_acquisition.hpp',root)
    spec['pins_header']=descriptor(BASE/'build/campaign_pins.hpp')
    put(root/'BACKEND.json',spec)
    return root

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True)
    print(build(parser.parse_args().output))
