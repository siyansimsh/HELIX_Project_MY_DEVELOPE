"""Owned three-lane owner and PS39/full-FFT/RXR1/one-MAC models."""
import fcntl,os,re,struct,subprocess,sys,time,zlib
from pathlib import Path
from collections import Counter
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def analyze_units(root,*,output_root=None):
    # Overflow on TERM retains the wire's pre-fault in-frame state; later
    # idle control bytes add the wire-state diagnostic (4|128), while all
    # lanes and completed prefixes stay fenced. Preserve both final bits.
    cases=[];masks={1:2,2:16,3:1,4:128,5:64,6:256,7:512,8:132,9:16}
    for index in range(10):
        pin=descriptor(root/'work'/f'THREE_OWNER_{index}.json');row=load(checked(pin));assert row['case']==index
        if index==0:assert row['completed']==row['enqueued']==[2,1,2] and row['faults']==row['pending']==0
        else:assert row['completed']==[0,0,1] and row['faults']==masks[index]
        cases.append(dict(file=pin,observed=row,trace=descriptor(root/'work'/f'THREE_OWNER_{index}.tsv')))
    atomic_json((output_root or root)/'QA.json',dict(status='PASS_THREE_STREAM_OWNER_TEN_CASES',cases=cases,
        scope='constructed unit XGMII/clock/reset/fault stimuli, no actual MAC/FFT/PS/C/RF',
        three_owner_completion_attribution=True,full_queue_backpressure=True,simultaneous_push_term=True,
        retained_prefix_and_global_fatal_fence=True,physical_or_wall_time_deadline_qualified=False))


def prepare(root):
    from .register_rpc import WIRE
    from .control_rx_ingress import frame,xgmii
    hra=WIRE.pack(b'HRA1',1,1,101,202,1,1,20,0x46434731,0,0,0,0,0)
    hrt=struct.pack('<4sHHQIHHII',b'HRT1',1,1,1,0xc0000201,42000,10000,64,0)+hra
    hrc=WIRE.pack(b'HRC1',1,1,101,202,1,1,20,0,0,25000,0,0,0);wire=frame(hrc);words=xgmii(wire)
    atomic_bytes(root/'MODEL_HRT.bin',hrt);atomic_bytes(root/'MODEL_HRC.bin',hrc);atomic_bytes(root/'MODEL_HRC_ETH.bin',wire)
    atomic_bytes(root/'work/MODEL_HRT.hex',''.join(f'{int.from_bytes(hrt[i:i+8],"little"):016x}\n' for i in range(0,96,8)).encode())
    atomic_bytes(root/'work/MODEL_HRC.hex',''.join(f'{c:02x}{d:016x}\n' for d,c in words).encode())
    atomic_bytes(root/'work/PS_DATA_MAC_INPUT.vh',f'`define MODEL_HRC_WORDS {len(words)}\n'.encode())


