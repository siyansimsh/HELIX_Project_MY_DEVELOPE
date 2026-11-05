#!/usr/bin/env python3
"""Bind a finite QPSK MP4 to the existing LOW acquisition and observer.

Derived from 20261105_002. Only file identity and finite-count guards change;
ApplicationHardware, barrier core, UDP hooks and numeric radio settings stay pinned.

Host build/layout only. No authorization, claim, socket, RF or board command is
created here. Future execution still traverses the original parent/session/
single-use/budget guards, now pinned to this separately built acquisition.
"""
from pathlib import Path
import argparse
import copy
import difflib
import importlib.util
import json
import struct
import re
import shutil
import subprocess
import sys
import time

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'scripts'))
from helix_host.common import descriptor,load,put,require,seal,sealed,sha,new_root
from helix_host.profiles import validate_plan

TASK='HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001'
OUTPUT_PARENT=REPO/'results/operator_campaigns'/TASK
ORIGINAL=REPO/'research'/TASK
OLD=ORIGINAL/'acquisition_001'
OBSERVER=Path('/home/lab609/HELIX_Project_My_Develope/research/HELIX_BW_COMPARISON_CRC_ROOTCAUSE_MP4_001/tx_source_level_review_001/low_time_observer_001')
DEFAULT=HERE/'acquisition_001'
CONTRACT='HELIX_QPSK_ACQUISITION_BINDING_V1'
BATCH_ID_POLICY='DYNAMIC_PROPOSAL_AUTHORIZATION_RUN_CONTEXT_V1'
OBSERVER_CONTRACT='HELIX_LOW_TIME_OBSERVER_BOUND_V1'


def one(text,old,new):
    require(text.count(old)==1,'SOURCE_SHAPE',old)
    return text.replace(old,new,1)


