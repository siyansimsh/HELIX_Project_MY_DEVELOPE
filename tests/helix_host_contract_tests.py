#!/usr/bin/env python3
"""Shared Host/app contract regressions using controlled copies of a decoded run.

Mutated receipts are contract test fixtures, never new decode or RF evidence.
"""
from __future__ import annotations
import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'scripts'))
from helix_host import application, archive, analysis, profiles
from helix_host.common import load, sha, descriptor, ContractError
import helix_p0_protocol as p0


def replace_json(path,value):
    path.write_text(json.dumps(value,indent=2)+'\n')
    if path.with_name(path.name+'.sha256').exists():path.with_name(path.name+'.sha256').write_text(sha(path)+'\n')


class Case:
    def __init__(self,source,root):
        shutil.copytree(source,root);self.root=root
        shutil.rmtree(root/'application',ignore_errors=True)
        self.m=load(root/'manifest.json');self.a=root/'analysis/split7_2x';self.s=load(self.a/'summary.json')
    def tb(self,index,raw):
        p=self.s['packets'][index];target=self.a/p['decoded_tb']['path'];target.write_bytes(raw)
        p['decoded_tb']=descriptor(target,self.a)
    def duplicate(self,conflict=False):
        source=copy.deepcopy(self.m['inputs'][0]);p=copy.deepcopy(self.s['packets'][0]);i=len(self.m['inputs'])
        source.update(index=i,attempt_id='CONTRACT_TEST_DUPLICATE')
        p.update(packet_index=i,attempt_id=source['attempt_id'])
        raw=(self.a/p['decoded_tb']['path']).read_bytes()
        if conflict:
            b=p0.validate_transport_block(raw)
            raw=p0.pack_data_tb(bytes([b.payload[0]^1])+b.payload[1:],file_id=b.header.file_id,
                chunk_index=0,total_chunks=b.header.total_chunks,original_file_size=b.header.original_file_size)
        target=self.a/'decoded_tbs'/f'Extra_{i}.tb';target.write_bytes(raw);p['decoded_tb']=descriptor(target,self.a)
        self.m['inputs'].append(source);self.s['packets'].append(p)
    def save(self):
        replace_json(self.root/'manifest.json',self.m)
        self.s['run_manifest_sha256']=sha(self.root/'manifest.json')
        replace_json(self.a/'summary.json',self.s)


def mutation(c,name):
    p=c.s['packets'][0]
    if name=='reordered':c.m['inputs'].reverse();c.s['packets'].reverse()
    elif name=='exact_duplicate':c.duplicate()
    elif name=='conflict_duplicate':c.duplicate(True)
    elif name=='missing_chunk':
        c.m['inputs'].pop();c.m['post_decode_references'].pop();c.s['packets'].pop()
    elif name=='nr_cb_crc':p['code_block_crc_errors'][1]=1
    elif name=='nr_tb_crc':p['nr_tb_crc_pass']=False
    elif name=='wrong_cb_count':p['code_block_crc_errors']=[0]
    elif name=='wrong_attempt':p['attempt_id']='WRONG'
    elif name=='wrong_mapping':c.m['inputs'][0]['expected_chunk_index']=1
    elif name in ('tb_hash','payload_crc','header_crc','padding'):
        i=4 if name=='padding' else 0
        target=c.a/c.s['packets'][i]['decoded_tb']['path'];raw=bytearray(target.read_bytes())
        raw[-1 if name=='padding' else 64 if name in ('payload_crc','tb_hash') else 16]^=1
        if name=='tb_hash':target.write_bytes(raw)
        else:c.tb(i,raw)
    elif name=='file_id':
        raw=(c.a/p['decoded_tb']['path']).read_bytes();b=p0.validate_transport_block(raw)
        c.tb(0,p0.pack_data_tb(b.payload,file_id=b'x'*16,chunk_index=0,total_chunks=5,original_file_size=p0.FIXTURE_SIZE))
    elif name=='raw_hash':
        target=c.root/c.m['inputs'][0]['raw']['path'];b=bytearray(target.read_bytes());b[0]^=1;target.write_bytes(b)
    elif name=='partial_raw':
        target=c.root/c.m['inputs'][0]['raw']['path'];target.write_bytes(target.read_bytes()[:100])
    elif name=='profile_conflict':c.m['phy']['n_re']=100
    elif name=='source_association':p['raw_sha256']='0'*64
    elif name=='decode_fail':c.s['decode_status']='FAIL'
    elif name=='isolation_no_tx_references':
        shutil.rmtree(c.root/'references')
    elif name=='crc_only_ber_na':
        for x in c.s['packets']:x['ber']=None;x['wrong_bits']=None
    else:raise AssertionError(name)

