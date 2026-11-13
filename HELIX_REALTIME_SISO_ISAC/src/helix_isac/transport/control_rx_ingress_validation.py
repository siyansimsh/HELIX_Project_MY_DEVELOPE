"""Original MAC RX/IP/UDP and complete control admission; Host-only."""
import fcntl,re,shutil,subprocess,sys,time
from pathlib import Path
from collections import Counter
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes,sha256
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False,shared=False,reuse_router_units=None):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    commands,inputs,support=[],[],[];failure=binary=kernel=oracle=None;stopped=False
    toolroot=Path('/home/lab609/Xilinx/Vivado/2022.2');gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
    tools={gcc.name:descriptor(gcc),python.name:descriptor(python)}
    for name in ['xvhdl','xvlog','xelab','xsim']:
        tools[name]=descriptor(toolroot/'bin'/name);support.append(descriptor(toolroot/'bin/unwrapped/lnx64.o'/name))
    support.append(descriptor(toolroot/'data/xsim/xsim.ini'))
    def group(stages,timeout=180):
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
                        child=subprocess.Popen(argv,cwd=root/'work',stdout=out,stderr=err)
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
                    elapsed=time.monotonic()-requested_at
                    if elapsed>5:
                        for child,*_ in handles:
                            if child.poll() is None:child.terminate()
                    if elapsed>8:
                        for child,*_ in handles:
                            if child.poll() is None:child.kill()
                time.sleep(.02)
        finally:
            for child,record,registry,stage,out,err in handles:
                if child.poll() is None:child.terminate()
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
        owner.archive(source_identity());(root/'work').mkdir();archive=root/'source_archive';rtl=archive/'src/helix_isac/transport/rtl'
        if shared:
            from .shared_control_rx import prepare,analyze
        else:
            from .control_rx_ingress import prepare,analyze
        if shared:prepare(root,reuse_units=reuse_router_units)
        else:prepare(root)
        binding=load(root/'CONTROL_TRANSACTION_INPUT.json')
        if shared:
            shared_binding=load(root/'SHARED_RX_INPUT.json');inputs.extend(shared_binding['unit_inputs'])
            inputs.extend([descriptor(root/'SHARED_RX_INPUT.json'),shared_binding['p3_clock_reference']])
            if shared_binding['reused_router_unit_qa']:inputs.append(shared_binding['reused_router_unit_qa'])
            inputs.extend(pin for row in shared_binding['derivations'] for pin in [row['original'],row['generated']])
        for row in binding['background']:inputs.extend([row['copy'],row['axis']])
        inputs.extend([binding['limits'],binding['derived_glue']['generated']])
        for name in ['cc1','collect2','as','ld','libubsan.so']:
            flag='-print-file-name=' if name=='libubsan.so' else '-print-prog-name='
            path=subprocess.check_output([str(gcc),flag+name],text=True).strip();support.append(descriptor(Path(shutil.which(path) if '/' not in path else path).resolve()))
        from .rx72_reference import REFERENCE_INPUTS
        name='fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_DEMOD_AXI_LITE.vhd';origin=REPO/name
        assert sha256(origin)==REFERENCE_INPUTS[name]
        target=root/'reference_archive'/name;atomic_bytes(target,origin.read_bytes())
        atomic_json(root/'REGISTER_REFERENCE.json',dict(original=descriptor(origin),archive=descriptor(target),full_fft_included=False,clock_converter_included=False))
        inputs.append(descriptor(target));group([('vhdl_compile',[str(toolroot/'bin/xvhdl'),'--2008',str(target)])])
        from .udp_reference import archive_reference as udp_reference
        from .platform_reference import archive_reference as platform_reference
        udp=udp_reference(root)[:6];mac=platform_reference(root)
        from .control_rx_reference import archive_reference as rx_reference
        rx=rx_reference(root)
        mac=[p for p in mac if p.name!='axis_async_fifo.v'] # Same pinned definition already in UDP compile order.
        sv=[*udp,*mac,*[rtl/name for name in ['axi_transaction_engine.sv','axi_transaction_mailbox.sv','fft_config_guard.sv','rxs1_register_frontend.sv',
            'control_udp_envelope.sv','control_rx_ingress.sv','control_reply_stream.sv','control_legacy_arbiter.sv','rxm1_mac_boundary.sv']],
            root/'control_reply_eth_egress.sv',rtl/'control_reply_mac_candidate.sv',*rx,
            *[archive/'tests/rtl'/name for name in ['isq_register_bfm.sv','axi_mailbox_tb.sv','control_rx_ingress_tb.sv']]]
        if shared:
            sv.remove(archive/'tests/rtl/control_rx_ingress_tb.sv')
            sv.extend([rtl/'control_frame_router.sv',rtl/'shared_control_rx.sv',archive/'tests/rtl/control_router_unit_tb.sv',root/'shared_control_rx_tb.sv'])
        inputs.extend(descriptor(p) for p in sv)
        group([('rtl_compile',[str(toolroot/'bin/xvlog'),'--sv','-i',str(root/'work'),*map(str,sv)])])
        top='shared_control_rx_tb' if shared else 'control_rx_ingress_tb'
        group([('elaborate',[str(toolroot/'bin/xelab'),'--relax','--debug','typical','--mt','2','work.'+top,'--snapshot','control_rx_ingress_sim'])])
        kernel=descriptor(root/'work/xsim.dir/control_rx_ingress_sim/xsimk')
        native=archive/'src/helix_isac/transport/native';library=root/'control_transaction.so'
        names=['axi_completion','axi_mailbox_backend','register_rpc_service','control_envelope','control_reply','control_transaction']
        files=[native/(name+'.c') for name in names];inputs.extend(descriptor(p) for p in [*files,*[native/(name+'.h') for name in names]])
        group([('c_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fsanitize=undefined','-fno-sanitize-recover=all','-fPIC','-shared',*map(str,files),'-o',str(library)])])
        binary=descriptor(library);driver=root/'shared_control_rx_checks.py' if shared else archive/'tests/control_rx_ingress_checks.py';wrapper=root/'CHECK.py'
        wrapper.write_text('import sys,runpy\n'+f'sys.path[:0]=[{str(archive/"src")!r},{str(archive/"tests")!r},{str(REPO)!r}]\n'+f'runpy.run_path({str(driver)!r},run_name="__main__")\n')
        script=root/'simulate.tcl';script.write_text('run all\nquit\n');inputs.extend(descriptor(p) for p in [driver,wrapper,script])
        group([('simulate',[str(toolroot/'bin/xsim'),'control_rx_ingress_sim','--tclbatch',str(script)]),('fresh_rx_transactions',[str(python),str(wrapper),str(library),str(root)])])
        output=(root/'simulate/stdout').read_text();assert 'RESULT PASS '+top in output
        analyze(root);oracle=descriptor(root/('SHARED_RX_QA.json' if shared else 'CONTROL_RX_QA.json'))
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or (isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch))
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root/('SHARED_RX_RECEIPT.json' if shared else 'CONTROL_RX_RECEIPT.json'),dict(schema='HELIX_CONTROL_RX_RECEIPT_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,binary=binary,simulation_kernel=kernel,oracle=oracle,
            input_binding=descriptor(root/'CONTROL_TRANSACTION_INPUT.json') if (root/'CONTROL_TRANSACTION_INPUT.json').exists() else None,
            shared_input_binding=descriptor(root/'SHARED_RX_INPUT.json') if (root/'SHARED_RX_INPUT.json').exists() else None,
            shared_raw_frame_router_included=shared,original_legacy_consumers_external=shared,
            owned_processes_after=owner.others(),hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,
            p3_dcp_opened=False,physical_transport_or_25ms_qualified=False,actual_firmware_or_dma_integrated=False,
            upstream_rx_mac_or_udp_parser_included=True,new_fft_simulations=0,new_cb_tb_crc_evaluations=0,new_synthesis_runs=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
