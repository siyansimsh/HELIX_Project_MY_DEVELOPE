"""Owned fresh C/RTL mailbox validation; symbolic offsets, no device MMIO/RF."""
import fcntl,re,shutil,subprocess,sys,time
from pathlib import Path
from collections import Counter
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes,sha256
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,synth=False,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    commands,inputs,support=[],[],[];failure=binary=kernel=oracle=None;stopped=False
    toolroot=Path('/home/lab609/Xilinx/Vivado/2022.2');gcc=Path(shutil.which('gcc')).resolve();python=Path(sys.executable).resolve()
    tools={gcc.name:descriptor(gcc),python.name:descriptor(python)}
    for name in (['vivado'] if synth else ['xvhdl','xvlog','xelab','xsim']):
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
                        record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(stage),kind='HOST_AXI_MAILBOX_VALIDATION',hardware_accessed=False)
                        registry=PROJECT/f'state/runtime/PROCESS_AXM_{child.pid}_{owner.epoch}.json'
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
        if synth:
            script=root/'synth.tcl';script.write_text(_synth_script(root,rtl,owner.epoch))
            inputs.extend(descriptor(p) for p in [script,rtl/'axi_transaction_engine.sv',rtl/'axi_transaction_mailbox.sv'])
            group([('synthesis',[str(toolroot/'bin/vivado'),'-mode','batch','-nolog','-nojournal','-source',str(script)])])
            _analyze_synth(root);oracle=descriptor(root/'AXI_MAILBOX_SYNTH_QA.json');return
        for name in ['cc1','collect2','as','ld','libubsan.so']:
            flag='-print-file-name=' if name=='libubsan.so' else '-print-prog-name='
            path=subprocess.check_output([str(gcc),flag+name],text=True).strip();support.append(descriptor(Path(shutil.which(path) if '/' not in path else path).resolve()))
        from .rx72_reference import REFERENCE_INPUTS
        name='fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_DEMOD_AXI_LITE.vhd';origin=REPO/name
        assert sha256(origin)==REFERENCE_INPUTS[name]
        target=root/'reference_archive'/name;atomic_bytes(target,origin.read_bytes())
        atomic_json(root/'REGISTER_REFERENCE.json',dict(original=descriptor(origin),archive=descriptor(target),full_fft_included=False,clock_converter_included=False))
        inputs.append(descriptor(target));group([('vhdl_compile',[str(toolroot/'bin/xvhdl'),'--2008',str(target)])])
        sv=[rtl/name for name in ['axi_transaction_engine.sv','axi_transaction_mailbox.sv','fft_config_guard.sv','rxs1_register_frontend.sv']]
        sv.extend(archive/'tests/rtl'/name for name in ['isq_register_bfm.sv','axi_mailbox_tb.sv']);inputs.extend(descriptor(p) for p in sv)
        group([('rtl_compile',[str(toolroot/'bin/xvlog'),'--sv',*map(str,sv)])])
        group([('elaborate',[str(toolroot/'bin/xelab'),'--relax','--debug','typical','--mt','2','work.axi_mailbox_tb','--snapshot','axi_mailbox_sim'])])
        kernel=descriptor(root/'work/xsim.dir/axi_mailbox_sim/xsimk')
        native=archive/'src/helix_isac/transport/native';library=root/'axi_mailbox.so'
        files=[native/name for name in ['axi_completion.c','axi_mailbox_backend.c','register_rpc_service.c']]
        inputs.extend(descriptor(p) for p in [*files,*[native/name for name in ['axi_completion.h','axi_mailbox_backend.h','register_rpc_service.h']]])
        group([('c_compile',[str(gcc),'-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-Wconversion','-fsanitize=undefined','-fno-sanitize-recover=all','-fPIC','-shared',*map(str,files),'-o',str(library)])])
        binary=descriptor(library);driver=archive/'tests/axi_mailbox_checks.py';wrapper=root/'CHECK.py'
        wrapper.write_text('import sys,runpy\n'+f'sys.path[:0]=[{str(archive/"src")!r},{str(archive/"tests")!r},{str(REPO)!r}]\n'+f'runpy.run_path({str(driver)!r},run_name="__main__")\n')
        script=root/'simulate.tcl';script.write_text('run all\nquit\n');inputs.extend(descriptor(p) for p in [driver,wrapper,script])
        group([('simulate',[str(toolroot/'bin/xsim'),'axi_mailbox_sim','--tclbatch',str(script)]),('fresh_native_requests',[str(python),str(wrapper),str(library),str(root)])])
        output=(root/'simulate/stdout').read_text();assert 'RESULT PASS axi_mailbox_tb' in output
        q=load(root/'NATIVE_MAILBOX_QA.json');assert q['status']=='PASS_FRESH_C_REQUEST_TO_RTL_COMPLETION'
        labels=re.findall(r'^PASS (axm_unit_\d+)$',output,re.M);assert len(labels)==len(set(labels))==15
        units=[load(root/f'work/MB_UNIT_{case}.json') for case in range(15)]
        for case in [1,2,3,4,5,7,10,11,13,14]:assert all(units[case][key]==0 for key in ['aw','w','ar','b','r'])
        counts=[load(root/f'work/MB_{case}_COUNTS.json') for case in range(7)]
        assert (counts[0]['accepted'],counts[0]['original_writes'],counts[0]['original_reads'],counts[0]['engine_faults'])==(10,2,4,64)
        assert (counts[1]['accepted'],counts[1]['aw'],counts[1]['w'],counts[1]['b'],counts[1]['late_valid'],counts[1]['engine_faults'])==(1,1,1,1,1,96)
        assert counts[2]['front_faults']==16 and counts[2]['r']==1
        assert counts[3]['accepted']==counts[3]['aw']==counts[3]['w']==counts[3]['b']==1
        assert counts[4]['accepted']==counts[4]['aw']==counts[4]['w']==counts[4]['ar']==0
        assert counts[5]['accepted']==0 and counts[6]['accepted']==counts[6]['r']==1
        atomic_json(root/'AXI_MAILBOX_QA.json',dict(schema='HELIX_AXI_MAILBOX_QA_V1',status='PASS_FRESH_NATIVE_MAILBOX_AND_ACTUAL_REGISTER_TARGETS',
            native_qa=descriptor(root/'NATIVE_MAILBOX_QA.json'),rtl_scenarios=labels,counts=counts,
            unit_counts=units,unit_count_files=[descriptor(root/f'work/MB_UNIT_{case}.json') for case in range(15)],
            count_files=[descriptor(root/f'work/MB_{case}_COUNTS.json') for case in range(7)],final_banks=[descriptor(root/f'work/MB_{case}_FINAL_BANK.hex') for case in range(7)],
            fresh_c_hrc_requests=15,actual_reference_target_transactions=10,ps_frontend_present=True,physical_mmio_hooks_integrated=False,
            model_clock_gated_during_host_ipc=True,physical_reset_or_25ms_qualified=False,hardware_accessed=False,rf_operations=0,
            new_fft_or_mac_simulations=0,new_cb_tb_crc_evaluations=0))
        oracle=descriptor(root/'AXI_MAILBOX_QA.json')
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or (isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch))
    finally:
        status='STOPPED_BY_REQUEST' if stopped else ('FAILED' if failure else 'PASS')
        atomic_json(root/'AXI_MAILBOX_RECEIPT.json',dict(schema='HELIX_AXI_MAILBOX_RECEIPT_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,tools=tools,tool_support=support,compile_inputs=inputs,binary=binary,simulation_kernel=kernel,oracle=oracle,
            owned_processes_after=owner.others(),synthesis_only=synth,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0,
            p3_dcp_opened=False,physical_transport_or_25ms_qualified=False,new_fft_or_mac_simulations=0,new_cb_tb_crc_evaluations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)


def _synth_script(root,rtl,epoch):
    from .axi_transaction_validation import _synth_script as engine_script
    text=engine_script(root,rtl/'axi_transaction_engine.sv',epoch)
    text=text.replace('gate before_synthesis',f'read_verilog -sv {{{rtl}/axi_transaction_mailbox.sv}}\ngate before_synthesis')
    return text.replace('-top axi_transaction_engine','-top axi_transaction_mailbox')


def _analyze_synth(root):
    text=(root/'UTILIZATION.rpt').read_text()
    def used(label):
        match=re.search(r'^\|\s*'+re.escape(label)+r'\s*\|\s*([0-9.]+)\s*\|',text,re.M)
        if not match:raise ValueError('utilization '+label)
        value=float(match.group(1));return int(value) if value.is_integer() else value
    types=Counter(line.split('\t')[1] for line in (root/'CELLS.tsv').read_text().splitlines()[1:])
    assert (root/'BLACKBOXES.txt').read_text().strip()=='0'
    atomic_json(root/'AXI_MAILBOX_SYNTH_QA.json',dict(status='MAILBOX_AND_ENGINE_MAPPING_PHYSICAL_UNQUALIFIED',
        clb_luts=used('CLB LUTs*'),logic_luts=used('LUT as Logic'),memory_luts=used('LUT as Memory'),registers=used('CLB Registers'),
        block_ram_tiles=used('Block RAM Tile'),dsp=used('DSPs'),cells=dict(types),blackboxes=0,dcp=descriptor(root/'candidate_synth.dcp'),
        utilization=descriptor(root/'UTILIZATION.rpt'),timing=descriptor(root/'TIMING.rpt'),cell_inventory=descriptor(root/'CELLS.tsv'),
        model_clock_period_ns=10,ps_register_frontend_synthesized=True,downstream_targets_synthesized=False,place_route_performed=False,
        physical_reset_or_timing_qualified=False,hardware_accessed=False,rf_operations=0))
