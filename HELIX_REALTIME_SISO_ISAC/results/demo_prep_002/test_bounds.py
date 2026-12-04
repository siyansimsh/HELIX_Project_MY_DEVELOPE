"""Exercise independent native caps and both real STOP mechanisms on loopback."""
import argparse
import os
import runpy
import signal
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import shutil

from demo import BUILD, HERE, SUB, NativeEnded, P3BoardEmulator, Radio, atomic_json, checked, descriptor, limits, load, now, rd


def operator_prompts():
    cli=runpy.run_path(str(SUB/'scripts/p3-session'))
    sample=SUB/'results/p3_lab_20261203_P3PDU_boot4/put_K1.json'
    args=SimpleNamespace(output=HERE/'UNWRITTEN_AUTH_TEST.json',run_id='UNITONLY',session_id='UNITONLY_001',
                         operator='offline',max_grids=38,max_seconds=60,card_readback=sample,
                         demo_bounds=(2,3,16),replay_copies=0,rd_bursts=0)
    writes=[]
    def ask(no):
        questions=[]
        def answer(q):
            questions.append(q)
            return 'no' if len(questions)-1==no else 'yes'
        with patch.dict(cli['authorize'].__globals__,{'atomic_json':lambda p,data:writes.append(data)}),patch('builtins.input',answer):
            cli['authorize'](args)
        return questions
    questions=ask(-1)
    auth=writes.pop()
    assert len(questions)==7 and auth['schema']=='P3_TDM_RF_AUTH_V2'
    assert auth['tdm']==limits(2,3,16,38,60) and auth['rf_environment']=='CONDUCTED'
    assert auth['total_attenuation_db']==10 and auth['antenna_or_amplifier_connected'] is False
    assert set(auth['confirmations'])=={'k1_card_confirmed','board_exclusive','uart_logger_running','packet_capture_running',
           'udp_ports_free','operator_present_for_rf_stop','finite_replay'}
    for n in range(len(questions)):
        try: ask(n)
        except SystemExit: pass
        else: raise AssertionError('denied confirmation accepted')
    assert not writes and not args.output.exists()
    return dict(confirmed_fields=list(auth['confirmations']),deny_cases=7,authorization_files_written=0)


def test_cases(out):
    out.mkdir(parents=True,exist_ok=False)
    probes=[
        ('sense_limit',1,3,24,['SENSE','SENSE'],'SENSING_BURST_LIMIT',1),
        ('comm_limit',3,1,52,['COMM','COMM'],'COMM_TB_LIMIT',1),
        ('cannot_fit_grid',3,3,17,['SENSE','COMM'],'GRID_LIMIT',1),
        ('exact_grid',3,3,18,['SENSE','COMM','COMM'],'GRID_LIMIT',2),
        ('exact_roles',1,1,30,['COMM','SENSE','COMM'],'ROLE_LIMITS',2),
        ('seconds',3,3,52,[],'SECONDS_LIMIT',0),
        ('stop_file',3,3,52,['SENSE'],'OPERATOR_STOP',1),
        ('ctrl_c_native',3,3,52,['COMM'],'OPERATOR_STOP',1),
    ]
    rows=[]
    for name,sense,comm,grids,roles,reason,tx_count in probes:
        root=out/name
        root.mkdir()
        seconds=2 if name=='seconds' else 30
        cfg=dict(mode='OFFLINE_SHIM',run_id='TDM2_TEST_'+name.upper(),build=descriptor(BUILD/'BUILD_RECEIPT.json'),
                 waveform=descriptor(rd.historical_tx()),limits=limits(sense,comm,16,grids,seconds))
        # A real encoded job from the 30-frame run supplies the two-copy protocol test.
        job=HERE/'mixed30_final/session/encoder/ENCODE_JOB_000.json'
        (root/'encoder').mkdir()
        encoded=root/'encoder'/job.name
        shutil.copyfile(job,encoded)
        camera_wave=load(encoded)['job']['waveforms'][0]
        with P3BoardEmulator(root) as board:
            radio=Radio(root,cfg,now()+seconds*10**9,None,board)
            try:
                for role in roles:
                    try:
                        if role=='COMM': radio.capture(role,camera_wave,encoded=descriptor(encoded),chunk=0)
                        else: radio.capture(role,cfg['waveform'])
                    except NativeEnded:
                        break
                if name=='stop_file':
                    (root/'STOP_REQUEST.json').touch()
                elif name=='ctrl_c_native':
                    os.kill(radio.proc.pid,signal.SIGINT)
                assert radio.proc.wait(timeout=40)==0
            finally:
                radio.close()
        p=root/'p3_run/P3_SESSION_RECEIPT.json';r=load(p);em=load(root/'P3_EMULATOR_RECEIPT.json')
        used={k:int(v) for k,v in r['usage']['used'].items()}
        assert r['end_reason']==reason and r['rx_enabled_after']=='false' and not r['cleanup_error'] and not r['first_error']
        assert len(em['tx'])==tx_count==int(r['trigger_tx_calls']) and used['total_grids']<=grids
        assert used['sensing_bursts']<=sense and used['communication_tbs']<=comm and not em['hardware_accessed']
        rows.append(dict(name=name,tx=tx_count,reason=reason,used=used,receipt=descriptor(p)))
    # Ask for canonical sensing samples under the identity of a different, encoded camera TB.
    # The executable must reject the mix-up before the very first triggerTX.
    root=out/'wrong_camera_grid'
    root.mkdir()
    (root/'encoder').mkdir()
    job=HERE/'mixed30_final/session/encoder/ENCODE_JOB_000.json'
    encoded=root/'encoder'/job.name
    shutil.copyfile(job,encoded)
    with P3BoardEmulator(root) as board:
        radio=Radio(root,cfg,now()+30*10**9,None,board)
        try:
            try: radio.capture('COMM',cfg['waveform'],encoded=descriptor(encoded),chunk=0)
            except RuntimeError: pass
            else: raise AssertionError('wrong TX accepted')
        finally: radio.close()
    p=root/'p3_run/P3_SESSION_RECEIPT.json'
    r=load(p)
    assert r['first_error']=='TDM_CAMERA_WAVEFORM' and not load(root/'P3_EMULATOR_RECEIPT.json')['tx']
    atomic_json(out/'VERIFIED.json',dict(status='PASS',scope='LOCALHOST_SHIM',operator=operator_prompts(),cases=rows,
                                         wrong_camera_rejected_before_trigger=descriptor(p)))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path)
    test_cases(p.parse_args().output.resolve())
