"""Isolated RXR1/Ethernet/owner mapping, with the original MAC external."""
from pathlib import Path
import re
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,checked,load
from .synthesis import execute,tcl_prologue,reports,TOOLROOT
from .udp_reference import archive_reference


def synthesize(owner,*,standby_after_read=False):
    root=owner.root;udp=archive_reference(root);rtl=root/'source_archive/src/helix_isac/transport/rtl'
    vendor=TOOLROOT/'data/ip/xpm/xpm_cdc/hdl/xpm_cdc.sv';copy=root/vendor.name;atomic_bytes(copy,vendor.read_bytes())
    names=['rxm1_producer.sv','rxm1_datagram_cdc.sv','rxs1_capture_fence.sv','rxs1_status_port.sv','rxs1_session_candidate.sv',
        'rxs1_register_frontend.sv','rxs1_register_candidate.sv','rxm1_eth_egress.sv','rxm1_mac_boundary.sv','rxr1_mac_path_candidate.sv']
    files=[copy,*udp[:6],*[rtl/name for name in names]]
    body=tcl_prologue(root,owner.epoch,standby_after_read=standby_after_read)
    body+='read_verilog -sv '+' '.join('{'+str(p)+'}' for p in files)+'\nhelix_after_read\nhelix_phase before_synthesis\n'
    body+='synth_design -top rxr1_mac_path_candidate -part xczu48dr-fsvg1517-2-e -mode out_of_context -flatten_hierarchy none\nhelix_phase after_synthesis\n'
    body+='create_clock -name rf_model -period 4.069010416 [get_ports rf_clk]\ncreate_clock -name udp_model -period 6.4 [get_ports udp_clk]\ncreate_clock -name ctrl_model -period 10 [get_ports ctrl_clk]\n'
    body+='''set f [open NEW_MAC_STATE.tsv w];puts $f "cell type init async"
foreach name {boundary/reset_event_reg boundary/fatal_level_reg final_fault_level_reg final_fault_sync_reg[0] final_fault_sync_reg[1]} {
 set c [get_cells -quiet -hier -filter [format {NAME == "%s"} $name]]
 if {[llength $c]!=1} {error "missing new retained/receiving state: $name"}
 puts $f "$c [get_property REF_NAME $c] [get_property INIT $c] [get_property ASYNC_REG $c]"
}
close $f
'''
    # No blanket clock groups: the later instance review must prove each cut
    # and leave every stable bundled-data transfer timed.
    body+=reports(root,'mac_owner_synth.dcp')
    run=execute(owner,body,[*[descriptor(p) for p in files],descriptor(vendor)])
    status=run['status'];failure=run['failure']
    if status=='TOOL_COMPLETED':
        try:
            if not (root/'mac_owner_synth.dcp').is_file() or int((root/'RAM_COUNT.txt').read_text())<=0:raise ValueError('mapped DCP/RAM absent')
            rows=[s.split() for s in (root/'NEW_MAC_STATE.tsv').read_text().splitlines()[1:]]
            if len(rows)!=5 or any(r[2]!="1'b0" for r in rows):raise ValueError('new state INIT0 mapping differs')
            if rows[0][1]!='FDPE' or any(r[3].lower() not in ['true','1'] for r in rows[-2:]):raise ValueError('reset event or receiving stages differ')
            status='RESOURCE_PASS_CDC_REVIEW_REQUIRED'
        except Exception as error:status='FAILED';failure=f'{type(error).__name__}: {error}'
    result=dict(schema='HELIX_MAC_OWNER_SYNTH_V1',status=status,failure=failure,top='rxr1_mac_path_candidate',
        source_archive=descriptor(root/'SOURCE_ARCHIVE.json'),compile_files=[descriptor(p) for p in files],tool_execution=run,
        outputs=[descriptor(p) for p in sorted(root.glob('*')) if p.suffix in ['.dcp','.tsv','.rpt','.txt']],
        model_clock_periods_ns=dict(rf=4.069010416,udp=6.4,control=10),owner_bits=6,frame_deadline_cycles=1048576,wire_deadline_cycles=1048576,
        scope='RXR1/RXS1/Ethernet/owner OOC resource mapping; original MAC/XGMII external; model clocks only',
        mac_internal_synthesized=False,fft_synthesized=False,new_ip_generated=False,blanket_clock_groups_applied=False,
        hardware_accessed=False,rf_operations=0,deployment_operations=0,board_commands=0,physical_clock_binding=False,
        full_cdc_qualified=False,routed_timing_qualified=False,physical_transport_qualified=False,owned_processes_after=owner.others())
    atomic_json(root/'MAC_OWNER_SYNTH_RECEIPT.json',result)
    owner.finish('PASS' if status=='RESOURCE_PASS_CDC_REVIEW_REQUIRED' else status,failure)
    from ..cli import save_current
    save_current();return status


