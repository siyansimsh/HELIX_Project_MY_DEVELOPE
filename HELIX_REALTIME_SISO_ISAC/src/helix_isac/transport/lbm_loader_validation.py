"""Managed DMA1/LBM SDK model, HSC callback integration and A53 closure."""
import fcntl,os,re,shutil,subprocess,sys
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop
from .dma0_binding_validation import function

def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity();pins=[];commands=[];failure=None;stopped=False;passed=0
    def execute(name,argv,*,cwd=None,env=None):
        owner.check_stop();owner.progress(name)
        for pin in pins:checked(pin)
        folder=root/name;folder.mkdir();cwd=cwd or root
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(cwd),identity_gate_before_exec=True))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop();gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=cwd,env=env,stdout=out,stderr=err,stdin=subprocess.PIPE)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_LBM_LOADER_COMPILE_OR_TEST',hardware_accessed=False);assert record['process_identity']
                registry=PROJECT/f'state/runtime/PROCESS_LBM_{child.pid}_{owner.epoch}.json';atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,returncode=code,**{k:descriptor(folder/n) for k,n in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        if code:raise RuntimeError(name+': '+(folder/'stderr').read_text()[-5000:])
        owner.check_stop();return (folder/'stdout').read_text().strip()
    try:
        owner.archive(source);archive=root/'source_archive';native=archive/'src/helix_isac/transport/native'
        gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve();compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc');nm=compiler.with_name('aarch64-none-elf-nm');readelf=compiler.with_name('aarch64-none-elf-readelf')
        pins.extend(descriptor(p) for p in [gcc,python,compiler,nm,readelf])
        for i,(tool,flag) in enumerate([(gcc,'-print-prog-name=cc1'),(gcc,'-print-prog-name=as'),(gcc,'-print-prog-name=collect2'),(gcc,'-print-prog-name=ld'),(gcc,'-print-file-name=libubsan.so'),(compiler,'-print-prog-name=cc1'),(compiler,'-print-prog-name=as')]):
            value=execute(f'support_{i}',[str(tool),flag]);path=Path(value);pins.append(descriptor((path if path.is_absolute() else Path(shutil.which(value))).resolve()))
        include=PROJECT/'results/historical_a53_headers_001/include';overlay=root/'host_include';overlay.mkdir();headers=[]
        replacements={
            'xil_io.h':'#ifndef HJL_IO_H\n#define HJL_IO_H\n#include "xil_types.h"\nu32 hjl_mmio_read(UINTPTR);void hjl_mmio_write(UINTPTR,u32);\n#define Xil_In32 hjl_mmio_read\n#define Xil_Out32 hjl_mmio_write\n#endif\n',
            'xil_cache.h':'#ifndef HJL_CACHE_H\n#define HJL_CACHE_H\n#include "xil_types.h"\nvoid hjl_flush(INTPTR,INTPTR);\n#define Xil_DCacheFlushRange hjl_flush\n#endif\n'}
        for file in sorted(include.rglob('*.h')):
            pin=descriptor(file);pins.append(pin);target=overlay/file.relative_to(include);raw=file.read_bytes();atomic_bytes(target,raw)
            if file.name in replacements:
                pre=root/'header_preimages'/file.name;atomic_bytes(pre,raw);atomic_bytes(target,replacements[file.name].encode());headers.append(dict(original=pin,preimage=descriptor(pre),overlay=descriptor(target)))
            else:headers.append(dict(original=pin,copy=descriptor(target)))
        sdk=PROJECT/'results/historical_a53_bsp_003/bsp/psu_cortexa53_0/libsrc/axidma_v9_15/src/xaxidma.c';pins.append(descriptor(sdk));body=sdk.read_text();parts=[function(body,n) for n in ['XAxiDma_Busy','XAxiDma_SimpleTransfer']]
        subset=root/'SDK_SUBMISSION.c';atomic_bytes(subset,('#include "xaxidma.h"\n#include "xdebug.h"\n'+'\n'.join(p[2] for p in parts)+'\n').encode())
        atomic_json(root/'HOST_OVERLAY.json',dict(headers=headers,sdk=descriptor(sdk),sdk_functions=[dict(name=n,start=p[0],end=p[1]) for n,p in zip(['XAxiDma_Busy','XAxiDma_SimpleTransfer'],parts)],sdk_subset=descriptor(subset),driver_struct_headers_unchanged=True,unique_mmio_cache_hook_names=True,gpio_and_clock_are_models=True,physical_qualified=False))
        units=[native/'lbm_loader.c',archive/'tests/native/lbm_loader_host.c'];inputs=[descriptor(p) for p in [*units,native/'lbm_loader.h',subset,archive/'tests/test_lbm_loader.py',*overlay.rglob('*.h')]];pins.extend(inputs)
        vendor=root/'SDK_SUBMISSION.o';execute('native_sdk_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-fPIC','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(overlay),'-c',str(subset),'-o',str(vendor)]);pins.append(descriptor(vendor))
        lib=root/'lbm_loader.so';execute('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fPIC','-shared','-fsanitize=undefined','-fno-sanitize-recover=all','-I',str(overlay),'-I',str(native),*map(str,units),str(vendor),'-Wl,-z,defs','-Wl,-Bsymbolic-functions','-o',str(lib)]);pins.append(descriptor(lib))
        pub=load(PROJECT/'results/dma0_rtl_validation_001/ACCEPTED_LIBRARY.json');dma0=load(checked(pub['input']));pins.extend([pub['receipt'],pub['input'],dma0['binary']])
        atomic_json(root/'NATIVE_INPUT.json',dict(binary=descriptor(lib),dma0_input=pub['input'],compile_inputs=inputs,host_overlay=descriptor(root/'HOST_OVERLAY.json'),source_sha256=source,actual_dma1_sdk_submission=True,physical_gpio_dma_cache_clock=False,fresh_rtl=False))
        env=dict(os.environ,HELIX_LBM_TEST_ROOT=str(root),PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        execute('native_tests',[str(python),'-m','unittest','-v','test_lbm_loader.LbmLoaderTests'],cwd=archive/'tests',env=env)
        match=re.search(r'Ran (\d+) tests',(root/'native_tests/stderr').read_text());assert match and int(match[1])==18;passed=18
        obj=root/'lbm_loader.o';dep=root/'lbm_loader.d'
        execute('a53_compile',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion','-I',str(native),'-I',str(include),'-MD','-MF',str(dep),'-c',str(native/'lbm_loader.c'),'-o',str(obj)])
        dependencies=[descriptor(Path(n)) for n in dep.read_text().replace(chr(92)+chr(10),' ').split(':',1)[1].split()];pins.extend(dependencies)
        layout=descriptor(PROJECT/'results/dma0_binding_native_004/A53_LAYOUT_QA.json');prior=load(checked(layout));pins.extend([layout,prior['partial_link']])
        closed=root/'lbm_loader_closed_partial.o';execute('partial_link',[str(compiler),'-nostdlib','-r',str(checked(prior['partial_link'])),str(obj),'-Wl,-Map,'+str(root/'partial_link.map'),'-o',str(closed)])
        defined=execute('defined',[str(nm),'-g','--defined-only',str(closed)]);undefined=execute('undefined',[str(nm),'-u',str(closed)]);relocations=execute('relocations',[str(readelf),'-rW',str(closed)])
        for name in ['hll_begin','hll_poll','hll_abort','hll_poll_stop','hdb_bind','hdrx_xaxidma_bind','XAxiDma_SimpleTransfer']:assert re.search(r'\b'+name+r'$',defined,re.M)
        from .dma_duplex_validation import live_undefined
        live,count=live_undefined(relocations,[line.split()[-1] for line in undefined.splitlines()]);assert not live,live
        atomic_json(root/'A53_QA.json',dict(object=descriptor(obj),dependencies=dependencies,depfile=descriptor(dep),partial_link=descriptor(closed),retained_layout=layout,live_undefined=live,relocation_count=count,firmware_linked=False,physical_qualified=False))
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS_DMA1_LBM_NONBLOCKING_SDK_HSC_MODELS_A53_OBJECT'
        atomic_json(root/'RECEIPT.json',dict(status=status,failure=failure,native_tests_passed=passed,source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,commands=commands,pins=pins,source_pre_post='UNCHANGED' if source_identity()==source else 'MISMATCH',hsc_loader_callbacks_native=True,dma1_gpio_cache_clock_and_memory_are_models=True,firmware_linked=False,new_xsim_runs=0,new_fft_runs=0,new_synthesis_runs=0,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure and not stopped:atomic_json(PROJECT/'results/lbm_loader_validation_001/ACCEPTED_NATIVE.json',dict(receipt=descriptor(root/'RECEIPT.json'),input=descriptor(root/'NATIVE_INPUT.json'),a53=descriptor(root/'A53_QA.json')))
        owner.finish('STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS',failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
