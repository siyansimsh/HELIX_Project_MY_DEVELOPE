"""Read only a pinned new legacy OOC DCP; original P3 is never an input."""
import csv
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,checked,load
from ..checkpoint import source_identity
from ..runner import admit,requested_stop
from .synthesis import execute,tcl_prologue,TOOLROOT


def run(root,*,entry,started_ns,receipt,standby=False,component_name='stream_manager_candidate',apply_policy=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    failure=None;stopped=False;tool_execution=None;qa=None;inputs=[]
    try:
        sources=source_identity();owner.archive(sources)
        receipt_pin=descriptor(receipt.resolve(strict=True));prior=load(checked(receipt_pin));inputs.append(receipt_pin)
        if prior['status']!='PASS_SEPARATE_LEGACY_COMPONENT_OOC_PHYSICAL_UNQUALIFIED':raise ValueError('pinned new legacy component QA required')
        allowed={'stream_manager_candidate':'legacy_rx_synth_002','stream_manager_cdc_candidate':'legacy_duplex_synth_001'}
        if component_name not in allowed or(apply_policy and component_name!='stream_manager_cdc_candidate'):raise ValueError('unsafe or unknown component policy')
        component=next(r for r in prior['components']if r['top']==component_name)
        original=checked(component['dcp']);expected_parent=PROJECT/'results'/allowed[component_name]/component_name
        if original.parent!=expected_parent:raise ValueError('only the newly generated legacy OOC input is allowed')
        with zipfile.ZipFile(original)as archive:
            metadata=ET.fromstring(archive.read('dcp.xml'))
        if metadata.find('Top').get('Name')!=component_name:raise ValueError('pinned DCP metadata top differs')
        copy=root/'INPUT.dcp';atomic_bytes(copy,original.read_bytes());copy_pin=descriptor(copy)
        assert copy_pin['sha256']==component['dcp']['sha256']
        binding=root/'INPUT_BINDING.json';atomic_json(binding,dict(receipt=receipt_pin,original=component['dcp'],copy=copy_pin,
            metadata_top=component_name,original_p3_input=False,p3_dcp_opened=False,hardware_accessed=False))
        inputs.extend([component['dcp'],copy_pin,descriptor(binding)])
        policies=[]
        for relative in ['xpm_cdc/tcl/xpm_cdc_gray.tcl','xpm_cdc/tcl/xpm_cdc_sync_rst.tcl','xpm_cdc/tcl/xpm_cdc_single.tcl',
                         'xpm_fifo/tcl/xpm_fifo_rst_axis.tcl']:
            p=TOOLROOT/'data/ip/xpm'/relative;target=root/'vendor_policy_archive'/relative
            atomic_bytes(target,p.read_bytes());policies.append(dict(original=descriptor(p),copy=descriptor(target)))
            inputs.extend([descriptor(p),descriptor(target)])
        atomic_json(root/'VENDOR_POLICY.json',dict(files=policies,policies_applied=False,
            scope='read installed vendor timing policy as primary source; no CDC waivers or exceptions applied'))
        query=root/'source_archive/src/helix_isac/transport/constraints/legacy_sm_inventory.tcl';inputs.append(descriptor(query))
        body=tcl_prologue(root,owner.epoch)+f'set root {{{root}}}\nopen_checkpoint {{{copy}}}\nhelix_after_read\n'
        body+=f'set sm_verified_top {{{component_name}}}\nset sm_continue {int(apply_policy)}\nsource {{{query}}}\n'
        if apply_policy:
            policy=root/'source_archive/src/helix_isac/transport/constraints/legacy_sm_cdc_ooc.tcl';inputs.append(descriptor(policy))
            body+=f'source {{{policy}}}\n'
        tool_execution=execute(owner,body,inputs)
        if tool_execution['status']!='TOOL_COMPLETED':raise RuntimeError(tool_execution['failure']or tool_execution['status'])
        assert (root/'CELL_INVENTORY_BEFORE.tsv').read_bytes()==(root/'CELL_INVENTORY_AFTER.tsv').read_bytes()
        rows=list(csv.DictReader((root/'CROSS_CLOCK_PATHS.tsv').open(),delimiter='\t'))
        assert len(rows)==41 and all(float(r['slack_ns'])<0 for r in rows)
        assert len({r['end_pin']for r in rows})==41
        policy_result=None
        if apply_policy:
            import re
            assert (root/'CELL_INVENTORY_BEFORE.tsv').read_bytes()==(root/'CELL_INVENTORY_REVIEWED.tsv').read_bytes()
            buses=list(csv.DictReader((root/'BOUNDED_GRAY_PATHS.tsv').open(),delimiter='\t'))
            stages=list(csv.DictReader((root/'RECEIVING_STAGE_PATHS.tsv').open(),delimiter='\t'))
            constraints=list(csv.DictReader((root/'SCOPED_CONSTRAINTS.tsv').open(),delimiter='\t'))
            assert len(buses)==36 and len(stages)==101 and len(constraints)==13
            assert all(float(row['slack_ns'])>=0 for row in buses+stages)
            assert not re.search(r'^CDC-\d+\s+Critical\s+[1-9]',(root/'CDC_REVIEWED.rpt').read_text(),re.M)
            timing=(root/'TIMING_REVIEWED.rpt').read_text().splitlines();i=next(i for i,line in enumerate(timing)if'WNS(ns)'in line and'TNS Failing Endpoints'in line)
            fields=timing[i+2].split();assert float(fields[0])>=0 and int(fields[2])==0
            policy_result=dict(groups=constraints,bounded_gray_paths=36,receiving_stage_paths=101,wns_ns=float(fields[0]),
                failing_setup_endpoints=0,reviewed_dcp=descriptor(root/'candidate_reviewed.dcp'),
                scoped_policy=descriptor(policy),gray_buses_left_timed=True,cdc_waivers_added=False,blanket_clock_groups_added=False)
        atomic_json(root/'LEGACY_CDC_QA.json',dict(status='PASS_SCOPED_LEGACY_CDC_REVIEW_PHYSICAL_UNQUALIFIED'if apply_policy else'PASS_READONLY_ALL41_TIMED_CROSSING_ENDPOINTS_INVENTORIED',
            input_binding=descriptor(binding),vendor_policy=descriptor(root/'VENDOR_POLICY.json'),crossings=rows,
            path_count=41,netlist_unchanged=True,timing_exceptions_added=apply_policy,cdc_waivers_added=False,policy_result=policy_result,
            outputs=[descriptor(p)for p in sorted(root.iterdir())if p.suffix in ['.tsv','.rpt','.xdc']],
            physical_cdc_or_reset_or_timing_qualified=False,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0))
        qa=descriptor(root/'LEGACY_CDC_QA.json');assert source_identity()==sources
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}'
        stopped=requested_stop(root,owner.epoch)and(isinstance(error,(SystemExit,InterruptedError))or(tool_execution and tool_execution['status']=='STOPPED_BY_REQUEST'))
    finally:
        status='STOPPED_BY_REQUEST'if stopped else('FAILED'if failure else'PASS')
        atomic_json(root/'LEGACY_CDC_RECEIPT.json',dict(status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,
            tool_execution=tool_execution,compile_inputs=inputs,qa=qa,owned_processes_after=owner.others(),
            p3_dcp_opened=False,new_synthesis_runs=0,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