def review(owner,receipt_path,*,standby_after_read=False):
    root=owner.root;receipt_pin=descriptor(receipt_path.resolve(strict=True));prior=load(checked(receipt_pin))
    if prior['schema']!='HELIX_MAC_OWNER_SYNTH_V1' or prior['status']!='RESOURCE_PASS_CDC_REVIEW_REQUIRED':
        raise ValueError('pinned successful MAC-owner resource receipt required')
    pins=[p for p in prior['outputs'] if Path(p['path']).name=='mac_owner_synth.dcp']
    if len(pins)!=1:raise ValueError('exactly one mapped MAC-owner DCP required')
    original=checked(pins[0]);dcp=root/'INPUT.dcp';atomic_bytes(dcp,original.read_bytes());copy=descriptor(dcp)
    if copy['sha256']!=pins[0]['sha256']:raise ValueError('DCP archive differs')
    atomic_json(root/'INPUT_BINDING.json',dict(receipt=receipt_pin,dcp=pins[0],archive=copy))
    constraints=root/'source_archive/src/helix_isac/transport/constraints'
    common=constraints/'rxr1_cdc_ooc.tcl';specific=constraints/'mac_owner_cdc_ooc.tcl'
    body=tcl_prologue(root,owner.epoch,standby_after_read=standby_after_read)
    body+=f'open_checkpoint {{{dcp}}}\nhelix_after_read\nhelix_phase before_constraint_review\n'
    body+=f'report_exceptions -file {{{root}/IMPORTED_EXCEPTIONS.rpt}}\nwrite_xdc -force {{{root}/IMPORTED_CONSTRAINTS.xdc}}\n'
    body+='reset_timing\ncreate_clock -name rf_model -period 4.069010416 [get_ports rf_clk]\ncreate_clock -name udp_model -period 6.4 [get_ports udp_clk]\ncreate_clock -name ctrl_model -period 10 [get_ports ctrl_clk]\n'
    body+=f'set mac_owner_common {{{common}}}\nsource {{{specific}}}\n'
    body+=reports(root,'mac_owner_reviewed.dcp')
    run=execute(owner,body,[receipt_pin,pins[0],copy,descriptor(common),descriptor(specific)])
    status=run['status'];failure=run['failure']
    if status=='TOOL_COMPLETED':
        try:
            rows=[s.split() for s in (root/'INSTANCE_CONSTRAINTS.tsv').read_text().splitlines()[1:]]
            if sum(r[0]=='single_bit' for r in rows)!=15 or sum(r[0]=='bounded_bus' for r in rows)!=5:raise ValueError('scoped MAC constraints incomplete')
            paths=[s.split() for s in (root/'MAC_BUS_PATHS.tsv').read_text().splitlines()[1:]]
            if len(paths)!=2272 or len({(r[0],r[1]) for r in paths})!=2272 or len({(r[0],r[2]) for r in paths})!=2272:
                raise ValueError('actual 2272 source/destination coverage differs')
            if re.search(r'^CDC-\d+\s+Critical\s+[1-9]',(root/'CDC_REVIEW.rpt').read_text(),re.M):raise ValueError('CDC Critical remains')
            before=sorted(tuple(s.split()) for s in (original.parent/'CELL_INVENTORY.tsv').read_text().splitlines()[1:])
            after=sorted(tuple(s.split()) for s in (root/'CELL_INVENTORY.tsv').read_text().splitlines()[1:])
            if before!=after:raise ValueError('logic/type/INIT changed during constraint review')
            status='CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED'
        except Exception as error:status='FAILED';failure=f'{type(error).__name__}: {error}'
    result=dict(schema='HELIX_MAC_OWNER_DCP_REVIEW_V1',status=status,failure=failure,input_binding=descriptor(root/'INPUT_BINDING.json'),
        source_archive=descriptor(root/'SOURCE_ARCHIVE.json'),constraint_archives=[descriptor(common),descriptor(specific)],tool_execution=run,
        outputs=[descriptor(p) for p in sorted(root.glob('*')) if p.suffix in ['.dcp','.rpt','.tsv','.txt','.xdc']],
        scope='same MAC-owner OOC DCP: scoped first stages and five bounded bundles with per-bit net/timing witnesses',
        resynthesized=False,new_ip_generated=False,blanket_clock_groups_applied=False,hardware_accessed=False,
        rf_operations=0,board_commands=0,deployment_operations=0,physical_clock_binding=False,full_cdc_qualified=False,
        routed_timing_qualified=False,physical_transport_qualified=False,owned_processes_after=owner.others())
    atomic_json(root/'MAC_OWNER_DCP_REVIEW.json',result)
    owner.finish('PASS' if status=='CONSTRAINT_REVIEW_PASS_PHYSICAL_UNQUALIFIED' else status,failure)
    from ..cli import save_current
    save_current();return status
