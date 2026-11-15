"""Actual TCC1 RF owner and vendor-XPM coherent control component checks."""
import json
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from .tx_continuous_bank import Bank,BankError


def prepare(root,pins,inputs):
    original=PROJECT/'results/legacy_lifetime_cdc_003/vendor_archive/xpm_cdc.sv'
    pin=descriptor(original);pins.append(pin)
    target=root/'reference_copy/xpm_cdc.sv';atomic_bytes(target,checked(pin).read_bytes())
    archive=root/'source_archive'
    files=[target,*[archive/'src/helix_isac/transport/rtl'/n for n in
        ['helix_tx_continuous_owner.sv','tx_continuous_command_port.sv','tx_continuous_control.sv']],
        archive/'tests/rtl/tx_continuous_cdc_tb.sv']
    atomic_json(root/'CDC_INPUT.json',dict(status='ACTUAL_TCC1_AND_VENDOR_XPM_COMPONENT_STIMULUS',
        vendor_xpm=pin,vendor_copy=descriptor(target),request_bits=360,response_words=44,response_lanes=[704,704],
        profile_gate='constructed RF-domain valid/version; no actual radio configuration bank or SoC mapping',
        same_sdk_mac_full_dsp=False,physical_or_rf_qualified=False,hardware_accessed=False))
    inputs.append(descriptor(root/'CDC_INPUT.json'))
    return files


REJECTED={'held_old_epoch','stale_epoch','cancel_before_arm','wrong_release_preserved','busy_preserved',
          'reset_during_arm','wrong_arm_key','wrong_arm_epoch','wrong_profile','channel_reset',
          'ctrl_resume_old_snapshot','profile_before_apply','profile_withdraw_before_apply',
          'warm_reset_held_bank','short_reset_queued_arm','reset_partial_lane'}
LABELS={'bootstrap','arm','end','normal_final','held_old_epoch','stale_epoch','rearm_new_epoch',
        'profile_changed','clock_resume','cancel_before_arm','wrong_release_initial','wrong_release_preserved',
        'busy_preserved','staged_input_immutable','reset_during_arm','ordered_cancel','after_cancel_new_epoch',
        'wrong_arm_key','wrong_arm_epoch','wrong_profile','channel_reset','delayed_lane','ctrl_resume_old_snapshot',
        'profile_before_apply','core_grid_fault','cancel_after_core_fault','cancel_during_live_output','profile_withdraw_before_apply','activation_preposted_input',
        'reset_held_initial','warm_reset_held_bank','short_reset_queued_arm','reset_partial_lane','cold_clock_resume','cold_resume_arm'}


def reset_observations(work):
    rows=[json.loads(line)for line in(work/'TCC1_RESET_PROBES.jsonl').read_text().splitlines()]
    expected={
        'warm_short_captured':(20,1,1,0,0,0,0,0,0),
        'warm_short_poisoned':(20,1,1,1,0,0,0,0,0),
        'poison_rejects_new_command':(20,1,1,1,0,0,0,0,0),
        'held_bank_captured':(21,1,1,0,0,1,210,1,0),
        'held_bank_poisoned':(21,1,1,1,0,1,210,1,0),
        'release_keeps_poison':(21,1,1,1,0,0,210,0,0),
        'queued_arm_captured':(22,1,1,0,0,0,220,1,0),
        'queued_arm_poisoned':(22,1,1,1,0,0,220,1,0),
        'partial_lane_held':(23,1,0,0,0,0,230,1,1),
        'partial_lane_reset_captured':(23,1,1,0,0,0,230,1,1),
        'partial_lane_poisoned':(23,1,1,1,0,0,230,1,1),
        'cold_held':(24,0,1,0,0,0,0,0,0),
        'cold_event_before_first_clock':(24,0,1,0,0,0,0,0,0),
        'cold_start_cleared':(24,1,0,0,1,0,0,0,0),
        'first_edge_then_warm':(25,1,1,0,0,0,0,0,0),
        'first_edge_warm_poisoned':(25,1,1,1,0,0,0,0,0),
    }
    fields=['instance','ever_up','reset_pending','command_fault','command_ready','bank_valid','last_cookie','mailbox_busy','lanes']
    assert len(rows)==len(expected)and{r['label']for r in rows}==set(expected)
    for r in rows:assert tuple(r[k]for k in fields)==expected[r['label']],r
    return rows


