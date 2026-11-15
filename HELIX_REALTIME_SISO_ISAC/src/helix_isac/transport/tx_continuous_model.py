"""TCC1 component validation; no physical MMIO or full-chain qualification."""
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
import json


def analyze_units(root):
    path=root/'work/TCC1_CASES.jsonl'
    rows=[json.loads(line)for line in path.read_text().splitlines()]
    assert [row['case']for row in rows]==list(range(35))
    masks={4:2,5:2,6:4,7:4,8:4,9:8,10:8,11:8,12:16,13:16,
           14:32,15:32,16:16,17:256,19:1,20:1,21:512,22:4096,
           23:1024,25:64,26:128,27:1,31:64,32:64,33:8,34:1024}
    for i,row in enumerate(rows):
        if i in masks:assert row['faults']&masks[i]==masks[i]
        else:assert row['faults']==0
    for i,n in [(0,2),(1,20)]:
        assert rows[i]['begun']==rows[i]['completed']==n and rows[i]['finished']==1
    assert rows[3]['begun']==3 and rows[3]['completed']==1
    assert rows[12]['completed']==rows[31]['completed']==0
    assert rows[24]['begun']==rows[24]['completed']==0 and rows[24]['finished']
    atomic_json(root/'QA.json',dict(status='PASS_TCC1_35_RF_DOMAIN_OWNER_UNIT_CASES',
        cases=rows,case_trace=descriptor(path),negative_fault_masks=masks,
        max_positive_burst_frames=20,credit_reserved_at_actual_first_word=True,
        simultaneous_retirement_reservation=True,whole_grid_cp_dac_lengths_checked=True,
        registered_event_pulses=True,constructed_max64_case=23,
        full_ifft_cp_fir_or_mac_in_this_run=False,coherent_cdc_qualified=False,
        full_same_sdk_continuous_qualified=False,physical_or_rf_qualified=False,
        hardware_accessed=False,rf_operations=0))


def prepare_saved(root,pins,inputs):
    parent=PROJECT/'results/tx_chain_019'
    receipt=descriptor(parent/'RECEIPT.json');assert load(checked(receipt))['status']=='FAILED'
    cfg_pin=descriptor(parent/'TX_INPUT.json');cfg=load(checked(cfg_pin))
    names=['TX_GRID.tsv','TX_OFDM.tsv','TX_DAC.tsv','TX_EVENTS.tsv']
    traces={name:descriptor(parent/'work'/name)for name in names}
    rows={name:[line.split()for line in checked(pin).read_text().splitlines()]for name,pin in traces.items()}
    grid=rows['TX_GRID.tsv'];cp=rows['TX_OFDM.tsv'];dac=rows['TX_DAC.tsv']
    assert len(grid)==24360 and len(cp)==30944 and len(dac)==247552
    assert b''.join(int(row[0],16).to_bytes(8,'little')for row in grid)==b''.join(checked(pin).read_bytes()for pin in cfg['canonical_grids'])
    assert [i for i,row in enumerate(grid)if int(row[2],16)]==[12179,24359]
    assert [i for i,row in enumerate(cp)if int(row[2],16)]==[15471,30943]
    assert all(int(row[1],16)==255 for row in grid+cp+dac)
    dac_cycles=[int(row[4])for row in dac]
    assert all(b-a==1 for a,b in zip(dac_cycles,dac_cycles[1:]))
    last=dac_cycles[-1];words=[0]*(last+3)
    for row in grid:
        cycle=int(row[4]);assert not words[cycle]
        words[cycle]=int(row[0],16)|(1<<64)|(int(row[2],16)<<65)
    for row in cp:words[int(row[4])]|=(1<<68)|(int(row[2],16)<<69)
    for row in dac:words[int(row[4])]|=1<<70
    commits=[];releases=[]
    for row in rows['TX_EVENTS.tsv']:
        if row[1]in ['GRID_COMMIT','GRID_RELEASE']:
            cycle=int(row[0]);commit=row[1]=='GRID_COMMIT';words[cycle]|=1<<(66 if commit else 67)
            (commits if commit else releases).append(cycle)
    assert len(commits)==len(releases)==2
    assert commits==[int(row[4])for row in grid if int(row[2],16)]
    assert commits[1]<dac_cycles[123775]
    words[commits[-1]+1]|=1<<71
    stimulus=root/'work/TCC1_SAVED_STIMULUS.hex'
    atomic_bytes(stimulus,''.join(f'{word:024x}\n'for word in words).encode())
    macros=dict(LAST_CYCLE=last,SECOND_COMMIT=commits[1],FIRST_RELEASE=releases[0],
                EARLY_CP=int(cp[10][4]),FIRST_CP_LAST=int(cp[15471][4]),DAC_HOLE=dac_cycles[100])
    header=root/'work/TCC1_SAVED_INPUT.vh'
    atomic_bytes(header,''.join(f'`define TCC1_{k} {v}\n'for k,v in macros.items()).encode())
    atomic_json(root/'SAVED_MODEL_INPUT.json',dict(status='PINNED_SAVED_MODEL_STIMULUS_NOT_NEW_DSP',
        parent_failed_receipt=receipt,config=cfg_pin,traces=traces,canonical_grids=cfg['canonical_grids'],
        stimulus=descriptor(stimulus),header=descriptor(header),mutation_positions=macros,
        continuous_dac_words=len(dac),grid_bytes_exact=True,original_failed_receipt_unchanged=True,
        no_timestamp_nearest_pairing=True,new_ifft_cp_fir_runs=0,hardware_accessed=False,rf_operations=0))
    pins.extend([receipt,cfg_pin,*traces.values(),*cfg['canonical_grids']])
    inputs.extend(descriptor(path)for path in [stimulus,header,root/'SAVED_MODEL_INPUT.json'])


def analyze_saved(root):
    path=root/'work/TCC1_SAVED_CASES.jsonl'
    rows=[json.loads(line)for line in path.read_text().splitlines()]
    assert [row['case']for row in rows]==list(range(7))
    assert rows[0]['faults']==0 and rows[0]['finished']==1
    assert [rows[0][key]for key in ['begun','committed','released','cp_completed','started','completed']]==[2]*6
    assert [rows[0][key]for key in ['grid_words','cp_words','dac_words']]==[24360,30944,247552]
    for row,mask in zip(rows[1:],[2,2,8,8,32,16]):
        assert row['faults']&mask==mask
        assert row['completed']==(2 if row['case']==6 else 0)
        assert row['fault_sequence']==(2 if row['case']==1 else 0 if row['case']==6 else 1)
    assert rows[1]['committed']==1 and rows[4]['cp_completed']==0 and rows[6]['started']==2
    atomic_json(root/'QA.json',dict(status='PASS_TCC1_DEFAULT_LENGTH_SAVED_MODEL_SEVEN_VARIANTS',
        cases=rows,case_trace=descriptor(path),input=descriptor(root/'SAVED_MODEL_INPUT.json'),
        stimulus_scope='saved original DSP MODEL trace; not saved RF or current full SDK chain',
        new_ifft_cp_fir_runs=0,original_p3_failed_result_unchanged=True,
        full_same_sdk_continuous_qualified=False,coherent_cdc_qualified=False,
        physical_or_rf_qualified=False,hardware_accessed=False,rf_operations=0))
