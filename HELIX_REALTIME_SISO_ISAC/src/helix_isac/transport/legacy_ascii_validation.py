"""Owned Host sanitizer actors. Original handlers use explicit hardware stubs."""
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from ..storage import PROJECT,atomic_json,atomic_bytes,descriptor,checked,load
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    commands=[];inputs=[];support=[];failure=None;stopped=False;binary=None;oracle=None
    gcc=Path(shutil.which('gcc')).resolve();tools=[descriptor(gcc)]

    def command(name,argv,negative=None):
        nonlocal stopped
        owner.check_stop();owner.progress(name)
        for pin in tools+support+inputs:checked(pin)
        if binary:checked(binary)
        environment=dict(ASAN_OPTIONS='detect_leaks=0:halt_on_error=1',UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1')
        stage=root/name;stage.mkdir();atomic_json(stage/'COMMAND.json',dict(argv=argv,cwd=str(root),expected_sanitizer=negative,sanitizer_environment=environment))
        with (stage/'stdout').open('xb')as out,(stage/'stderr').open('xb')as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a')as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                child=subprocess.Popen(argv,cwd=root,stdout=out,stderr=err,env=dict(os.environ,**environment))
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),kind='HOST_ASCII_SANITIZER',hardware_accessed=False)
                registry=PROJECT/f'state/runtime/PROCESS_ASCII_{child.pid}_{owner.epoch}.json'
                atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
            deadline=time.monotonic()+120;stop_time=None;timeout=False
            try:
                while child.poll()is None:
                    if requested_stop(root,owner.epoch)or time.monotonic()>=deadline:
                        if stop_time is None:
                            timeout=time.monotonic()>=deadline;stopped=not timeout;stop_time=time.monotonic();child.terminate()
                        if time.monotonic()-stop_time>3:child.kill()
                    time.sleep(.02)
            finally:
                if child.poll()is None:child.terminate()
                code=child.wait();publish_terminal(record,registry,returncode=code)
        row=dict(name=name,command=descriptor(stage/'COMMAND.json'),stdout=descriptor(stage/'stdout'),stderr=descriptor(stage/'stderr'),
                 process=descriptor(stage/'PROCESS.json'),terminal=descriptor(stage/'PROCESS_TERMINAL.json'),returncode=code,expected_sanitizer=negative)
        commands.append(row)
        for pin in tools+support+inputs:checked(pin)
        if binary:checked(binary)
        if stopped:raise InterruptedError('operator stop')
        if timeout:raise TimeoutError(name)
        error=checked(row['stderr']).read_text(errors='replace')
        if negative:
            if not code or not re.search(r'ERROR: AddressSanitizer: '+re.escape(negative),error):
                raise RuntimeError(name+': expected specific ASan diagnosis, got '+str(code)+' '+error[-1500:])
        elif code or 'runtime error:'in error or 'AddressSanitizer:'in error:
            raise RuntimeError(name+': '+str(code)+' '+error[-2000:])
        return row

    try:
        sources=source_identity();owner.archive(sources);archive=root/'source_archive'
        native=archive/'src/helix_isac/transport/native';test=archive/'tests/ascii_host'
        from .legacy_ascii_reference import archive_reference
        refs=archive_reference(root);inputs.extend(pin for row in refs for pin in row.values())
        original=root/'reference_archive/arm_baremetal_app'
        text=(original/'cmd_parser.c').read_text()
        table=re.findall(r'\{"([^"]+)","[^"]*",\s*"([^"]*)",',text)
        candidate_table=re.findall(r'\{"([^"]+)","([^"]*)"\}',(native/'legacy_ascii_candidate.c').read_text())
        assert len(table)==14 and table==candidate_table
        assert 'for (int i = 0; *cmdtab[i].cmdString; i++)'in text and 'strcpy(strLocal, strPtr)'in text
        for name in ['cc1','collect2','as','ld','libasan.so','libubsan.so']:
            flag='-print-file-name='if name.endswith('.so')else'-print-prog-name='
            path=subprocess.check_output([str(gcc),flag+name],text=True).strip()
            support.append(descriptor(Path(shutil.which(path)if'/'not in path else path).resolve()))
        inputs.extend(descriptor(p)for p in [native/'legacy_ascii_candidate.c',native/'legacy_ascii_candidate.h',native/'legacy_ascii_dispatch.c',test/'xil_io.h',test/'consumer_checks.c'])
        # Historical warnings stay in their original TU. New code is strict.
        obj=root/'original_parser.o'
        common=[str(gcc),'-std=c11','-O1','-g','-fno-pie','-fno-omit-frame-pointer','-I',str(test),'-I',str(original),'-I',str(native)]
        # Disable only Host libc fortification in this diagnostic TU, so ASan
        # observes the actual out-of-bounds access instead of __strcpy_chk
        # aborting first. Original source bytes and production flags stay put.
        command('original_compile',common+['-Wall','-Wextra','-U_FORTIFY_SOURCE','-D_FORTIFY_SOURCE=0','-fsanitize=address','-include','strings.h','-c',str(original/'cmd_parser.c'),'-o',str(obj)])
        inputs.append(descriptor(obj));exe=root/'ascii_consumer'
        command('candidate_compile',common+['-Wall','-Wextra','-Werror','-Wconversion','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie',
            str(native/'legacy_ascii_candidate.c'),str(native/'legacy_ascii_dispatch.c'),str(test/'consumer_checks.c'),str(obj),'-o',str(exe)])
        binary=descriptor(exe)
        negatives=[]
        for name,expected in [('known','global-buffer-overflow'),('unknown','global-buffer-overflow'),('overflow','stack-buffer-overflow'),('unterminated','heap-buffer-overflow')]:
            row=command('original_'+name,[str(exe),'original',name],negative=expected)
            negatives.append(dict(case=name,diagnosis=expected,returncode=row['returncode'],stderr=row['stderr']))
        row=command('candidate_checks',[str(exe),'selftest']);selftest=json.loads(checked(row['stdout']).read_text())
        # Explicit replay of exact accepted PS AXIS from two SAVED MAC cases.
        saved=PROJECT/'results/legacy_duplex_003';receipt=descriptor(saved/'LEGACY_RX_RECEIPT.json')
        saved_qa=load(checked(load(checked(receipt))['oracle']));upload=load(checked(saved_qa['upload_qa']))
        inputs.extend([receipt,descriptor(saved/'LEGACY_DUPLEX_QA.json'),saved_qa['upload_qa']])
        from .legacy_rx import split_axis
        from .shared_control_rx import read_axis,valid_bytes
        payloads=[]
        for row in upload['cases']:
            pin=row['traces']['PS'];frames,partial=split_axis(read_axis(checked(pin)));assert not partial and len(frames)==3
            inputs.append(pin)
            for index,words in enumerate(frames):
                data=valid_bytes(words);assert data==f'readReg 0x0000000{index}\n'.encode()
                target=root/f'payloads/PS_{row["case"]}_{index}.bin';atomic_bytes(target,data);inputs.append(descriptor(target))
                payloads.append(dict(case=row['case'],index=index,axis=pin,payload=descriptor(target),actual_length=len(data)))
        atomic_json(root/'INPUT.json',dict(schema='HELIX_ASCII_CONSUMER_INPUT_V1',references=descriptor(root/'ASCII_REFERENCE.json'),
            saved_mac_receipt=receipt,saved_duplex_qa=descriptor(saved/'LEGACY_DUPLEX_QA.json'),payloads=payloads,grammar=table,
            command_handlers='original readReg/writeReg/initPlatform bodies; device/send/delay and other handlers are HOST STUBS',
            actual_length_source='accepted saved PS AXIS TKEEP/TLAST; original firmware recv() does not supply length',
            saved_ps_replay_only=True,new_rtl_runs=0,hardware_accessed=False))
        inputs.append(descriptor(root/'INPUT.json'))
        row=command('saved_ps_consumer',[str(exe),'consume',*[r['payload']['path']for r in payloads]])
        consumed=[json.loads(line)for line in checked(row['stdout']).read_text().splitlines()]
        assert len(consumed)==6
        for index,(source,result)in enumerate(zip(payloads,consumed)):
            assert result==dict(index=index,length=source['actual_length'],handler=5,address=source['index'],read_count=1,reply_count=1,reply_value=0xcafe0000^source['index'])
        assert selftest['commands']==14 and selftest['fuzz_inputs']==10000 and selftest['checks']>=40
        assert source_identity()==sources
        atomic_json(root/'ASCII_CONSUMER_QA.json',dict(schema='HELIX_ASCII_CONSUMER_QA_V1',status='PASS_ISOLATED_ASCII_LENGTH_AND_GRAMMAR',
            input=descriptor(root/'INPUT.json'),binary=binary,original_negative_actors=negatives,candidate_checks=selftest,saved_ps_consumers=consumed,
            original_command_count=14,grammar_exact=True,all_command_dispatches_checked=True,int_handler_failure_propagated=True,
            leak_detection_qualified=False,leak_detection_disabled_for_ptrace_environment=True,
            wrong_length_or_unknown_or_numeric_rejections_have_no_handler_calls=True,rejected_output_and_input_preserved=True,
            actual_length_required=True,original_dma_supplies_actual_length=False,original_handlers_device_functions_are_stubs=True,
            actual_firmware_or_dma_integrated=False,actual_router_fault_delivery_bound=False,saved_ps_replay_only=True,new_rtl_runs=0,
            new_fft_runs=0,new_cb_tb_crc_evaluations=0,new_synthesis_runs=0,p3_dcp_opened=False,
            physical_transport_or_25ms_qualified=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        oracle=descriptor(root/'ASCII_CONSUMER_QA.json')
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or(isinstance(error,(InterruptedError,SystemExit))and requested_stop(root,owner.epoch))
    finally:
        status='STOPPED_BY_REQUEST'if stopped else('FAILED'if failure else'PASS')
        atomic_json(root/'ASCII_CONSUMER_RECEIPT.json',dict(schema='HELIX_ASCII_CONSUMER_RECEIPT_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,binary=binary,oracle=oracle,
            owned_processes_after=owner.others(),saved_ps_replay_only=True,new_rtl_runs=0,new_synthesis_runs=0,p3_dcp_opened=False,
            actual_firmware_or_dma_integrated=False,actual_router_fault_delivery_bound=False,hardware_accessed=False,rf_operations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
