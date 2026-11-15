"""Inspect the actual mapped TCC1 CDC candidate without resynthesis or P3 access."""
from pathlib import Path
import csv,math,re,zipfile,xml.etree.ElementTree as ET
from ..storage import PROJECT,load,checked,descriptor,atomic_bytes,atomic_json
from ..checkpoint import source_identity
from ..runner import admit,requested_stop
from .synthesis import execute,tcl_prologue,TOOLROOT


def candidate(receipt):
    pin=descriptor(Path(receipt).resolve(strict=True));prior=load(checked(pin))
    if prior.get('schema')!='HELIX_TCC1_RF_CORE_OOC_V1' or prior['status']!='PASS':
        raise ValueError('successful TCC1 OOC receipt required')
    qa=load(checked(prior['qa']))
    if not qa['control_wrapper_mapped'] or qa['part']!='xczu48dr-fsvg1517-2-e':
        raise ValueError('mapped TCC1 control wrapper required')
    dcp=next(row for row in qa['outputs']if row['path'].endswith('/candidate_synth.dcp'))
    path=checked(dcp)
    if path.parent not in [PROJECT/'results'/name for name in ['tx_continuous_cdc_ooc_002','tx_continuous_cdc_ooc_003']]:
        raise ValueError('only the pinned new TCC1 candidate is allowed')
    with zipfile.ZipFile(path)as z:
        if ET.fromstring(z.read('dcp.xml')).find('Top').get('Name')!='tx_continuous_control':
            raise ValueError('candidate DCP top differs')
    return pin,prior,qa,dcp


def expected_syncs():
    result={}
    for name,sc,dc in [('commands','ctrl_model','rf_model'),('response_lo','rf_model','ctrl_model'),('response_hi','rf_model','ctrl_model')]:
        prefix='mailbox/'+name
        result[prefix+'/xpm_cdc_single_src2dest_inst/syncstages_ff_reg[0]']=(prefix+'/src_sendd_ff_reg',sc,dc,3)
        result[prefix+'/xpm_cdc_single_dest2src_inst/syncstages_ff_reg[0]']=(prefix+'/dest_req_ff_reg',dc,sc,3)
    result['mailbox/peer_sync_reg[0]']=('mailbox/command_fault_reg','ctrl_model','rf_model',2)
    result['mailbox/ready_sync_reg[0]']=('rf_command_ready_reg','rf_model','ctrl_model',2)
    return result


