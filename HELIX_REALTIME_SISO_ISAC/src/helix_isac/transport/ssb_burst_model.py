"""Original Host tight UDP burst drives the same native HSC and fresh full RTL."""
import ast,difflib
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once

def prepare_burst(root,pins,inputs,case):
    from .ssb_session_model import prepare_session_full
    fixture,parent=prepare_session_full(root,pins,inputs,case)
    binding=load(PROJECT/'results/ssb_burst_validation_001/ACCEPTED_CLIENT.json');client=load(checked(binding['input']));checked(client['binary'])
    for key in ['receipt','input']:pins.append(binding[key])
    pins.append(client['binary']);atomic_json(root/'BURST_INPUT.json',dict(runtime_directory=str(PROJECT/'state/runtime'),client=binding,host_binary=client['binary'],receive_timeout_us=client['receive_timeout_us'],original_default_timeout_us=client['original_default_timeout_us'],physical_timeout_qualified=False))
    before=parent.read_text();after=replace_once(before,'from ssb_session_full_checks import SessionActor as PlatformGuard','from ssb_burst_checks import BurstActor as PlatformGuard');ast.parse(after)
    actor=root/'ssb_burst_actor.py';atomic_bytes(actor,after.encode());diff=root/'BURST_ACTOR.diff';atomic_bytes(diff,''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True))).encode())
    inputs.extend(descriptor(p) for p in [actor,diff,root/'BURST_INPUT.json',root/'source_archive/tests/ssb_burst_checks.py'])
    return fixture,actor

def analyze_burst(root):
    from .ssb_session_model import analyze_session_full
    analyze_session_full(root)
    q=load(root/'QA.json');s=load(root/'SESSION_FULL_C_QA.json');h=load(checked(s['host_burst']))
    assert h['status']=='PASS_ORIGINAL_HOST_UNPACED_BURST_TO_SAME_C_RTL_OWNER'
    assert h['all_bulk_and_next_command_received_before_cpu_bulk_arm'] and h['entire_xgmii_burst_before_cpu_bulk_arm']
    assert h['rtl_remaining_in_after_burst']==0 and h['rtl_deferred_before_cpu_bulk_arm']
    assert h['rx_packets_before_burst']==h['rx_packets_after_burst']==10
    assert h['owner_sequences_before_burst']==h['owner_sequences_after_burst']==[10,11,10,10]
    assert h['original_host_function_bodies_unmodified'] and h['receive_timeout_us']==30000000
    assert h['host_returncode']==0 and not h['physical_timeout_qualified']
    assert h['datagram_lengths']==s['datagram_lengths']
    rows=s['source_rows'];burst=[r for r in rows if r['kind']==62][-1];serial=burst['serial'] if 'serial' in burst else None
    # The wire batch precedes every bulk DMA permit; exact rows are persisted.
    index=rows.index(burst);permits=[i for i,r in enumerate(rows) if r['kind']==68]
    assert permits[0]<index and all(i>index for i in permits[1:])
    assert len(permits)==len(h['datagram_lengths'])+2
    assert [r['offset'] for r in rows[index+1:] if r['kind']==66][:2]==[0,1]
    for pin in [h['command_payload'],h['next_command_payload'],*h['bulk_payloads'],*h['wire_replies'],h['client_input'],h['client_process'],h['client_terminal'],h['client_stdout'],h['client_stderr']]:checked(pin)
    assert b''.join(checked(p).read_bytes() for p in h['bulk_payloads'])==checked(s['received']).read_bytes()
    process=load(checked(h['client_process']));terminal=load(checked(h['client_terminal']))
    assert process['process_identity']==terminal['process_identity'] and terminal['returncode']==0 and terminal['observed_terminal']
    q.update(status='PASS_ORIGINAL_HOST_BURST_SAME_HSC_FULL_FFT_MAC_MODEL',host_burst=s['host_burst'],original_host_unpaced_burst=True,all_input_before_cpu_bulk_arm=True,original_200ms_or_physical_25ms_qualified=False)
    atomic_json(root/'QA.json',q)
