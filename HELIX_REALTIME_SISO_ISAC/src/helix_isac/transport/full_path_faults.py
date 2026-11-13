"""Fault evidence from actual full reference-path simulation, no RF/CRC."""
from dataclasses import asdict
from .rxs1 import Status,Binding,RxsError
from ..storage import load,atomic_bytes,atomic_json,descriptor,checked


def analyze_faults(root):
    work=root/'work';banks={}
    for path in sorted(work.glob('FAULT_*.hex')):
        words=path.read_text().splitlines()
        if len(words)!=32:raise ValueError('FAULT_BANK_WORDS')
        data=b''.join(int(x,16).to_bytes(4,'little') for x in words)
        target=root/'banks'/(path.stem+'.bin');atomic_bytes(target,data);banks[path.stem]=dict(file=descriptor(target),decoded=asdict(Status.decode(data)))
    cases=[load(work/f'FULL_FAULT_{i}.json') for i in [1,2]];rejections=[]
    for name in ['FAULT_PROFILE','FAULT_UDP_RESET']:
        status=Status.decode(checked(banks[name]['file']).read_bytes())
        try:status.healthy()
        except RxsError as error:
            if str(error)!='RX_STATUS_FAULT':raise
            rejections.append(dict(bank=name,reason=str(error)))
        else:raise ValueError('FAULT_BANK_ACCEPTED')
    b=Binding.from_banks(checked(banks['FAULT_PREPARE_1']['file']).read_bytes(),checked(banks['FAULT_START_1']['file']).read_bytes(),
        expected_nonce=0x123456789abcdef0,prepare_cookie=1,start_cookie=2,source_kind='RTL_COMPONENT_SIMULATION',command_fault=False)
    if b.first_sequence!=1 or not 0<cases[0]['selected_words']<12180 or cases[0]['tap_complete'] or not cases[0]['tap_faults']&1:raise ValueError('PROFILE_ABORT_IDENTITY')
    if cases[1]['selected_words'] or not cases[1]['egress_faults']&1:raise ValueError('RESET_ADMITTED_SOURCE')
    reset=Status.decode(checked(banks['FAULT_UDP_RESET']['file']).read_bytes())
    if not reset.faults[3]&0x10000 or not reset.faults[3]&4:raise ValueError('EGRESS_AND_CDC_RESET_STATUS_NOT_OBSERVED')
    for row in cases:
        if row['wire_packets'] or row['source_committed'] or row['egress_completed'] or row['running'] or not row['session_faults']:raise ValueError('FAULT_EXPORT_OR_AUTOHEAL')
    counter=load(work/'EGRESS_COUNTER.json')
    if counter['accepted']!=(1<<64)-1 or counter['completed']!=(1<<64)-1 or not counter['faults']&32 or not counter['level'] or counter['idle']:raise ValueError('EGRESS_COUNTER_WRAP')
    result=dict(schema='HELIX_FULL_RX_PATH_FAULT_QA_V1',status='PASS',scope='full FFT/profile and prepared UDP-reset fault paths plus constructed Ethernet counter boundary',
        banks=banks,cases=cases,counter=counter,rejections=rejections,new_rf_acquisitions=0,crc_evaluated=False,hardware_accessed=False,rf_operations=0,
        physical_transport_qualified=False,full_cdc_qualified=False,routed_timing_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False)
    atomic_json(root/'FAULT_QA.json',result);return result
