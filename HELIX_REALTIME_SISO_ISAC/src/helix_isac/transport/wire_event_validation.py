"""New HRT CSR and original digital MAC, with real C snapshot consumer."""
import fcntl,os,shutil,subprocess,sys,time,zlib
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_bytes,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False,observed=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    source=source_identity();commands=[];pins=[];inputs=[];failure=None;binary=partial=None;objects=[];live=[];stopped=False
    def group(stages,*,env=None,timeout=180):
        nonlocal stopped
        handles=[];reason=None
        try:
            for name,argv in stages:
                owner.check_stop();owner.progress(name)
                for pin in pins+inputs:checked(pin)
                folder=root/name;folder.mkdir();atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
                out=(folder/'stdout').open('xb');err=(folder/'stderr').open('xb')
                with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                    gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                    child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',env=env,stdin=subprocess.PIPE,stdout=out,stderr=err)
                    record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_HRT_WIRE_EVENT',hardware_accessed=False)
                    assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_HWE_{child.pid}_{owner.epoch}.json'
                    atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
                handles.append((child,record,registry,folder,out,err))
            deadline=time.monotonic()+timeout
            while any(c.poll() is None for c,*_ in handles):
                requested=requested_stop(root,owner.epoch)
                bad=any(c.poll() not in [None,0] for c,*_ in handles)
                expired=time.monotonic()>=deadline
                if reason is None and (requested or bad or expired):
                    stopped=requested and not bad and not expired;reason='operator' if stopped else 'child_failed' if bad else 'deadline'
                    atomic_bytes(root/'work/BRIDGE_EXIT',b'cooperative group stop\n')
                    atomic_json(root/'GROUP_STOP.json',dict(reason=reason,cooperative=True))
                time.sleep(.01)
        finally:
            for child,record,registry,folder,out,err in handles:
                code=child.wait();out.close();err.close();publish_terminal(record,registry,returncode=code)
                commands.append(dict(name=folder.name,command=descriptor(folder/'COMMAND.json'),process=descriptor(folder/'PROCESS.json'),
                    terminal=descriptor(folder/'PROCESS_TERMINAL.json'),stdout=descriptor(folder/'stdout'),stderr=descriptor(folder/'stderr'),returncode=code))
        if stopped:raise InterruptedError('wire event operator stop')
        if reason:raise RuntimeError('wire event group '+reason)
        for c in commands[-len(handles):]:
            if c['returncode']:raise RuntimeError(c['name']+': '+checked(c['stderr']).read_text()[-3000:])
    try:
        owner.archive(source);(root/'work').mkdir();archive=root/'source_archive';rtl=archive/'src/helix_isac/transport/rtl';native=archive/'src/helix_isac/transport/native'
        gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve();vivado=Path('/home/lab609/Xilinx/Vivado/2022.2')
        tools=[gcc,python,*[vivado/'bin'/n for n in ['xvlog','xelab','xsim']]]
        pins.extend(descriptor(p) for p in tools)
        pins.extend(descriptor(vivado/'bin/unwrapped/lnx64.o'/n) for n in ['xvlog','xelab','xsim'])
        from .udp_reference import archive_reference as udp_ref
        from .platform_reference import archive_reference as mac_ref
        refs=udp_ref(root)[:6]+[p for p in mac_ref(root) if p.name!='axis_async_fifo.v']
        glue=[]
        for name in ['control_reply_eth_egress.sv','legacy_ps_eth_egress.sv']:
            origin=PROJECT/'results/legacy_cold_start_001'/name;target=root/name
            pin=descriptor(origin);atomic_bytes(target,checked(pin).read_bytes());pins.append(pin);glue.append(target)
        sv=[*refs,*glue,*[rtl/n for n in ['rxm1_eth_egress.sv','control_reply_stream.sv','control_legacy_arbiter.sv','rxm1_mac_boundary.sv','legacy_return_mac_candidate.sv','hrt_wire_event_csr.sv','legacy_return_mac_observed.sv']],
            *[archive/'tests/rtl'/n for n in ['isq_register_bfm.sv','hrt_wire_event_units.sv','wire_event_mac_tb.sv']]]
        if observed:sv.append(archive/'tests/rtl/observed_control_tb.sv')
        inputs.extend(descriptor(p) for p in sv)
        group([('rtl_compile',[str(vivado/'bin/xvlog'),'--sv',*map(str,sv)])])
        top='observed_control_tb' if observed else 'wire_event_mac_tb'
        group([('elaborate',[str(vivado/'bin/xelab'),'--relax','--debug','typical','--mt','2','work.'+top,'--snapshot','wire_event_sim'])])
        pins.append(descriptor(root/'work/xsim.dir/wire_event_sim/xsimk'))
        names=['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply','control_transaction_fault',
            'dma_rx_owner','dma_rx_control','dma_tx_owner','dma_control_supervisor','wire_event_source']
        if observed:names.append('dma_wire_control')
        files=[native/(n+'.c') for n in names]+[archive/'tests/native/dma_duplex_host.c']
        actor='observed_control_checks.py' if observed else 'wire_event_checks.py'
        inputs.extend(descriptor(p) for p in [*files,*native.glob('*.h'),native/'control_transaction.c',archive/'tests'/actor,archive/'tests/wire_event_checks.py',archive/'tests/test_dma_duplex.py',archive/'tests/test_dma_rx_owner.py'])
        lib=root/'wire_event_host.so'
        group([('native_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fsanitize=undefined','-fno-sanitize-recover=all',
            '-fPIC','-shared','-I',str(native),*map(str,files),'-o',str(lib)])])
        binary=descriptor(lib);pins.append(binary)
        replay=descriptor(PROJECT/'results/control_transaction_001/CONTROL_TRANSACTION_NATIVE_QA.json');pins.append(replay)
        atomic_json(root/'NATIVE_INPUT.json',dict(binary=binary,control_replay=replay,compile_inputs=inputs,rx_mm2s_cache_clock_are_fakes=True,axi_target_replies_are_saved=True))
        script=root/'simulate.tcl';atomic_bytes(script,b'run all\nquit\n');inputs.append(descriptor(script))
        env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        group([('simulate',[str(vivado/'bin/xsim'),'wire_event_sim','--tclbatch',str(script)]),('c_actor',[str(python),str(archive/'tests'/actor),str(root)])],env=env)
        assert 'RESULT PASS '+top in (root/'simulate/stdout').read_text()
        from .platform_mac import decode_xgmii
        observations=[]
        for i in range(3):
            frames,starts,terms=decode_xgmii((root/f'work/WIRE_MAC_{i}.hex').read_text().splitlines())
            assert len(frames)==(2 if i==0 else 1 if i==1 else 0)
            for frame in frames:assert frame[-4:]==zlib.crc32(frame[:-4]).to_bytes(4,'little')
            controls=[f for f in frames if f[42:46]==b'HRA1'];assert len(controls)==(1 if i<2 else 0)
            packed=(root/f'FRESH_HRT_{i}.bin').read_bytes()
            if i<2:assert controls[0][42:-4]==packed[32:]
            words=[line.split() for line in (root/f'work/WIRE_HRT_{i}.hex').read_text().splitlines()]
            assert len(words)==(12 if i<2 else 11) and all(x[2]=='ff' and int(x[3])==(j==11) for j,x in enumerate(words))
            accepted=b''.join(int(x[1],16).to_bytes(8,'little') for x in words);assert accepted==(packed if i<2 else packed[:88])
            target=root/f'ACCEPTED_HRT_{i}.bin';atomic_bytes(target,accepted)
            counts=load(root/f'work/WIRE_MAC_COUNTS_{i}.json')
            if i<2:assert counts['accepted']==counts['submitted']==counts['serialized']==counts['enqueued']==1
            else:assert counts['accepted']==counts['submitted']==counts['serialized']==counts['enqueued']==0 and counts['tap_words']==11
            assert (counts['completed'],counts['retired'],counts['fatal']!=0)==((1,1,False) if i==0 else (0,0,True))
            attempt=b''.join(int(x,16).to_bytes(8,'little') for x in (root/f'work/WIRE_ATTEMPTED_{i}.hex').read_text().split())
            assert attempt==(packed if i<2 else packed[:-8]+(int.from_bytes(packed[-8:],'little')^1).to_bytes(8,'little'))
            observations.append(dict(case=i,accepted_hrt=descriptor(target),complete_hrt_accepted=i<2,attempted=descriptor(root/f'work/WIRE_ATTEMPTED_{i}.hex'),
                counts=counts,wire_frames=len(frames),wire=descriptor(root/f'work/WIRE_MAC_{i}.hex')))
        progress=[list(map(int,line.split())) for line in (root/'work/WIRE_EVENT_PROGRESS_0.tsv').read_text().splitlines()]
        background=[r for r in progress if r[1]==1 and r[2]==0];assert background and all(r[3]!=2 for r in background)
        units=[]
        for i in range(0 if observed else 14):
            u=load(root/f'work/WIRE_UNIT_{i}.json');u['completed_event_published']=u['phase']==2 and u['fatal']==0;units.append(u)
        if not observed:assert units[0]['retired']==1 and units[0]['fatal']==0 and all(u['fatal'] for u in units[1:])
        atomic_json(root/'WIRE_EVENT_QA.json',dict(status='PASS_SAME_RUN_HRT_CSR_ORIGINAL_MAC_C_EVENT',cases=observations,units=units,
            normal_wire_frames=2,fault_wire_frames=1,payload_fault_wire_frames=0,control_fcs_frames=2,background_term_observed_without_hrt_credit=True,
            hardware_accessed=False,actual_dma_integrated=False,physical_mac_or_peer_qualified=False,physical_25ms_or_rf_stop_qualified=False))
        # A53 source/MMIO candidate builds against real headers. No base address
        # is chosen, no target instructions or CPU accesses are executed.
        compiler=Path('/home/lab609/Xilinx/Vitis/2022.2/gnu/aarch64/lin/aarch64-none/bin/aarch64-none-elf-gcc')
        readelf=compiler.with_name('aarch64-none-elf-readelf');nm=compiler.with_name('aarch64-none-elf-nm')
        old=load(PROJECT/'results/dma_duplex_003/RECEIPT.json');pins.extend(old['pins']);pins.extend(descriptor(p) for p in [compiler,readelf,nm])
        include=PROJECT/'results/historical_a53_headers_001/include';inputs.extend(descriptor(p) for p in include.rglob('*.h'))
        a53_names=['dma_control_supervisor','wire_event_source','wire_event_mmio','dma_wire_control'] if observed else ['wire_event_source','wire_event_mmio']
        for i,name in enumerate(a53_names):
            unit=native/(name+'.c');obj=root/(name+'.o');dep=root/(name+'.d');inputs.append(descriptor(unit))
            group([(f'a53_compile_{i}',[str(compiler),'-std=c11','-O2','-ffreestanding','-fno-common','-Wall','-Wextra','-Werror','-Wconversion',
                '-I',str(include),'-I',str(native),'-MD','-MF',str(dep),'-c',str(unit),'-o',str(obj)])])
            deps=[descriptor(Path(n)) for n in dep.read_text().replace('\\\n',' ').split(':',1)[1].split()];inputs.extend(deps)
            objects.append(dict(source=descriptor(unit),object=descriptor(obj),dependencies=deps,depfile=descriptor(dep)))
        prior=checked(old['partial_link']);pins.append(old['partial_link']);target=root/'wire_event_control_partial.o'
        if observed:
            rx=old['retained_rx_partial']['partial_link'];checked(rx);pins.append(rx)
            retained=[row for row in old['new_a53_objects'] if Path(row['source']['path']).stem!='dma_control_supervisor']
            for row in retained:
                for pin in [row['source'],row['object'],*row['dependencies']]:checked(pin);pins.append(pin)
                if Path(row['source']['path']).name in ['dma_tx_owner.c','dma_tx_xaxidma.c']:
                    assert descriptor(native/Path(row['source']['path']).name)['sha256']==row['source']['sha256']
            symbol_pin=descriptor(PROJECT/'results/wire_event_validation_001/link_symbols_001/RECEIPT.json');pins.append(symbol_pin)
            roots=load(checked(symbol_pin))['public_symbols']+['hds_attach_wire','hds_attach_hwe','hwe_ready']
            pins.extend(old['libraries'])
            args=[rx['path'],*[row['object']['path'] for row in retained],*[row['object']['path'] for row in objects],
                '-Wl,--gc-sections',*[f'-Wl,--undefined={name}' for name in roots],'-Wl,--start-group',*[pin['path'] for pin in old['libraries']],'-Wl,--end-group']
        else:args=[str(prior),*[r['object']['path'] for r in objects]]
        group([('a53_partial_link',[str(compiler),'-nostdlib','-r',*args,'-o',str(target)])])
        partial=descriptor(target)
        group([('a53_elf',[str(readelf),'-h',str(target)]),('a53_undefined',[str(nm),'-u',str(target)]),('a53_relocations',[str(readelf),'-rW',str(target)])])
        assert 'AArch64' in (root/'a53_elf/stdout').read_text() and int.from_bytes(target.read_bytes()[16:18],'little')==1
        from .dma_duplex_validation import live_undefined
        raw=[r.split()[-1] for r in (root/'a53_undefined/stdout').read_text().splitlines()]
        live,count=live_undefined((root/'a53_relocations/stdout').read_text(),raw);assert not live,live
        if observed:
            group([('a53_definitions',[str(nm),'-g','--defined-only',str(target)])])
            definitions={line.split()[-1] for line in (root/'a53_definitions/stdout').read_text().splitlines() if len(line.split())==3}
            assert set(roots)<=definitions
            atomic_json(root/'A53_OBSERVED_SYMBOLS.json',dict(expected=roots,defined=sorted(definitions),retained_objects=retained,retained_rx_partial=rx,
                prior_globals=84,new_apis=3,firmware_linked=False))
        atomic_json(root/'A53_WIRE_EVENT_QA.json',dict(status='PASS_REAL_BSP_EVENT_SOURCE_MMIO_OBJECTS_PARTIAL_ONLY',objects=objects,partial=partial,
            raw_unused_undefined=raw,live_undefined=live,relocations=count,actual_mmio_accessed=False,physical_base_selected=False,firmware_linked=False))
        for pin in pins+inputs:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_WIRE_EVENT_VALIDATION_V1',status=status,failure=failure,source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,pins=pins,compile_inputs=inputs,binary=binary,a53_objects=objects,a53_partial=partial,source_count=len(source),
            owned_processes_after=owner.others(),hardware_accessed=False,p3_dcp_opened=False,new_fft_runs=0,new_cb_tb_crc_evaluations=0,new_synthesis_runs=0,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure:
            publication='observed_control_validation_001' if observed else 'wire_event_validation_001'
            atomic_json(PROJECT/'results'/publication/'ACCEPTED_EXECUTION.json',dict(status='ACCEPTED_OBSERVED_HDS_COMMIT_BEFORE_MM2S' if observed else 'ACCEPTED_OFFLINE_DIGITAL_MAC_CSR_AND_C',
                receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'WIRE_EVENT_QA.json'),native=descriptor(root/'WIRE_EVENT_NATIVE_QA.json'),a53=descriptor(root/'A53_WIRE_EVENT_QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