def frozen():
    path=ORIGINAL/'source_builder.py'
    require(sha(path)=='c2ca10e16ebaf7ce231b33e40b6065a0ee660e7d10535ffdcc7ab176145c6edd','ORIGINAL_BUILDER_SHA',path)
    spec=importlib.util.spec_from_file_location('low_observer_frozen_builder',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def expected_boot():
    return frozen().expected_boot()


def compile_stage(root,name,args):
    before=time.monotonic_ns()
    with (root/(name+'.stdout')).open('x') as out,(root/(name+'.stderr')).open('x') as err:
        result=subprocess.run(args,cwd=REPO,stdout=out,stderr=err)
    receipt=dict(stage=name,returncode=result.returncode,elapsed_ns=time.monotonic_ns()-before)
    put(root/(name+'.exit.json'),receipt)
    require(result.returncode==0,'HOST_BUILD_FAILED',root/(name+'.stderr'))
    return receipt


def prepare(plan_path, output):
    root=Path(output).resolve()
    require(not root.exists(), 'REFUSE_OVERWRITE', root)
    old=sealed(OLD/'BINDING.json')
    require(old['builder']==descriptor(ORIGINAL/'source_builder.py'),'ORIGINAL_BINDING_BUILDER',OLD)
    inherited=load(OLD/'RUNTIME_PINS.json')
    for path,value in inherited.items():require(sha(path)==value,'ORIGINAL_RUNTIME_PIN',path)
    observer_receipt=load(OBSERVER/'BUILD_AND_TEST_RECEIPT.json')
    previous=load(OBSERVER/'SOURCE_PREPARATION.json')
    require(descriptor(OBSERVER/'observer.hpp')==previous['observer'],'OBSERVER_HEADER_SHA',OBSERVER)
    for row in previous['sources']:
        require(descriptor(row['candidate']['path'])==row['candidate'],'OBSERVER_SOURCE_SHA',row)
    require(observer_receipt['ApplicationHardware_byte_exact'] and observer_receipt['barrier_acquire_core_byte_exact'],
            'OBSERVER_CORE_EQUIVALENCE',OBSERVER)
    from helix_host.mp4_multichunk import application_contract
    app_path=Path(plan_path).resolve();app,app_rows=application_contract(app_path)
    total=app['application']['total_chunks']
    require(1 <= total <= 256, 'FINITE_FILE_LIMIT', total)
    boot=expected_boot();require(boot==old['boot_image'],'ORIGINAL_BOOT_BINDING',boot)
    root=new_root(root,'observer_acquisition')
    for name in ('source','child','build','plans','identities','diffs','waveform_text'):(root/name).mkdir()
    shutil.copyfile(OBSERVER/'observer.hpp',root/'observer.hpp')
    observer=dict(contract=OBSERVER_CONTRACT,header=descriptor(root/'observer.hpp'),
                  inherited_mock_receipt=descriptor(OBSERVER/'BUILD_AND_TEST_RECEIPT.json'),
                  recorder_capacity=16384,single_thread_only=True,extra_tx_rx=0,
                  trace_name='LOW_TIME_OBSERVER.csv',metadata_name='LOW_TIME_OBSERVER.csv.meta.json',
                  dump_position='AFTER_ORIGINAL_ACQUIRE_OR_CAUGHT_CLEANUP',
                  overflow_policy='DROP_OBSERVATIONS_ONLY_NO_ADDED_STOP_OR_WAIT',
                  clock_scope='HOST_MONOTONIC_WITH_NON_HOT_BRACKETED_REALTIME_ANCHORS')
    children=[]
    template=load(old['children'][0]['plan']['path'])
    app_desc=descriptor(app_path)
    profile_desc=descriptor(app_path.parent/app['resolved']['artifacts']['phy_contract.json']['path'])
    for row in app_rows:
        i=row['wire_index'];p=copy.deepcopy(template)
        wave=Path(row['waveform']['path'])
        text_wave=root/'waveform_text'/f'Waveform_{i}.txt'
        text_wave.write_text(''.join(f'{v[0]}\n' for v in struct.iter_unpack('<h',wave.read_bytes())))
        p.update(observer=observer, chunk_index=i, total_chunks=total,
            application_plan=app_desc, parent_plan=str(app_path), parent_plan_sha256=app_desc['sha256'],
            measured_waveform=row['waveform'], measured_text=descriptor(text_wave), expected_tb=row['tb'],
            offset_bytes=row['offset_bytes'],valid_length_bytes=row['valid_length_bytes'],
            file_sha256=app['application']['sha256'],file_id=app['application']['file_id'])
        p['host_application_profile'].update(profile_contract=profile_desc,application_plan_sha256=app_desc['sha256'])
        target=root/'plans'/f'CHUNK_{i}_PLAN.json';put(target,p)
        children.append(dict(wire_index=i,plan=descriptor(target),expected_tb=row['tb'],waveform=row['waveform']))
    for source in (OLD/'child').iterdir():
        if source.is_file():shutil.copyfile(source,root/'child'/source.name)
    child_path=root/'child/run_chunk.py'
    child=child_path.read_text()
    child=one(child,"a.get('live_execution_authorized') is not True or a.get('test_fixture') or",
              "a.get('live_execution_authorized') is not True or any(a.get(k) for k in ('test_fixture','offline_fixture','mock_only')) or")
    child=one(child,"if s.get('live_execution_authorized') is not True:",
              "if s.get('live_execution_authorized') is not True or any(s.get(k) for k in ('test_fixture','offline_fixture','mock_only')):")
    require(child.count('conducted_10db_confirmed')==2,'OTA_CHILD_SOURCE_SHAPE',child_path)
    child=child.replace('conducted_10db_confirmed','ota_antennas_confirmed')
    child=one(child,'total > 12','total > 256')
    child_path.write_text(child)
    command=root/'PENDING_LIVE_COMMAND.sh'
    command.write_text('#!/usr/bin/env bash\nset -euo pipefail\nexec python3 '+str(root/'child/run_chunk.py')+' execute-live "$@"\n')
    source_rows=[]
    for name in ('mp4_runner.cpp','sealed_runner_base.inc','barrier_repro_core.hpp','udp_transport_observed.cpp'):
        source=OBSERVER/'source'/name;before=source.read_text();after=before
        if name=='mp4_runner.cpp':
            require(after.count('conducted_10db_confirmed')==2,'OTA_NATIVE_SOURCE_SHAPE',name)
            after=after.replace('conducted_10db_confirmed','ota_antennas_confirmed')
            require(after.count('total<=12')==2,'FINITE_NATIVE_GUARD',name)
            after=after.replace('total<=12','total<=256')
            after=one(after,'count==3 && chunk>=0','count>=1 && count<=256 && chunk>=0')
            after=one(after,'        require(mode!="--execute-reviewed","LOW_TIME_OBSERVER_PREPARATION_ONLY_UNBOUND_NO_LIVE");\n','')
            after=one(after,'auth.get<bool>("live_execution_authorized",false) && !auth.get<bool>("test_fixture",false) &&',
                      'auth.get<bool>("live_execution_authorized",false) && !auth.get<bool>("test_fixture",false) &&\n        !auth.get<bool>("offline_fixture",false) && !auth.get<bool>("mock_only",false) &&')
            after=one(after,'require(session.get<bool>("live_execution_authorized",false),"LIVE_NOT_EXECUTED: new authorization required");',
                      'require(session.get<bool>("live_execution_authorized",false) && !session.get<bool>("test_fixture",false) &&\n                !session.get<bool>("offline_fixture",false) && !session.get<bool>("mock_only",false),"LIVE_NOT_EXECUTED: new non-fixture authorization required");')
            after=one(after,'    return p;\n}',r'''    const auto observer_spec=campaign_a::read_json(campaign_a::kSpecPath);
    require(p.get<std::string>("observer.contract")=="HELIX_LOW_TIME_OBSERVER_BOUND_V1" &&
            same_descriptor(p.get_child("observer.header"),observer_spec.get_child("observer.header")) &&
            p.get<std::string>("observer.dump_position")=="AFTER_ORIGINAL_ACQUIRE_OR_CAUGHT_CLEANUP" &&
            p.get<int>("observer.extra_tx_rx")==0,"OBSERVER_PLAN_SOURCE_BINDING");
    return p;
}'''.replace('\\"','"'))
            after=one(after,'Json metadata; metadata.add_child("host_application_profile",plan.get_child("host_application_profile"));',r'''Json metadata; metadata.add_child("host_application_profile",plan.get_child("host_application_profile"));
    Json observer_metadata=plan.get_child("observer");
    observer_metadata.put("run_id",cfg.replicate_id);
    observer_metadata.put("output_root",record.result_dir.parent_path().string());
    observer_metadata.put("record_count",low_time::state.used);
    observer_metadata.put("overflow_count",low_time::state.overflow);
    observer_metadata.put("observation_error",low_time::state.observation_error);
    const auto observer_trace=record.result_dir.parent_path()/"LOW_TIME_OBSERVER.csv";
    const auto observer_clock_meta=fs::path(observer_trace.string()+".meta.json");
    observer_metadata.put("status",cfg.dry_run?"NOT_RUN_OFFLINE":
        low_time::state.observation_error?"DUMP_FAILED":low_time::state.overflow?"INCOMPLETE_OVERFLOW":
        fs::is_regular_file(observer_trace)&&fs::is_regular_file(observer_clock_meta)?"COLLECTED_HOST_ONLY":"MISSING_TRACE");
    if(!cfg.dry_run) {
        try {
            for(const auto& item:std::vector<std::pair<std::string,fs::path>>{{"trace",observer_trace},{"clock_metadata",observer_clock_meta}}) {
                if(fs::is_regular_file(item.second)) {
                    Json d;d.put("path",item.second.string());d.put("sha256",::sha256_file(item.second));d.put("size_bytes",fs::file_size(item.second));
                    observer_metadata.add_child(item.first,d);
                }
            }
        } catch(const std::exception& e) { observer_metadata.put("status","OBSERVATION_METADATA_ERROR");observer_metadata.put("metadata_error",e.what()); }
    }
    metadata.add_child("low_time_observer",observer_metadata);'''.replace('\\"','"'))
        target=root/'source'/name;target.write_text(after)
        diff=root/'diffs'/(name+'.patch');diff.write_text(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile=str(source),tofile=str(target))))
        source_rows.append(dict(original_observer=descriptor(source),successor=descriptor(target),diff=descriptor(diff)))
    require(sha(root/'observer.hpp')==sha(OBSERVER/'observer.hpp'),'HEADER_CHANGED',root)
    require(sha(root/'source/barrier_repro_core.hpp')==sha(OLD/'source/barrier_repro_core.hpp'),'CORE_CHANGED',root)
    require(sha(root/'source/sealed_runner_base.inc')==sha(OBSERVER/'source/sealed_runner_base.inc') and
            sha(root/'source/udp_transport_observed.cpp')==sha(OBSERVER/'source/udp_transport_observed.cpp'),'HOOK_LOGIC_CHANGED',root)
    # Reuse exact existing objects except the replaced udp_transport object.
    old_commands=load(OLD/'BUILD_COMMANDS.json');libraries=[]
    for value in old_commands['link']:
        if value.endswith('.o') and not value.endswith('/mp4_runner.o') and not value.endswith('/udp_transport.o'):libraries.append(Path(value))
        elif value.endswith('.a'):libraries.append(Path(value))
    require(len(libraries)==5,'REUSED_LINK_SHAPE',libraries)
    spec=copy.deepcopy(load(OLD/'RUNNER_SPEC.json'))
    spec.update(scope='QPSK_FINITE_FILE_OBSERVER_OPERATOR_V1',total_chunks=total,application_plan=app_desc,observer=observer,
                observer_source_rows=source_rows,inherited_observer_receipt=descriptor(OBSERVER/'BUILD_AND_TEST_RECEIPT.json'),
                chunk_plan_sha256={str(c['wire_index']):c['plan']['sha256'] for c in children})
    pinned={p['path']:p['sha256'] for p in spec['pinned_files']}
    extras=[Path(__file__).resolve(),root/'observer.hpp',command,*list((root/'source').iterdir()),*list((root/'child').iterdir()),
            *[Path(c['plan']['path']) for c in children],*libraries,OBSERVER/'BUILD_AND_TEST_RECEIPT.json',OBSERVER/'SOURCE_PREPARATION.json']
    extras += [app_path,Path(profile_desc['path']),*list((root/'waveform_text').iterdir()),*[Path(c[k]['path']) for c in children for k in ('waveform','expected_tb')]]
    pinned.update({str(p.resolve()):sha(p) for p in extras})
    spec['pinned_files']=[dict(path=p,sha256=h) for p,h in sorted(pinned.items())]
    put(root/'RUNNER_SPEC.json',spec)
    (root/'build/campaign_pins.hpp').write_text('#pragma once\nnamespace campaign_a {\n'+
        f'inline constexpr const char* kSpecPath="{root}/RUNNER_SPEC.json";\n'+
        f'inline constexpr const char* kSpecSha256="{sha(root/"RUNNER_SPEC.json")}";\n}}\n')
    common=['g++','-std=c++17','-O2','-Wall','-Wextra','-Wpedantic']
    commands=dict(compile_runner=common+['-I'+str(root/'build'),'-I'+str(REPO/'experiments'),'-I'+str(REPO/'lib'),'-MMD','-MF',str(root/'build/mp4_runner.d'),'-c',str(root/'source/mp4_runner.cpp'),'-o',str(root/'build/mp4_runner.o')],
                  compile_udp=common+['-I'+str((OBSERVER/'source/udp_transport_observed.cpp').parent),'-I'+str(REPO/'lib'),'-MMD','-MF',str(root/'build/udp_transport_observed.d'),'-c',str(root/'source/udp_transport_observed.cpp'),'-o',str(root/'build/udp_transport_observed.o')],
                  link=['g++',str(root/'build/mp4_runner.o'),str(root/'build/udp_transport_observed.o'),*map(str,libraries),'-pthread','-Wl,-Map='+str(root/'build/link.map'),'-o',str(root/'build/mp4_runner')])
    # The UDP source's relative header falls back to the original pinned include tree.
    udp_original=next(x['original']['path'] for x in previous['sources'] if x['candidate']['path'].endswith('/udp_transport_observed.cpp'))
    commands['compile_udp'].insert(6,'-I'+str(Path(udp_original).parent))
    put(root/'BUILD_COMMANDS.json',commands)
    stages=[compile_stage(root,name,args) for name,args in commands.items()]
    binary=descriptor(root/'build/mp4_runner')
    put(root/'BUILD_RECEIPT.json',dict(status='LOW_OBSERVER_SUCCESSOR_HOST_BUILD_PASS_NOT_AUTHORIZED',binary=binary,spec=descriptor(root/'RUNNER_SPEC.json'),stages=stages,observer=observer,source_rows=source_rows,observer_header_byte_exact=True,barrier_acquire_core_byte_exact=True,udp_hook_byte_exact=True,new_translation_units=2,reused_link_inputs=[descriptor(p) for p in libraries],inherited_mock_receipt=descriptor(OBSERVER/'BUILD_AND_TEST_RECEIPT.json'),waveform_mocks_rerun=False,hardware_accessed=False,actual_TX=0,new_claims=0))
    for c in children:
        target=root/'identities'/f"CHUNK_{c['wire_index']}_IDENTITY.json"
        put(target,dict(new_runner_sha256=binary['sha256'],canonical_plan_sha256=c['plan']['sha256'],successor_boot_sha256=boot['sha256'],boot_image=boot,task_id=TASK,live_qualification='NOT_RUN',execution_authorized=False,observer=observer))
        c['identity']=descriptor(target)
    runtime=dict(pinned)
    runtime.update({str(p.resolve()):sha(p) for p in [root/'RUNNER_SPEC.json',root/'build/campaign_pins.hpp',root/'build/mp4_runner',root/'BUILD_RECEIPT.json',*list((root/'identities').iterdir())]})
    put(root/'RUNTIME_PINS.json',runtime)
    time_observer=dict(contract='HELIX_LOW_TIME_OBSERVER_SUCCESSOR_V1',prior_inactive_binding=descriptor(OBSERVER/'CANDIDATE_BINDING_INACTIVE.json'),observer_header=descriptor(root/'observer.hpp'),differential_receipt=descriptor(OBSERVER/'BUILD_AND_TEST_RECEIPT.json'),observation_entry=descriptor(HERE/'observation_gate.py'))
    binding=dict(contract=CONTRACT,task_id=TASK,batch_id_policy=BATCH_ID_POLICY,application_plan=app_desc,boot_image=boot,profile_contract=profile_desc,children=children,total_chunks=total,order=list(range(total)),planned_budget=dict(processes=total,tx_reservations=2*total,triggerTX=2*total,triggerRX=total,retries=0),spec=descriptor(root/'RUNNER_SPEC.json'),runtime_pins=descriptor(root/'RUNTIME_PINS.json'),binary=binary,build_receipt=descriptor(root/'BUILD_RECEIPT.json'),builder=descriptor(Path(__file__).resolve()),child_entry=descriptor(root/'child/run_chunk.py'),capture_launcher=descriptor(root/'child/live_capture.sh'),run_command=descriptor(command),output_parent=str(OUTPUT_PARENT),source_equivalence=dict(application_hardware_byte_identical=True,acquisition_core_byte_identical=True,base_hardware_cleanup_byte_identical=True,native_initialization_changed=False,observer_header_byte_identical=True,existing_observer_hooks_byte_identical=True),observer=observer,time_observer=time_observer,original_binding=descriptor(OLD/'BINDING.json'),execution_authorized=False,live_qualification='NOT_RUN',actual_TX=0,board_commands=0)
    put(root/'BINDING.json',binding);seal(root/'BINDING.json')
    validate_binding(root/'BINDING.json')
    return root/'BINDING.json'


