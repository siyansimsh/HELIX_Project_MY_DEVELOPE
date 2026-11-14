"""Generate isolated Vivado 2022.2 PS AXI128 downsizer/protocol IP."""
import fcntl
import json
import subprocess
import sys
import time
from pathlib import Path
from ..storage import PROJECT,REPO,load,checked,descriptor,atomic_bytes,atomic_json
from ..checkpoint import source_identity
from ..processes import process_identity,publish_terminal
from ..runner import admit,requested_stop


def run(root,*,entry,started_ns):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    sources=source_identity();tool=Path('/home/lab609/Xilinx/Vivado/2022.2')
    pins=[];commands=[];failure=None;stopped=False
    try:
        owner.archive(sources);(root/'work').mkdir();(root/'ip').mkdir()
        ps=REPO/'HELIX/HELIX.srcs/sources_1/bd/design_1/ip/design_1_zynq_ultra_ps_e_0_0/design_1_zynq_ultra_ps_e_0_0.xci'
        pins.append(descriptor(ps));x=json.loads(checked(pins[-1]).read_text(),strict=False)
        hpm=x['ip_inst']['boundary']['interfaces']['M_AXI_HPM1_FPD']['parameters']
        schema={k:v[0]['value'] for k,v in hpm.items()}
        assert [schema[k] for k in ['PROTOCOL','DATA_WIDTH','ADDR_WIDTH','ID_WIDTH','AWUSER_WIDTH','ARUSER_WIDTH']]==['AXI4','128','40','16','16','16']
        atomic_json(root/'PS_REFERENCE.json',dict(xci=pins[-1],json_strict_control_characters=False,hpm1=schema,
            reference_architecture_only=True,deployed_boot_identity_proven=False,physical_base_assigned=False))
        for name in ['axi_dwidth_converter_v2_1','axi_protocol_converter_v2_1']:
            pins.append(descriptor(tool/'data/ip/xilinx'/name/'component.xml'))
        for f in [tool/'bin/vivado',tool/'bin/unwrapped/lnx64.o/vivado',Path(sys.executable).resolve()]:pins.append(descriptor(f))
        script=root/'generate.tcl'
        text='create_project helix_ps_axi128 {'+str(root/'project')+'} -part xczu48dr-fsvg1517-2-e\n'
        settings={
            'helix_ps128_dw':('axi_dwidth_converter',dict(PROTOCOL='AXI4',READ_WRITE_MODE='READ_WRITE',ADDR_WIDTH=40,SI_DATA_WIDTH=128,MI_DATA_WIDTH=32,SI_ID_WIDTH=16,FIFO_MODE=0,ACLK_ASYNC=0)),
            'helix_ps128_pc':('axi_protocol_converter',dict(SI_PROTOCOL='AXI4',MI_PROTOCOL='AXI4LITE',READ_WRITE_MODE='READ_WRITE',TRANSLATION_MODE=2,ADDR_WIDTH=40,DATA_WIDTH=32,ID_WIDTH=0))}
        for module,(name,parameters) in settings.items():
            text+='create_ip -name '+name+' -vendor xilinx.com -library ip -version 2.1 -module_name '+module+' -dir {'+str(root/'ip')+'}\n'
            text+='set_property -dict [list '+ ' '.join('CONFIG.'+k+' {'+str(v)+'}' for k,v in parameters.items())+'] [get_ips '+module+']\n'
        text+='generate_target all [get_ips]\n'
        text+='set f [open {'+str(root/'IP_PROPERTIES.tsv')+'} w]\nforeach ip [get_ips] {foreach prop [list_property $ip] {if {[string match CONFIG.* $prop]} {puts $f "$ip $prop [get_property $prop $ip]"}}}\nclose $f\nclose_project\nexit\n'
        atomic_bytes(script,text.encode());pins.append(descriptor(script))
        folder=root/'generate';folder.mkdir();argv=[str(tool/'bin/vivado'),'-mode','batch','-nojournal','-nolog','-source',str(script)]
        atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root/'work'),identity_gate_before_exec=True))
        with (folder/'stdout').open('xb') as out,(folder/'stderr').open('xb') as err:
            with (PROJECT/'state/runtime/.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX);owner.check_stop();owner.progress('GENERATE_PS_AXI128_IP')
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root/'work',stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_PS_AXI128_IP_GENERATION',hardware_accessed=False)
                assert record['process_identity'];registry=PROJECT/f'state/runtime/PROCESS_AXI128_GEN_{child.pid}_{owner.epoch}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            # Generation has no hardware action. STOP is retained and observed
            # after the current finite vendor command; no force kill/restart.
            while child.poll() is None:
                if requested_stop(root,owner.epoch):stopped=True
                time.sleep(.02)
            code=child.wait();publish_terminal(record,registry,returncode=code)
        commands.append(dict(returncode=code,**{k:descriptor(folder/v) for k,v in [('command','COMMAND.json'),('process','PROCESS.json'),('terminal','PROCESS_TERMINAL.json'),('stdout','stdout'),('stderr','stderr')]}))
        if code:raise RuntimeError('Vivado IP generation returncode '+str(code))
        owner.check_stop();generated=[];cores={}
        for module,(name,parameters) in settings.items():
            xci=root/'ip'/module/(module+'.xci');data=json.loads(xci.read_text(),strict=False)
            actual=data['ip_inst']['parameters']['component_parameters']
            for k,v in parameters.items():assert actual[k][0]['value']==str(v),(module,k,actual.get(k),v)
            cores[module]=dict(xci=descriptor(xci),settings=parameters,boundary=data['ip_inst']['boundary'])
        for path in sorted((root/'ip').rglob('*')):
            if path.is_file():generated.append(descriptor(path))
        for pin in pins:checked(pin)
        assert source_identity()==sources
        atomic_json(root/'GENERATED_INPUTS.json',dict(files=generated,cores=cores))
        atomic_json(root/'QA.json',dict(status='PASS_VENDOR_AXI128_TO_AXI32_AND_FULL_AXILITE_CONVERSION_GENERATED',cores=cores,
            generated=descriptor(root/'GENERATED_INPUTS.json'),source_ps_xci=descriptor(ps),reference=descriptor(root/'PS_REFERENCE.json'),
            simulation_or_synthesis_executed=False,physical_base_assigned=False,formal_soc_mounted=False,hardware_accessed=False,rf_operations=0))
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=stopped or isinstance(error,(SystemExit,InterruptedError)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_PS_AXI128_IP_GENERATION_V1',status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,
            source_count=len(sources),commands=commands,pins=pins,
            qa=descriptor(root/'QA.json') if (root/'QA.json').exists() else None,
            owned_processes_after=owner.others(),new_synthesis_runs=0,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
