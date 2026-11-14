"""Owned vendor AXI128/AXI32/Lite, full-address guard and actual CSR validation."""
import fcntl,re,subprocess,sys,time,json
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    sources=source_identity();commands=[];pins=[];inputs=[];failure=None;stopped=False;kernel=None
    tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
    def command(name,argv):
        nonlocal stopped
        owner.check_stop();owner.progress(name)
        for p in pins+inputs:checked(p)
        folder=root/name;folder.mkdir();atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_PS_AXI128',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_PS_AXI128_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            reason=None;deadline=time.monotonic()+180
            while child.poll() is None:
                if reason is None and (requested_stop(root,owner.epoch) or time.monotonic()>=deadline):
                    stopped=requested_stop(root,owner.epoch);reason='operator' if stopped else 'deadline'
                    atomic_bytes(root/'work/BRIDGE_EXIT',b'cooperative PS control stop\n')
                    atomic_json(root/'GROUP_STOP.json',dict(reason=reason))
                time.sleep(.01)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        row=dict(name=name,returncode=code,**{k:descriptor(folder/f) for k,f in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]})
        commands.append(row)
        if stopped:raise InterruptedError('PS control stop')
        output=checked(row['stdout']).read_text(errors='replace')+'\n'+checked(row['stderr']).read_text(errors='replace')
        if reason or code or re.search(r'(^|\n)(ERROR:|Fatal:|Error:)',output):raise RuntimeError(name+': '+output[-2500:])
    try:
        owner.archive(sources);(root/'work').mkdir();archive=root/'source_archive'
        binding=load(PROJECT/'results/ps_axi128_validation_001/ACCEPTED_IP.json')
        generated=load(checked(binding['generated']));pins.extend([binding['receipt'],binding['qa'],binding['generated']])
        for pin in generated['files']:checked(pin)
        for name in ['xvlog','xelab','xsim']:
            pins.extend([descriptor(tool/'bin'/name),descriptor(tool/'bin/unwrapped/lnx64.o'/name)])
        pins.extend([descriptor(Path(sys.executable).resolve()),descriptor(tool/'data/xsim/xsim.ini')])
        libraries=['axi_dwidth_converter_v2_1_27','axi_protocol_converter_v2_1_27','axi_infrastructure_v1_1_0',
            'axi_register_slice_v2_1_27','axi_data_fifo_v2_1_26','axi_clock_converter_v2_1_26','generic_baseblocks_v2_1_0','fifo_generator_v13_2_7','lib_cdc_v1_0_2']
        library_files=[]
        for name in libraries:
            folder=tool/'data/xsim/ip'/name;assert folder.is_dir()
            for path in sorted(folder.rglob('*')):
                if path.is_file():library_files.append(descriptor(path))
        pins.extend(library_files);atomic_json(root/'PRECOMPILED_LIBRARIES.json',dict(libraries=libraries,files=library_files))
        refs=root/'reference_copy';refs.mkdir();sv=[]
        for module in ['helix_ps128_dw','helix_ps128_pc']:
            xci=checked(generated['cores'][module]['xci']);origin=xci.parent/'sim'/(module+'.v')
            pin=next(row for row in generated['files'] if row['path']==str(origin));checked(pin);pins.append(pin)
            target=refs/(module+'.v');atomic_bytes(target,origin.read_bytes());sv.append(target)
        sv.extend([tool/'data/ip/xpm/xpm_cdc/hdl/xpm_cdc.sv',tool/'data/verilog/src/glbl.v'])
        sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['legacy_domain_reset_release.sv','ps_control_fabric.sv','axi_aperture_guard.sv',
            'ps_axi128_entry.sv','axi_transaction_engine.sv','axi_transaction_mailbox.sv','hrt_wire_event_csr.sv'])
        sv.extend(archive/'tests/rtl'/name for name in ['ps_axi128_bfm.sv','ps_axi128_tb.sv']);inputs.extend(descriptor(path) for path in sv)
        bd=REPO/'HELIX/HELIX.srcs/sources_1/bd/design_1/design_1.bd';pins.append(descriptor(bd))
        segments=load(bd)['design']['addressing']['/zynq_ultra_ps_e_0']['address_spaces']['Data']['segments']
        def span(text):return int(text[:-1])*1024**('KMG'.index(text[-1])+1) if text[-1] in 'KMG' else int(text,0)
        base=0xb0020000
        assert all(base+8192<=int(row['offset'],0) or base>=int(row['offset'],0)+span(row['range']) for row in segments.values())
        atomic_json(root/'TEST_MAPPING.json',dict(test_only_base=base,span=8192,bd=descriptor(bd),reference_overlap=False,
            physical_base_assigned=False,formal_soc_mounted=False,boot_identity_proven=False))
        command('compile',[str(tool/'bin/xvlog'),'--sv',*map(str,sv)])
        args=[str(tool/'bin/xelab'),'--relax','--debug','typical','--mt','2']
        for name in libraries+['unisims_ver']:args.extend(['-L',name])
        command('elaborate',args+['work.ps_axi128_tb','work.glbl','--snapshot','ps_axi128_sim'])
        kernel=descriptor(root/'work/xsim.dir/ps_axi128_sim/xsimk');pins.append(kernel)
        script=root/'simulate.tcl';atomic_bytes(script,b'run all\nquit\n');inputs.append(descriptor(script))
        command('simulate',[str(tool/'bin/xsim'),'ps_axi128_sim','--tclbatch',str(script)])
        output=(root/'simulate/stdout').read_text();assert 'RESULT PASS ps_axi128_tb' in output
        labels=re.findall(r'^PASS ps_axi128_(\d+)$',output,re.M);assert sorted(map(int,labels))==list(range(6))
        counts=[load(root/f'work/AXI128_{i}.json') for i in range(6)]
        assert [c['bridge_faults'] for c in counts]==[0,0,0,0,1,1]
        assert counts[0]['nonzero_writes']==[5,3] and counts[1]['nonzero_writes']==[0,3]
        for i in [4,5]:assert sum(counts[i]['writes']+counts[i]['reads'])==0
        for pin in pins+inputs:checked(pin)
        assert source_identity()==sources
        atomic_json(root/'QA.json',dict(status='PASS_VENDOR_AXI128_NARROW_BURST_ID_AND_FULL_ADDRESS_GUARD_TO_ACTUAL_CSR',
            cases=counts,count_files=[descriptor(root/f'work/AXI128_{i}.json') for i in range(6)],
            trace_files=[descriptor(root/f'work/AXI128_{i}.tsv') for i in range(6)],vendor_cores_used=True,
            source_data_width=128,source_addr_width=40,source_id_width=16,actual_axm_hwe_csrs=True,
            libraries=descriptor(root/'PRECOMPILED_LIBRARIES.json'),test_mapping=descriptor(root/'TEST_MAPPING.json'),
            full_same_transaction_rx_hds_mac_closure=False,axi_user_security_qualified=False,
            physical_base_assigned=False,formal_soc_mounted=False,actual_ps_or_firmware_executed=False,
            physical_cdc_reset_or_timing_or_25ms_qualified=False,hardware_accessed=False,rf_operations=0))
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_PS_AXI128_VALIDATION_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,pins=pins,compile_inputs=inputs,source_count=len(sources),simulation_kernel=kernel,
            qa=descriptor(root/'QA.json') if (root/'QA.json').exists() else None,owned_processes_after=owner.others(),
            new_synthesis_runs=0,new_c_builds=0,new_a53_builds=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,
            p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