def analyze(root):
    work=root/'work';cases=[json.loads(line)for line in(work/'TCC1_CDC_BANKS.jsonl').read_text().splitlines()]
    assert {r['label']for r in cases}==LABELS and len(cases)==len(LABELS)
    result=load(work/'TCC1_CDC_FINAL.json')
    assert result==dict(instances=26,normal_frames=2,cookie_replay_rejected=1,partial_lane_not_published=1,stopped_rf_no_fake_ack=1,stopped_ctrl_no_fake_ack=1,reset_probes=16)
    probes=reset_observations(work)
    rows=[]
    for case in cases:
        path=work/('BANK_'+case['label']+'.hex')
        bank=Bank(tuple(int(line,16)for line in path.read_text().splitlines()))
        args=dict(cookie=case['cookie'],nonce=case['nonce'],epoch=case['epoch'],operation=case['op'],
                  transport_fault=bool(case['transport_fault']),context_epoch=case['context_epoch']or None,
                  profile=case['profile']if case['op']in [1,2]else None)
        try:
            disposition=bank.verify(**args);reason=None
            assert case['label']not in REJECTED
        except BankError as e:
            assert case['label']in REJECTED,(case['label'],str(e))
            disposition='REJECTED';reason=str(e)
        rows.append(dict(**case,bank=descriptor(path),disposition=disposition,reason=reason,
                         device_epoch=bank.epoch,core_faults=bank.fault,bridge_faults=bank.bridge_fault))
    lookup={r['label']:r for r in rows}
    assert lookup['arm']['disposition']=='ARM_APPLIED' and lookup['end']['disposition']=='END_APPLIED'
    assert lookup['ordered_cancel']['disposition']=='CANCEL_ACK_INGRESS_FENCED'
    assert lookup['cancel_after_core_fault']['disposition']==lookup['cancel_during_live_output']['disposition']=='CANCEL_ACK_WITH_CORE_FAULT'
    assert lookup['normal_final']['bank']['sha256']==lookup['held_old_epoch']['bank']['sha256']
    assert lookup['wrong_release_initial']['bank']['sha256']==lookup['wrong_release_preserved']['bank']['sha256']
    assert lookup['core_grid_fault']['core_faults']==4 and lookup['profile_changed']['bridge_faults']&4
    assert lookup['reset_held_initial']['bank']['sha256']==lookup['warm_reset_held_bank']['bank']['sha256']
    assert lookup['cold_resume_arm']['disposition']=='ARM_APPLIED'
    atomic_json(root/'QA.json',dict(status='PASS_TCC1_ACTUAL_RF_OWNER_COHERENT_CONTROL_COMPONENT',
        input=descriptor(root/'CDC_INPUT.json'),banks=rows,final=descriptor(work/'TCC1_CDC_FINAL.json'),
        manifest=descriptor(work/'TCC1_CDC_BANKS.jsonl'),instances=26,bank_words=44,response_lanes=[704,704],
        reset_probes=probes,reset_observations=descriptor(work/'TCC1_RESET_PROBES.jsonl'),short_reset_pulse_model_ps=100,
        rf_clock_period_ps=4069,ctrl_clock_period_ps=10000,ctrl_phase_offset_ps=830,
        actual_tcc1_owner=True,actual_vendor_xpm=True,constructs_profile_gate=True,
        lane_delay_is_constructed_vendor_ff_force=True,acks_are_not_rf_stop=True,
        rf_sample_ticks_or_phase_coherence_qualified=False,physical_cdc_or_timing_qualified=False,
        full_sdk_continuous_qualified=False,hardware_accessed=False,rf_operations=0,new_fft_runs=0))
