"""Managed joint SDK/backend/HSC Native model and A53/linker contract checks."""
import difflib,fcntl,os,re,shutil,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop

def function(text,name):
    start=text.index('u32 '+name+'(');brace=text.index('{',start);depth=0
    for end in range(brace,len(text)):
        depth+=int(text[end]=='{')-int(text[end]=='}')
        if not depth:return start,end+1,text[start:end+1]
    raise ValueError('unclosed SDK function '+name)

def run(root,*,entry,started_ns,retain_prefix=None,wire=False,control_handlers=False):
    if control_handlers and (not wire or retain_prefix is not None):raise ValueError('TX handlers require a fresh wire SDK library')
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity();pins=[];commands=[];objects=[];failure=None;stopped=False;passed=None
    def execute(name,argv,*,cwd=None,env=None,expect_failure=False):
        owner.check_stop();owner.progress(name)
        for pin in pins:checked(pin)
        folder=root/name;folder.mkdir();cwd=cwd or root
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(cwd),identity_gate_before_exec=True,expected_failure=expect_failure))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop();gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=cwd,env=env,stdout=out,stderr=err,stdin=subprocess.PIPE)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_DMA0_BINDING_COMPILE_OR_TEST',hardware_accessed=False);assert record['process_identity']
                registry=PROJECT/f'state/runtime/PROCESS_DMA0_BIND_{child.pid}_{owner.epoch}.json';atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,returncode=code,expected_failure=expect_failure,**{k:descriptor(folder/n) for k,n in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        if bool(code)!=expect_failure:raise RuntimeError(name+': '+(folder/'stderr').read_text()[-4500:])
        owner.check_stop();return (folder/'stdout').read_text().strip()
    try:
        owner.archive(source);archive=root/'source_archive';native=archive/'src/helix_isac/transport/native'
        gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve();readelf_host=Path(shutil.which('readelf')).resolve()
        compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc');nm=compiler.with_name('aarch64-none-elf-nm');readelf=compiler.with_name('aarch64-none-elf-readelf')
        pins.extend(descriptor(p) for p in [gcc,python,readelf_host,compiler,nm,readelf])
        real=compiler.with_name('aarch64-none-elf-gcc.real')
        if real.exists():pins.append(descriptor(real))
        for i,(tool,flag) in enumerate([(gcc,'-print-prog-name=cc1'),(gcc,'-print-prog-name=as'),(gcc,'-print-prog-name=collect2'),(gcc,'-print-prog-name=ld'),(gcc,'-print-file-name=libubsan.so'),(compiler,'-print-prog-name=cc1'),(compiler,'-print-prog-name=as')]):
            value=execute(f'support_{i}',[str(tool),flag]);path=Path(value);pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        if retain_prefix is None:
            include=PROJECT/'results/historical_a53_headers_001/include';pins.append(descriptor(include.parent/'RECEIPT.json'));overlay=root/'host_include';overlay.mkdir();headers=[]
            for file in sorted(include.rglob('*.h')):
                pin=descriptor(file);pins.append(pin);target=overlay/file.relative_to(include);atomic_bytes(target,file.read_bytes());headers.append(dict(original=pin,copy=descriptor(target)))
            replacement={
              'xil_io.h':'#ifndef HJD_IO_H\n#define HJD_IO_H\n#include "xil_types.h"\nu32 hjd_mmio_read(UINTPTR);void hjd_mmio_write(UINTPTR,u32);\n#define Xil_In32 hjd_mmio_read\n#define Xil_Out32 hjd_mmio_write\n#endif\n',
              'xil_cache.h':'#ifndef HJD_CACHE_H\n#define HJD_CACHE_H\n#include "xil_types.h"\nvoid Xil_DCacheFlushRange(INTPTR,INTPTR);void Xil_DCacheInvalidateRange(INTPTR,INTPTR);\n#endif\n'}
            preimages={}
            for name,text in replacement.items():
                raw=(overlay/name).read_bytes();reference=root/'host_header_reference'/name;atomic_bytes(reference,raw);preimages[name]=descriptor(reference)
                before=raw.decode();atomic_bytes(root/(name+'.diff'),''.join(difflib.unified_diff(before.splitlines(True),text.splitlines(True))).encode());atomic_bytes(overlay/name,text.encode())
            for row in headers:
                if Path(row['copy']['path']).name in replacement:row.pop('copy');row['original_copy_before_overlay']=preimages[Path(row['original']['path']).name];row['overlay']=descriptor(overlay/Path(row['original']['path']).name)
            sdk=PROJECT/'results/historical_a53_bsp_003/bsp/psu_cortexa53_0/libsrc/axidma_v9_15/src/xaxidma.c';pins.append(descriptor(sdk));body=sdk.read_text();parts=[function(body,n) for n in ['XAxiDma_Busy','XAxiDma_SimpleTransfer']]
            subset=root/'SDK_SUBMISSION.c';atomic_bytes(subset,('#include "xaxidma.h"\n#include "xdebug.h"\n'+'\n'.join(p[2] for p in parts)+'\n').encode())
            tx=native/'dma_tx_xaxidma.c';before=tx.read_text();start=before.index('uint64_t hdma_a53_clock_us(');after=before[:start]+'uint64_t hdma_a53_clock_us(void *p){(void)p;return 0;}\n'
            native_tx=root/'HOST_TX_BACKEND.c';atomic_bytes(native_tx,after.encode());atomic_bytes(root/'HOST_CLOCK_OVERLAY.diff',''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True))).encode())
            atomic_json(root/'HOST_OVERLAY.json',dict(headers=headers,sdk=descriptor(sdk),sdk_functions=[dict(name=n,start=p[0],end=p[1]) for n,p in zip(['XAxiDma_Busy','XAxiDma_SimpleTransfer'],parts)],sdk_subset=descriptor(subset),tx_original=descriptor(tx),tx_overlay=descriptor(native_tx),clock_diff=descriptor(root/'HOST_CLOCK_OVERLAY.diff'),only_io_cache_headers_and_unused_clock_are_substituted=True,driver_struct_headers_unchanged=True,physical_cache_or_timer_qualified=False))
            pins.extend([descriptor(subset),descriptor(native_tx),descriptor(root/'HOST_OVERLAY.json'),*[descriptor(p) for p in overlay.rglob('*.h')]])
            original=PROJECT/'results/ssb_upload_native_001/reference_archive/arm_baremetal_app';pins.extend(descriptor(p) for p in original.glob('*.h'))
            units=[native/(n+'.c') for n in ['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply','control_transaction_fault','dma_rx_owner','dma_tx_owner','legacy_ascii_candidate','ps_rx_dispatch','ps_mixed_supervisor','platform_fault_guard','dma_quarantine','ps_fault_scheduler','bulk_mode_backend','ssb_upload','ssb_session_controller','dma0_binding','dma_rx_xaxidma','dma_quarantine_xaxidma']]+[native_tx,archive/'tests/native/dma0_binding_host.c']
            if wire:units.extend(native/(n+'.c') for n in ['wire_event_source','legacy_wire_source','mixed_wire_source'])
            if control_handlers:
                # Compile exact original function bodies with explicit Host
                # I/O/reply/delay/log seams. Never rewrite shared handlers.
                def body(origin,name):
                    text=origin.read_text();match=re.search(r'\b(?:int|void)\s+'+name+r'\s*\([^;{}]*\)\s*\{',text);assert match
                    begin=match.start();brace=match.end()-1;depth=0
                    for end in range(brace,len(text)):
                        depth+=int(text[end]=='{')-int(text[end]=='}')
                        if not depth:return text[begin:end+1],text[:begin].count('\n')+1
                    raise ValueError('unclosed original handler '+name)
                rows=[];bodies=[]
                for filename,name in [('cmd_parser.c','readReg'),('cmd_parser.c','writeReg'),('tx_driver.c','triggerTX')]:
                    origin=REPO/'arm_baremetal_app'/filename;pin=descriptor(origin);pins.append(pin);content,line=body(checked(pin),name)
                    saved=root/'handler_bodies'/(name+'.c');atomic_bytes(saved,content.encode());rows.append(dict(name=name,origin=pin,line=line,body=descriptor(saved)));bodies.append(content)
                generated=root/'ORIGINAL_TX_HANDLERS.c'
                header=REPO/'arm_baremetal_app/udp_driver.h';pins.append(descriptor(header));atomic_bytes(overlay/'udp_driver.h',checked(pins[-1]).read_bytes());pins.append(descriptor(overlay/'udp_driver.h'))
                prelude='#include "legacy_ascii_candidate.h"\n#include "xparameters.h"\n#include "udp_driver.h"\n#include "tx72_control_shim.h"\n#define printf(...) ((void)0)\n#undef Xil_In32\n#undef Xil_Out32\n#define Xil_In32 hjt_control_read\n#define Xil_Out32 hjt_control_write\n#define sendUDPcmd hjt_capture_reply\n#define usleep hjt_control_delay\n'
                atomic_bytes(generated,(prelude+'\n\n'.join(bodies)+'\n').encode())
                atomic_json(root/'HANDLER_BODY_REVIEW.json',dict(functions=rows,generated=descriptor(generated),udp_header=dict(original=descriptor(header),copy=descriptor(overlay/'udp_driver.h')),function_body_text_unchanged=True,seams=['MMIO callbacks','staged reply capture','delay callback','printf log suppression'],physical_or_firmware_qualified=False))
                units=[archive/'tests/native/tx72_binding_host.c' if path==archive/'tests/native/dma0_binding_host.c' else path for path in units]
                units.append(generated)
            trace_review=None
            if control_handlers:
                # Retained loader libraries pin the common fixture verbatim.
                # Derive only this TX library's logging depth in its new root.
                base=archive/'tests/native/dma0_binding_host.c';original_fixture=base.read_text();extended=original_fixture
                fixture_edits=[('struct event events[4096];','struct event events[65536];'),
                               ('if(active->used<4096)','if(active->used<65536)')]
                for before,after in fixture_edits:
                    assert extended.count(before)==1;extended=extended.replace(before,after)
                query='\nuint32_t hjd_event_capacity(void){return 65536U;}\n';extended+=query
                restored=extended[:-len(query)]
                for before,after in reversed(fixture_edits):
                    assert restored.count(after)==1;restored=restored.replace(after,before)
                assert restored==original_fixture
                derived=root/'HOST_DMA0_TRACE_FIXTURE.c';atomic_bytes(derived,extended.encode())
                diff=root/'HOST_DMA0_TRACE_FIXTURE.diff';atomic_bytes(diff,''.join(difflib.unified_diff(original_fixture.splitlines(True),extended.splitlines(True),fromfile=str(base),tofile=str(derived))).encode())
                trace_review=root/'HOST_DMA0_TRACE_FIXTURE_REVIEW.json'
                atomic_json(trace_review,dict(original=descriptor(base),derived=descriptor(derived),diff=descriptor(diff),
                    exact_restoration_verified=True,only_event_depth_and_capacity_query_changed=True,
                    default_fixture_unchanged=True,source_capacity=4096,derived_capacity=65536,physical_or_firmware_qualified=False))
            inputs=[descriptor(p) for p in [*units,subset,*native.glob('*.h'),native/'control_transaction.c',archive/'tests/test_dma0_binding.py']];pins.extend(inputs)
            if control_handlers:inputs.extend(descriptor(path) for path in [archive/'tests/native/dma0_binding_host.c',archive/'tests/native/tx72_control_shim.h',archive/'tests/test_tx72_handlers.py',root/'HANDLER_BODY_REVIEW.json']);pins.extend(inputs[-4:])
            if control_handlers:inputs.extend(descriptor(path)for path in [derived,diff,trace_review]);pins.extend(inputs[-3:])
            vendor=root/'SDK_SUBMISSION.o';execute('native_sdk_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-fPIC','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(overlay),'-c',str(subset),'-o',str(vendor)]);pins.append(descriptor(vendor))
            fixture_limits=dict(tx_handler_events=4096,dma_device_events=65536) if control_handlers else None
            lib=root/('tx72_binding.so' if control_handlers else 'dma0_binding.so');execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fPIC','-shared','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(overlay),'-I',str(original),'-I',str(native),*(['-I',str(archive/'tests/native'),'-I',str(root),'-DHJT_EXTENDED_DMA0_FIXTURE'] if control_handlers else []),*map(str,units),str(vendor),'-Wl,-z,defs','-o',str(lib)]);binary=descriptor(lib);pins.append(binary)
            dynamic=execute('native_dynamic',[str(readelf_host),'-d',str(lib)]);assert all(n not in dynamic for n in ['ssb_session.so','ps_fault_scheduler.so','ps_mixed_supervisor.so'])
            canonical=load(checked(load(PROJECT/'results/ssb_session_validation_001/ACCEPTED_NATIVE.json')['input']))['canonical_binary'];replay=descriptor(PROJECT/'results/control_transaction_001/CONTROL_TRANSACTION_NATIVE_QA.json');pins.extend([canonical,replay])
            atomic_json(root/'NATIVE_INPUT.json',dict(binary=binary,compile_inputs=inputs,control_replay=replay,canonical_binary=canonical,host_overlay=descriptor(root/'HOST_OVERLAY.json'),source_sha256=source,wire_sources_included=wire,controlled_tx_handlers=control_handlers,handler_body_review=descriptor(root/'HANDLER_BODY_REVIEW.json') if control_handlers else None,fixture_trace_limits=fixture_limits,fixture_trace_review=descriptor(trace_review)if trace_review else None,actual_backend_and_sdk_submit_bodies=True,csr_wire_cache_loader_registers_are_models=True,physical_allocation_or_mmio=False))
            env=dict(os.environ,HELIX_DMA0_BINDING_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
            if control_handlers:env['HELIX_TX72_BINDING_TEST_ROOT']=str(root)
            execute('native_tests',[str(python),'-m','unittest','-v','test_dma0_binding.Dma0BindingTests',*(['test_tx72_handlers.Tx72HandlerTests'] if control_handlers else [])],cwd=archive/'tests',env=env);match=re.search(r'Ran (\d+) tests',(root/'native_tests/stderr').read_text());assert match and int(match[1])==(24 if control_handlers else 12);passed=int(match[1])
            if not wire:
                for i,name in enumerate(['dma0_binding','dma_quarantine_xaxidma']):
                    unit=native/(name+'.c');obj=root/(name+'.o');dep=root/(name+'.d')
                    execute(f'a53_compile_{i}',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion','-I',str(native),'-I',str(include),'-MD','-MF',str(dep),'-c',str(unit),'-o',str(obj)])
                    deps=[descriptor(Path(n)) for n in dep.read_text().replace(chr(92)+chr(10),' ').split(':',1)[1].split()];pins.extend(deps);objects.append(dict(source=descriptor(unit),object=descriptor(obj),dependencies=deps,depfile=descriptor(dep)))
                retained_path=PROJECT/'results/dma_duplex_003/RECEIPT.json';retained=load(retained_path);pins.extend([descriptor(retained_path),retained['partial_link']])
                for row in retained['new_a53_objects'][:3]:
                    if Path(row['source']['path']).name in ['dma_tx_owner.c','dma_tx_xaxidma.c']:assert checked(row['source']).read_bytes()==(native/Path(row['source']['path']).name).read_bytes()
                closed=root/'dma0_binding_closed_partial.o';execute('partial_link',[str(compiler),'-nostdlib','-r',str(checked(retained['partial_link'])),*[row['object']['path'] for row in objects],'-Wl,-Map,'+str(root/'partial_link.map'),'-o',str(closed)])
                symbols=execute('defined',[str(nm),'-g','--defined-only',str(closed)])
                for name in ['hdb_init','hdb_bind','hdb_view','hdrx_xaxidma_bind','hdtx_xaxidma_bind','hdq_xaxidma_bind','XAxiDma_SimpleTransfer']:assert re.search(r'\b'+name+r'$',symbols,re.M)
                undefined=execute('undefined',[str(nm),'-u',str(closed)]);relocations=execute('relocations',[str(readelf),'-rW',str(closed)])
                from .dma_duplex_validation import live_undefined
                live,count=live_undefined(relocations,[line.split()[-1] for line in undefined.splitlines()]);assert not live,live
        else:
            parent=retain_prefix.resolve(strict=True);assert parent.is_relative_to(PROJECT/'results')
            previous=load(parent/'RECEIPT.json');assert previous['status']=='FAILED' and previous['native_tests_passed']==12 and '.note.gnu.build-id' in previous['failure'] and previous['source_pre_post']=='UNCHANGED'
            for command in previous['commands']:
                for key in ['command','process','terminal','stdout','stderr']:checked(command[key])
            for pin in previous['pins']:checked(pin)
            prior_source=load(checked(previous['source_archive']))['source_sha256']
            differences=sorted(n for n,h in prior_source.items() if source[n]!=h)
            assert differences==['HELIX_REALTIME_SISO_ISAC/scripts/test-platform-fault','HELIX_REALTIME_SISO_ISAC/src/helix_isac/transport/dma0_binding_validation.py']
            test=next(c for c in previous['commands'] if c['name']=='native_tests');assert test['returncode']==0 and 'Ran 12 tests' in checked(test['stderr']).read_text() and '\nOK\n' in checked(test['stderr']).read_text()
            pins.extend(previous['pins']);pins.extend([descriptor(parent/'RECEIPT.json'),descriptor(parent/'NATIVE_INPUT.json')]);objects=previous['new_a53_objects'];passed=12
            native_input=load(parent/'NATIVE_INPUT.json');binary=native_input['binary'];checked(binary);lib=Path(binary['path'])
            # Preserve the original input bytes and its source generation.
            atomic_bytes(root/'NATIVE_INPUT.json',(parent/'NATIVE_INPUT.json').read_bytes())
            closed=parent/'dma0_binding_closed_partial.o';pins.append(descriptor(closed))
            from .dma_duplex_validation import live_undefined
            live,count=live_undefined((parent/'relocations/stdout').read_text(),[line.split()[-1] for line in (parent/'undefined/stdout').read_text().splitlines()]);assert not live
            retained_path=PROJECT/'results/dma_duplex_003/RECEIPT.json';retained=load(retained_path)
            atomic_json(root/'RETAINED_EXECUTION.json',dict(receipt=descriptor(parent/'RECEIPT.json'),native_input=descriptor(parent/'NATIVE_INPUT.json'),native_test=test,partial=descriptor(closed),source_differences=differences,native_backend_sources_unchanged=True,only_layout_is_reexecuted=True))
        if not wire:
            layout=archive/'tests/native/dma0_layout.c';layout_obj=root/'dma0_layout.o';script=archive/'src/helix_isac/transport/constraints/dma0_regions.ld';pins.extend([descriptor(layout),descriptor(script)])
            execute('layout_compile',[str(compiler),'-std=c11','-ffreestanding','-Wall','-Wextra','-Werror','-c',str(layout),'-o',str(layout_obj)])
            def layout_args(length,output):return [str(compiler),'-nostdlib',str(layout_obj),'-Wl,--defsym=HELIX_DMA_ORIGIN=0x01000000','-Wl,--defsym=HELIX_DMA_LENGTH='+length,'-Wl,-e,0','-Wl,--build-id=none','-Wl,-T,'+str(script),'-Wl,-Map,'+str(output)+'.map','-o',str(output)]
            execute('layout_valid',layout_args('0x50000',root/'layout_only.elf'));execute('layout_too_small',layout_args('0x2000',root/'invalid_layout.elf'),expect_failure=True)
            layout_symbols=execute('layout_symbols',[str(nm),'-n',str(root/'layout_only.elf')]);layout_sections=execute('layout_sections',[str(readelf),'-SW',str(root/'layout_only.elf')])
            assert layout_sections.count('NOBITS')==3
            for line in layout_sections.splitlines():
                m=re.search(r'\[\s*\d+\]\s+(\S+)\s+(\S+)\s+[0-9a-f]+\s+[0-9a-f]+\s+([0-9a-f]+)\s+[0-9a-f]+\s+(\S+)',line)
                if m and 'A' in m[4] and m[2]!='NOBITS':assert int(m[3],16)==0,line
            bounds={name:int(address,16) for address,kind,name in (line.split() for line in layout_symbols.splitlines() if len(line.split())==3)}
            assert bounds['__helix_dma0_rx_start']==0x1000000 and bounds['__helix_dma0_rx_end']-bounds['__helix_dma0_rx_start']==8192 and bounds['__helix_dma0_tx_end']-bounds['__helix_dma0_tx_start']==512 and bounds['__helix_ssb_upload_end']-bounds['__helix_ssb_upload_start']==262144
            atomic_json(root/'A53_LAYOUT_QA.json',dict(partial_link=descriptor(closed),objects=objects,retained_receipt=descriptor(retained_path),retained_partial=retained['partial_link'],live_undefined=live,relocation_count=count,layout=descriptor(root/'layout_only.elf'),script=descriptor(script),layout_symbols=bounds,expected_invalid_layout_rejected=True,no_executable_text_or_startup=True,physical_allocation_or_firmware=False))
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS_NATIVE_SDK_DMA0_WITH_WIRE_SOURCES_MODEL' if wire else 'PASS_HSC_SDK_BACKEND_REGISTER_CACHE_MODELS_A53_LAYOUT_ONLY'
        atomic_json(root/'RECEIPT.json',dict(status=status,failure=failure,retained_prefix=descriptor(root/'RETAINED_EXECUTION.json') if (root/'RETAINED_EXECUTION.json').exists() else None,native_reexecuted=retain_prefix is None,source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,partial_archive=descriptor(root/'runner/PARTIAL_ARCHIVE.json') if (root/'runner/PARTIAL_ARCHIVE.json').exists() else None,commands=commands,pins=pins,new_a53_objects=objects,native_tests_passed=passed,source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',actual_backend_bodies_and_sdk_submission=True,physical_mmio_or_cache_executed=False,register_cache_hooks_executed=passed==12,concurrent_rtl_actor=False,firmware_linked=False,physical_mapping_or_clock_reset_qualified=False,new_fft_runs=0,new_xsim_runs=0,new_synthesis_runs=0,new_cb_tb_crc_evaluations=0,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure and not stopped:
            publication=PROJECT/('results/tx72_sdk_validation_001/ACCEPTED_NATIVE.json' if control_handlers else 'results/dma0_rtl_validation_001/ACCEPTED_LIBRARY.json' if wire else 'results/dma0_binding_validation_001/ACCEPTED_NATIVE.json')
            atomic_json(publication,dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'NATIVE_INPUT.json'),layout=None if wire else descriptor(root/'A53_LAYOUT_QA.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS',failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
