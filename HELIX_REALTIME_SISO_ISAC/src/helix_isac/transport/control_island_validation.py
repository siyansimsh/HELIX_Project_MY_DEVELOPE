"""Owned four-clock, three-target island execution; no hardware or RF."""
import fcntl,re,subprocess,sys,time
from pathlib import Path
from collections import defaultdict
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_json,atomic_bytes,sha256
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop
from .rxm1 import Packet


def analyze(root):
    work=root/'work';counts=[load(work/f'COUNTS_{case}.json') for case in range(4)];banks=[]
    for case,count in enumerate(counts):
        plans=[line.split() for line in (work/f'PLAN_{case}.tsv').read_text().splitlines()]
        events=defaultdict(list)
        for line in (work/f'TARGET_{case}.tsv').read_text().splitlines():
            tag,window,kind,address,data,aux=line.split();events[int(tag)].append((int(window),kind,int(address,16),int(data,16),int(aux,16)))
        assert len(plans)==count['transactions']
        for serial,op,wid,offset,value in plans:
            tag=int(serial);op=int(op);wid=int(wid);offset=int(offset,16);value=int(value,16)
            pin=descriptor(work/f'BANK_{case}_{tag}.hex');words=[int(line,16) for line in checked(pin).read_text().splitlines()]
            assert len(words)==24 and words[:2]==[0x31545841,0x10018] and words[4:8]==[0x101,0x11223344,tag,0]
            assert words[8:14]==[wid,op,offset,value,15 if op==2 else 0,2048]
            actual=events.pop(tag,[])
            if case==3:assert words[2]==2 and not actual
            else:
                assert words[2]==0 and words[15]==(2 if case==1 else 0)
                expected=['AW','W','B'] if op==2 else ['AR','R']
                assert sorted(event[1] for event in actual)==sorted(expected) and all(event[0]==wid for event in actual)
                address_event=next(event for event in actual if event[1]==expected[0]);assert address_event[2]==offset
                response_event=next(event for event in actual if event[1]==expected[-1]);assert response_event[4]==words[15]
                if op==1:assert response_event[3]==words[16]
                else:assert next(event for event in actual if event[1]=='W')[3:]==(value,15)
            banks.append(pin)
        assert not events
        for lane in count['lanes']:assert lane['aw']==lane['w']==lane['b'] and lane['ar']==lane['r']
    assert counts[0]['original_writes']==2 and counts[0]['original_reads']==2
    assert counts[0]['selected_words']==12180 and counts[0]['payload_packets']==12
    assert [count['engine_faults'] for count in counts]==[0,64,0,16]
    assert [count['front_faults'] for count in counts]==[0,0,16,0]
    assert counts[2]['original_writes']==1 and counts[2]['lanes'][0]['aw']==1
    assert sum(sum(lane.values()) for lane in counts[3]['lanes'])==0
    seq=[int(line,16) for line in (work/'SEQ_BANK.hex').read_text().splitlines()]
    assert len(seq)==32 and seq[:2]==[0x49535131,0x10020] and seq[3]==0
    assert seq[4:10]==[0x404,0x99aabbcc,1,0,77,0] and seq[12:20]==[1,0]*4
    receiver=[]
    for cookie in range(1,4):
        words=[int(line,16) for line in (work/f'RX_BANK_{cookie}.hex').read_text().splitlines()]
        assert len(words)==32 and words[0]==0x31535852 and words[4:10]==[0x202,0x55667788,1,0,cookie,0]
        assert words[24:29]==[0]*5 and words[29]==cookie
        receiver.append(words)
    assert receiver[0][3]==0x33 and receiver[0][30:32]==[1,0]
    assert receiver[1][3]&0x80 and receiver[2][3]==0x131
    assert receiver[2][14:24]==[1,0,1,0,12,0,12,0,12,0]
    packets=[];pending=bytearray()
    for line in (work/'PAYLOAD_0.tsv').read_text().splitlines():
        word,last=line.split();pending.extend(int(word,16).to_bytes(8,'little'))
        if int(last):packets.append(Packet.decode(bytes(pending)));pending.clear()
    assert not pending and len(packets)==12 and [packet.index for packet in packets]==list(range(12))
    for packet in packets:
        assert packet.context.nonce==0x5566778800000202 and packet.context.epoch==packet.context.sequence==1 and packet.context.flags==packet.context.faults==0
    raw=b''.join(packet.payload for packet in packets)
    expected=b''.join(((0x90000000+i)<<32|0x10000000+i).to_bytes(8,'little') for i in range(12180))
    assert raw==expected and len(raw)==97440
    atomic_bytes(root/'RECEIVED_CONSTRUCTED_GRID.bin',raw)
    atomic_json(root/'QA.json',dict(status='PASS_THREE_ACTUAL_TARGETS_RX_SESSION_AND_TX_SNAPSHOT',cases=counts,banks=banks,
        seq_bank=descriptor(work/'SEQ_BANK.hex'),receiver_banks=[descriptor(work/f'RX_BANK_{cookie}.hex') for cookie in range(1,4)],
        constructed_grid=descriptor(root/'RECEIVED_CONSTRUCTED_GRID.bin'),actual_transactions=len(banks),
        target_traces=[descriptor(work/f'TARGET_{case}.tsv') for case in range(4)],payload_trace=descriptor(work/'PAYLOAD_0.tsv'),
        actual_target_windows=[1,2,3],actual_rxr_session=True,actual_isq_binding_and_snapshot=True,original_fcg_vhdl_slave=True,
        original_fft_datapath_included=False,ps_axi128_or_hwe_mac_included=False,new_physical_segment_allocated=False,
        rx_payload_sink_is_model=True,wire_fcs_frames=0,synthetic_grid_words=12180,received_grid_bytes=97440,rxm1_datagrams=12,
        independent_rx_and_tx_observer_clocks=True,physical_time_or_phase_coherence_qualified=False,hardware_accessed=False,rf_operations=0))


