"""Offline field Tcl replay. Hardware Manager commands are supplied only by Tcl doubles."""
import argparse
import csv
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT/'src'))
from helix_isac.capture.p3 import ila_evidence as ev
from helix_isac.storage import atomic_json, checked, descriptor, load, sha256

SESSION = 'P3PDUA_OFFLINE_FIXTURE'
ORIGINAL = ev.RESULTS/'p3_lab_20261207_P3PDUA_boot4'
SOURCE_CSV = ev.RESULTS/'p3_lab_20261207_P3PDUA_boot5/ILA/rehearsal1.csv'


def boot_fixture(parent):
    stage = parent/'BOOT_GATE/S4'
    native = stage/'p3_run'
    native.mkdir(parents=True)
    k1 = parent/'put_K1.json'
    atomic_json(k1, load(ORIGINAL/k1.name))
    auth = parent/'BOOT_GATE/AUTH.json'
    source = ORIGINAL/'BOOT_GATE/S4/P3_SESSION_CONFIG.json'
    old_auth = load(checked(load(source)['authorization']))
    run_id = SESSION+'_BOOT_GATE_S4'
    atomic_json(auth, dict(old_auth, session_id=SESSION, run_id=run_id, card_readback=descriptor(k1)))
    cfg = stage/'P3_SESSION_CONFIG.json'
    atomic_json(cfg, dict(load(source), run_id=run_id, authorization=descriptor(auth)))
    receipt = native/'P3_SESSION_RECEIPT.json'
    atomic_json(receipt, dict(load(source.parent/'p3_run'/receipt.name), run_id=run_id, config_sha256=sha256(cfg)))
    atomic_json(native/'AUTHORIZATION_CLAIM.json', dict(session_id=SESSION, run_id=run_id,
                config_sha256=sha256(cfg), authorization_sha256=sha256(auth)))
    atomic_json(stage.parent/'BOOT_GATE.json', dict(load(ORIGINAL/'BOOT_GATE/BOOT_GATE.json'),
                session=SESSION, run_id=run_id, receipt=descriptor(receipt)))