def validate_coverage(bounds,drivers,bits,cuts,stages,before,after):
    """Refuse partial/overridden coverage, source substitutions and hidden paths."""
    def need(value,reason):
        if not value:raise ValueError(reason)
    def unique(rows,key):
        result={r[key]:r for r in rows};need(len(result)==len(rows),'duplicate '+key);return result
    def timed(row,budget):
        req=float(row['requirement_ns']);slack=float(row['slack_ns'])
        need(math.isfinite(req)and abs(req-budget)<0.002 and math.isfinite(slack)and slack>=0,'unbounded or failing path')
    specs={'mailbox/commands':(360,'ctrl_model','rf_model'),'mailbox/response_lo':(704,'rf_model','ctrl_model'),'mailbox/response_hi':(704,'rf_model','ctrl_model')}
    dests=unique(drivers,'destination');paths=unique(bits,'destination');bb=unique(bounds,'bundle')
    expected={f'{prefix}/dest_hsdata_ff_reg[{i}]':(prefix,i,sc,dc)for prefix,(width,sc,dc)in specs.items()for i in range(width)}
    need(set(dests)==set(paths)==set(expected),'incomplete mapped data-bit coverage')
    need(set(bb)==set(specs),'incomplete bundle coverage')
    for prefix,(width,_,_)in specs.items():
        r=bb[prefix];need(int(r['actual_sources'])==int(r['destinations'])==width and abs(float(r['budget_ns'])-4.069)<1e-6,'bundle count or budget differs')
    for dest,(prefix,index,sc,dc)in expected.items():
        d=dests[dest];r=paths[dest];source=f'{prefix}/src_hsdata_ff_reg[{index}]'
        need(d['bundle']==r['bundle']==prefix and d['source']==r['source']==source,'mapped source substitution')
        need(d['type']=='FDRE'and(d['source_clock'],d['dest_clock'])==(sc,dc),'wrong driver type or clocks')
        # Vivado all_fanin -startpoints_only identifies a FF by its launch C
        # pin. This is a timing-graph source, not a literal Q-net inventory.
        need(d['input_pin']==dest+'/D'and d['source_pin']==source+'/C','driver pin differs')
        need(r['startpoint']==source+'/C'and r['endpoint']==dest+'/D','timed path differs from net driver')
        timed(r,4.069)
    syncs=expected_syncs();cc=unique(cuts,'destination');need(set(cc)==set(syncs),'unexpected synchronizer cut')
    expected_stages={}
    for dest,(source,sc,dc,count)in syncs.items():
        r=cc[dest];need((r['source'],r['source_clock'],r['dest_clock'],r['async_reg'])==(source,sc,dc,'1'),'invalid synchronizer/ASYNC_REG')
        need(r['ignored_path_count']=='1'and r['ignored_slack'].lower()in ['','inf','infinity'],'first-stage exception not independently witnessed')
        for i in range(1,count):expected_stages[dest.replace('[0]',f'[{i}]')]=(dest.replace('[0]',f'[{i-1}]'),4.069 if dc=='rf_model'else 10.0)
    ss=unique(stages,'destination');need(set(ss)==set(expected_stages),'receiving stage-to-stage coverage differs')
    for dest,(source,budget)in expected_stages.items():need(ss[dest]['source']==source,'receiving stage source differs');timed(ss[dest],budget)
    raw=unique(before,'endpoint');reviewed=unique(after,'endpoint')
    data_endpoints={dest+'/D'for dest in dests};sync_endpoints={dest+'/D'for dest in syncs}
    need(set(raw)==data_endpoints|sync_endpoints and set(reviewed)==data_endpoints,'unaccounted crossing or data path hidden')
    for endpoint,r in raw.items():
        if endpoint in data_endpoints:
            dest=endpoint[:-2];d=dests[dest];identity=(d['source']+'/C',d['source_clock'],d['dest_clock'])
        else:
            source,sc,dc,_=syncs[endpoint[:-2]];identity=(source+'/C',sc,dc)
        need((r['startpoint'],r['source_clock'],r['dest_clock'])==identity,'raw crossing mapping differs')
        if endpoint in reviewed:
            rr=reviewed[endpoint];need((rr['startpoint'],rr['source_clock'],rr['dest_clock'])==identity,'reviewed crossing mapping differs');timed(rr,4.069)
    return dict(bundle_count=3,timed_data_bits=1768,first_stage_cuts=8,timed_receiving_stage_paths=14,raw_crossing_endpoints=1776,reviewed_timed_crossing_endpoints=1768)


def validate_reset_preset(row,methodology):
    expected=dict(latch='mailbox/reset_event_reg',latch_ref='FDPE',clock='ctrl_model',preset_pin='mailbox/reset_event_reg/PRE',driver_ref='LUT1',driver_init="2'h1",input_count='1',source_count='1',source_class='port',source_name='ctrl_resetn')
    if any(row[k]!=v for k,v in expected.items()):raise ValueError('reset-event preset is not a single-input direct ctrl_resetn inversion')
    if re.search(r'^\| LUTAR-1\s+\|',methodology,re.M):raise ValueError('LUT-driven async-reset warning remains')
    return dict(status='PASS_DIRECT_CTRL_RESET_PRESET_MODEL_STRUCTURE',row=row,glitch_observed=False,physical_reset_timing_qualified=False)


