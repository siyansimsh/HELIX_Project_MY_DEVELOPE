#!/usr/bin/env python3
"""RX7.2x full-attempt transport dispatch of the sealed A02 classifier."""
import csv
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
import importlib.util
_context_path = Path(__file__).resolve().parent / 'mp4_context.py'
_context_spec = importlib.util.spec_from_file_location('helix16_context_'+hashlib.sha256(str(_context_path).encode()).hexdigest()[:12], _context_path)
context = importlib.util.module_from_spec(_context_spec)
_context_spec.loader.exec_module(context)

BOARD, HOST = '192.168.5.128', '192.168.5.1'
N = 97440
LENGTHS = [8192]*11+[7328]


def config(path):
    with path.open() as f:
        return {(r['label'], r['address']): r['raw_32bit'] for r in csv.DictReader(f, delimiter='\t')}


def classify(run):
    b, plan, identity = context.validate_context(run)
    obs, engine = run/'observability', run/'engine'
    manifest = context.load(engine/'manifest.json')
    context.require(not any(manifest.get('metadata_flags', {}).values()), 'unexpected side-info flags', 'HARNESS_IDENTITY_ERROR')
    required = [engine/'budget.jsonl', obs/'runner_exit_code.txt', obs/'observer_exit_codes.txt',
                obs/'tcpdump.stderr', obs/'pcap_parser_exit_code.txt', obs/'udp_endpoint_parser_exit_code.txt']
    for p in required:
        context.require(p.is_file(), 'missing evidence: '+str(p), 'HARNESS_EVIDENCE_ERROR')
    context.require(all((obs/name).read_text().strip() == value for name,value in [
        ('observer_exit_codes.txt','timestamp=0 tee=0'), ('pcap_parser_exit_code.txt','0'),
        ('udp_endpoint_parser_exit_code.txt','0')]), 'capture processing failed', 'HARNESS_EVIDENCE_ERROR')
    rows = context.pcap_rows(b['pcap_path'])
    data = [r for r in rows if r['src']==BOARD and r['dst']==HOST and r['sport']==r['dport']==10001]
    txdata = [r for r in rows if r['src']==HOST and r['dst']==BOARD and r['sport']==r['dport']==10001]
    controls = [r for r in rows if r['src']==HOST and r['dst']==BOARD and r['dport']==10000]
    foreign_data = [r for r in rows if r['dst']==HOST and r['dport']==10001 and not (r['src']==BOARD and r['sport']==10001)]
    def command(r): return r['payload'].decode('ascii', errors='replace').strip('\0 \r\n')
    transactions=[]
    for i,r in enumerate(controls):
        cmd=command(r)
        if not cmd.startswith(('triggerTX ', 'triggerRX ', 'enableRX ')): continue
        end=controls[i+1]['ns'] if i+1<len(controls) else 2**63
        replies=[x for x in rows if r['ns']<=x['ns']<end and x['src']==BOARD and x['dst']==HOST and x['sport']==x['dport']==10000]
        transactions.append(dict(command=cmd,command_ns=r['ns'],ack_ok=len(replies)==1 and replies[0]['payload']==bytes.fromhex('10000000')))
    txcmd=[x for x in transactions if x['command'].startswith('triggerTX ')]
    rxcmd=[x for x in transactions if x['command'].startswith('triggerRX ')]
    tx_ok=len(txcmd)==2 and all(x['command']=='triggerTX 97440' and x['ack_ok'] for x in txcmd)
    rx_ok=len(rxcmd)==1 and rxcmd[0]['command']==f'triggerRX {N} 0 0 0 1' and rxcmd[0]['ack_ok']
    # enableRX is the inherited fire-and-forget command; there is no ACK contract.
    cleanup_ok=bool(controls) and command(controls[-1])=='enableRX 0'
    stream=b''.join(x['payload'] for x in data)
    lengths=[len(x['payload']) for x in data]
    dropped=re.search(r'(\d+) packets dropped by kernel',(obs/'tcpdump.stderr').read_text())
    context.require(dropped is not None, 'PCAP stop/drop receipt missing', 'HARNESS_EVIDENCE_ERROR')
    events=[json.loads(x) for x in (engine/'budget.jsonl').read_text().splitlines() if x.strip()]
    names=[x.get('event') for x in events]
    reservations=[x for x in events if x.get('event')=='TX_ATTEMPT_RESERVED']
    barrier_ok=(len(reservations)==2 and [x.get('detail') for x in reservations]==['PRIMING_RX_DISABLED','MEASURED_0'] and
        'TX_FRAGMENTATION_BASELINE_ZERO' in names and 'TX_FRAGMENTATION_COMPLETION_0_TO_1' in names and
        names.index('TX_FRAGMENTATION_BASELINE_ZERO') < names.index('TX_ATTEMPT_RESERVED') <
        names.index('TX_FRAGMENTATION_COMPLETION_0_TO_1') < names.index('TX_ATTEMPT_RESERVED',names.index('TX_ATTEMPT_RESERVED')+1))
    stopped=[x.get('detail','') for x in events if x.get('event')=='STOP_FAILED']
    runner_rc=int((obs/'runner_exit_code.txt').read_text().strip())
    control_stop=bool(runner_rc and stopped and not stopped[-1].startswith('measured acquisition incomplete/transport evidence failed at '))
    raw, transport_path=Path(b['raw_path']),Path(b['transport_path'])
    # An incomplete acquisition may legitimately have no raw. Claimed saved data must exist.
    context.require(raw.is_file() or manifest['capture']['received_packets']==0,
                    'manifest claims saved raw but raw is missing', 'HARNESS_EVIDENCE_ERROR')
    if not control_stop:
        context.require(transport_path.is_file(), 'transport receipt missing', 'HARNESS_EVIDENCE_ERROR')
    transport=context.load(transport_path) if transport_path.is_file() else {}
    receive, datagrams=transport.get('receive',{}),transport.get('datagrams',[])
    if receive.get('status')=='complete':
        context.require(raw.is_file(), 'complete receiver receipt without raw', 'HARNESS_EVIDENCE_ERROR')
    raw_bytes=raw.read_bytes() if raw.is_file() else None
    if raw_bytes is not None and receive.get('status')=='complete':
        context.require(len(raw_bytes)==receive.get('received_bytes'), 'saved raw size differs from receiver receipt', 'HARNESS_EVIDENCE_ERROR')
        # A matching packetization with different bytes means the evidence chain is broken.
        if lengths==LENGTHS:
            context.require(stream==raw_bytes, 'PCAP/raw byte identity mismatch', 'HARNESS_EVIDENCE_ERROR')
    pcap_shape=lengths==LENGTHS
    pcap_checksums=all(x['ip_checksum_ok'] and x['udp_checksum_present'] and x['udp_checksum_ok'] for x in data)
    nic=transport.get('nic',{})
    nic_ok=all(nic.get(x,{}).get('valid') is True for x in ('before','after')) and all(
        nic.get('delta',{}).get(x)==0 for x in ('rx_dropped','rx_errors','tx_dropped','tx_errors','rx_missed_errors','rx_fifo_errors'))
    transport_ok=(nic_ok and raw_bytes is not None and len(raw_bytes)==N and receive.get('status')=='complete' and
        receive.get('received_bytes')==N and receive.get('observed_datagram_count')==12 and
        [x.get('wire_bytes') for x in datagrams]==LENGTHS and not receive.get('desynchronized') and
        all(not x.get('truncated') and x.get('source_ip')==BOARD and x.get('source_port')==10001 for x in datagrams) and
        receive.get('socket_counters',{}).get('so_rxq_ovfl_enabled') is True and receive.get('socket_counters',{}).get('so_rxq_ovfl_delta')==0 and stream==raw_bytes)
    tx_waveform_ok=len(txdata)==24 and sum(len(x['payload']) for x in txdata)==194880
    expected_tx = Path(plan['priming_waveform']['path']).read_bytes()+Path(plan['measured_waveform']['path']).read_bytes()
    context.require(hashlib.sha256(expected_tx[:N]).hexdigest()==plan['priming_waveform']['sha256'] and
                    hashlib.sha256(expected_tx[N:]).hexdigest()==plan['measured_waveform']['sha256'],
                    'application waveform identity changed','HARNESS_IDENTITY_ERROR')
    tx_waveform_ok = tx_waveform_ok and [len(x['payload']) for x in txdata]==LENGTHS*2 and b''.join(x['payload'] for x in txdata)==expected_tx
    early_data=sum(x['ns']<txdata[12]['ns'] for x in data) if len(txdata)==24 else None
    ack_data_invalidated=bool(data) and bool(rxcmd) and not rxcmd[-1]['ack_ok']
    config_ok=False
    if not control_stop:
        config_ok=config(run/'config_baseline_post_program.tsv')==config(run/'config_verify_post_experiment.tsv')
    if control_stop:
        classification,reason='CONTROL_FAIL',stopped[-1]
    elif ack_data_invalidated:
        classification,reason='ACK_DATA_INVALIDATED','triggerRX ACK/data transaction invalid'
    elif not (transport_ok and pcap_shape and pcap_checksums and int(dropped.group(1))==0 and early_data==0 and not foreign_data):
        classification,reason='TRANSPORT_FAIL',('extra_rx_data_datagram' if len(data)>12 else receive.get('status','invalid_capture_contract'))
        if reason=='complete':reason='invalid_full_attempt_capture_contract'
    elif not (cleanup_ok and tx_ok and rx_ok and tx_waveform_ok and barrier_ok and runner_rc==0 and config_ok):
        classification,reason='CONTROL_FAIL','control/barrier/cleanup/config evidence failed'
    else:
        classification,reason='RX72_CAPTURE_CONTRACT_PASS',None
    return {'case_id':'MP4_RX72_CHUNK','classification':classification,'reason':reason,
        'scope':'RX7.2x transport contract only; application decoder follows',
        'transport':{'bytes':len(stream),'datagrams':len(data),'lengths':lengths,'complete':transport_ok,
            'pcap_equals_raw':raw_bytes is not None and stream==raw_bytes,'full_attempt_shape_ok':pcap_shape,
            'unexpected_rx_endpoint_datagrams':len(foreign_data),'pcap_checksums':pcap_checksums,
            'pcap_kernel_drops':int(dropped.group(1)),'raw_sha256':hashlib.sha256(raw_bytes).hexdigest() if raw_bytes is not None else None},
        'control':{'transactions':transactions,'barrier_ok':barrier_ok,'trigger_tx_ok':tx_ok,'trigger_rx_ok':rx_ok,
            'cleanup_ok':cleanup_ok,'independent_RX_disabled_readback':False,'runner_exit_code':runner_rc},
        'visibility':None,'markers':None,'TB_CRC':None,'BER':None,'correlation_threshold':None,
        'full_RF_ADC_chain_validated':False,'uart_evidence_level':'PENDING_OPERATOR_OBSERVATION'}


def main():
    run=Path(sys.argv[1]).resolve()
    context.require(not (run/'RUN_RESULT.json').exists(),'classification exists; no overwrite')
    if not (run/'USAGE_RECEIPT.json').exists():context.put(run/'USAGE_RECEIPT.json',context.usage(run))
    try:
        result=classify(run)
    except Exception as e:
        result={'case_id':'MP4_RX72_CHUNK','classification':getattr(e,'classification','HARNESS_EVIDENCE_ERROR' if isinstance(e,(OSError,ValueError,AssertionError)) else 'HARNESS_CLASSIFICATION_ERROR'),'reason':str(e),'visibility':None,'markers':None}
    context.write_result(run,result)
    print(result['classification'])
    return 0 if result['classification']=='RX72_CAPTURE_CONTRACT_PASS' else (42 if result['classification'].startswith('HARNESS_') else 2)

if __name__=='__main__':raise SystemExit(main())