def validate_binding(path):
    path=Path(path).resolve();b=sealed(path)
    require(b['contract']==CONTRACT and b['task_id']==TASK and b['builder']==descriptor(Path(__file__).resolve()) and b['execution_authorized'] is False and b['batch_id_policy']==BATCH_ID_POLICY,'BINDING_IDENTITY',path)
    for key in ('application_plan','boot_image','profile_contract','spec','runtime_pins','binary','build_receipt','child_entry','capture_launcher','run_command'):
        require(b[key]==descriptor(b[key]['path']),'BINDING_DESCRIPTOR',key)
    require(b['boot_image']==expected_boot() and b['output_parent']==str(OUTPUT_PARENT),'BOOT_OR_OUTPUT_BINDING',path)
    validate_plan(b['application_plan']['path'])
    for file,value in load(b['runtime_pins']['path']).items():require(sha(file)==value,'RUNTIME_PIN',file)
    total=load(b['application_plan']['path'])['application']['total_chunks']
    require(1<=total<=256 and b['total_chunks']==total and b['order']==list(range(total)) and [c['wire_index'] for c in b['children']]==list(range(total)) and b['planned_budget']==dict(processes=total,tx_reservations=2*total,triggerTX=2*total,triggerRX=total,retries=0),'BINDING_BUDGET',path)
    spec=load(b['spec']['path'])
    require(b['observer']==spec['observer'] and b['observer']['header']==descriptor(b['observer']['header']['path']),'OBSERVER_BINDING',path)
    require(b['time_observer']['contract']=='HELIX_LOW_TIME_OBSERVER_SUCCESSOR_V1','TIME_OBSERVER_CONTRACT',path)
    for key in ('prior_inactive_binding','observer_header','differential_receipt','observation_entry'):
        require(b['time_observer'][key]==descriptor(b['time_observer'][key]['path']),'TIME_OBSERVER_DESCRIPTOR',key)
    for c in b['children']:
        for key in ('plan','identity','expected_tb','waveform'):require(c[key]==descriptor(c[key]['path']),'CHILD_DESCRIPTOR',key)
        p=load(c['plan']['path']);ident=load(c['identity']['path'])
        require(p['observer']==b['observer'] and spec['chunk_plan_sha256'][str(c['wire_index'])]==c['plan']['sha256'] and p['boot_image']==b['boot_image'] and ident['new_runner_sha256']==b['binary']['sha256'] and ident['successor_boot_sha256']==b['boot_image']['sha256'],'CHILD_IDENTITY',c['wire_index'])
    return b