def analyze(root,*,baseline_metrics=None,require_direct_reset=False):
    root=Path(root);rows=lambda n:list(csv.DictReader((root/n).open(),delimiter='\t'))
    coverage=validate_coverage(*(rows(n)for n in ['BUNDLE_BOUNDS.tsv','BUNDLE_DRIVERS.tsv','SOURCE_BIT_PATHS.tsv','SYNC_CUTS.tsv','RECEIVING_STAGE_PATHS.tsv','CROSS_CLOCK_PATHS.tsv','CROSS_CLOCK_REVIEWED.tsv']))
    if (root/'PRIMITIVES.tsv').read_bytes()!=(root/'PRIMITIVES_AFTER.tsv').read_bytes():raise ValueError('primitive/init/ASYNC_REG mapping changed')
    cdc=(root/'CDC_REVIEWED.rpt').read_text();summary={(rule,severity):int(count)for rule,severity,count in re.findall(r'^(CDC-\d+)\s+(Info|Warning|Critical)\s+(\d+)\s',cdc,re.M)}
    if summary!={('CDC-3','Info'):8,('CDC-15','Warning'):1768}:raise ValueError('unexpected CDC summary')
    warning_pairs=set(re.findall(r'^\s*\d+\s+CDC-15\s+Warning\s+.+?\s{2,}0\s{2,}Max Delay Datapath Only\s{2,}(\S+)\s{2,}(\S+)\s*$',cdc,re.M))
    expected={(r['source']+'/C',r['destination']+'/D')for r in rows('BUNDLE_DRIVERS.tsv')}
    if warning_pairs!=expected:raise ValueError('warning endpoints or effective exceptions differ')
    xdc=(root/'APPLIED_CONSTRAINTS.xdc').read_text()
    if re.search(r'^\s*(?:create_waiver|set_clock_groups)\s',xdc,re.M):raise ValueError('unexpected waiver or blanket clock group')
    if [len(re.findall(r'^'+name+r'\s',xdc,re.M))for name in ['set_false_path','set_max_delay','set_bus_skew']]!=[8,3,3]:raise ValueError('scoped rule count differs')
    metrics=load(root/'REVIEW_METRICS.json')
    if baseline_metrics is None:baseline_metrics=dict(wns_ns=0.014,ctrl_wns_ns=8.439)
    if any(not math.isfinite(v)or v<0 for v in metrics.values()):raise ValueError('nonfinite or failing model timing')
    if metrics['rf_internal_wns_ns']!=baseline_metrics['wns_ns']or metrics['ctrl_internal_wns_ns']!=baseline_metrics['ctrl_wns_ns']:raise ValueError('internal timing changed from pinned input OOC')
    bus=(root/'BUS_SKEW.rpt').read_text()
    if 'VIOLATED' in bus or len(re.findall(r'^Requirement:\s*4\.069ns',bus,re.M))!=3:raise ValueError('bus skew budget missing or failing')
    reset=None
    if require_direct_reset:
        values=rows('RESET_PRESET.tsv')
        if len(values)!=1:raise ValueError('one mapped reset-event latch required')
        reset=validate_reset_preset(values[0],(root/'METHODOLOGY.rpt').read_text())
    return dict(status='PASS_ALL_MAPPED_CROSSINGS_SCOPED_MODEL_REVIEW_PHYSICAL_UNQUALIFIED',**coverage,metrics=metrics,model_bundle_budget_ns=4.069,cdc_warnings_retained=1768,cdc_critical=0,new_waivers=0,blanket_clock_groups_added=False,primitive_type_init_and_async_mapping_unchanged=True,model_internal_timing_met=True,reset_preset=reset,physical_cdc_or_timing_qualified=False,full_sdk_continuous_qualified=False,hardware_accessed=False)