def analyze_full(root,*,output_root=None):
    from .platform_owner import read_axis
    from .platform_mac import decode_xgmii
    from .full_path import sum16
    from .rxm1 import Assembler,Packet
    output=output_root or root
    work=root/'work';counts=load(work/'COUNTS.json')
    assert counts['input_beats']==15360 and counts['fft_words']==counts['selected_words']==12180
    assert counts['owner_completed']==[1,4,12] and counts['owner_faults']==0 and counts['hwe_retired']==1 and counts['validated_hrc']==1
    axis=read_axis((work/'AXIS.tsv').read_text().splitlines(),owner_column=True);wire,starts,terms=decode_xgmii((work/'XGMII.hex').read_text().splitlines())
    assert len(axis)==len(wire)==17 and Counter(row['owner'] for row in axis)=={0:1,1:4,2:12}
    frames=[];assembler=Assembler(0x5566778800000202,1,first_sequence=1);events=[]
    for index,(row,raw) in enumerate(zip(axis,wire)):
        assert not row['bad'] and raw==row['data']+zlib.crc32(row['data']).to_bytes(4,'little')
        path=output/'wire_frames'/f'{index:02d}.bin';atomic_bytes(path,raw)
        frames.append(dict(owner=row['owner'],frame=descriptor(path),first_axis_cycle=row['first_cycle'],last_axis_cycle=row['last_cycle'],start_cycle=starts[index][0],term_cycle=terms[index][0]))
        if row['owner'] in (0,2):
            data=row['data'];ip=data[14:34];udp=data[34:];assert data[:14]==bytes.fromhex('0200000000020200000000010800')
            assert ip[0]==0x45 and ip[9]==17 and ip[12:]==bytes.fromhex('c6336402c0000201') and sum16(ip)==65535
            assert int.from_bytes(ip[2:4],'big')==len(data)-14 and int.from_bytes(udp[4:6],'big')==len(udp)
            assert sum16(ip[12:]+b'\0\x11'+len(udp).to_bytes(2,'big')+udp)==65535
            if row['owner']==0:assert udp[:4]==struct.pack('>HH',10000,42000) and udp[8:]==(root/'MODEL_HRT.bin').read_bytes()[32:]
            else:
                assert udp[:4]==struct.pack('>HH',10011,10011);packet=Packet.decode(udp[8:]);assert packet.context.flags==0
                events.extend(assembler.feed(udp[8:],index))
    legacy=[row['data'] for row in axis if row['owner']==1]
    assert legacy==[b''.join((0x1111000000000000+(frame<<8)+word).to_bytes(8,'little') for word in range(8)) for frame in range(4)]
    complete=[event for event in events if event.status=='COMPLETE'];assert len(complete)==1
    tap=bytearray()
    for index,line in enumerate((work/'TAP.hex').read_text().splitlines()):
        serial,word,sof,last,selected=line.split();assert int(serial)==index and int(sof)==int(index==0) and int(last)==int(index==12179) and selected=='1'
        tap.extend(int(word,16).to_bytes(8,'little'))
    assert len(tap)==97440 and complete[0].raw==bytes(tap)
    atomic_bytes(output/'RECEIVED_GRID.bin',complete[0].raw)
    hre=b''.join(int(line,16).to_bytes(8,'little') for line in (work/'HRE.hex').read_text().splitlines())
    assert len(hre)==96 and hre[:4]==b'HRE1' and hre[32:]==(root/'MODEL_HRC.bin').read_bytes()
    for line in (work/'OWNERS.tsv').read_text().splitlines():
        cycle,*values=line.split();cycle=int(cycle);enq=list(map(int,values[:3]));done=list(map(int,values[3:6]));pending=int(values[6]);fault=int(values[7],16)
        assert not fault and 0<=pending<=2
        for lane in range(3):
            assert enq[lane]==sum(row['owner']==lane and row['last_cycle']<cycle for row in axis)
            assert done[lane]==sum(row['owner']==lane and row['term_cycle']<cycle for row in frames)
    stop=[int(line,16) for line in (work/'RX_BANK_3.hex').read_text().splitlines()];assert stop[22:24]==[12,0]
    hwe=[int(line,16) for line in (work/'HWE_BANK.hex').read_text().splitlines()];assert hwe[24:26]==[1,0]
    atomic_json(output/'QA.json',dict(status='PASS_PS39_FULL_FFT_RXR_HWE_THREE_OWNER_ONE_MAC_MODEL',counts=counts,frames=frames,
        received_raw=descriptor(output/'RECEIVED_GRID.bin'),actual_hre=descriptor(work/'HRE.hex'),stop_bank=descriptor(work/'RX_BANK_3.hex'),hwe_bank=descriptor(work/'HWE_BANK.hex'),
        independent_model_clock_periods_ns=dict(ps=10,ctrl=10,rf=4.069010416,udp=6.4,mac_rx=8.2,seq=7.4),
        full_fft_and_ps_control_same_top=True,hwe_csr_control_to_udp_converter=True,one_mac=True,three_completion_lanes=True,
        rxr_stop_counts_only_rxr=True,hwe_completion_counts_only_hrt=True,wire_fcs_ip_udp_checks=True,
        control_driver='SV PS39/128bit BFM; constructed HRT from fresh Python wire encoding',actual_c_dispatcher_used=False,
        actual_mac_rx_hrc_to_hre=True,legacy_ethernet_fixture_frames=4,legacy_arp_sm_engine_integrated=False,
        rxr_grids=1,rxr_packets=12,wire_frames=17,cb_tb_crc_evaluations=0,
        physical_clock_reset_io_pnr_or_25ms_qualified=False,rf_time_or_phase_coherence_qualified=False,hardware_accessed=False,rf_operations=0))


