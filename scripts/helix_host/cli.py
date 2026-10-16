"""Thin CLI over shared profile, acquisition archive, decode and app adapters."""
from __future__ import annotations
import argparse
import json
import sys
from .common import ContractError, load
from . import profiles, archive, analysis, application


def common_profile(parser):
    parser.add_argument('--profile',default='exact4900_bwlow')
    parser.add_argument('--modulation',default='QPSK')
    parser.add_argument('--tx-split',default='7.2x')
    parser.add_argument('--rx-split',default='7.2x')
    parser.add_argument('--n-re',type=int,default=145)
    parser.add_argument('--output',help='new output directory; defaults to unique results/manual_host path')


def request(a):
    return dict(profile=a.profile,modulation=a.modulation,tx_split=a.tx_split,rx_split=a.rx_split,n_re=a.n_re)


def main(argv=None):
    parser=argparse.ArgumentParser(description='HELIX shared operator/application tools; offline default, no implicit hardware access')
    sub=parser.add_subparsers(dest='command',required=True)
    pp=sub.add_parser('profiles');pp.add_subparsers(dest='action',required=True).add_parser('list')
    pp=sub.add_parser('plan');common_profile(pp);pp.add_argument('--measured',type=int,default=1)
    pp=sub.add_parser('run');pp.add_argument('--plan',required=True);pp.add_argument('--output')
    mode=pp.add_mutually_exclusive_group();mode.add_argument('--synthetic',action='store_true');mode.add_argument('--mock',action='store_true');mode.add_argument('--dry-run',action='store_true');mode.add_argument('--execute-live',action='store_true');mode.add_argument('--replay')
    pp.add_argument('--without-reference',action='store_true')
    pp.add_argument('--authorization',help='new plan-bound live authorization bundle; old campaign budgets are rejected')
    pp=sub.add_parser('decode');pp.add_argument('--run',required=True)
    app=sub.add_parser('app').add_subparsers(dest='action',required=True)
    pp=app.add_parser('prepare');common_profile(pp);pp.add_argument('--input',required=True);pp.add_argument('--kind',choices=('bytes','mp4'),required=True);pp.add_argument('--max-chunks',type=int,default=256)
    pp=app.add_parser('rf-bridge',help='sealed two-chunk successor MP4 bridge; no implicit live authority')
    pp.add_argument('bridge_mode',choices=('describe','authorization-template','preflight-live','execute-live'))
    pp.add_argument('--batch-id');pp.add_argument('--authorization');pp.add_argument('--output')
    for name in ('assemble','verify','play'):
        pp=app.add_parser(name);pp.add_argument('--run',required=True)
        if name=='assemble':pp.add_argument('--analysis')
        if name=='play':pp.add_argument('--dry-run',action='store_true')
    a=parser.parse_args(argv)
    try:
        if a.command=='profiles':print(json.dumps(profiles.candidates(),indent=2));return 0
        if a.command=='plan':
            path=profiles.plan(request(a),a.output,a.measured);p=load(path/'plan.json')
            print(json.dumps(dict(plan=str(path/'plan.json'),phy=p['resolved']['phy'],schedule=p['schedule'],live_prerequisites=p['resolved']['live_prerequisites']),indent=2));return 0
        if a.command=='run':
            mode='execute-live' if a.execute_live else 'synthetic' if a.synthetic else 'mock' if a.mock else 'replay' if a.replay else 'dry-run'
            path=archive.run(a.plan,a.output,mode,a.replay,not a.without_reference,a.authorization)
        elif a.command=='decode':
            path=analysis.decode(a.run)
            summary=load(path/('normalized_summary.json' if (path/'normalized_summary.json').exists() else 'summary.json'))
            print(analysis.terminal_summary(summary))
        elif a.action=='rf-bridge':
            from . import mp4_bridge
            path=mp4_bridge.main(a)
        elif a.action=='prepare':path=application.prepare(a.input,a.kind,request(a),a.output,a.max_chunks)
        elif a.action=='assemble':path=application.assemble(a.run,a.analysis)
        elif a.action=='verify':
            path,r,file=application.verify(a.run);print(json.dumps(r,indent=2));return 0
        else:print(json.dumps(application.play(a.run,a.dry_run),indent=2));return 0
        print(path);return 0
    except (ContractError,ValueError,OSError,KeyError) as error:
        live_attempt=(getattr(a,'execute_live',False) or getattr(a,'bridge_mode',None)=='execute-live') and not str(getattr(error,'code','')).startswith('LIVE_')
        print(json.dumps(dict(status='FAIL',error=str(error),actual_tx_reservations='SEE_ARCHIVE_LEDGER' if live_attempt else 0,hardware_accessed='SEE_ARCHIVE_LEDGER' if live_attempt else False)),file=sys.stderr);return 2
