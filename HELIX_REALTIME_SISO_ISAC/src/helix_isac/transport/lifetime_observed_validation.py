"""Complete lifetime wrapper with fresh RTL events and retained current C."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys
import time
import zlib
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_bytes,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns,standby=False,joint=False,fabric=False,axi128=False,island=False):
    if fabric and not joint:raise ValueError('PS fabric requires the fresh joint transaction path')
    if axi128 and not fabric:raise ValueError('PS AXI128 requires the PS fabric path')
    if island and not axi128:raise ValueError('Control island requires AXI128 path')
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    sources=source_identity();commands=[];pins=[];inputs=[];failure=None;stopped=False
    def group(stages,*,env=None):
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
                    record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_LIFETIME_OBSERVED',hardware_accessed=False)
                    assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_HWL_{child.pid}_{owner.epoch}.json'
                    atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
                handles.append((child,record,registry,folder,out,err))
            deadline=time.monotonic()+(600 if island else 180)
            while any(c.poll() is None for c,*_ in handles):
                requested=requested_stop(root,owner.epoch);bad=any(c.poll() not in [None,0] for c,*_ in handles);expired=time.monotonic()>=deadline
                if reason is None and (requested or bad or expired):
                    stopped=requested and not bad and not expired;reason='operator' if stopped else 'child_failed' if bad else 'deadline'
                    atomic_bytes(root/'work/BRIDGE_EXIT',b'cooperative lifetime stop\n');atomic_json(root/'GROUP_STOP.json',dict(reason=reason))
                time.sleep(.01)
        finally:
            for child,record,registry,folder,out,err in handles:
                code=child.wait();out.close();err.close();publish_terminal(record,registry,returncode=code)
                commands.append(dict(name=folder.name,command=descriptor(folder/'COMMAND.json'),process=descriptor(folder/'PROCESS.json'),
                    terminal=descriptor(folder/'PROCESS_TERMINAL.json'),stdout=descriptor(folder/'stdout'),stderr=descriptor(folder/'stderr'),returncode=code))
        if stopped:raise InterruptedError('lifetime observed stop')
        if reason:raise RuntimeError('lifetime group '+reason)
        if any(c['returncode'] for c in commands[-len(handles):]):raise RuntimeError('lifetime child failed')
    try:
        owner.archive(sources);(root/'work').mkdir();archive=root/'source_archive'
        tools=Path('/home/lab609/Xilinx/Vivado/2022.2');python=Path(sys.executable).resolve()
        pins.append(descriptor(python))
        for name in ['xvhdl','xvlog','xelab','xsim']:
            pins.extend([descriptor(tools/'bin'/name),descriptor(tools/'bin/unwrapped/lnx64.o'/name)])
        oldroot=PROJECT/'results/legacy_cold_start_001';oldpin=descriptor(oldroot/'LEGACY_RX_RECEIPT.json');pins.append(oldpin);old=load(checked(oldpin))
        oldpins={r['path']:r for r in old['compile_inputs']+old['tool_support']}
        def copy_input(origin):
            origin=Path(origin);pin=oldpins[str(origin)];checked(pin);pins.append(pin)
            if origin.is_relative_to(oldroot/'source_archive'):
                target=archive/origin.relative_to(oldroot/'source_archive');assert descriptor(target)['sha256']==pin['sha256']
            else:
                target=root/'reference_copy'/origin.relative_to(oldroot);atomic_bytes(target,origin.read_bytes())
            inputs.append(descriptor(target));return target
        def argv(name):
            row=next(r for r in old['commands'] if r['name']==name);pins.append(row['command']);return load(checked(row['command']))['argv']
        vhdl=[copy_input(p) for p in argv('vhdl_compile')[1:] if p.endswith('.vhd')]
        if axi128:
            probe=archive/'tests/rtl/request_file_probe.vhd';vhdl.append(probe);inputs.append(descriptor(probe))
        oldargs=argv('rtl_compile');include=[]
        for i,arg in enumerate(oldargs):
            if arg=='-i':
                directory=Path(oldargs[i+1])
                if directory==oldroot/'work':include.extend(['-i',str(root/'work')]);continue
                target=root/'reference_copy'/directory.relative_to(oldroot);target.mkdir(parents=True,exist_ok=True)
                for header in directory.rglob('*.vh'):copy_input(header)
                include.extend(['-i',str(target)])
        sv=[copy_input(p) for p in oldargs[1:] if p.endswith(('.sv','.v')) and not Path(p).name.endswith(('_tb.sv','_units.sv'))]
        sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['hrt_wire_event_csr.sv','legacy_lifetime_observed_assembly.sv'])
        sv.append(archive/'tests/rtl'/('ps_island_integrated_tb.sv' if island else 'ps_axi128_integrated_tb.sv' if axi128 else 'ps_control_integrated_tb.sv' if fabric else 'transaction_observed_tb.sv' if joint else 'lifetime_observed_tb.sv'))
        if joint and not island:sv.append(archive/'tests/rtl/axi_mailbox_tb.sv')
        if fabric:sv.extend([archive/'tests/rtl'/('ps_axi128_bfm.sv' if axi128 else 'ps_control_bfm.sv'),archive/'src/helix_isac/transport/rtl/ps_control_fabric.sv'])
        libraries=[]
        if axi128:
            binding=load(PROJECT/'results/ps_axi128_validation_001/ACCEPTED_IP.json');generated=load(checked(binding['generated']))
            pins.extend([binding['receipt'],binding['qa'],binding['generated']])
            for pin in generated['files']:checked(pin)
            libpin=descriptor(PROJECT/'results/ps_axi128_001/PRECOMPILED_LIBRARIES.json');pins.append(libpin)
            lib=load(checked(libpin));libraries=lib['libraries'];pins.extend(lib['files'])
            for module in ['helix_ps128_dw','helix_ps128_pc']:
                xci=checked(generated['cores'][module]['xci']);origin=xci.parent/'sim'/(module+'.v')
                pin=next(row for row in generated['files'] if row['path']==str(origin));checked(pin);pins.append(pin)
                target=root/'vendor_reference'/(module+'.v');atomic_bytes(target,origin.read_bytes());sv.append(target)
            sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['axi_aperture_guard.sv','ps_axi128_entry.sv'])
            atomic_json(root/'RETAINED_VENDOR_IP.json',dict(generation=binding,libraries=libpin,new_ip_generation_runs=0))
        if island:
            oldcfg_pin=descriptor(PROJECT/'results/configured_host_003/CONFIGURED_HOST_RECEIPT.json');pins.append(oldcfg_pin);oldcfg=load(checked(oldcfg_pin))
            pins.extend(oldcfg['vendor_library_pins'])
            cc_pin=next(pin for pin in oldcfg['compile_inputs'] if Path(pin['path']).name=='helix_fft_cfg_cc.v');pins.append(cc_pin)
            cc=root/'vendor_reference/helix_fft_cfg_cc.v';atomic_bytes(cc,checked(cc_pin).read_bytes());sv.append(cc)
            libraries=list(dict.fromkeys([*libraries,'axi_clock_converter_v2_1_26','xpm']))
            sv=[path for path in sv if path.name not in ['xpm_cdc.sv','xpm_fifo.sv','xpm_memory.sv']]
            sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['ps_hpm1_control_entry.sv','ps_control_island.sv','axi_control_island.sv','fft_config_bridge.sv','rxm1_producer.sv','rxm1_datagram_cdc.sv','rxs1_capture_fence.sv','rxs1_status_port.sv','rxs1_register_candidate.sv','rxs1_session_candidate.sv'])
            sv.extend(archive/'src/helix_isac/sequence/rtl'/name for name in ['isac_sequence_core.sv','isac_instance_bridge.sv','isac_snapshot_port.sv','isac_register_frontend.sv','isac_register_candidate.sv'])
            sv=list(dict.fromkeys(sv))
            atomic_json(root/'RETAINED_FCG_IP.json',dict(receipt=oldcfg_pin,wrapper=cc_pin,libraries=oldcfg['vendor_library_pins'],new_ip_generation_runs=0))
        inputs.extend(descriptor(p) for p in sv)
        from .control_rx_ingress import frame,xgmii
        payload=b'LEGACY_PS_LIFETIME'+bytes(64-len(b'LEGACY_PS_LIFETIME'));wire=frame(payload);words=xgmii(wire)
        atomic_bytes(root/'BACKGROUND_PS_PAYLOAD.bin',payload);atomic_bytes(root/'BACKGROUND_PS_FRAME.bin',wire)
        atomic_bytes(root/'work/BACKGROUND_PS.hex',''.join(f'{ctrl:02x}{data:016x}\n' for data,ctrl in words).encode())
        atomic_bytes(root/'work/LIFETIME_OBSERVED.vh',f'`define LIFETIME_PS_WORDS {len(words)}\n'.encode())
        inputs.extend(descriptor(root/p) for p in ['BACKGROUND_PS_PAYLOAD.bin','BACKGROUND_PS_FRAME.bin','work/BACKGROUND_PS.hex','work/LIFETIME_OBSERVED.vh'])
        # No native or A53 rebuild: every retained compiled project C/header
        # input is checked against current bytes before using the old binary.
        croot=PROJECT/'results/observed_control_001';cpin=descriptor(croot/'RECEIPT.json');pins.append(cpin);c=load(checked(cpin))
        for pin in c['compile_inputs']:
            original=checked(pin);pins.append(pin)
            if original.is_relative_to(croot/'source_archive') and original.suffix in ['.c','.h']:
                assert descriptor(PROJECT/original.relative_to(croot/'source_archive'))['sha256']==pin['sha256']
        checked(c['binary']);pins.append(c['binary'])
        native_input=load(croot/'NATIVE_INPUT.json')
        if joint:native_input=dict(native_input,control_replay=None,control_replay_used=False)
        atomic_json(root/'NATIVE_INPUT.json',dict(native_input,retained_current_c_receipt=cpin))
        a53=descriptor(croot/'A53_WIRE_EVENT_QA.json');pins.append(a53)
        for row in load(checked(a53))['objects']:
            checked(row['object']);pins.append(row['object'])
        atomic_json(root/'RETAINED_C_AND_A53.json',dict(status='CURRENT_C_AND_A53_INPUTS_UNCHANGED_NOT_REBUILT',receipt=cpin,binary=c['binary'],a53=a53,
            previous_15_cases=descriptor(croot/'LEGACY_HDS_CURRENT_QA.json'),a53_symbols=descriptor(croot/'A53_OBSERVED_SYMBOLS.json')))
        actor=archive/'tests'/('ps_island_integrated_checks.py' if island else 'transaction_observed_checks.py' if joint else 'lifetime_observed_checks.py');inputs.append(descriptor(actor))
        top='ps_island_integrated_tb' if island else 'ps_axi128_integrated_tb' if axi128 else 'ps_control_integrated_tb' if fabric else 'transaction_observed_tb' if joint else 'lifetime_observed_tb'
        group([('vhdl_compile',[str(tools/'bin/xvhdl'),'--2008',*map(str,vhdl)])])
        group([('rtl_compile',[str(tools/'bin/xvlog'),'--sv',*include,*map(str,sv)])])
        extra=[]
        for name in libraries:extra.extend(['-L',name])
        group([('elaborate',[str(tools/'bin/xelab'),'--relax','--debug','typical','--mt','2',*extra,'-L','unisims_ver','work.'+top,'work.glbl','--snapshot','lifetime_observed_sim'])])
        pins.append(descriptor(root/'work/xsim.dir/lifetime_observed_sim/xsimk'))
        script=root/'simulate.tcl';atomic_bytes(script,b'run all\nquit\n');inputs.append(descriptor(script))
        env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
        group([('simulate',[str(tools/'bin/xsim'),'lifetime_observed_sim','--tclbatch',str(script)]),('c_actor',[str(python),str(actor),str(root)])],env=env)
        assert 'RESULT PASS '+top in (root/'simulate/stdout').read_text()
        if island:
            from .ps_island_integrated import analyze
            analyze(root)
        elif axi128:
            from .ps_axi128_integrated import analyze
            analyze(root)
        elif fabric:
            from .ps_control_integrated import analyze
            analyze(root)
        elif joint:
            from .transaction_observed import analyze
            analyze(root)
        else:_analyze_lifetime(root,payload)
        for pin in pins+inputs:checked(pin)
        assert source_identity()==sources
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_TRANSACTION_OBSERVED_VALIDATION_V1' if joint else 'HELIX_LIFETIME_OBSERVED_VALIDATION_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            commands=commands,pins=pins,compile_inputs=inputs,source_count=len(sources),owned_processes_after=owner.others(),
            fresh_full_lifetime_assembly=True,joint_control_transaction=joint,ps_control_fabric_integrated=fabric,ps_axi128_integrated=axi128,production_control_island=island,simulation_group_wall_budget_s=600 if island else 180,new_ip_generation_runs=0,new_c_builds=0,new_a53_builds=0,new_synthesis_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,
            p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure:
            publication='ps_island_integrated_validation_001' if island else 'ps_axi128_integrated_validation_001' if axi128 else 'ps_control_integrated_validation_001' if fabric else 'transaction_observed_validation_001' if joint else 'lifetime_observed_validation_001'
            prefix='TRANSACTION_OBSERVED' if joint else 'LIFETIME_OBSERVED'
            atomic_json(PROJECT/'results'/publication/'ACCEPTED_EXECUTION.json',dict(status='ACCEPTED_FRESH_JOINT_TRANSACTION' if joint else 'ACCEPTED_FULL_LIFETIME_OBSERVED',
                receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/('PS_ISLAND_INTEGRATED_QA.json' if island else 'PS_AXI128_INTEGRATED_QA.json' if axi128 else 'PS_CONTROL_INTEGRATED_QA.json' if fabric else prefix+'_QA.json')),native=descriptor(root/(prefix+'_NATIVE_QA.json')),retained=descriptor(root/'RETAINED_C_AND_A53.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)


def _analyze_lifetime(root,payload):
    from .platform_mac import decode_xgmii
    cases=[]
    for i in range(6):
        counts=load(root/f'work/FULL_COUNTS_{i}.json');packed=(root/f'FRESH_HRT_{i}.bin').read_bytes()
        rows=[r.split() for r in (root/f'work/FULL_HRT_{i}.hex').read_text().splitlines()]
        accepted=b''.join(int(r[1],16).to_bytes(8,'little') for r in rows)
        assert accepted==(packed if i in [0,5] else b'' if i==4 else packed[:24])
        frames,starts,terms=decode_xgmii((root/f'work/FULL_MAC_{i}.hex').read_text().splitlines())
        assert len(frames)==(2 if i==0 else 1 if i==5 else 0)
        for f in frames:assert f[-4:]==zlib.crc32(f[:-4]).to_bytes(4,'little')
        if i in [0,5]:assert next(f for f in frames if f[42:46]==b'HRA1')[42:-4]==packed[32:]
        assert counts['retired']==int(i in [0,5]) and counts['nonce']==777
        if i in [1,2,3,5]:assert counts['fatal']&16 and counts['pulse_seen']==1 and counts['lifetime_faults']==(1 if i==1 else 2 if i==2 else 4)
        if i==4:assert counts['fatal']&8 and counts['dma_beats']==0
        ps=[r.split() for r in (root/f'work/FULL_PS_{i}.hex').read_text().splitlines()]
        if i==0:assert b''.join(int(r[0],16).to_bytes(8,'little') for r in ps)==payload and ps[-1][-1]=='1'
        else:assert not ps
        cases.append(dict(case=i,counts=counts,wire_frames=len(frames),wire=descriptor(root/f'work/FULL_MAC_{i}.hex'),
            accepted_hrt=descriptor(root/f'work/FULL_HRT_{i}.hex'),received_legacy_ps=descriptor(root/f'work/FULL_PS_{i}.hex')))
    atomic_json(root/'LIFETIME_OBSERVED_QA.json',dict(status='PASS_FULL_LIFETIME_EVENT_GATE_AND_STOPPED_RESET_RETENTION',cases=cases,
        healthy_events_before_any_fault=2,precompletion_fault_cases=4,postretirement_fault_cases=1,wire_fcs_frames=3,
        actual_rx_legacy_ps_payload=descriptor(root/'BACKGROUND_PS_PAYLOAD.bin'),native=descriptor(root/'LIFETIME_OBSERVED_NATIVE_QA.json'),
        actual_full_hre_control_request_path=False,old_core_bytes_unchanged=True,clock_periods_ns=[6.4,8.2,10.0],
        physical_clock_reset_io_or_pnr_qualified=False,physical_25ms_or_rf_stop_qualified=False,hardware_accessed=False,rf_operations=0))
