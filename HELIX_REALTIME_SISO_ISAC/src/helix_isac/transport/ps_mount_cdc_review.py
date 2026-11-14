"""Repair model-only bundle constraints on the new mount, without resynthesis."""
import fcntl,re,subprocess,sys,time
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop
from .synthesis import tcl_prologue


def sanitized_import(text,prefixes):
    scope='';removed=[];kept=[]
    for number,line in enumerate(text.splitlines(),1):
        value=line.strip()
        if value.startswith('current_instance '):scope=value[len('current_instance '):] if value!='current_instance -quiet' else ''
        kind=None
        if value.startswith(('set_max_delay ','set_bus_skew ')) and 'src_hsdata_ff_reg*' in value:
            if scope not in prefixes or not re.search(r' (1000\.000|3003\.000)$',value):raise ValueError('unrecognized imported bundle rule')
            kind=value.split()[0]
        elif value.startswith('create_clock '):
            if not re.search(r'-name (ps|ctrl|rf|udp|seq)_clk_model ',value):raise ValueError('unrecognized imported clock')
            kind='create_clock'
        elif value.startswith('create_waiver '):
            if '-user "xpm_cdc"' not in value or '-internal' not in value:raise ValueError('unrecognized imported waiver')
            kind='existing_vendor_waiver_not_recreated'
        if kind:removed.append(dict(line=number,scope=scope,kind=kind,text=line))
        else:kept.append(line)
    counts={kind:sum(row['kind']==kind for row in removed) for kind in ['set_max_delay','set_bus_skew','create_clock','existing_vendor_waiver_not_recreated']}
    if counts!=dict(set_max_delay=14,set_bus_skew=10,create_clock=5,existing_vendor_waiver_not_recreated=14):raise ValueError('imported constraint counts differ')
    return '\n'.join(kept)+'\n',removed


