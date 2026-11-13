"""Full legacy ARP/IP/UDP and RF stream manager through original MAC; offline."""
import fcntl,os,re,shutil,subprocess,sys,time
from pathlib import Path
from collections import Counter
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes,sha256
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False,original=False,mapping=False,duplex=False,cdc_mapping=False,control=False,return_tx=False,return_faults=False,assembly_mapping=False,assembly_behavior=False,assembly_reset_source=None,assembly_lifetime=False,lifetime_mapping=False,domain_lifetime=False,lifetime_domain_mapping=False,cold_start=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    commands,inputs,support=[],[],[];failure=binary=kernel=oracle=None;stopped=False
    toolroot=Path('/home/lab609/Xilinx/Vivado/2022.2');gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
    tools={gcc.name:descriptor(gcc),python.name:descriptor(python)}
    for name in ['xvhdl','xvlog','xelab','xsim']:
        tools[name]=descriptor(toolroot/'bin'/name);support.append(descriptor(toolroot/'bin/unwrapped/lnx64.o'/name))
    support.append(descriptor(toolroot/'data/xsim/xsim.ini'))
    if mapping:
        tools['vivado']=descriptor(toolroot/'bin/vivado');support.append(descriptor(toolroot/'bin/unwrapped/lnx64.o/vivado'))
    def group(stages,timeout=180,environment=None):
        nonlocal stopped
        handles=[];reason=None;requested_at=None
        def pins():
            for pin in [*tools.values(),*support,*inputs]:checked(pin)
            if binary:checked(binary)
            if kernel:checked(kernel)
        try:
            for name,argv in stages:
                owner.check_stop();owner.progress(name);pins()
                stage=root/name;stage.mkdir();atomic_json(stage/'COMMAND.json',dict(argv=argv,cwd=str(root/'work')))
                out,err=(stage/'stdout').open('xb'),(stage/'stderr').open('xb')
                try:
                    with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                        fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                        child=subprocess.Popen(argv,cwd=root/'work',stdout=out,stderr=err,env=environment)
                        record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),kind='HOST_CONTROL_RX_VALIDATION',hardware_accessed=False)
                        registry=PROJECT/f'state/runtime/PROCESS_HRX_{child.pid}_{owner.epoch}.json'
                        atomic_json(stage/'PROCESS.json',record);atomic_json(registry,record)
                except BaseException:out.close();err.close();raise
                handles.append((child,record,registry,stage,out,err))
            deadline=time.monotonic()+timeout
            while any(row[0].poll() is None for row in handles):
                requested=requested_stop(root,owner.epoch);expired=time.monotonic()>=deadline
                bad=any(row[0].poll() not in [None,0] for row in handles)
                if requested or expired or bad:
                    if requested_at is None:
                        stopped=requested and not expired and not bad;reason='operator' if stopped else ('deadline' if expired else 'child_failed')
                        requested_at=time.monotonic();atomic_bytes(root/'work/BRIDGE_EXIT',b'stop\n')
                        atomic_json(root/'GROUP_STOP.json',dict(reason=reason,operator_requested=stopped))
                        if mapping:
                            # synth_design is monolithic: request its next Tcl
                            # gate and retain the actual live actor until wait.
                            # Pause/deadline must never force-kill synthesis.
                            atomic_json(root/'STOP_REQUEST.json',dict(reason=reason,cooperative_synthesis=True))
                    elapsed=time.monotonic()-requested_at
                    if elapsed>5 and not mapping:
                        for child,*_ in handles:
                            if child.poll() is None:child.terminate()
                    if elapsed>8 and not mapping:
                        for child,*_ in handles:
                            if child.poll() is None:child.kill()
                time.sleep(.02)
        finally:
            for child,record,registry,stage,out,err in handles:
                if child.poll() is None and not mapping:child.terminate()
                code=child.wait();out.close();err.close();publish_terminal(record,registry,returncode=code)
                commands.append(dict(name=stage.name,command=descriptor(stage/'COMMAND.json'),stdout=descriptor(stage/'stdout'),stderr=descriptor(stage/'stderr'),
                    returncode=code,process=descriptor(stage/'PROCESS.json'),terminal=descriptor(stage/'PROCESS_TERMINAL.json')))
        pins()
        if stopped:raise InterruptedError('mailbox operator stop')
        if reason:raise RuntimeError('mailbox group '+reason)
        for row in commands[-len(handles):]:
            output=checked(row['stdout']).read_text(errors='replace')+'\n'+checked(row['stderr']).read_text(errors='replace')
            if row['returncode'] or re.search(r'(^|\n)(ERROR:|Fatal:|Error:|ERROR\s)',output):raise RuntimeError(row['name']+': '+output[-3000:])
    try:
        sources=source_identity();owner.archive(sources);(root/'work').mkdir();archive=root/'source_archive';rtl=archive/'src/helix_isac/transport/rtl'
        from .legacy_rx_reference import archive_reference
        from .legacy_rx import prepare,analyze
        refs=archive_reference(root)
        if control:
            assert duplex and not mapping and not original
            from .legacy_ascii_reference import archive_reference as ascii_reference
            rows=ascii_reference(root);inputs.extend(pin for row in rows for pin in row.values())
            from .rx72_reference import REFERENCE_INPUTS
            name='fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_DEMOD_AXI_LITE.vhd'
            origin=REPO/name;assert sha256(origin)==REFERENCE_INPUTS[name]
            target=root/'reference_archive'/name;atomic_bytes(target,origin.read_bytes());refs.append(target);inputs.append(descriptor(origin))
        if mapping:
            if lifetime_domain_mapping:
                assert not control and not original and not cdc_mapping and not assembly_mapping and not lifetime_mapping
                from .legacy_lifetime_synthesis import prepare_domains as synth_prepare,analyze as synth_analyze
            elif lifetime_mapping:
                assert not control and not original and not cdc_mapping and not assembly_mapping
                from .legacy_lifetime_synthesis import prepare as synth_prepare,analyze as synth_analyze
            elif assembly_mapping:
                assert not control and not original and not cdc_mapping
                from .legacy_assembly_synthesis import prepare as synth_prepare,analyze as synth_analyze
            else:
                from .legacy_rx_synthesis import prepare as synth_prepare,analyze as synth_analyze
            vendor=[]
            for name in ['xpm_cdc','xpm_memory','xpm_fifo']:
                p=toolroot/f'data/ip/xpm/{name}/hdl/{name}.sv';target=root/'vendor_archive'/p.name
                atomic_bytes(target,p.read_bytes());support.append(descriptor(p));vendor.append(target)
            for p in refs:inputs.append(descriptor(p))
            rows,pins=synth_prepare(root,archive,refs,vendor,owner.epoch,cdc=cdc_mapping);inputs.extend(pins)
            environment=dict(os.environ,XILINXD_LICENSE_FILE='/home/lab609/.Xilinx/Xilinx.lic')
            for row in rows:
                group([(row['top']+'_synthesis',[str(toolroot/'bin/vivado'),'-mode','batch','-nolog','-nojournal','-source',row['script']['path']])],timeout=360 if lifetime_domain_mapping else 240,environment=environment)
            synth_analyze(root,rows);oracle=descriptor(root/'LEGACY_RX_SYNTH_QA.json')
            assert source_identity()==sources
            return
        if duplex:
            if assembly_lifetime:
                assert return_tx and control and not return_faults and not assembly_behavior
                if domain_lifetime:
                    from .legacy_lifetime_cdc import prepare,analyze
                else:
                    from .legacy_lifetime import prepare,analyze
            elif assembly_behavior:
                assert return_tx and control and not return_faults
                if cold_start:
                    from .legacy_cold_start import prepare,analyze
                else:
                    from .legacy_assembly_behavior import prepare,analyze
            elif return_faults:
                assert return_tx and control
                from .legacy_return_faults import prepare,analyze
            elif return_tx:
                assert control
                from .legacy_return import prepare,analyze
            elif control:
                from .legacy_control import prepare,analyze
            else:
                from .legacy_duplex import prepare,analyze
            if assembly_behavior:prepare(root,reset_probe_source=assembly_reset_source)
            else:prepare(root)
            inputs.extend([descriptor(root/'DUPLEX_INPUT.json'),descriptor(root/'DUPLEX_FIXTURE.diff')])
            if control:inputs.extend([descriptor(root/'LEGACY_CONTROL_INPUT.json'),descriptor(root/'CONTROL_FIXTURE.diff')])
            if return_tx:
                inputs.extend(descriptor(root/name)for name in ['LEGACY_RETURN_INPUT.json','RETURN_FIXTURE.diff','RETURN_DRIVER.diff','PS_PARTIAL_LAST.diff'])
            if return_faults:
                inputs.extend(descriptor(root/name)for name in ['LEGACY_RETURN_FAULT_INPUT.json','LEGACY_RETURN_FAULT_INPUTS.json','RETURN_FAULT_FIXTURE.diff','RETURN_FAULT_MAILBOX.diff'])
            if assembly_behavior:
                inputs.extend(descriptor(root/name)for name in ['LEGACY_ASSEMBLY_BEHAVIOR_INPUT.json','ASSEMBLY_BEHAVIOR_FIXTURE.diff','ASSEMBLY_MAILBOX.diff','ASSEMBLY_RETURN_ANALYSIS.py','ASSEMBLY_ANALYSIS.diff','work/ASSEMBLY_RESET.vh','work/RESET_RX_FRAME.hex'])
            if cold_start:inputs.extend(descriptor(root/name)for name in ['LEGACY_COLD_START_INPUT.json','COLD_FIXTURE.diff'])
            if assembly_lifetime:
                inputs.extend(descriptor(root/name)for name in ['LEGACY_LIFETIME_INPUT.json','LEGACY_LIFETIME_INPUTS.json','LIFETIME_FIXTURE.diff','work/LIFETIME_FIXTURE.vh'])
        else:prepare(root,original=original)
        binding_path=root/('LEGACY_LIFETIME_INPUTS.json'if assembly_lifetime else'LEGACY_RETURN_FAULT_INPUTS.json'if return_faults else'LEGACY_INPUT.json')
        binding=load(binding_path);inputs.extend([descriptor(binding_path),binding['limits']])
        for row in binding['cases']:
            inputs.extend([row['stimulus'],row['rf_payload']]);inputs.extend(r['body']for r in row['frames'])
        for p in refs:inputs.append(descriptor(p))
        vhdl=[p for p in refs if p.suffix=='.vhd']
        group([('vhdl_compile',[str(toolroot/'bin/xvhdl'),'--2008',*map(str,vhdl)])])
        vendor=[]
        for name in ['xpm_cdc','xpm_memory','xpm_fifo']:
            p=toolroot/f'data/ip/xpm/{name}/hdl/{name}.sv';target=root/'vendor_archive'/p.name
            atomic_bytes(target,p.read_bytes());support.append(descriptor(p));inputs.append(descriptor(target));vendor.append(target)
        p=toolroot/'data/verilog/src/glbl.v';target=root/'vendor_archive/glbl.v'
        atomic_bytes(target,p.read_bytes());support.append(descriptor(p));inputs.append(descriptor(target));vendor.append(target)
        # Generated FIFO and cached slice infrastructure are byte-identical;
        # compile one definition, preserving both input pins.
        reference_sv=[p for p in refs if p.suffix=='.v']
        duplicate=[p for p in reference_sv if 'generated/fifo_CCD/hdl/axis_infrastructure_'in str(p)]
        assert len(duplicate)==1
        original_infra=next(p for p in refs if 'axis_register_slice_0/hdl/axis_infrastructure_v1_1_vl_rfs.v'in str(p))
        assert duplicate[0].read_bytes()==original_infra.read_bytes()
        reference_sv=[p for p in reference_sv if p not in duplicate]
        tb=root/'legacy_cold_start_tb.sv'if cold_start else root/'legacy_lifetime_tb.sv'if assembly_lifetime else root/'legacy_assembly_behavior_tb.sv'if assembly_behavior else root/'legacy_return_faults_tb.sv'if return_faults else root/'legacy_return_tb.sv'if return_tx else root/'legacy_control_tb.sv'if control else root/'legacy_duplex_tb.sv'if duplex else archive/'tests/rtl/legacy_rx_tb.sv'
        sv=[*vendor,*reference_sv,*[rtl/name for name in ['control_udp_envelope.sv','control_rx_ingress.sv','control_frame_router.sv','shared_control_rx.sv','legacy_udp_demux.sv','legacy_udp_candidate.sv']],archive/'tests/rtl/isq_register_bfm.sv',tb]
        if not original:
            sv.extend([rtl/'packet_fragmentation_candidate.sv',rtl/'stream_manager_candidate.sv'])
        if duplex:sv.append(rtl/'stream_manager_cdc_candidate.sv')
        if control:
            sv.extend(rtl/name for name in ['axi_transaction_engine.sv','axi_transaction_mailbox.sv','fft_config_guard.sv','rxs1_register_frontend.sv'])
            sv.append(root/'assembly_axi_mailbox_tb.sv'if assembly_behavior or assembly_lifetime else root/'fault_axi_mailbox_tb.sv'if return_faults else archive/'tests/rtl/axi_mailbox_tb.sv')
        if return_tx:
            sv.extend(rtl/name for name in ['rxm1_eth_egress.sv','control_reply_stream.sv','control_legacy_arbiter.sv','rxm1_mac_boundary.sv','legacy_return_mac_candidate.sv'])
            sv.extend([root/'control_reply_eth_egress.sv',root/'legacy_ps_eth_egress.sv'])
        if assembly_behavior:sv.extend([rtl/'legacy_return_assembly_candidate.sv',archive/'tests/rtl/legacy_assembly_reset_tb.sv'])
        if assembly_lifetime:sv.extend([rtl/'legacy_return_assembly_candidate.sv',rtl/'legacy_reset_lifetime.sv',rtl/'legacy_lifetime_fenced_assembly.sv',archive/'tests/rtl/legacy_lifetime_units.sv'])
        if domain_lifetime:sv.extend([rtl/'legacy_domain_reset_release.sv',rtl/'legacy_lifetime_cdc_assembly.sv',archive/'tests/rtl/legacy_domain_reset_unit.sv'])
        if cold_start:sv.extend([rtl/'legacy_reset_lifetime.sv',rtl/'legacy_domain_reset_release.sv',rtl/'legacy_lifetime_cdc_assembly.sv'])
        inputs.extend(descriptor(p)for p in sv)
        include=[root/'work',original_infra.parent,root/'legacy_reference_archive/research/HELIX_P3_INTEGRATED_BUILD_20261110_001/tests/integrated_S3/generated/fifo_CCD/hdl']
        group([('rtl_compile',[str(toolroot/'bin/xvlog'),'--sv',*[item for p in include for item in ['-i',str(p)]],*map(str,sv)])])
        top='legacy_cold_start_tb'if cold_start else'legacy_lifetime_tb'if assembly_lifetime else'legacy_assembly_behavior_tb'if assembly_behavior else'legacy_return_faults_tb'if return_faults else'legacy_return_tb'if return_tx else'legacy_control_tb'if control else'legacy_duplex_tb'if duplex else'legacy_rx_tb'
        group([('elaborate',[str(toolroot/'bin/xelab'),'--relax','--debug','typical','--mt','2','-L','unisims_ver','work.'+top,'work.glbl','--snapshot','legacy_rx_sim'])])
        kernel=descriptor(root/'work/xsim.dir/legacy_rx_sim/xsimk')
        if control:
            for name in ['cc1','collect2','as','ld','libubsan.so']:
                flag='-print-file-name='if name.endswith('.so')else'-print-prog-name='
                path=subprocess.check_output([str(gcc),flag+name],text=True).strip()
                support.append(descriptor(Path(shutil.which(path)if'/'not in path else path).resolve()))
            native=archive/'src/helix_isac/transport/native';host=archive/'tests/ascii_host';original_dir=root/'reference_archive/arm_baremetal_app'
            common=[str(gcc),'-std=c11','-O1','-g','-fPIC','-fsanitize=undefined','-fno-sanitize-recover=all',
                    '-I',str(host),'-I',str(original_dir),'-I',str(native)]
            obj=root/'original_parser.o'
            group([('original_c_compile',common+['-Wall','-Wextra','-include','strings.h','-c',str(original_dir/'cmd_parser.c'),'-o',str(obj)])])
            inputs.append(descriptor(obj));names=['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply','control_transaction_fault']
            files=[native/(name+'.c')for name in names]+[native/'legacy_ascii_candidate.c',native/'legacy_ascii_dispatch.c',host/'legacy_control_host.c']
            inputs.extend(descriptor(p)for p in [*files,*[native/(name+'.h')for name in names],native/'control_transaction.c',native/'control_transaction.h',native/'legacy_ascii_candidate.h',host/'xil_io.h'])
            library=root/'legacy_control.so'
            group([('candidate_c_compile',common+['-Wall','-Wextra','-Werror','-Wconversion','-shared',*map(str,files),str(obj),'-o',str(library)])])
            binary=descriptor(library);driver=root/'legacy_lifetime_checks.py'if assembly_lifetime else root/'legacy_return_fault_checks.py'if return_faults else root/'legacy_return_checks.py'if return_tx else archive/'tests/legacy_control_checks.py';wrapper=root/'CHECK.py'
            atomic_bytes(wrapper,('import sys,runpy\n'+f'sys.path[:0]={[str(archive/"src"),str(archive/"tests"),str(REPO)]!r}\n'+f'runpy.run_path({str(driver)!r},run_name="__main__")\n').encode())
            inputs.extend(descriptor(p)for p in [driver,wrapper])
        script=root/'simulate.tcl';atomic_bytes(script,b'run all\nquit\n');inputs.append(descriptor(script))
        stages=[('simulate',[str(toolroot/'bin/xsim'),'legacy_rx_sim','--tclbatch',str(script)])]
        if control:stages.append(('control_actor',[str(python),str(wrapper),str(library),str(root)]))
        group(stages)
        assert 'RESULT PASS '+top in(root/'simulate/stdout').read_text()
        analyze(root);oracle=descriptor(root/('LEGACY_COLD_START_QA.json'if cold_start else'LEGACY_LIFETIME_QA.json'if assembly_lifetime else'LEGACY_ASSEMBLY_BEHAVIOR_QA.json'if assembly_behavior else'LEGACY_RETURN_FAULT_QA.json'if return_faults else'LEGACY_RETURN_QA.json'if return_tx else'LEGACY_CONTROL_QA.json'if control else'LEGACY_DUPLEX_QA.json'if duplex else'LEGACY_RX_QA.json'));assert source_identity()==sources
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or (isinstance(error,(InterruptedError,SystemExit))and requested_stop(root,owner.epoch))
    finally:
        status='STOPPED_BY_REQUEST'if stopped else('FAILED'if failure else'PASS')
        atomic_json(root/'LEGACY_RX_RECEIPT.json',dict(schema='HELIX_LEGACY_RX_RECEIPT_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,binary=binary,simulation_kernel=kernel,oracle=oracle,
            original_stream_manager=original,separate_component_mapping=mapping,duplex_constructed_return=duplex,cdc_mapping=cdc_mapping,owned_processes_after=owner.others(),hardware_accessed=False,rf_operations=0,
            c_actor_execution_flag_scope='COMPLETE_NATIVE_QA_MARKER_NOT_PARTIAL_EXECUTION_WITNESS',
            actual_c_actor_executed=control and(root/('LEGACY_LIFETIME_NATIVE_QA.json'if assembly_lifetime else'LEGACY_RETURN_FAULT_NATIVE_QA.json'if return_faults else'LEGACY_RETURN_NATIVE_QA.json'if return_tx else'LEGACY_CONTROL_NATIVE_QA.json')).exists(),actual_firmware_or_dma_integrated=False,
            actual_ascii_command_parser_executed=control and(root/('LEGACY_LIFETIME_NATIVE_QA.json'if assembly_lifetime else'LEGACY_RETURN_FAULT_NATIVE_QA.json'if return_faults else'LEGACY_RETURN_NATIVE_QA.json'if return_tx else'LEGACY_CONTROL_NATIVE_QA.json')).exists(),
            actual_router_fault_delivery_bound='OFFLINE_EVENT_IPC'if control and(root/('LEGACY_LIFETIME_QA.json'if assembly_lifetime else'LEGACY_RETURN_FAULT_QA.json'if return_faults else'LEGACY_RETURN_QA.json'if return_tx else'LEGACY_CONTROL_QA.json')).exists()else False,
            legacy_control_event_variant=control,digital_return_tx_variant=return_tx,return_fault_cancel_variant=return_faults,complete_assembly_mapping=assembly_mapping,canonical_assembly_behavior=assembly_behavior,retained_reset_lifetime_variant=assembly_lifetime,retained_reset_lifetime_mapping=lifetime_mapping,destination_domain_lifetime=domain_lifetime,destination_domain_lifetime_mapping=lifetime_domain_mapping,cold_clock_start_variant=cold_start,p3_dcp_opened=False,new_fft_runs=0,new_cb_tb_crc_evaluations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