CASES={'reordered':None,'exact_duplicate':None,'crc_only_ber_na':None,'isolation_no_tx_references':None,
    'missing_chunk':'MISSING_CHUNKS','conflict_duplicate':'DUPLICATE_CONFLICT',
    'nr_cb_crc':'NR_CRC_FAILED','nr_tb_crc':'NR_CRC_FAILED','wrong_cb_count':'NR_CRC_FAILED',
    'wrong_attempt':'ATTEMPT_MAPPING','wrong_mapping':'ATTEMPT_CHUNK_MISMATCH',
    'tb_hash':'ARTIFACT_HASH','payload_crc':'PAYLOAD_CRC_MISMATCH','header_crc':'HEADER_CRC_MISMATCH',
    'padding':'NONZERO_UNUSED_PAYLOAD','file_id':'FILE_IDENTITY','raw_hash':'ARTIFACT_HASH',
    'partial_raw':'ARTIFACT_SIZE','profile_conflict':'PROFILE_CONFLICT',
    'source_association':'ATTEMPT_MAPPING','decode_fail':'DECODE_NOT_PASS'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    before={str(p.relative_to(a.run)):sha(p) for p in a.run.rglob('*') if p.is_file()}
    results=[]
    for name,error in CASES.items():
        c=Case(a.run,a.output/name);mutation(c,name);c.save()
        try:
            output=application.assemble(c.root)
        except (ContractError,p0.P0ProtocolError) as e:
            assert e.code==error,(name,e.code,error)
            assert not list((c.root/'application').glob('assembly_*/SUCCESS.json'))
            assert not list((c.root/'application').glob('assembly_*/FILE_RECEIPT.json'))
            assert list((c.root/'application').glob('*.partial/FAILED.json'))
            observed=e.code
        else:
            assert error is None,name
            r=load(output/'FILE_RECEIPT.json');assert r['file_sha256']==p0.FIXTURE_SHA256
            assert r['exact_duplicate_count']==int(name=='exact_duplicate')
            application.verify(c.root);observed='PASS'
        results.append(dict(case=name,observed=observed,pass_expected=True));print(name,observed,flush=True)
    after={str(p.relative_to(a.run)):sha(p) for p in a.run.rglob('*') if p.is_file()}
    assert before==after
    # No acquisition executable or radio may be reached by dry-run or denied live intent.
    with patch('socket.socket',side_effect=AssertionError('unexpected socket')),patch('subprocess.Popen',side_effect=AssertionError('unexpected child process')):
        mock=archive.run(a.plan,a.output/'dry_run')
        m=archive.validate_run(mock);assert not m['inputs'] and m['actual_tx_reservations']==0
        try:archive.run(a.plan,a.output/'not_created',mode='execute-live')
        except ContractError as e:assert e.code=='LIVE_PREREQUISITES_UNMET'
        else:raise AssertionError('live intent bypassed prerequisites')
        assert not (a.output/'not_created').exists()
        try:archive.run(a.plan,mock)
        except ContractError as e:assert e.code=='REFUSE_OVERWRITE'
        else:raise AssertionError('archive overwritten')
    results.extend([dict(case=x,observed='PASS',pass_expected=True) for x in ('dry_run_no_hardware','live_intent_denied_without_process','refuse_overwrite')])
    for request,code in [({'profile':'unknown'},'UNKNOWN_PROFILE'),({'modulation':'bogus'},'PROFILE_ARTIFACT_UNAVAILABLE'),({'rx_split':'99'},'UNKNOWN_SPLIT')]:
        req=dict(profile='exact4900_bwlow',modulation='QPSK',n_re=145,tx_split='7.2x',rx_split='7.2x');req.update(request)
        try:profiles.plan(req,a.output/code)
        except ContractError as e:assert e.code==code,(e.code,code)
        else:raise AssertionError('bad profile accepted')
        results.append(dict(case=code,observed='PASS',pass_expected=True))
    result=dict(status='PASS',cases=results,total=len(results),source_run_unchanged=True,
        scope='MUTATED_OFFLINE_CONTRACT_FIXTURES_NOT_NEW_RF_OR_DECODE',actual_tx_reservations=0)
    (a.output/'TEST_RESULTS.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