def classify_fifo_warnings(cdc,bits,attrs,fifo_source):
    """Review the exact retained FIFO topology; keep every warning visible.

    This is an operational model review. Reset can change multiple Gray bits;
    physical reset sequencing, placement and metastability remain unqualified.
    """
    fifo_source=Path(fifo_source);pin=descriptor(fifo_source)
    if pin['sha256']!='d9f248e3f2e1fef47db1df631595c67fdd9e67fdbebbebbd9df5b577e265bdc8':
        raise ValueError('FIFO classification requires the retained compiled source')
    prefix='island/receiver/session/transport/fifo/'
    pattern=r'^\s*\d+\s+(CDC-\d+)\s+Warning\s+(.+?)\s{2,}(\d+)\s{2,}(.+?)\s{2,}(\S+)\s{2,}(\S+)\s*$'
    warnings=[dict(rule=m[0],description=m[1],depth=int(m[2]),exception=m[3],source=m[4],destination=m[5])
              for m in re.findall(pattern,cdc,re.M)]
    assert len(warnings)==13,'unexpected detailed CDC warning count'
    gray=[row for row in warnings if row['rule']=='CDC-6']
    assert len(gray)==1 and gray[0]['depth']==2 and gray[0]['exception']=='Max Delay Datapath Only'
    assert gray[0]['source']==prefix+'rd_ptr_gray_reg_reg[11:0]/C'
    assert gray[0]['destination']==prefix+'rd_ptr_gray_sync1_reg_reg[11:0]/D'
    frames=[row for row in warnings if row['rule']=='CDC-15'];assert len(frames)==12
    expected={(prefix+f'wr_ptr_sync_gray_reg_reg[{bit}]/C',prefix+f'wr_ptr_gray_sync1_reg_reg[{bit}]/D') for bit in range(12)}
    assert {(row['source'],row['destination']) for row in frames}==expected
    assert all(row['depth']==0 and row['exception']=='Max Delay Datapath Only' for row in frames)
    properties={row[0]:row[2] for row in attrs}
    for bit in range(12):
        for stage in (1,2):assert properties[prefix+f'rd_ptr_gray_sync{stage}_reg_reg[{bit}]']=='1'
        assert prefix+f'wr_ptr_gray_sync1_reg_reg[{bit}]' not in properties
    for label,source,destination in [('FIFO_GRAY','rd_ptr_gray_reg_reg','rd_ptr_gray_sync1_reg_reg'),
                                     ('FIFO_FRAME','wr_ptr_sync_gray_reg_reg','wr_ptr_gray_sync1_reg_reg')]:
        rows=[row for row in bits if row[0]==label];assert len(rows)==12
        assert {(row[1],row[2]) for row in rows}=={(prefix+f'{source}[{bit}]',prefix+f'{destination}[{bit}]') for bit in range(12)}
        assert all(float(row[5])==6.4 and float(row[6])>=0 for row in rows)
    text=re.sub(r'//[^\n]*','',fifo_source.read_text());compact=re.sub(r'\s+','',text)
    for statement in ['rd_ptr_temp=rd_ptr_reg+1;','rd_ptr_reg<=rd_ptr_temp;',
                      'rd_ptr_gray_reg<=rd_ptr_temp^(rd_ptr_temp>>1);',
                      'rd_ptr_gray_sync1_reg<=rd_ptr_gray_reg;','rd_ptr_gray_sync2_reg<=rd_ptr_gray_sync1_reg;',
                      "endelseif(wr_ptr_update_sync2_reg^wr_ptr_update_sync3_reg)beginwr_ptr_gray_sync1_reg<=wr_ptr_sync_gray_reg;",
                      "if(wr_ptr_update_reg==wr_ptr_update_ack_sync2_reg)begin"]:
        assert statement in compact,statement
    assignments=re.findall(r'rd_ptr_gray_reg<=([^;]+);',compact)
    assert assignments.count('rd_ptr_temp^(rd_ptr_temp>>1)')==1 and len(assignments)==3
    assert all(value=='rd_ptr_temp^(rd_ptr_temp>>1)' or value=="{ADDR_WIDTH+1{1'b0}}" for value in assignments)
    # Exhaust normal hold/increment transitions, including the 4095 -> 0 wrap.
    distances=[]
    for value in range(4096):
        current=value^(value>>1)
        for step in (0,1):
            next_value=(value+step)&4095;distance=(current^(next_value^(next_value>>1))).bit_count()
            assert distance==step;distances.append(distance)
    return dict(status='REVIEWED_MODEL_TOPOLOGIES_WARNINGS_RETAINED',warnings=warnings,fifo_compiled_source=pin,
        gray_width=12,gray_normal_transitions_checked=len(distances),gray_increment_wrap_included=True,
        gray_two_stage_receivers=True,frame_pointer_uses_update_ack_hold_and_ce=True,
        frame_pointer_marked_async_reg=False,all_24_fifo_data_paths_bounded_ns=6.4,
        new_waivers=0,reset_transitions_covered_by_gray_invariant=False,
        physical_reset_placement_metastability_or_full_cdc_qualified=False,
        guidance='https://docs.amd.com/r/2024.1-English/ug906-vivado-design-analysis/Multi-Bit-Synchronizer')