def run(root,*,entry,started_ns,mode,case_index=0):
    dsp_mode=mode in ['tx72-dsp','tx-continuous-dsp']
    # Same-SDK per-register wire round trips cost tens of wall seconds in the
    # full model. This is a bounded offline CPU allowance, not a model/RF
    # operation deadline or permission to pause any RF clock.
    group_wall_budget=14400 if mode=='tx-continuous-dsp' else 3600 if dsp_mode else 180 if mode=='tx-register' else 600
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity()
    pins=[];inputs=[];commands=[];failure=None;stopped=False
    tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
    def command(name,argv):
        owner.check_stop();owner.progress(name);folder=root/name;folder.mkdir()
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
        for pin in pins+inputs:checked(pin)
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_PS_DATA_MAC_'+name.upper(),hardware_accessed=False);assert record['process_identity']
                registry=PROJECT/f'state/runtime/PROCESS_PS_DATA_{child.pid}_{owner.epoch}.json';atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(name=name,returncode=code,**{key:descriptor(folder/file) for key,file in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        owner.check_stop()
        output=(folder/'stdout').read_text(errors='replace')+'\n'+(folder/'stderr').read_text(errors='replace')
        if code or re.search(r'(^|\n)(ERROR:|Fatal:|Error:)',output):raise RuntimeError(name+': '+output[-2500:])
    def native_group(simulation,actor,env,*,budget=600,actor_name='c_actor'):
        nonlocal stopped
        handles=[];reason=None
        try:
            for name,argv in [('simulate',simulation),(actor_name,actor)]:
                owner.check_stop();folder=root/name;folder.mkdir()
                atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
                for pin in pins+inputs:checked(pin)
                out=(folder/'stdout').open('xb');err=(folder/'stderr').open('xb')
                with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                    gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                    child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',env=env,stdin=subprocess.PIPE,stdout=out,stderr=err)
                    record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_PS_DATA_NATIVE_'+name.upper(),hardware_accessed=False);assert record['process_identity']
                    registry=PROJECT/f'state/runtime/PROCESS_PS_DATA_NATIVE_{child.pid}_{owner.epoch}.json'
                    atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
                handles.append((child,record,registry,folder,out,err))
            deadline=time.monotonic()+budget
            while any(child.poll() is None for child,*_ in handles):
                requested=requested_stop(root,owner.epoch)
                model_failed=dsp_mode and ((root/'work/TX_SIM_FAILED.txt').exists() or (handles[0][0].poll() is not None and not (root/'work/TX_SIM_DONE.txt').exists()))
                bad=model_failed or any(child.poll() not in [None,0] for child,*_ in handles);expired=time.monotonic()>=deadline
                if reason is None and (requested or bad or expired):
                    stopped=requested and not bad and not expired;reason='operator' if stopped else 'model_failed' if model_failed else 'child_failed' if bad else 'deadline'
                    atomic_bytes(root/'work/BRIDGE_EXIT',b'native model cooperative group stop\n');atomic_json(root/'GROUP_STOP.json',dict(reason=reason))
                    if dsp_mode and not (root/'STOP_REQUEST.json').exists():
                        atomic_json(root/'STOP_REQUEST.json',dict(reason=reason,cooperative_full_model_tcl_stop=True,user_pause_requested=stopped))
                time.sleep(.01)
        finally:
            for child,record,registry,folder,out,err in handles:
                code=child.wait();out.close();err.close();publish_terminal(record,registry,returncode=code)
                commands.append(dict(name=folder.name,returncode=code,**{key:descriptor(folder/file) for key,file in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        if stopped:raise InterruptedError('native model group stop')
        if dsp_mode and ((root/'work/TX_SIM_FAILED.txt').exists() or not (root/'work/TX_SIM_DONE.txt').exists()):raise RuntimeError('full DSP simulation ended without a clean completion marker')
        if reason or any(row['returncode'] for row in commands[-len(handles):]):raise RuntimeError('native model group '+str(reason))
    try:
        owner.archive(source);(root/'work').mkdir();archive=root/'source_archive';vhdl=[];sv=[];libraries=[];include=[];vhdl_groups=[];sv_groups=[]
        for name in ['xvhdl','xvlog','xelab','xsim']:pins.extend([descriptor(tool/'bin'/name),descriptor(tool/'bin/unwrapped/lnx64.o'/name)])
        if mode=='tx-register':
            from .tx_register_model import prepare as prepare_tx_register
            vhdl,sv,libraries=prepare_tx_register(root,pins,inputs);top='tx_register_tb'
        elif mode=='tx-profile':
            from .tx_profile_model import prepare as prepare_tx_profile
            vhdl,sv,libraries=prepare_tx_profile(root,pins,inputs);top='tx_profile_tb'
        elif mode=='tx-continuous-cdc':
            from .tx_continuous_cdc_model import prepare as prepare_continuous_cdc
            sv=prepare_continuous_cdc(root,pins,inputs);top='tx_continuous_cdc_tb'
            glbl=tool/'data/verilog/src/glbl.v';pins.append(descriptor(glbl))
            target=root/'reference_copy/glbl.v';atomic_bytes(target,glbl.read_bytes());sv.append(target)
        elif mode=='tx-continuous-units':
            saved_continuous=case_index in [1,3]
            top='tx_continuous_saved_tb' if saved_continuous else 'tx_continuous_tb'
            sv=[archive/'src/helix_isac/transport/rtl/helix_tx_continuous_owner.sv',archive/'tests/rtl'/(top+'.sv')]
            if saved_continuous:
                from .tx_continuous_model import prepare_saved as prepare_continuous_saved
                prepare_continuous_saved(root,pins,inputs);include.extend(['-i',str(root/'work')])
            if case_index in [2,3]:
                from .tx_continuous_model import prepare_lockstep
                top,reference,fixture=prepare_lockstep(root,pins,inputs,saved=saved_continuous)
                sv=[sv[0],reference,fixture]
        elif mode=='tx-grid-buffer-units':
            sv=[archive/'src/helix_isac/transport/rtl/tx_continuous_grid_buffer.sv',archive/'tests/rtl/tx_grid_buffer_units.sv'];top='tx_grid_buffer_units'
        elif mode=='tx-admission-units':
            sv=[archive/'src/helix_isac/transport/rtl/helix_p3_grid_admission.sv',archive/'tests/rtl/tx_admission_tb.sv'];top='tx_admission_tb'
        elif mode=='tx-chain':
            from .tx_chain_model import prepare as prepare_tx_chain
            vhdl,sv,libraries,vhdl_groups,sv_groups=prepare_tx_chain(root,pins,inputs,case_index);top='tx_chain_tb'
        elif mode=='lbm-sample-units':
            from .lbm_sample_model import prepare_units as prepare_formatter
            prepare_formatter(root,inputs)
            sv=[archive/'src/helix_isac/transport/rtl/lbm_sample_formatter.sv',archive/'tests/rtl/lbm_sample_formatter_tb.sv'];top='lbm_sample_formatter_tb'
        elif mode=='bulk-units':
            from .ps_bulk_validation import prepare_bulk
            prepare_bulk(root,pins,inputs)
            origin=REPO/'fpga/IP_REPO/udp_stack_1_0/hdl/axis_fifo.v';pins.append(descriptor(origin));target=root/'reference_copy/axis_fifo.v';atomic_bytes(target,origin.read_bytes())
            sv=[target,*[archive/'src/helix_isac/transport/rtl'/name for name in ['ps_bulk_packet_store.sv','control_legacy_arbiter.sv','ps_bulk_mode_csr.sv','ps_bulk_frame_fifo.sv','ps_bulk_rx_path.sv']],archive/'tests/rtl/ps_bulk_units.sv'];top='ps_bulk_units'
        elif mode=='platform-status-units':
            sv=[archive/'src/helix_isac/transport/rtl/platform_status_csr.sv',archive/'tests/rtl/platform_status_units.sv'];top='platform_status_units'
        elif mode=='legacy-event-units':
            sv=[*[archive/'src/helix_isac/transport/rtl'/name for name in ['legacy_frame_tracker.sv','legacy_wire_event_csr.sv']],archive/'tests/rtl/legacy_completion_units.sv'];top='legacy_completion_units'
        elif mode=='dma-units':
            fifo=REPO/'fpga/IP_REPO/udp_stack_1_0/hdl/axis_async_fifo.v';pins.append(descriptor(fifo));target=root/'reference_copy/axis_async_fifo.v';atomic_bytes(target,fifo.read_bytes())
            sync_fifo=REPO/'fpga/IP_REPO/udp_stack_1_0/hdl/axis_fifo.v';pins.append(descriptor(sync_fifo));sync_target=root/'reference_copy/axis_fifo.v';atomic_bytes(sync_target,sync_fifo.read_bytes())
            sv=[target,sync_target,*[archive/'src/helix_isac/transport/rtl'/name for name in ['control_legacy_arbiter.sv','ps_dma_sync_transport.sv','ps_dma_frame_cdc.sv','ps_dma_tx_router.sv','ps_dma_bridge.sv']],archive/'tests/rtl/ps_dma_bridge_units.sv'];top='ps_dma_bridge_units'
        elif mode=='admission-units':
            sv=[archive/'src/helix_isac/transport/rtl/axis_frame_admission.sv',archive/'tests/rtl/frame_admission_units.sv'];top='frame_admission_units'
        elif mode=='fault-units':
            xpm=PROJECT/'results/legacy_lifetime_cdc_003/vendor_archive/xpm_cdc.sv';pins.append(descriptor(xpm))
            copy=root/'reference_copy/xpm_cdc.sv';atomic_bytes(copy,xpm.read_bytes())
            sv=[copy,*[archive/'src/helix_isac/transport/rtl'/name for name in ['legacy_reset_lifetime.sv','legacy_domain_reset_release.sv','platform_fault_fence.sv']],archive/'tests/rtl/platform_fault_fence_units.sv'];top='platform_fault_fence_units'
            glbl=tool/'data/verilog/src/glbl.v';pins.append(descriptor(glbl));target=root/'reference_copy/glbl.v';atomic_bytes(target,glbl.read_bytes());sv.append(target)
        elif mode=='probe':
            vhdl=[archive/'tests/rtl/native_file_probe.vhd'];sv=[archive/'tests/rtl/native_stop_probe_tb.sv'];top='native_stop_probe_tb'
        elif mode=='owner':
            sv=[archive/'src/helix_isac/transport/rtl/three_stream_mac_owner.sv',archive/'tests/rtl/three_stream_owner_tb.sv'];top='three_stream_owner_tb'
        else:
            seen={}
            ps_libraries=descriptor(PROJECT/'results/ps_axi128_001/PRECOMPILED_LIBRARIES.json');pins.append(ps_libraries)
            pins.extend(load(checked(ps_libraries))['files'])
            receipts=['configured_host_003/CONFIGURED_HOST_RECEIPT.json','ps_island_integrated_002/RECEIPT.json']
            if mode in ['legacy','fault','fault-extra','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:receipts.append('legacy_lifetime_cdc_003/LEGACY_RX_RECEIPT.json')
            for rel in receipts:
                receipt_pin=descriptor(PROJECT/'results'/rel);r=load(checked(receipt_pin));pins.append(receipt_pin);pins.extend(r.get('vendor_library_pins',[]))
                for c in r['commands']:
                    if c['name']=='elaborate':
                        args=load(checked(c['command']))['argv'];pins.append(c['command']);libraries.extend(args[i+1] for i,arg in enumerate(args) if arg=='-L')
                for pin in r['compile_inputs']:
                    origin=Path(pin['path']);name=origin.name
                    if origin.suffix not in ['.vhd','.v','.sv','.vh'] or name.endswith(('_tb.sv','_fixture.sv','_units.sv')) or name in ['xpm_cdc.sv','xpm_fifo.sv','xpm_memory.sv']:continue
                    checked(pin);pins.append(pin)
                    relative=pin['path'].split('/source_archive/',1)[-1]
                    if '/source_archive/' in pin['path'] and (archive/relative).is_file():target=archive/relative
                    else:target=root/'reference_copy'/name;atomic_bytes(target,origin.read_bytes())
                    if name in seen:
                        assert descriptor(target)['sha256']==seen[name]['sha256'],'different same-name compile sources: '+name
                        continue
                    seen[name]=descriptor(target)
                    if origin.suffix=='.vhd':vhdl.append(target)
                    elif origin.suffix=='.vh':include.extend(['-i',str(target.parent)])
                    else:sv.append(target)
            sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['three_stream_mac_owner.sv','ps_data_mac_island.sv'])
            native_mode=mode in ['native','legacy','fault','fault-extra','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']
            if mode in ['legacy','fault','fault-extra','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:
                sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['legacy_stream_engines.sv','ps_legacy_data_mac_island.sv'])
            if mode in ['fault','fault-extra','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:
                sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['platform_fault_fence.sv','ps_fault_data_mac_island.sv'])
            if mode in ['fault-extra','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:
                sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['legacy_udp_observed.sv','legacy_stream_protocol.sv','ps_legacy_protocol_island.sv','ps_protocol_fault_island.sv'])
            if mode in ['admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:
                sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['axis_frame_admission.sv','legacy_stream_admission.sv','ps_legacy_admission_island.sv','ps_admitted_fault_island.sv'])
            if mode in ['dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['ps_dma_frame_cdc.sv','ps_dma_sync_transport.sv','ps_dma_tx_router.sv','ps_dma_bridge.sv','ps_dma_fault_island.sv'])
            if mode in ['legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['legacy_frame_tracker.sv','legacy_wire_event_csr.sv','legacy_stream_tagged.sv','ps_legacy_event_island.sv','ps_dma_completion_island.sv'])
            if mode in ['platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['platform_status_csr.sv','ps_platform_status_island.sv'])
            if mode in ['bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['ps_bulk_packet_store.sv','ps_bulk_mode_csr.sv','ps_bulk_frame_fifo.sv','ps_bulk_rx_path.sv','ps_bulk_dma_tx_path.sv','legacy_stream_bulk_raw.sv','ps_legacy_bulk_raw_island.sv','ps_bulk_platform_island.sv'])
            sv.extend(archive/'tests/rtl'/name for name in ['ps_axi128_bfm.sv','ps_data_native_tb.sv' if native_mode else 'ps_data_mac_tb.sv'])
            sv=list(dict.fromkeys(sv));include.extend(['-i',str(root/'work')]);top='ps_data_native_tb' if mode=='native' else 'ps_data_mac_tb'
            if native_mode:
                vhdl.append(archive/'tests/rtl/native_file_probe.vhd')
                from .ps_data_native import prepare_native
                prepare_native(root,pins,inputs)
                if mode=='legacy':
                    from .ps_legacy_stream import prepare_legacy
                    fixture=prepare_legacy(root,pins,inputs)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='ps_legacy_native_tb'
                elif mode=='fault':
                    from .platform_fault_model import prepare_fault
                    fixture,fault_actor=prepare_fault(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='ps_fault_native_tb'
                elif mode=='fault-extra':
                    from .platform_protocol_model import prepare_extra
                    fixture,fault_actor=prepare_extra(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='platform_protocol_tb'
                elif mode=='tx-continuous-dsp':
                    from .tx_continuous_dsp_model import prepare as prepare_continuous_dsp
                    fixture,fault_actor,extra_sv,extra_libraries,extra_vhdl_groups,extra_sv_groups=prepare_continuous_dsp(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv]+extra_sv;top='tx_continuous_dsp_tb'
                    libraries.extend(extra_libraries);vhdl_groups.extend(extra_vhdl_groups);sv_groups.extend(extra_sv_groups)
                elif dsp_mode:
                    from .tx72_dsp_model import prepare as prepare_tx72_dsp
                    fixture,fault_actor,extra_sv,extra_libraries,extra_vhdl_groups,extra_sv_groups=prepare_tx72_dsp(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv]+extra_sv;top='tx72_dsp_tb'
                    libraries.extend(extra_libraries);vhdl_groups.extend(extra_vhdl_groups);sv_groups.extend(extra_sv_groups)
                elif mode=='tx72-ingress':
                    from .tx72_sdk_model import prepare as prepare_tx72
                    fixture,fault_actor=prepare_tx72(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='tx72_sdk_tb'
                elif mode=='lbm-samples':
                    from .lbm_sample_model import prepare_samples
                    fixture,fault_actor=prepare_samples(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='lbm_samples_sdk_tb'
                elif mode=='lbm-rtl':
                    from .lbm_rtl_model import prepare as prepare_lbm
                    fixture,fault_actor=prepare_lbm(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='lbm_sdk_tb'
                elif mode=='dma0-rtl':
                    from .dma0_rtl_model import prepare
                    fixture,fault_actor=prepare(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='dma0_sdk_tb'
                elif mode=='ssb-fault':
                    from .ssb_bulk_fault_model import prepare_fault as prepare_bulk_fault
                    fixture,fault_actor=prepare_bulk_fault(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='ssb_bulk_fault_tb'
                elif mode=='ssb-burst':
                    from .ssb_burst_model import prepare_burst
                    fixture,fault_actor=prepare_burst(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='ssb_session_tb'
                elif mode=='ssb-full':
                    from .ssb_session_model import prepare_session_full
                    fixture,fault_actor=prepare_session_full(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='ssb_session_tb'
                elif mode=='bulk-full':
                    from .ps_bulk_full_model import prepare_bulk_full
                    fixture,fault_actor=prepare_bulk_full(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='ps_bulk_full_tb'
                elif mode=='fault-scheduler':
                    from .fault_scheduler_model import prepare_scheduler
                    fixture,fault_actor=prepare_scheduler(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='fault_scheduler_tb'
                elif mode=='platform-guard':
                    from .platform_guard_model import prepare_guard
                    fixture,fault_actor=prepare_guard(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='platform_guard_tb'
                elif mode=='mixed':
                    from .ps_mixed_model import prepare_mixed
                    fixture,fault_actor=prepare_mixed(root,pins,inputs)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='ps_mixed_tb'
                elif mode=='legacy-event':
                    from .legacy_completion_model import prepare_legacy_event
                    fixture,fault_actor=prepare_legacy_event(root,pins,inputs)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='legacy_completion_tb'
                elif mode=='dma':
                    from .ps_dma_model import prepare_dma
                    fixture,fault_actor=prepare_dma(root,pins,inputs)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='ps_dma_tb'
                elif mode=='admission':
                    from .frame_admission_model import prepare_admission
                    fixture,fault_actor=prepare_admission(root,pins,inputs,case_index)
                    sv=[fixture if path.name=='ps_data_native_tb.sv' else path for path in sv];top='frame_admission_tb'
            else:
                prepare(root)
                inputs.extend(descriptor(root/name) for name in ['MODEL_HRT.bin','MODEL_HRC.bin','MODEL_HRC_ETH.bin','work/MODEL_HRT.hex','work/MODEL_HRC.hex','work/PS_DATA_MAC_INPUT.vh'])
        if mode in ['lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:
            from .lbm_rtl_model import add_ip
            add_ip(root,pins,sv,vhdl,libraries)
            if mode in ['lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:sv.extend(archive/'src/helix_isac/transport/rtl'/name for name in ['lbm_sample_formatter.sv','helix_lbm_sample_path.sv'])
        inputs.extend(descriptor(path) for path in vhdl+sv+[p for _,group in vhdl_groups+sv_groups for p in group])
        atomic_json(root/'INPUT.json',dict(source_sha256=source,mode=mode,top=top,compile_inputs=inputs,pins=pins,libraries=list(dict.fromkeys(libraries)),configured_native_group_wall_budget_seconds=group_wall_budget))
        for lib,group in vhdl_groups:command('vhdl_compile_'+lib,[str(tool/'bin/xvhdl'),'--2008','--work',lib,*map(str,group)])
        for lib,group in sv_groups:command('rtl_compile_'+lib,[str(tool/'bin/xvlog'),'--sv','--work',lib,*map(str,group)])
        if vhdl:command('vhdl_compile',[str(tool/'bin/xvhdl'),'--2008',*map(str,vhdl)])
        command('rtl_compile',[str(tool/'bin/xvlog'),'--sv',*include,*map(str,sv)])
        extra=[]
        for lib in dict.fromkeys(libraries):extra.extend(['-L',lib])
        command('elaborate',[str(tool/'bin/xelab'),'--relax','--debug','typical','--mt','2',*extra,'work.'+top,*(['work.glbl'] if mode in ['tx-register','tx-profile','tx-continuous-cdc','tx-chain','full','native','legacy','fault','fault-extra','fault-units','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] else []),'--snapshot','ps_data_sim'])
        inputs.append(descriptor(root/'work/xsim.dir/ps_data_sim/xsimk'))
        if mode in ['tx-chain','tx72-dsp','tx-continuous-dsp']:
            from .synthesis import tcl_prologue
            # XSim uses the same Tcl stop contract, without Vivado set_param.
            body=tcl_prologue(root,owner.epoch).split('\n',1)[1]
            limit=10000 if dsp_mode else 400
            body+='for {set step 0} {$step < '+str(limit)+'} {incr step} {\n helix_phase tx_chunk_$step\n run 10us\n'
            body+=' if {[file exists {'+str(root/'work/TX_SIM_FAILED.txt')+'}]} {helix_phase simulation_failed;quit}\n'
            body+=' if {[file exists {'+str(root/'work/TX_SIM_DONE.txt')+'}]} {helix_phase complete;quit}\n}\nerror "bounded TX observation exhausted"\n'
            atomic_bytes(root/'run.tcl',body.encode())
        else:atomic_bytes(root/'run.tcl',b'run all\nquit\n')
        inputs.append(descriptor(root/'run.tcl'))
        simulation=[str(tool/'bin/xsim'),'ps_data_sim','--tclbatch',str(root/'run.tcl')]
        if mode=='tx-register':
            actor=archive/'tests/tx_register_host_checks.py';inputs.append(descriptor(actor));pins.append(descriptor(Path(sys.executable).resolve()))
            env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
            native_group(simulation,[sys.executable,str(actor),str(root)],env,budget=group_wall_budget,actor_name='host_actor')
        elif mode in ['native','legacy','fault','fault-extra','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp']:
            actor=fault_actor if mode in ['fault','fault-extra','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] else archive/'tests'/('ps_legacy_native_checks.py' if mode=='legacy' else 'ps_data_native_checks.py');inputs.append(descriptor(actor));pins.append(descriptor(Path(sys.executable).resolve()))
            env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(archive/'src'),str(archive/'tests'),str(REPO)]))
            native_group(simulation,[sys.executable,str(actor),str(root)],env,budget=group_wall_budget)
        else:command('simulate',simulation)
        marker='RESULT PASS '+top
        assert marker in (root/'simulate/stdout').read_text()
        if mode=='tx-continuous-cdc':
            from .tx_continuous_cdc_model import analyze as analyze_continuous_cdc
            analyze_continuous_cdc(root)
        elif mode=='tx-continuous-units':
            from .tx_continuous_model import analyze_units as analyze_continuous_units,analyze_saved as analyze_continuous_saved,analyze_lockstep
            if case_index in [2,3]:analyze_lockstep(root,saved=case_index==3)
            else:(analyze_continuous_saved if case_index==1 else analyze_continuous_units)(root)
        elif mode=='tx-grid-buffer-units':
            rows=[load(root/'work'/f'TX_GRID_BUFFER_{i}.json') for i in range(16)]
            assert [row['case'] for row in rows]==list(range(16)) and all(row['passed'] for row in rows)
            assert rows[0]['frame_words']==12180 and rows[0]['output_words']==36540
            assert rows[1]['frame_words']==12180 and rows[1]['output_words']==73080 and rows[1]['overlap_cycles']>1000
            assert [row['checked_fault_code'] for row in rows]==[0,0,1,2,5,3,3,0,0,0,1,3,0,0,4,0]
            atomic_json(root/'QA.json',dict(status='PASS_SIXTEEN_TWO_BANK_GRID_BUFFER_UNITS',cases=rows,scope='RF-clock buffer full capacity, parallel collection/drain, payload/order, backpressure, reuse, LAST/KEEP, total deadline, reset and injected storage LAST fault; no MAC, CDC, DSP or physical RF qualification',hardware_accessed=False,rf_operations=0))
        elif mode=='tx-admission-units':
            qa=load(root/'work/TX_ADMISSION_FINAL.json');assert len(qa)==6 and all(value==1 for value in qa.values())
            atomic_json(root/'QA.json',dict(status='PASS_SIX_P3_GRID_ADMISSION_MODEL_CASES',cases=qa,hardware_accessed=False,physical_or_rf_qualified=False))
        elif mode=='tx-chain':
            from .tx_chain_model import analyze as analyze_tx_chain
            analyze_tx_chain(root)
        elif mode=='bulk-units':
            from .ps_bulk_validation import analyze_bulk
            analyze_bulk(root,pins,inputs)
        elif mode=='platform-status-units':
            rows=[load(root/'work'/f'PFS_UNIT_{i}.json') for i in range(12)]
            atomic_json(root/'QA.json',dict(status='PASS_TWELVE_PS_PLATFORM_STATUS_CSR_UNITS',cases=rows,inputs_are_unit_models=True,physical_qualified=False,hardware_accessed=False))
        elif mode=='legacy-event-units':
            rows=[load(root/'work'/f'LWE_UNIT_{i}.json') for i in range(16)]
            atomic_json(root/'QA.json',dict(status='PASS_SIXTEEN_LEGACY_WIRE_EVENT_UNITS',cases=rows,actual_mac=False,physical_qualified=False,hardware_accessed=False))
        elif mode=='dma-units':
            rows=[load(root/'work'/f'PS_DMA_UNIT_{i}.json') for i in range(24)]
            atomic_json(root/'QA.json',dict(status='PASS_PS_DMA_24_COMMON_AND_ASYNC_UNITS',cases=rows,physical_qualified=False,hardware_accessed=False))
        elif mode=='admission-units':
            cases=[load(root/'work'/f'ADMISSION_UNIT_{index}.json') for index in range(16)]
            assert [row['fatal_faults'] for row in cases]==[0,0,0,0,0,0,0,16,1,0,64,512,32,128,128,128]
            atomic_json(root/'QA.json',dict(status='PASS_SIXTEEN_WHOLE_FRAME_ADMISSION_UNITS',cases=cases,scope='constructed headers payload USER KEEP stalls resets and lengths; no MAC/C/FFT',physical_qualified=False,hardware_accessed=False))
        elif mode=='fault-units':
            cases=[load(root/'work'/f'FAULT_UNIT_{index}.json') for index in range(10)]
            assert all(row['first_causes']&row['expected'] for row in cases)
            assert cases[6]['irq_before_udp_resume']==1 and cases[6]['snapshot_before_udp_resume']==0 and cases[9]['first_rf_release_edge']==2
            atomic_json(root/'QA.json',dict(status='PASS_TEN_PLATFORM_FAULT_FENCE_UNITS',cases=cases,scope='constructed sticky category levels and counts; no MAC/C/FFT',physical_qualified=False,hardware_accessed=False))
        elif mode=='probe':
            probe=load(root/'work/PROBE_QA.json');assert probe==dict(status='PASS_STOP_WITHOUT_CLOCK_AND_PENDING_REQUEST',requested_serial=2,ready_serial=1,stopping=1,clock_edges=0)
            atomic_json(root/'QA.json',dict(probe,actual_operator_pause=False,global_stop_marker_written=False,hardware_accessed=False))
        elif mode=='lbm-sample-units':
            from .lbm_sample_model import analyze_units as analyze_formatter
            analyze_formatter(root)

        elif mode=='tx-register':
            from .tx_register_model import analyze as analyze_tx_register
            analyze_tx_register(root)
        elif mode=='tx-profile':
            from .tx_profile_model import analyze as analyze_tx_profile
            analyze_tx_profile(root)
        elif mode=='tx-continuous-dsp':
            from .tx_continuous_dsp_model import analyze as analyze_continuous_dsp
            analyze_continuous_dsp(root)
        elif dsp_mode:
            from .tx72_dsp_model import analyze as analyze_tx72_dsp
            analyze_tx72_dsp(root)
        elif mode=='tx72-ingress':
            from .tx72_sdk_model import analyze as analyze_tx72
            analyze_tx72(root)
        elif mode=='lbm-samples':
            from .lbm_sample_model import analyze_samples
            analyze_samples(root)

        elif mode=='lbm-rtl':
            from .lbm_rtl_model import analyze as analyze_lbm
            analyze_lbm(root)

        elif mode=='dma0-rtl':
            from .dma0_rtl_model import analyze
            analyze(root)
        elif mode=='ssb-fault':
            from .ssb_bulk_fault_model import analyze_fault as analyze_bulk_fault
            analyze_bulk_fault(root)
        elif mode=='ssb-burst':
            from .ssb_burst_model import analyze_burst
            analyze_burst(root)
        elif mode=='ssb-full':
            from .ssb_session_model import analyze_session_full
            analyze_session_full(root)
        elif mode=='bulk-full':
            from .ps_bulk_full_model import analyze_bulk_full
            analyze_bulk_full(root)
        elif mode=='fault-scheduler':
            from .fault_scheduler_model import analyze_scheduler
            analyze_scheduler(root)
        elif mode=='platform-guard':
            from .platform_guard_model import analyze_guard
            analyze_guard(root)
        elif mode=='mixed':
            from .ps_mixed_model import analyze_mixed
            analyze_mixed(root)
        elif mode=='legacy-event':
            from .legacy_completion_model import analyze_legacy_event
            analyze_legacy_event(root)
        elif mode=='dma':
            from .ps_dma_model import analyze_dma
            analyze_dma(root)
        elif mode=='admission':
            from .frame_admission_model import analyze_admission
            analyze_admission(root)
        elif mode=='fault-extra':
            from .platform_protocol_model import analyze_extra
            analyze_extra(root)
        elif mode=='fault':
            from .platform_fault_model import analyze_fault
            analyze_fault(root)
        elif mode=='legacy':
            from .ps_legacy_stream import analyze_legacy
            analyze_legacy(root)
        elif mode=='native':
            from .ps_data_native import analyze_native
            analyze_native(root)
        else:(analyze_units if mode=='owner' else analyze_full)(root)
        for pin in pins+inputs:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_PS_DATA_MAC_MODEL_V1',status=status,failure=failure,mode=mode,source_count=len(source),configured_native_group_wall_budget_seconds=group_wall_budget,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            input=descriptor(root/'INPUT.json') if (root/'INPUT.json').exists() else None,commands=commands,pins=pins,compile_inputs=inputs,case_index=case_index,
            qa=descriptor(root/'QA.json') if (root/'QA.json').exists() else None,new_fft_runs=int(mode in ['tx-chain','tx72-dsp','tx-continuous-dsp'] and case_index==0 and any(row['name']=='simulate' for row in commands))+int(mode not in ['ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] and (mode in ['ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] or mode in ['full','native','legacy','dma','legacy-event','mixed'] or mode in ['platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] and case_index==0 or mode=='fault' and case_index==0 or mode=='fault-extra' and case_index==13 or mode=='admission' and case_index==19) and any(row['name']=='simulate' for row in commands)),
            actual_c_dispatcher_used=mode in ['native','legacy','fault','fault-extra','admission','dma','legacy-event','mixed','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] and ((root/'NATIVE_QA.json').exists() or mode in ['lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] and (root/'DMA0_RTL_C_QA.json').exists() or mode=='dma0-rtl' and (root/'DMA0_RTL_C_QA.json').exists() or mode=='ssb-fault' and (root/'BULK_FAULT_C_QA.json').exists()),c_actor_invoked=any(row['name']=='c_actor' for row in commands),host_backend_invoked=any(row['name']=='host_actor' for row in commands),
            new_ip_generation_runs=0,new_synthesis_runs=0,new_cb_tb_crc_evaluations=0,original_p3_opened=False,
            hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure:
            publication='tx_grid_buffer_validation_001' if mode=='tx-grid-buffer-units' else 'tx_continuous_dsp_validation_001' if mode=='tx-continuous-dsp' else 'tx_register_validation_001' if mode=='tx-register' else 'tx_profile_validation_001' if mode=='tx-profile' else 'tx_continuous_reset_validation_001' if mode=='tx-continuous-cdc' else 'tx_continuous_timing_001' if mode=='tx-continuous-units' and case_index in [2,3] else 'tx_continuous_validation_001' if mode=='tx-continuous-units' else 'tx72_dsp_validation_001' if dsp_mode else 'tx72_sdk_validation_001' if mode=='tx72-ingress' else 'tx_chain_validation_001' if mode in ['tx-chain','tx-admission-units'] else 'lbm_samples_validation_001' if mode in ['lbm-sample-units','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] else 'lbm_rtl_validation_001' if mode=='lbm-rtl' else 'dma0_rtl_validation_001' if mode=='dma0-rtl' else 'ssb_fault_validation_001' if mode=='ssb-fault' else 'ssb_burst_validation_001' if mode=='ssb-burst' else 'ssb_session_validation_001' if mode=='ssb-full' else 'ps_bulk_full_validation_001' if mode=='bulk-full' else 'ps_bulk_validation_001' if mode=='bulk-units' else 'fault_scheduler_validation_001' if mode=='fault-scheduler' else 'platform_guard_validation_001' if mode in ['platform-status-units','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] else 'mixed_supervisor_validation_001' if mode=='mixed' else 'legacy_completion_validation_001' if mode in ['legacy-event-units','legacy-event'] else 'ps_dma_bridge_validation_001' if mode in ['dma-units','dma'] else 'frame_admission_validation_001' if mode in ['admission-units','admission'] else 'platform_protocol_validation_001' if mode=='fault-extra' else 'ps_fault_validation_001' if mode in ['fault','fault-units'] else 'ps_legacy_stream_validation_001' if mode=='legacy' else 'ps_data_native_validation_001'
            name='ACCEPTED_UNITS.json' if mode=='tx-grid-buffer-units' else ('ACCEPTED_LOCKSTEP_SAVED.json' if case_index==3 else 'ACCEPTED_LOCKSTEP_UNITS.json') if mode=='tx-continuous-units' and case_index in [2,3] else 'ACCEPTED_SAVED.json' if mode=='tx-continuous-units' and case_index==1 else f'ACCEPTED_CASE_{case_index}.json' if mode in ['fault','fault-extra','admission','platform-guard','fault-scheduler','bulk-full','ssb-full','ssb-burst','ssb-fault','dma0-rtl','lbm-rtl','lbm-samples','tx72-ingress','tx72-dsp','tx-continuous-dsp'] else 'ACCEPTED_UNITS.json' if mode in ['fault-units','admission-units','dma-units','legacy-event-units','platform-status-units','bulk-units','lbm-sample-units','tx-chain','tx-admission-units','tx-continuous-units','tx-continuous-cdc'] else 'ACCEPTED_OWNER.json' if mode=='owner' else 'ACCEPTED_PROBE.json' if mode=='probe' else 'ACCEPTED_MIXED.json' if mode=='mixed' else 'ACCEPTED_LWE.json' if mode=='legacy-event' else 'ACCEPTED_DMA.json' if mode=='dma' else 'ACCEPTED_MODEL.json'
            atomic_json(PROJECT/'results'/publication/name,dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
