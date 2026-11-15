"""TCC1 component validation; no physical MMIO or full-chain qualification."""
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
import json
import re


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


def prepare_lockstep(root,pins,inputs,*,saved):
    """Compare all ports to the sealed pre-optimization RTL on the same clocks."""
    baseline=PROJECT/'results/tx_continuous_timing_001/BASELINE.json'
    before=load(baseline)['reference_owner'];old=checked(before).read_text()
    old_name='helix_tx_continuous_owner';new_name=old_name+'_before_timing'
    anchor='module '+old_name+' #('
    assert old.count(anchor)==1
    renamed=old.replace(anchor,'module '+new_name+' #(',1)
    assert renamed.replace('module '+new_name+' #(',anchor,1)==old
    reference=root/'timing_reference_owner.sv';atomic_bytes(reference,renamed.encode())
    outputs={1:['s_ready','m_valid','m_last','permit','busy','armed','collecting','finished',
                 'aborted_partial','begin_event','start_event','complete_event'],
             2:['credits'],8:['m_keep'],32:['faults','first_fault'],
             64:['m_data','nonce','epoch','begun','committed','released','cp_completed','started','completed',
                 'fault_epoch','fault_sequence','aborted_nonce','aborted_epoch','aborted_first','aborted_last']}
    names=[name for group in outputs.values()for name in group];assert len(names)==31
    incoming=['clk','resetn','arm_valid','arm_key','arm_nonce','arm_epoch','end_valid','end_sequence',
              'cancel','s_data','s_keep','s_valid','s_last','m_ready','grid_commit','grid_release',
              'frame_fault','starvation','cp_valid','cp_ready','cp_last','out_valid','out_ready']
    declarations='\n'.join('wire '+(''if width==1 else f'[{width-1}:0] ')+','.join('g_'+n for n in group)+';'for width,group in outputs.items())
    ports=','.join('.'+n+'('+n+')'for n in incoming)+','+','.join('.'+n+'(g_'+n+')'for n in names)
    params=''if saved else '#(.GRID_WORDS(4),.CP_WORDS(3),.DAC_WORDS(6),.COLLECT_TIMEOUT_CYCLES(20))'
    both='{'+','.join(names)+'}';gold='{'+','.join('g_'+n for n in names)+'}'
    diagnose='\n'.join(f'if({n}!==g_{n})$display("LOCKSTEP_DIFF {n} new%h old%h",{n},g_{n});'for n in names)
    additions=declarations+'\n'+new_name+' '+params+' golden('+ports+');\n'
    additions+='integer lockstep_edges=0;\nalways @(posedge clk)begin #1;\n'
    additions+='if('+both+'!=='+gold+')begin\n'+diagnose+'\n$fatal(1,"TCC1 all-port lockstep mismatch");end\nlockstep_edges=lockstep_edges+1;end\n'
    additions+='task lockstep_finish;integer lf;begin\nlf=$fopen("TCC1_LOCKSTEP_FINAL.json","w");\n'
    additions+='$fdisplay(lf,"{\\"compared_edges\\":%0d,\\"outputs\\":31}",lockstep_edges);$fclose(lf);end endtask\n'
    top='tx_continuous_saved_tb'if saved else 'tx_continuous_tb'
    template=root/'source_archive/tests/rtl'/(top+'.sv');text=template.read_text()
    assert text.count('module '+top+';')==1
    assert text.count('dut(.*);')==1
    text=text.replace('dut(.*);','dut(.*);\n'+additions,1)
    text,nforce=re.subn(r'force dut\.(\w+)=([^;]+);',lambda m:m[0]+'force golden.'+m[1]+'='+m[2]+';',text)
    text,nrelease=re.subn(r'release dut\.(\w+);',lambda m:m[0]+'release golden.'+m[1]+';',text)
    assert nforce==nrelease==(0 if saved else 7)
    marker='$display("RESULT PASS '+top
    assert text.count(marker)==1;text=text.replace(marker,'lockstep_finish();'+marker,1)
    new_top=top.removesuffix('_tb')+'_lockstep_tb'
    assert text.count(top)==2;text=text.replace(top,new_top)
    fixture=root/(new_top+'.sv');atomic_bytes(fixture,text.encode())
    atomic_json(root/'LOCKSTEP_INPUT.json',dict(status='PINNED_PREOPTIMIZATION_ALL_PORT_COMPARISON',
        baseline=descriptor(baseline),reference=before,renamed_reference=descriptor(reference),
        reference_renames_only_module=True,template=descriptor(template),fixture=descriptor(fixture),
        output_widths=outputs,output_count=31,compared_at='every rising edge after NBA, same clocks/inputs',
        mirrored_constructed_forces=nforce,any_cases_skipped=False,hardware_accessed=False))
    pins.extend([descriptor(baseline),before])
    inputs.extend(descriptor(path)for path in [reference,fixture,root/'LOCKSTEP_INPUT.json'])
    return new_top,reference,fixture


def analyze_lockstep(root,*,saved):
    (analyze_saved if saved else analyze_units)(root)
    qa=load(root/'QA.json');result=load(root/'work/TCC1_LOCKSTEP_FINAL.json')
    assert result['outputs']==31 and result['compared_edges']>(500000 if saved else 100)
    qa.update(status='PASS_TCC1_ALL_PORT_LOCKSTEP_'+('SAVED_MODEL'if saved else '35_UNITS'),
              lockstep=descriptor(root/'LOCKSTEP_INPUT.json'),lockstep_result=descriptor(root/'work/TCC1_LOCKSTEP_FINAL.json'),
              compared_edges=result['compared_edges'],compared_outputs=31,reference_timing_owner_unchanged=True)
    atomic_json(root/'QA.json',qa)