def synthetic_capture(path, profile):
    with SOURCE_CSV.open() as f:
        header, radix, template = [next(csv.reader(f)) for _ in range(3)]
    keys = ev.NAMES
    position = {'A': 0, 'E': 257, 'S4': 1024}[profile]
    with path.open('x',newline='') as f:
        writer=csv.writer(f)
        writer.writerows((header,radix))
        for i in range(131072):
            row=dict(zip(header,template))
            row.update({'Sample in Buffer':i,'Sample in Window':i,'TRIGGER':int(i==position)})
            if profile in ('A','E'):
                row[keys['rst']]=1
                row[keys['valid']]=0
            if profile=='S4':
                rel=(i-1024)%123776
                row[keys['rst']]=1
                row[keys['valid']]=int(rel%8==0)
                row[keys['marker']+'[0:0]']=int(rel==0)
                row[keys['busy']]=int(rel!=0)
                row[keys['count']+'[11:0]']=format(0 if rel==0 else 1088+(rel-123712)//8 if rel>=123712 else 1,'x')
                row[keys['sym']+'[5:0]']='d' if rel>=123712 else '0'
            writer.writerow(row.values())


def prearm_fixtures(parent):
    source = parent/'mock_a.csv'
    synthetic_capture(source,'A')
    with source.open(newline='') as f:
        reader = csv.reader(f)
        header, radix, w0, w1 = [next(reader) for _ in range(4)]
    valid = header.index(ev.NAMES['valid'])
    bad = parent/'bad_prearm'
    trace = bad/'rehearsal_wait/PREARM.csv'
    trace.parent.mkdir(parents=True)
    for value, expected in [('1', "got '1'"), ('X', "got 'X'"), ('0', 'expected 131072, got 2')]:
        w1[valid] = value
        with trace.open('w',newline='') as f:
            csv.writer(f).writerows([header,radix,w0,w1])
        try:
            ev.check_prearm_tvalid(bad)
        except ValueError as exc:
            assert expected in str(exc)
        else:
            raise AssertionError(f'invalid pre-arm CSV passed: {value}')
        if value=='1':
            (parent/'mock_a_high.csv').write_bytes(trace.read_bytes())


def calibration_fixture(root):
    arm=ev.ready_arm(root,SESSION)
    auth=root/'RF_AUTH.json'
    atomic_json(auth,dict(run_id=root.name,schema=ev.SCHEMA,session_id=SESSION,ila_arm_sha256=sha256(arm)))
    native=root/'S4/p3_run'
    native.mkdir(parents=True)
    cfg=root/'S4/P3_SESSION_CONFIG.json'
    atomic_json(cfg,dict(session_id=SESSION,boot_sha256=ev.BOOT,ila_arm_path=str(arm),authorization=descriptor(auth)))
    atomic_json(native/'AUTHORIZATION_CLAIM.json',dict(run_id=root.name,session_id=SESSION,
                authorization_sha256=sha256(auth),config_sha256=sha256(cfg)))
    atomic_json(native/'P3_SESSION_RECEIPT.json',dict(run_id=root.name,status='COMPLETE',completed_grids='16',
                drain_status=str(0xd4d00010),config_sha256=sha256(cfg),boot_sha256_pinned=ev.BOOT,
                trigger_tx_calls='1',stats=dict(done32_before='0',done32_after='16'),
                authorization_schema=ev.SCHEMA,cleanup_error='',first_error='',rx_enabled_after='false'))
    synthetic_capture(arm.with_name('CAPTURE.csv'),'S4')
    arm.with_name('CAPTURE.ila').write_bytes(b'TEST DOUBLE ONLY')
    ev.record_upload(root,'s4_normal','FULL')
    cal=runpy.run_path(str(PROJECT/'scripts/p3-session-ila'))['calibrate']
    with patch('builtins.input',return_value='no'):
        try:
            cal(root,SESSION)
        except ValueError as exc:
            assert 'unconfirmed' in str(exc)
        else:
            raise AssertionError('unconfirmed mapping accepted')
    assert not (root/'CALIBRATION.json').exists()
    with patch('builtins.input',return_value='yes'):
        cal(root,SESSION)
    assert ev.calibrated_busy(root,SESSION)==1
    return load(root/'CALIBRATION.json')['marker']


def evidence_negatives(parent, root):
    bad = parent/'bad_wait'
    stage = bad/'rehearsal_wait'
    stage.mkdir(parents=True)
    normal = list(range(0, 180001, 20000))
    outcomes = []
    for label, times, states in (
        ('short_A', normal[:-1], ['WAITING FOR TRIGGER']*9),
        ('gap_over_30s', [0, 35000, *normal[2:]], ['WAITING FOR TRIGGER']*10),
        ('A_left_WAIT', normal, ['WAITING FOR TRIGGER']*9+['FULL'])):
        (stage/'STATUS.tsv').write_text('monotonic_ms\tstatus\n'+''.join(
            f'{t}\t{s}\n' for t,s in zip(times,states)))
        try:
            ev.finish_wait(bad)
        except ValueError as exc:
            assert 'A needs continuous WAIT' in str(exc)
            outcomes.append(label)
        else:
            raise AssertionError(label)
    terminal = root/'S4/p3_run/P3_SESSION_RECEIPT.json'
    complete = load(terminal)
    atomic_json(terminal, dict(complete,status='FAULT_STOPPED',first_error='BURST_EXTRA_WINDOW_OR_LOSS'))
    assert ev.s4_terminal(root,SESSION)['status']=='FAULT_STOPPED'
    atomic_json(terminal, dict(complete,stats=dict(done32_before='0',done32_after='14')))
    try:
        ev.s4_terminal(root,SESSION)
    except ValueError as exc:
        assert 'TX completion unconfirmed' in str(exc)
        outcomes.append('incomplete_TX_before_upload')
    else:
        raise AssertionError('unconfirmed TX allowed export')
    atomic_json(terminal, complete)
    # A reset-low trigger sample with tvalid high must also fail at CSV upload verification.
    high = {'TRIGGER':'1', ev.NAMES['rst']:'0', ev.NAMES['valid']:'1'}
    with patch.object(ev, 'samples', return_value=[(257, high)]):
        try:
            ev.record_upload(root,'rehearsal_full','FULL')
        except ValueError as exc:
            assert 'E trigger requires tvalid low' in str(exc)
            outcomes.append('E_trigger_tvalid_high')
        else:
            raise AssertionError('E accepted a tvalid-high trigger sample')
    # Modify only the disposable synthetic positive-control data.
    path = root/'rehearsal_full/CAPTURE.ila'
    with path.open('ab') as f:
        f.write(b'CHANGED')
    try:
        ev.ready_arm(root,SESSION)
    except ValueError as exc:
        assert 'identity mismatch' in str(exc)
        outcomes.append('E_hash_changed')
    else:
        raise AssertionError('changed E capture accepted')
    return outcomes


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--wall',action='store_true')
    p.add_argument('--receipt',type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='ila_offline_',dir=ev.RESULTS) as tmp:
        parent=Path(tmp)
        root=parent/'OFFLINE_ILA_S4'
        boot_fixture(parent)
        prearm_fixtures(parent)
        synthetic_capture(parent/'mock_e.csv','E')
        with tempfile.NamedTemporaryFile(prefix='p3-ila-host-test-') as snapshot:
            baseline = dict(os.environ, PYTHONHOME='/missing/python', PYTHONPATH='/missing/site',
                            LD_LIBRARY_PATH='/missing/vendor', LD_PRELOAD='/usr/lib/x86_64-linux-gnu/libm.so.6',
                            TCL_LIBRARY='/missing/tcl', XILINX_VIVADO='/missing/xilinx')
            subprocess.run(['/usr/bin/env','-0'], env=baseline, stdout=snapshot, check=True)
            proc=subprocess.run(['tclsh',str(HERE/'mock_field.tcl'),str(root),SESSION,'wall' if a.wall else 'virtual'],
                                env=dict(os.environ,P3_ILA_HOST_ENV=snapshot.name),
                                text=True,capture_output=True,timeout=235)
        if proc.returncode:
            raise RuntimeError(proc.stdout+proc.stderr)
        print(proc.stdout,flush=True)
        preview=proc.stdout.split('BEGIN_DRYRUN\n',1)[1].split('END_DRYRUN\n',1)[0]
        rows=[line.split('\t') for line in preview.splitlines() if line.endswith(('\tVERIFY','\tWRITE'))]
        for profile,position in ev.POSITIONS.items():
            plan=[r for r in rows if r[0]==profile]
            assert len(plan)==26 and len({(r[1],r[2]) for r in plan})==26
            assert any(r[2:] == ['CONTROL.CAPTURE_MODE','true','ALWAYS','ALWAYS','VERIFY'] for r in plan)
            assert any(r[2]=='CONTROL.TRIGGER_POSITION' and r[5:]==[str(position),'WRITE'] for r in plan)
            assert sum(r[2]=='TRIGGER_COMPARE_VALUE' for r in plan)==21
        assert len(rows)==104
        arm=ev.ready_arm(root,SESSION)
        wait=load(root/'rehearsal_wait/WAIT.json')
        wait_arm=load(checked(wait['arm']))
        assert checked(wait_arm['prearm_tvalid']) == root/'rehearsal_wait/PREARM.csv'
        ev.check_compares(wait_arm['probes'], dict(valid="eq1'b1"))
        full=load(root/'rehearsal_full/UPLOAD.json')
        full_arm=load(checked(full['arm']))
        assert full_arm['prearm_tvalid'] == wait_arm['prearm_tvalid']
        ev.check_compares(full_arm['probes'], dict(valid="eq1'b0"))
        assert load(root/'rehearsal_wait/UPLOAD.json')['status']=='NO_HIT'
        markers=load(root/'CALIBRATION.json')['marker']
        rejected=evidence_negatives(parent,root)
        receipt=dict(status='PASS',level='OFFLINE_TCL_HARDWARE_MANAGER_DOUBLE',real_elapsed_wait=a.wall,
                     dryrun_property_rows=len(rows),read_only_mismatch_rejected=True,
                     python_child_environment_and_parent_pid_verified=True,
                     duration_ms=wait['duration_ms'],max_gap_ms=wait['max_gap_ms'],samples=wait['samples'],
                     positive_control=dict(rows=full['samples'],position=full['trigger_position'],
                                           reused_A_prearm_sha256=full_arm['prearm_tvalid']['sha256'],
                                           reset_levels_tested=[0,1],trigger_tvalid=0,
                                           csv_sha256=full['csv']['sha256'],ila_test_double_sha256=full['native']['sha256']),
                     arm_probe_compares=len(load(arm)['probes']),s4_position=load(arm)['position'],
                     prearm_valid_zero_samples=131072,prearm_high_rejected_before_wait_arm=True,
                     prearm_unknown_and_short_rejected=True,wait_qualified_with_idle_reset_high=True,
                     sourcing_field_clears_context=True,
                     wrong_serial_rejected=True,wrong_uuid_rejected=True,s4_requires_rehearsals=True,
                     wait_uploads=0,continuous_connection=True,uncalibrated_narrow_rejected=True,
                     synthetic_calibration_markers=markers,operator_refusal_rejected=True,
                     rejected_bad_rehearsals=rejected,
                     active_rf_rejects=['arm','upload','finish'],
                     closed_target_rejected=True,calibrated_long_position=load(root/'long_narrow/ILA_ARM.json')['position'])
        print(json.dumps(receipt))
        ev.publish_once(a.receipt.resolve(),receipt)


if __name__=='__main__':
    if sys.argv[1:2]==['--calibration-fixture']:
        calibration_fixture(Path(sys.argv[2]))
    else:
        main()