def analyze(root,*,output_root=None,fifo_source):
    root=Path(root);output=Path(output_root) if output_root else root
    if (output/'QA.json').exists():raise FileExistsError('analysis output already exists')
    rows=lambda name:[line.split('\t') for line in (root/name).read_text().splitlines()[1:]]
    bounds=rows('BUNDLE_BOUNDS.tsv');bits=rows('SOURCE_BIT_PATHS.tsv');dest=rows('BUNDLE_DESTINATIONS.tsv');attrs=rows('ASYNC_PROPERTIES.tsv')
    assert len(bounds)==16 and len(bits)==2932 and len(dest)==3679 and len(attrs)==33
    assert sum(row[5] in ['GND','VCC'] for row in dest)==747 and sum(row[5]=='REGISTER' for row in dest)==2932
    assert all(float(row[5])==6.4 for row in bounds)
    assert all(float(row[5])==6.4 and float(row[6])>=0 for row in bits)
    assert len({row[2] for row in bits})==2932
    assert all(row[2].lower() in ['1','true'] for row in attrs)
    before=(root/'PRIMITIVES_BEFORE.tsv').read_text().splitlines();after=(root/'PRIMITIVES_AFTER.tsv').read_text().splitlines();assert sorted(before)==sorted(after)
    cdc=(root/'CDC_REVIEW.rpt').read_text();timing=(root/'TIMING.rpt').read_text();bus=(root/'BUS_SKEW.rpt').read_text();applied=(root/'APPLIED_CONSTRAINTS.xdc').read_text()
    assert not re.search(r'^CDC-\d+\s+Critical\s+[1-9]',cdc,re.M)
    warnings={rule:int(count) for rule,count in re.findall(r'^(CDC-\d+)\s+Warning\s+(\d+)\s',cdc,re.M)}
    assert warnings=={'CDC-6':1,'CDC-15':12}
    classification=classify_fifo_warnings(cdc,bits,attrs,fifo_source)
    assert 'All user specified timing constraints are met.' in timing and 'VIOLATED' not in bus
    requirements=[float(value) for value in re.findall(r'^Requirement:\s*([-0-9.]+)ns',bus,re.M)]
    assert len(requirements)==16 and set(requirements)=={6.4}
    assert not re.search(r'^set_(?:max_delay|bus_skew).* (?:1000|3003)\.0+$',applied,re.M)
    atomic_json(output/'CDC_CLASSIFICATION.json',classification)
    atomic_json(output/'QA.json',dict(status='PASS_SCOPED_MODEL_BUNDLES_AND_FIFO_SYNCHRONIZERS_PHYSICAL_UNQUALIFIED',
        bundle_count=16,xpm_bundle_count=14,fifo_bundle_count=2,actual_timed_source_destination_bits=2932,constant_destination_bits=747,mapped_destination_bits=3679,
        actual_source_bit_paths=descriptor(root/'SOURCE_BIT_PATHS.tsv'),destination_coverage=descriptor(root/'BUNDLE_DESTINATIONS.tsv'),bounds=descriptor(root/'BUNDLE_BOUNDS.tsv'),
        receiving_ffs_marked=33,receiving_properties=descriptor(root/'ASYNC_PROPERTIES.tsv'),new_user_waivers=0,new_clock_group_exceptions=False,
        primitive_type_and_init_mapping_unchanged=True,primitives_before=descriptor(root/'PRIMITIVES_BEFORE.tsv'),primitives_after=descriptor(root/'PRIMITIVES_AFTER.tsv'),
        bus_skew_requirements_ns=requirements,all_model_bundle_budgets_ns=6.4,cdc_warnings=warnings,cdc_critical=0,
        cdc_classification=descriptor(output/'CDC_CLASSIFICATION.json'),all_cdc_warnings_retained=True,
        timing=descriptor(root/'TIMING.rpt'),cdc=descriptor(root/'CDC_REVIEW.rpt'),bus_skew=descriptor(root/'BUS_SKEW.rpt'),check_timing=descriptor(root/'CHECK_TIMING.rpt'),
        reviewed_dcp=descriptor(root/'MOUNT_MODEL_REVIEWED.dcp'),physical_clock_reset_io_or_timing_qualified=False,formal_soc_mounted=False,
        rtl_or_full_control_model_rerun=False,resynthesized=False,original_p3_opened=False,hardware_accessed=False,rf_operations=0))


