"""Exercise both real native entry points with socket creation prohibited by the kernel."""
import argparse
import contextlib
import ctypes
import io
import json
import os
from pathlib import Path
import runpy
import signal
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

from field_checks import ORIGINAL, PROJECT, SESSION, boot_fixture
from helix_isac.capture.p3 import ila_evidence as ev
from helix_isac.capture.p3.session import run_offline, write_config
from helix_isac.storage import atomic_json, checked, descriptor, load, sha256


def no_socket():
    lib=ctypes.CDLL('libseccomp.so.2')
    lib.seccomp_init.argtypes=[ctypes.c_uint32]
    lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p]
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_load.argtypes=[ctypes.c_void_p]
    ctx=lib.seccomp_init(0x7fff0000)  # default allow
    for name in (b'socket',b'connect',b'sendto',b'sendmsg',b'sendmmsg'):
        nr=lib.seccomp_syscall_resolve_name(name)
        if not ctx or nr<0 or lib.seccomp_rule_add(ctx,0x80000000,nr,0):
            raise RuntimeError('cannot install offline syscall filter')
    if lib.seccomp_load(ctx):
        raise RuntimeError('cannot load offline syscall filter')


def isolated(argv):
    env=dict(os.environ)
    env.pop('LD_PRELOAD',None)
    return subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--no-network-exec',*map(str,argv)],
                          env=env,text=True,capture_output=True,timeout=15)