def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    sources=source_identity();commands=[];pins=[];inputs=[];failure=None;stopped=False;kernel=None
    tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
    def command(name,argv):
        nonlocal stopped
        owner.check_stop();owner.progress(name)
        for pin in pins+inputs:checked(pin)
        folder=root/name;folder.mkdir();atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop()
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_CONTROL_ISLAND',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_CONTROL_ISLAND_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            while child.poll() is None:
                if requested_stop(root,owner.epoch):stopped=True
                time.sleep(.02)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        row=dict(name=name,returncode=code,**{key:descriptor(folder/file) for key,file in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]});commands.append(row)
        if stopped:raise InterruptedError('stop observed after finite vendor command')
        output=checked(row['stdout']).read_text(errors='replace')+'\n'+checked(row['stderr']).read_text(errors='replace')
        if code or re.search(r'(^|\n)(ERROR:|Fatal:|Error:)',output):raise RuntimeError(name+': '+output[-3000:])
    try:
        owner.archive(sources);(root/'work').mkdir();archive=root/'source_archive';rtl=archive/'src/helix_isac/transport/rtl'
        from .ps_reference_contract import observe
        contract=observe(root);pins.extend([contract['bd'],contract['ps_xci']])
        oldpin=descriptor(PROJECT/'results/configured_host_003/CONFIGURED_HOST_RECEIPT.json');old=load(checked(oldpin));pins.append(oldpin)
        pins.extend(old['vendor_library_pins'])
        converter=next(pin for pin in old['compile_inputs'] if Path(pin['path']).name=='helix_fft_cfg_cc.v')
        original=next(pin for pin in old['compile_inputs'] if Path(pin['path']).name=='OFDM_DEMOD_AXI_LITE.vhd')
        pins.extend([converter,original]);cc=root/'vendor_reference/helix_fft_cfg_cc.v';vhdl=root/'vendor_reference/OFDM_DEMOD_AXI_LITE.vhd'
        atomic_bytes(cc,checked(converter).read_bytes());atomic_bytes(vhdl,checked(original).read_bytes())
        fifo_pin=next(pin for pin in old['compile_inputs'] if Path(pin['path']).name=='axis_async_fifo.v')
        pins.append(fifo_pin);fifo=root/'vendor_reference/axis_async_fifo.v';atomic_bytes(fifo,checked(fifo_pin).read_bytes())
        for name in ['xvhdl','xvlog','xelab','xsim']:
            pins.extend(descriptor(path) for path in [tool/'bin'/name,tool/'bin/unwrapped/lnx64.o'/name])
        pins.append(descriptor(Path(sys.executable).resolve()));inputs.append(descriptor(vhdl))
        command('vhdl_compile',[str(tool/'bin/xvhdl'),'--2008',str(vhdl)])
        sv=[tool/'data/verilog/src/glbl.v',cc,fifo]
        sv.extend(rtl/name for name in ['axi_transaction_engine.sv','axi_transaction_mailbox.sv','fft_config_guard.sv','fft_config_bridge.sv','rxm1_producer.sv','rxm1_datagram_cdc.sv','rxs1_capture_fence.sv','rxs1_status_port.sv','rxs1_register_frontend.sv','rxs1_session_candidate.sv','rxs1_register_candidate.sv','axi_control_island.sv'])
        sv.extend(archive/'src/helix_isac/sequence/rtl'/name for name in ['isac_sequence_core.sv','isac_instance_bridge.sv','isac_snapshot_port.sv','isac_register_frontend.sv','isac_register_candidate.sv'])
        sv.extend(archive/'tests/rtl'/name for name in ['isq_register_bfm.sv','control_island_tb.sv']);inputs.extend(descriptor(path) for path in sv)
        command('rtl_compile',[str(tool/'bin/xvlog'),'--sv',*map(str,sv)])
        libraries=['axi_clock_converter_v2_1_26','axi_infrastructure_v1_1_0','axi_register_slice_v2_1_27','generic_baseblocks_v2_1_0','fifo_generator_v13_2_7','xpm','unisims_ver']
        args=[]
        for library in libraries:args.extend(['-L',library])
        command('elaborate',[str(tool/'bin/xelab'),'--relax','--debug','typical','--mt','2',*args,'work.control_island_tb','work.glbl','--snapshot','control_island_sim'])
        kernel=descriptor(root/'work/xsim.dir/control_island_sim/xsimk');pins.append(kernel)
        script=root/'simulate.tcl';atomic_bytes(script,b'run all\nquit\n');inputs.append(descriptor(script))
        command('simulate',[str(tool/'bin/xsim'),'control_island_sim','--tclbatch',str(script)])
        assert 'RESULT PASS control_island_tb' in (root/'simulate/stdout').read_text()
        analyze(root)
        for pin in pins+inputs:checked(pin)
        assert source_identity()==sources
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or isinstance(error,(SystemExit,InterruptedError)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_CONTROL_ISLAND_VALIDATION_V1',status=status,failure=failure,source_count=len(sources),
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,commands=commands,pins=pins,compile_inputs=inputs,simulation_kernel=kernel,
            qa=descriptor(root/'QA.json') if (root/'QA.json').exists() else None,reference_contract=descriptor(root/'PS_REFERENCE_CONTRACT.json') if (root/'PS_REFERENCE_CONTRACT.json').exists() else None,
            owned_processes_after=owner.others(),new_ip_generation_runs=0,new_c_builds=0,new_a53_builds=0,new_synthesis_runs=0,new_fft_runs=0,new_cb_tb_crc_evaluations=0,
            p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure:
            atomic_json(PROJECT/'results/control_island_validation_001/ACCEPTED_EXECUTION.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json'),reference_contract=descriptor(root/'PS_REFERENCE_CONTRACT.json')))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