def run(root,*,entry,started_ns,receipt,apply_policy=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    source=source_identity();failure=None;stopped=False;result=None;inputs=[]
    try:
        owner.archive(source);pin,prior,qa,dcp=candidate(receipt)
        inputs.extend([pin,prior['qa'],dcp])
        for item in prior['compile_inputs']:
            checked(item);inputs.append(item)
            if '/source_archive/'in item['path']and item['path'].endswith('.sv'):
                if checked(item).read_bytes()!=(PROJECT/'src/helix_isac/transport/rtl'/Path(item['path']).name).read_bytes():raise ValueError('mapped RTL differs from current source')
        copy=root/'INPUT.dcp';atomic_bytes(copy,checked(dcp).read_bytes());inputs.append(descriptor(copy))
        for name in ['xpm_cdc_handshake.tcl','xpm_cdc_single.tcl']:
            origin=TOOLROOT/'data/ip/xpm/xpm_cdc/tcl'/name;dest=root/'vendor_policy_archive'/name
            atomic_bytes(dest,origin.read_bytes());inputs.extend([descriptor(origin),descriptor(dest)])
        lic=load(PROJECT/'results/sdfec_license_diagnostic_002/LICENSE_DIAGNOSTIC.json')['license_file'];checked(lic);inputs.append(lic)
        query=root/'source_archive/src/helix_isac/transport/constraints/tx_continuous_cdc_inventory.tcl';inputs.append(descriptor(query))
        body=tcl_prologue(root,owner.epoch)+f'set env(XILINXD_LICENSE_FILE) {{{lic["path"]}}}\nopen_checkpoint {{{copy}}}\nhelix_after_read\nset tcc_apply_policy {int(apply_policy)}\nsource {{{query}}}\n'
        if apply_policy:
            policy=root/'source_archive/src/helix_isac/transport/constraints/tx_continuous_cdc_ooc.tcl';inputs.append(descriptor(policy));body+=f'source {{{policy}}}\n'
        atomic_json(root/'INPUT.json',dict(pins=inputs,source_sha256=source,original_p3_input=False,hardware_accessed=False))
        result=execute(owner,body,inputs)
        if result['status']!='TOOL_COMPLETED':raise RuntimeError(result['failure']or result['status'])
        rows=lambda name:list(csv.DictReader((root/name).open(),delimiter='\t'))
        qa=analyze(root,baseline_metrics=qa['metrics'],require_direct_reset=Path(dcp['path']).parent.name=='tx_continuous_cdc_ooc_003')if apply_policy else dict(status='INVENTORIED_NEW_TCC1_MAPPING_CONSTRAINTS_NOT_APPLIED',bundles=rows('BUNDLES.tsv'),cross_clock_endpoint_count=len(rows('CROSS_CLOCK_PATHS.tsv')),driver_rows=len(rows('BUNDLE_DRIVERS.tsv')))
        qa.update(original_dcp=dcp,outputs=[descriptor(f)for f in sorted(root.iterdir())if f.suffix in ['.tsv','.rpt','.xdc','.dcp','.json']and f.name not in ['INPUT.json']],new_timing_exceptions=apply_policy,physical_cdc_or_timing_qualified=False,hardware_accessed=False,resynthesized=False,place_route_run=False,io_delays_defined=False)
        atomic_json(root/'QA.json',qa)
        assert source_identity()==source
    except BaseException as e:
        failure=f'{type(e).__name__}: {e}'
        stopped=requested_stop(root,owner.epoch)and(isinstance(e,(InterruptedError,SystemExit))or(result and result['status']=='STOPPED_BY_REQUEST'))
    finally:
        status='STOPPED_BY_REQUEST'if stopped else'FAILED'if failure else'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_TCC1_CDC_REVIEW_V1',status=status,failure=failure,source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,input=descriptor(root/'INPUT.json')if(root/'INPUT.json').exists()else None,tool_execution=result,compile_inputs=inputs,qa=descriptor(root/'QA.json')if(root/'QA.json').exists()else None,source_count=len(source),source_pre_post=source_identity()==source,owned_processes_after=owner.others(),original_p3_opened=False,new_synthesis_runs=0,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if status=='PASS'and apply_policy and qa.get('reset_preset'):
            atomic_json(PROJECT/'results/tx_continuous_reset_validation_001/ACCEPTED_CDC_REVIEW.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)


def run_saved(root,*,entry,started_ns,receipt):
    """Reanalyze sealed completed tool outputs; never rerun or relabel old work."""
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity()
    failure=None;inputs=[];qa=None
    try:
        owner.archive(source);pin=descriptor(Path(receipt).resolve(strict=True));r=load(checked(pin))
        expected=PROJECT/'results/tx_continuous_cdc_review_002'
        if Path(pin['path'])!=expected/'RECEIPT.json' or r['status']!='FAILED' or r['failure']!='ValueError: driver pin differs':
            raise ValueError('only the preserved postprocess failure is eligible')
        tool=r['tool_execution']
        if tool['status']!='TOOL_COMPLETED' or tool['returncode']!=0:raise ValueError('successful terminal Vivado execution required')
        terminal=load(checked(tool['terminal']))
        if not terminal['observed_terminal'] or terminal['returncode']!=0:raise ValueError('terminal tool witness required')
        correction=descriptor(PROJECT/'results/tx_continuous_cdc_constraints_001/POSTPROCESS_CORRECTION_002.json');sealed=load(checked(correction))
        if sealed['prior_receipt']!=pin:raise ValueError('postprocess receipt seal differs')
        inputs.extend([pin,correction,*sealed['outputs']])
        for item in inputs:checked(item)
        candidate(PROJECT/'results/tx_continuous_cdc_ooc_002/RECEIPT.json')
        for item in r['compile_inputs']:
            checked(item)
            if '/source_archive/'in item['path']and item['path'].endswith('.sv'):
                if checked(item).read_bytes()!=(PROJECT/'src/helix_isac/transport/rtl'/Path(item['path']).name).read_bytes():raise ValueError('mapped RTL differs')
        qa=analyze(expected)
        qa.update(original_failed_receipt=pin,completed_tool=tool,outputs=sealed['outputs'],analyzed_with=descriptor(root/'source_archive/src/helix_isac/transport/tx_continuous_cdc_review.py'),new_vivado_runs=0,new_synthesis_runs=0,place_route_run=False,io_delays_defined=False)
        atomic_json(root/'QA.json',qa)
        for item in inputs:checked(item)
        assert source_identity()==source
    except BaseException as e:failure=f'{type(e).__name__}: {e}'
    finally:
        status='FAILED'if failure else'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_TCC1_CDC_SAVED_ANALYSIS_V1',status=status,failure=failure,source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,compile_inputs=inputs,qa=descriptor(root/'QA.json')if(root/'QA.json').exists()else None,source_count=len(source),source_pre_post=source_identity()==source,new_vivado_runs=0,new_synthesis_runs=0,original_p3_opened=False,owned_processes_after=owner.others(),hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure:raise RuntimeError(failure)
