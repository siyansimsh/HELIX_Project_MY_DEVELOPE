#!/usr/bin/env python3
"""Live broker contract tests; call validation only, never execute acquisition.

All identity/observer/approval documents are simulated test fixtures. The only
executable in them exits immediately; these documents cannot access a radio.
"""
from pathlib import Path
import argparse,copy,datetime,json,os,shutil,sys
from unittest.mock import patch
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from helix_host.common import descriptor,sha,ContractError,put,load
from helix_host.live import check_authorization


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--plan',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();root=args.output.resolve();root.mkdir(parents=True,exist_ok=False);plan=args.plan.resolve();p=load(plan)
    executable=root/'mock_only';executable.write_text('#!/bin/sh\nexit 86\n');executable.chmod(0o700)
    put(root/'review.json',dict(status='SIMULATED_CONTRACT_FIXTURE_NOT_RF_AUTHORITY'))
    boot='0'*64
    backend=dict(contract='HELIX_ACQUISITION_ADAPTER_V1',campaign_bound=False,reviewed_by='TEST_ONLY_NOT_RF_AUTHORITY',
        review_evidence=descriptor(root/'review.json',root),executable=descriptor(executable,root),
        recipe_id=p['resolved']['recipe']['id'],max_tx_per_invocation=2,budget_enforced=True,
        eligible_boot_sha256=boot,interface='--request-json-v1')
    put(root/'backend.json',backend)
    put(root/'eligibility.json',dict(status='QUALIFIED',profile_requested=p['requested'],evidence='SIMULATED_TEST_ONLY',approved_by='NOT_AN_OPERATOR'))
    put(root/'session.json',dict(active_boot='SIMULATED',boot_full_path='NOT_A_BOARD',boot_sha256=boot,approximate_boot_time='TEST_ONLY',
        operator='TEST_ONLY',session_id='SIMULATED',network_interface='NOT_A_NIC',no_reboot_or_reprogram_since_boot=True,conducted_attenuation_db=20))
    log=root/'mock.log';log.write_text('NOT_A_UART_OR_PCAP_LOG\n')
    item=dict(pid=os.getpid(),process_token=Path(__file__).name,log_path=str(log),inode=log.stat().st_ino)
    put(root/'observers.json',dict(uart=item,pcap=item,nic_counters_before={},kernel_counters_before={},uart_start_utc='TEST',pcap_start_utc='TEST'))
    a=dict(contract='HELIX_OPERATOR_AUTHORIZATION_V1',plan_sha256=sha(plan),operator_intent='LIVE_RF_FOR_THIS_PLAN_ONLY',operator='TEST_ONLY_NOT_REAL_AUTHORITY',
        expires_utc=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(minutes=5)).isoformat(),max_tx_reservations=2,session_id='SIMULATED',
        eligibility=descriptor(root/'eligibility.json',root),session=descriptor(root/'session.json',root),observers=descriptor(root/'observers.json',root),backend=descriptor(root/'backend.json',root))
    cases=[('valid_mock_contract',{},None),('old_campaign',{'contract':'OLD_CAMPAIGN'},'LIVE_AUTHORIZATION_CONTRACT'),
        ('wrong_plan',{'plan_sha256':'1'*64},'LIVE_PLAN_IDENTITY'),('no_explicit_intent',{'operator_intent':'MOCK'},'LIVE_OPERATOR_AUTHORIZATION'),
        ('expired',{'expires_utc':'2000-01-01T00:00:00+00:00'},'LIVE_AUTHORIZATION_EXPIRED'),('wrong_budget',{'max_tx_reservations':4},'LIVE_TX_BUDGET'),
        ('wrong_session',{'session_id':'WRONG'},'LIVE_SESSION_IDENTITY')]
    results=[]
    with patch('subprocess.Popen',side_effect=AssertionError('No executable may launch in this test')),patch('socket.socket',side_effect=AssertionError('No sockets')):
        for name,changes,error in cases:
            value=copy.deepcopy(a);value.update(changes);path=root/(name+'.json');put(path,value)
            try:check_authorization(plan,path)
            except ContractError as e:
                assert error==e.code,(name,e.code,error);observed=e.code
            else:assert error is None;observed='PASS_VALIDATION_ONLY'
            results.append(dict(case=name,observed=observed))
        # Completed campaign executables and review metadata remain rejected.
        old=copy.deepcopy(backend);old['campaign_bound']=True;put(root/'old_backend.json',old)
        value=copy.deepcopy(a);value['backend']=descriptor(root/'old_backend.json',root);put(root/'old_backend_approval.json',value)
        try:check_authorization(plan,root/'old_backend_approval.json')
        except ContractError as e:assert e.code=='HISTORICAL_CAMPAIGN_BACKEND_REJECTED'
        else:raise AssertionError('old campaign accepted')
        results.append(dict(case='historical_campaign_backend',observed='HISTORICAL_CAMPAIGN_BACKEND_REJECTED'))
    put(root/'RESULTS.json',dict(status='PASS',cases=results,total=len(results),actual_tx_reservations=0,hardware_accessed=False,scope='SIMULATED_GATE_TESTS_NOT_AUTHORIZATION'))
    print(f'{len(results)}/{len(results)} gate tests PASS; actual TX=0')

if __name__=='__main__':main()