def run(root,*,entry,started_ns,receipt):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity();commands=[];pins=[];inputs=[];failure=None;stopped=False
    try:
        rpin=descriptor(receipt.resolve(strict=True));r=load(checked(rpin))
        if r.get('schema')!='HELIX_PS_ISLAND_MOUNT_SYNTH_V1' or r['status']!='PASS':raise ValueError('new PS mount synthesis receipt required; original P3 is not accepted')
        q=load(checked(r['qa']));original=checked(q['dcp']);pins.extend([rpin,r['qa'],q['dcp']])
        binding=load(checked(r['input']));fifo_pin=next(pin for pin in binding['compiled_inputs'] if Path(pin['path']).name=='axis_async_fifo.v')
        pins.extend([r['input'],fifo_pin])
        owner.archive(source);atomic_bytes(root/'INPUT.dcp',original.read_bytes());inputs.append(descriptor(root/'INPUT.dcp'))
        inv=PROJECT/'results/ps_mount_cdc_inventory_002';inv_r=load(inv/'RECEIPT.json');assert inv_r['status']=='PASS_MAPPING_PRESERVED_REPORTS_ONLY'
        assert load(checked(inv_r['input']))['pins'][2]['sha256']==q['dcp']['sha256']
        pins.extend([descriptor(inv/'RECEIPT.json'),descriptor(inv/'IMPORTED.xdc'),descriptor(inv/'BUNDLES.tsv')])
        prefixes={line.split('\t')[0] for line in (inv/'BUNDLES.tsv').read_text().splitlines()[1:]}
        safe,removed=sanitized_import((inv/'IMPORTED.xdc').read_text(),prefixes)
        atomic_bytes(root/'SAFE_BASE.xdc',safe.encode());atomic_bytes(root/'EXPECTED_BUNDLES.tsv',(inv/'BUNDLES.tsv').read_bytes());atomic_json(root/'REMOVED_IMPORT_RULES.json',removed)
        policy=root/'source_archive/src/helix_isac/transport/constraints/ps_control_island_cdc_ooc.tcl'
        inputs.extend(descriptor(file) for file in [root/'SAFE_BASE.xdc',root/'EXPECTED_BUNDLES.tsv',policy])
        body=tcl_prologue(root,owner.epoch)+'open_checkpoint {'+str(root/'INPUT.dcp')+'}\nhelix_after_read\n'
        body+='proc dump_primitives {file} {set f [open $file w]; foreach c [get_cells -hier -filter {IS_PRIMITIVE == 1}] {puts $f [join [list [get_property NAME $c] [get_property REF_NAME $c] [get_property -quiet INIT $c]] "\\t"]};close $f}\n'
        body+='dump_primitives PRIMITIVES_BEFORE.tsv\nreset_timing\n'
        for name,period in [('ps',10),('ctrl',6.4),('rf',10),('udp',6.4),('seq',7.4)]:body+=f'create_clock -name {name}_clk_model -period {period} [get_ports {name}_clk]\n'
        body+='read_xdc {'+str(root/'SAFE_BASE.xdc')+'}\ncurrent_instance -quiet\nhelix_phase before_policy\nsource {'+str(policy)+'}\nhelix_phase after_policy\n'
        body+='dump_primitives PRIMITIVES_AFTER.tsv\nreport_timing_summary -file TIMING.rpt\nreport_cdc -details -file CDC_REVIEW.rpt\ncheck_timing -verbose -file CHECK_TIMING.rpt\nreport_clocks -file CLOCKS.rpt\n'
        body+='helix_phase before_checkpoint\nwrite_checkpoint -force MOUNT_MODEL_REVIEWED.dcp\nhelix_phase complete\nexit\n'
        script=root/'review.tcl';atomic_bytes(script,body.encode());inputs.append(descriptor(script))
        tool=Path('/home/lab609/Xilinx/Vivado/2022.2');pins.extend(descriptor(file) for file in [tool/'bin/vivado',tool/'bin/unwrapped/lnx64.o/vivado',Path(sys.executable).resolve()])
        folder=root/'tool';folder.mkdir();argv=[str(tool/'bin/vivado'),'-mode','batch','-nojournal','-nolog','-source',str(script)];atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root),identity_gate_before_exec=True))
        for pin in pins+inputs:checked(pin)
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_PS_MOUNT_MODEL_CDC_REVIEW',hardware_accessed=False);assert record['process_identity']
                registry=PROJECT/f'state/runtime/PROCESS_PS_MOUNT_CDC_{child.pid}_{owner.epoch}.json';atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(returncode=code,**{key:descriptor(folder/file) for key,file in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        owner.check_stop();assert code==0;analyze(root,fifo_source=checked(fifo_pin))
        for pin in pins+inputs:checked(pin)
        assert source_identity()==source
    except BaseException as error:failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_PS_MOUNT_CDC_REVIEW_V1',status=status,failure=failure,source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,pins=pins,inputs=inputs,qa=descriptor(root/'QA.json') if (root/'QA.json').exists() else None,new_synthesis_runs=0,original_p3_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure:atomic_json(PROJECT/'results/ps_mount_cdc_validation_001/ACCEPTED_REVIEW.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