def load_capture_modules(binding_path):
    b=validate_binding(binding_path);child=Path(b['child_entry']['path']).parent;modules=[]
    for name in ('mp4_context','classify_mp4'):
        p=child/(name+'.py');s=importlib.util.spec_from_file_location('low_observer_'+name+'_'+sha(p)[:12],p)
        m=importlib.util.module_from_spec(s);s.loader.exec_module(m);modules.append(m)
    return tuple(modules)


def offline_layout(binding_path,wire_index,output,run_id):
    b=validate_binding(binding_path);root=Path(binding_path).resolve().parent;out=Path(output).resolve()
    require(not out.is_relative_to(root) and not out.is_relative_to(OUTPUT_PARENT),'OFFLINE_OUTPUT_SCOPE',out)
    require(type(wire_index) is int and wire_index in range(b['total_chunks']) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',run_id or '') and out.name==run_id,'LAYOUT_INPUT',out)
    c=b['children'][wire_index];p=load(c['plan']['path']);out=new_root(out,'layout');(out/'observability').mkdir()
    context,_=load_capture_modules(binding_path)
    rb=dict(task_id=TASK,case_id=p['case_id'],run_id=run_id,output_root=str(out),raw_split_label='SPLIT7_2x',plan_path=c['plan']['path'],plan_sha256=c['plan']['sha256'],runner_sha256=b['binary']['sha256'],offline=True,actual_board_commands=0,actual_TX=0,fixture_kind='CONFIGURATION_ONLY',source=None,eligible_for_live_result=False)
    context.bind_context(out,rb,c['identity']['path']);put(out/'RUN_BINDING.json',rb)
    args=[b['binary']['path'],'--offline-layout',c['plan']['path'],str(out),str(out/'RUN_BINDING.json'),run_id]
    result=subprocess.run(args,cwd=REPO,capture_output=True,text=True,timeout=30)
    put(out/'EXIT.json',dict(argv=args,returncode=result.returncode,stdout=result.stdout,stderr=result.stderr,actual_TX=0,board_commands=0))
    require(result.returncode==0,'OFFLINE_LAYOUT_REJECTED',result.stderr)
    audit=load(out/'ACQUISITION_CONFIG.json');manifest=load(out/'engine/manifest.json')
    require(int(audit['chunk_index'])==wire_index and manifest['low_time_observer']['status']=='NOT_RUN_OFFLINE','LAYOUT_AUDIT',out)
    return out
