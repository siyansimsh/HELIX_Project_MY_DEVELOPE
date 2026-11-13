"""Review the pinned configured-RX DCP without resynthesis or hardware access."""
from pathlib import Path
import re
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,checked,load
from .synthesis import execute,tcl_prologue,reports


def review(owner,receipt_path,*,standby_after_read=False):
    root=owner.root;receipt_pin=descriptor(receipt_path.resolve(strict=True));prior=load(checked(receipt_pin))
    if prior['schema']!='HELIX_CONFIGURED_RX_SYNTH_V1' or prior['status']!='RESOURCE_PASS_CDC_REVIEW_REQUIRED' or not prior['configured']:
        raise ValueError('successful configured-RX resource receipt required')
    dcps=[pin for pin in prior['outputs'] if Path(pin['path']).name=='configured_rx_synth.dcp']
    if len(dcps)!=1:raise ValueError('one configured-RX DCP required')
    original=checked(dcps[0]);dcp=root/'INPUT.dcp';atomic_bytes(dcp,original.read_bytes());input_pin=descriptor(dcp)
    if input_pin['sha256']!=dcps[0]['sha256']:raise ValueError('DCP copy differs')
    atomic_json(root/'INPUT_BINDING.json',dict(receipt=receipt_pin,dcp=dcps[0],archive=input_pin))
    constraints=root/'source_archive/src/helix_isac/transport/constraints'
    common=constraints/'rxr1_cdc_ooc.tcl';configured=constraints/'configured_rx_cdc_ooc.tcl'
    body=tcl_prologue(root,owner.epoch,standby_after_read=standby_after_read)
    body+=f'open_checkpoint {{{dcp}}}\nhelix_after_read\nhelix_phase before_constraint_review\n'
    body+=f'report_exceptions -file {{{root}/IMPORTED_EXCEPTIONS.rpt}}\nwrite_xdc -force {{{root}/IMPORTED_CONSTRAINTS.xdc}}\n'
    body+='reset_timing\ncreate_clock -name rf_model -period 4.069010416 [get_ports rf_clk]\ncreate_clock -name udp_model -period 6.4 [get_ports udp_clk]\ncreate_clock -name ctrl_model -period 10 [get_ports ctrl_clk]\n'
    body+=f'report_cdc -details -file {{{root}/CDC_RESET_CONSTRAINTS.rpt}}\nset cfg_common_constraint {{{common}}}\nsource {{{configured}}}\n'
    body+=reports(root,'configured_rx_reviewed.dcp')
    run=execute(owner,body,[receipt_pin,dcps[0],input_pin,descriptor(common),descriptor(configured),descriptor(Path(__file__))])
    status=run['status'];failure=run['failure']
    if status=='TOOL_COMPLETED':
        try:
            rows=[line.split() for line in (root/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
            if sum(x[0]=='single_bit' for x in rows)!=26 or sum(x[0]=='bounded_bus' for x in rows)!=10:raise ValueError('configured scoped constraint coverage differs')
            paths=[line.split() for line in (root/'CONFIGURED_BUS_PATHS.tsv').read_text().splitlines()[1:]]
            constants=(root/'CONFIGURED_BUS_CONSTANTS.tsv').read_text().splitlines()[1:]
            if len({(row[0],row[1]) for row in paths})!=1942 or len(paths)+len(constants)!=2374:
                raise ValueError('actual-source or destination timing/constant coverage differs')
            if len((root/'CONFIGURED_ASYNC_PROPERTIES.tsv').read_text().splitlines())!=39:raise ValueError('38 additional receiving registers required')
            if re.search(r'^CDC-\d+\s+Critical\s+[1-9]',(root/'CDC_REVIEW.rpt').read_text(),re.M):raise ValueError('CDC Critical remains')
            before=sorted(tuple(x.split()) for x in (original.parent/'CELL_INVENTORY.tsv').read_text().splitlines()[1:])
            after=sorted(tuple(x.split()) for x in (root/'CELL_INVENTORY.tsv').read_text().splitlines()[1:])
            if before!=after:raise ValueError('logic/type/INIT mapping changed during timing review')
            status='CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED'
        except Exception as error:status='FAILED';failure=f'{type(error).__name__}: {error}'
    source_pins=[descriptor(PROJECT/'src/helix_isac/transport/constraints'/p.name) for p in [common,configured]]
    result=dict(schema='HELIX_CONFIGURED_RX_DCP_REVIEW_V1',status=status,failure=failure,input_binding=descriptor(root/'INPUT_BINDING.json'),
        source_archive=descriptor(root/'SOURCE_ARCHIVE.json'),constraint_sources=source_pins,constraint_archives=[descriptor(common),descriptor(configured)],tool_execution=run,
        outputs=[descriptor(p) for p in sorted(root.glob('*')) if p.suffix in ['.rpt','.tsv','.txt','.dcp','.xdc']],owned_processes_after=owner.others(),
        scope='same configured-RX DCP: explicit model clocks, scoped request/ack/reset first stages and ten timed bundles with actual-source-bit witnesses',
        model_clock_periods_ns=dict(rf=4.069010416,udp=6.4,control=10),resynthesized=False,new_ip_generated=False,blanket_clock_groups_applied=False,
        hardware_accessed=False,rf_operations=0,deployment_operations=0,board_commands=0,physical_clock_binding=False,full_cdc_qualified=False,
        routed_timing_qualified=False,physical_transport_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False)
    atomic_json(root/'CONFIGURED_RX_DCP_REVIEW.json',result)
    owner.finish('PASS' if status=='CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED' else status,failure)
    from ..cli import save_current
    save_current()
    return status
