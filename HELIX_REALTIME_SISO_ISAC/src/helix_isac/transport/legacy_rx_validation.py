"""Full legacy ARP/IP/UDP and RF stream manager through original MAC; offline."""
import fcntl,os,re,shutil,subprocess,sys,time
from pathlib import Path
from collections import Counter
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes,sha256
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False,original=False,mapping=False,duplex=False,cdc_mapping=False):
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
        if mapping:
            from .legacy_rx_synthesis import prepare as synth_prepare,analyze as synth_analyze
            vendor=[]
            for name in ['xpm_cdc','xpm_memory','xpm_fifo']:
                p=toolroot/f'data/ip/xpm/{name}/hdl/{name}.sv';target=root/'vendor_archive'/p.name
                atomic_bytes(target,p.read_bytes());support.append(descriptor(p));vendor.append(target)
            for p in refs:inputs.append(descriptor(p))
            rows,pins=synth_prepare(root,archive,refs,vendor,owner.epoch,cdc=cdc_mapping);inputs.extend(pins)
            environment=dict(os.environ,XILINXD_LICENSE_FILE='/home/lab609/.Xilinx/Xilinx.lic')
            for row in rows:
                group([(row['top']+'_synthesis',[str(toolroot/'bin/vivado'),'-mode','batch','-nolog','-nojournal','-source',row['script']['path']])],timeout=240,environment=environment)
            synth_analyze(root,rows);oracle=descriptor(root/'LEGACY_RX_SYNTH_QA.json')
            assert source_identity()==sources
            return
        if duplex:
            from .legacy_duplex import prepare,analyze
            prepare(root)
            inputs.extend([descriptor(root/'DUPLEX_INPUT.json'),descriptor(root/'DUPLEX_FIXTURE.diff')])
        else:prepare(root,original=original)
        binding=load(root/'LEGACY_INPUT.json');inputs.extend([descriptor(root/'LEGACY_INPUT.json'),binding['limits']])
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
        tb=root/'legacy_duplex_tb.sv'if duplex else archive/'tests/rtl/legacy_rx_tb.sv'
        sv=[*vendor,*reference_sv,*[rtl/name for name in ['control_udp_envelope.sv','control_rx_ingress.sv','control_frame_router.sv','shared_control_rx.sv','legacy_udp_demux.sv','legacy_udp_candidate.sv']],archive/'tests/rtl/isq_register_bfm.sv',tb]
        if not original:
            sv.extend([rtl/'packet_fragmentation_candidate.sv',rtl/'stream_manager_candidate.sv'])
        if duplex:sv.append(rtl/'stream_manager_cdc_candidate.sv')
        inputs.extend(descriptor(p)for p in sv)
        include=[root/'work',original_infra.parent,root/'legacy_reference_archive/research/HELIX_P3_INTEGRATED_BUILD_20261110_001/tests/integrated_S3/generated/fifo_CCD/hdl']
        group([('rtl_compile',[str(toolroot/'bin/xvlog'),'--sv',*[item for p in include for item in ['-i',str(p)]],*map(str,sv)])])
        top='legacy_duplex_tb'if duplex else'legacy_rx_tb'
        group([('elaborate',[str(toolroot/'bin/xelab'),'--relax','--debug','typical','--mt','2','-L','unisims_ver','work.'+top,'work.glbl','--snapshot','legacy_rx_sim'])])
        kernel=descriptor(root/'work/xsim.dir/legacy_rx_sim/xsimk')
        script=root/'simulate.tcl';atomic_bytes(script,b'run all\nquit\n');inputs.append(descriptor(script))
        group([('simulate',[str(toolroot/'bin/xsim'),'legacy_rx_sim','--tclbatch',str(script)])])
        assert 'RESULT PASS '+top in(root/'simulate/stdout').read_text()
        analyze(root);oracle=descriptor(root/('LEGACY_DUPLEX_QA.json'if duplex else'LEGACY_RX_QA.json'));assert source_identity()==sources
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or (isinstance(error,(InterruptedError,SystemExit))and requested_stop(root,owner.epoch))
    finally:
        status='STOPPED_BY_REQUEST'if stopped else('FAILED'if failure else'PASS')
        atomic_json(root/'LEGACY_RX_RECEIPT.json',dict(schema='HELIX_LEGACY_RX_RECEIPT_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,simulation_kernel=kernel,oracle=oracle,
            original_stream_manager=original,separate_component_mapping=mapping,duplex_constructed_return=duplex,cdc_mapping=cdc_mapping,owned_processes_after=owner.others(),hardware_accessed=False,rf_operations=0,
            actual_c_actor_executed=False,actual_firmware_or_dma_integrated=False,actual_ascii_command_parser_executed=False,
            actual_router_fault_delivery_bound=False,p3_dcp_opened=False,new_fft_runs=0,new_cb_tb_crc_evaluations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