def native_checks(parent, binary):
    ordinary=runpy.run_path(str(PROJECT/'scripts/p3-session'))['authorize']
    boot_fixture(parent)
    arm=parent/'opaque.txt'
    arm.write_bytes(b'Deliberately opaque to RF native. Not JSON.\n')
    a=SimpleNamespace(card_readback=parent/'put_K1.json',max_seconds=60,max_grids=16,replay_copies=16,
                      rd_bursts=0,operator='OFFLINE',session_id=SESSION,run_id='OFFLINE_S4',output=parent/'model.json')
    with contextlib.redirect_stdout(io.StringIO()),patch('builtins.input',return_value='yes'):
        ordinary(a,ila_arm_sha256=sha256(arm))
    good=load(a.output)
    normal_schema='HELIX_P3_RF_AUTHORIZATION_V1'
    cases={}
    for index in range(len(good['confirmations'])):
        a.output=parent/f'refuse_{index}.json'
        keys_seen=[]
        def refuse(line):
            keys_seen.append(line)
            return 'no' if len(keys_seen)==index+1 else 'yes'
        with contextlib.redirect_stdout(io.StringIO()),patch('builtins.input',side_effect=refuse):
            try:
                ordinary(a,ila_arm_sha256=sha256(arm))
            except SystemExit:
                pass
            else:
                raise AssertionError('declined questionnaire written')
        assert len(keys_seen)==len(good['confirmations']) and not a.output.exists()
    def case(label,cli='--ila-diagnostic',update=None,expected='',consumed=False,stop=False,program=None,
             config_patch=None):
        root=parent/label
        root.mkdir()
        auth_path=root/'AUTH.json'
        auth=dict(good,deadline_monotonic_ns=time.monotonic_ns()+58_000_000_000)
        auth.update(update or {})
        atomic_json(auth_path,auth)
        cfg=write_config(root/'S4',mode='PHYSICAL_CONDUCTED',run_id=a.run_id,max_seconds=60,max_grids=16,
                         waveforms=[descriptor(ev.WAVE)],authorization=auth_path,replay_copies=16,burst_drain=True,
                         ila_identity=dict(session_id=SESSION,boot_sha256=ev.BOOT,ila_arm_path=str(arm)))
        if config_patch:
            atomic_json(cfg,dict(load(cfg),**config_patch))
        if stop:
            (cfg.parent/'STOP_REQUEST.json').touch()
        marker=Path(str(auth_path)+'.consumed')
        if consumed:
            marker.write_bytes(b'PRECLAIM\n')
        proc=isolated([program or binary,cli,cfg])
        output=proc.stdout+proc.stderr
        assert proc.returncode>0 and expected.lower() in output.lower(), (label,proc.returncode,output)
        assert not (cfg.parent/'p3_run/AUTHORIZATION_CLAIM.json').exists()
        assert marker.exists()==consumed and (not consumed or marker.read_bytes()==b'PRECLAIM\n')
        cases[label]=output.strip().splitlines()[-1].replace(str(parent),'$TEST')
    case('ordinary_rejects_diagnostic','--physical',expected='RF_AUTHORIZATION_SCHEMA')
    case('diagnostic_rejects_ordinary',update=dict(schema=normal_schema),expected='RF_AUTHORIZATION_SCHEMA')
    case('diagnostic_rejects_tdm',update=dict(schema='P3_TDM_RF_AUTH_V2'),expected='RF_AUTHORIZATION_SCHEMA')
    legacy=checked(load(ORIGINAL/'BOOT_GATE/BOOT_GATE.json')['host'])
    case('pinned_normal_host_rejects_diagnostic','--physical',expected='RF_AUTHORIZATION_MISMATCH',program=legacy)
    case('arm_sha_changed',update=dict(ila_arm_sha256='0'*64),expected='opaque.txt')
    case('expired',update=dict(deadline_monotonic_ns=time.monotonic_ns()-1),expected='ILA_STOP_OR_DEADLINE')
    case('deadline_extended',update=dict(deadline_monotonic_ns=time.monotonic_ns()+150_000_000_000),expected='ILA_STOP_OR_DEADLINE')
    case('operator_stop',stop=True,expected='ILA_STOP_OR_DEADLINE')
    case('boot_session_changed',config_patch=dict(session_id='OTHER_BOOT'),expected='ILA_S4_SCOPE')
    case('boot_image_changed',config_patch=dict(boot_sha256='0'*64),expected='ILA_S4_SCOPE')
    case('extra_grid',update=dict(max_grids=17),expected='ILA_S4_SCOPE')
    case('wrong_run',update=dict(run_id='OTHER'),expected='RF_AUTHORIZATION_MISMATCH')
    k1=parent/'bad_k1.json'
    atomic_json(k1,dict(load(a.card_readback),verified_files=11))
    case('invalid_k1',update=dict(card_readback=descriptor(k1)),expected='P3_K1_MISMATCH')
    case('wrong_wave',config_patch=dict(input=dict(kind='STATIC',waveforms=[descriptor(arm)],repeat=1)),expected='ILA_S4_SCOPE')
    case('opaque_bytes_reach_single_use_check',consumed=True,expected='consumed')
    case('ordinary_reaches_single_use_check',cli='--physical',update=dict(schema=normal_schema),
         consumed=True,expected='consumed')
    # Use the archived V2.3 TDM config/Host. Change only the authority envelope,
    # the expired deadline and the output location inside the temporary fixture.
    archive=ev.RESULTS/'tdm23_20261207_230634'
    tdm=parent/'archived_tdm'
    tdm.mkdir()
    tdm_auth=tdm/'RF_AUTH.json'
    atomic_json(tdm_auth,dict(load(archive/'RF_AUTH.json'),schema=ev.SCHEMA,ila_arm_sha256=sha256(arm)))
    tdm_cfg=tdm/'P3_SESSION_CONFIG.json'
    atomic_json(tdm_cfg,dict(load(archive/tdm_cfg.name),authorization=descriptor(tdm_auth),
                            tdm_deadline_ns=time.monotonic_ns()+1_000_000_000))
    archived_binary=checked(load(ev.RESULTS/'demo_prep_002d/native/BUILD_RECEIPT.json')['binary'])
    pro=isolated([archived_binary,'--physical',tdm_cfg])
    assert pro.returncode>0 and 'RF_AUTHORIZATION_MISMATCH' in pro.stderr, (pro.returncode,pro.stderr)
    assert not Path(str(tdm_auth)+'.consumed').exists() and not (tdm/'p3_run/AUTHORIZATION_CLAIM.json').exists()
    cases['v23_tdm_rejects_diagnostic']=pro.stderr.strip()
    env_argv=[sys.executable,'-B',PROJECT/'scripts/p3-session']
    pro=isolated([*env_argv,'run','--run-dir',parent/'unused','--build',ev.BUILD,'--authorization',parent/'model.json',
                  '--run-id',a.run_id,'--grids','16','--max-seconds','60'])
    assert pro.returncode>0 and 'RF_AUTHORIZATION_SCHEMA' in pro.stderr
    old=checked(load(parent/'BOOT_GATE/S4/P3_SESSION_CONFIG.json')['authorization'])
    pro=isolated([sys.executable,'-B',PROJECT/'scripts/p3-session-ila','run',parent/'unused',SESSION,'--authorization',old])
    assert pro.returncode>0 and 'RF_AUTHORIZATION_SCHEMA' in pro.stderr
    return dict(native=cases,host_cross_rejections=2,questionnaire_single_refusals=len(good['confirmations']),
                syscall_filter='KILL_PROCESS on socket/connect/sendto/sendmsg/sendmmsg',arm_payload='opaque non-JSON bytes')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('kind',choices=['auth','shim'])
    p.add_argument('--receipt',required=True,type=Path)
    a=p.parse_args()
    build=load(ev.BUILD/'BUILD_RECEIPT.json')
    binary=checked(build['binary'])
    with tempfile.TemporaryDirectory(prefix='ila_offline_',dir=ev.RESULTS) as tmp:
        parent=Path(tmp)
        if a.kind=='auth':
            trap=isolated([sys.executable,'-c','import socket; socket.socket()'])
            assert trap.returncode==-signal.SIGSYS, ('socket filter self-test',trap.returncode,trap.stderr)
            result=native_checks(parent,binary)
        else:
            cfg=write_config(parent/'S4',mode='OFFLINE_SHIM',run_id='ILA_OFFLINE_SHIM_S4',max_seconds=60,max_grids=16,
                             waveforms=[descriptor(ev.WAVE)],replay_copies=16,burst_drain=True)
            out=run_offline(ev.BUILD,cfg,timeout=100)
            r=out['receipt']
            assert out['returncode']==0 and r['status']=='COMPLETE' and int(r['drain_status'])==0xd4d00010,r
            stamps=[load(cfg.parent/'p3_run'/f'Grid_{i}.json') for i in range(16)]
            assert len(stamps)==16 and int(r['trigger_tx_calls'])==1 and r['rx_enabled_after']=='false'
            result={key:r[key] for key in ('status','completed_grids','drain_sent','drain_received','drain_status','rx_enabled_after','trigger_tx_calls')}
        result.update(level='OFFLINE_'+a.kind.upper(),status='PASS',native_sha256=sha256(binary))
        print(json.dumps(result,indent=2))
        ev.publish_once(a.receipt.resolve(),result)


if __name__=='__main__':
    if sys.argv[1:2]==['--no-network-exec']:
        no_socket()
        os.execv(sys.argv[2],sys.argv[2:])
    main()
