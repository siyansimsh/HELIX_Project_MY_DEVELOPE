"""Read the archived P3 design boundary; never link or write a checkpoint."""
from pathlib import Path
from ..storage import PROJECT,atomic_bytes,atomic_json,descriptor,checked,load
from .synthesis import execute,tcl_prologue


def inspect(owner,receipt_path,*,standby_after_read=False):
    root=owner.root;receipt_pin=descriptor(receipt_path.resolve(strict=True));prior=load(checked(receipt_pin))
    if prior['schema']!='HELIX_BASE_PLATFORM_LINEAGE_AUDIT_V1' or not all(prior[k] for k in
            ['routed_identity_matches','all_source_bindings_match','all_input_bindings_match','preserve_p3_tx_path_required']):
        raise ValueError('fully traced P3 source/DCP lineage required')
    original=checked(prior['routed_dcp']);dcp=root/'INPUT.dcp';atomic_bytes(dcp,original.read_bytes());copy_pin=descriptor(dcp)
    if copy_pin['sha256']!=prior['routed_dcp']['sha256']:raise ValueError('P3 DCP archive differs')
    bindings=[receipt_pin,prior['routed_dcp'],copy_pin,prior['source_manifest'],prior['artifact_receipt']]
    bindings += [x['observed'] for x in prior['actual_final_synthesis_sources']]
    bindings += [x['observed'] for x in prior['historical_inputs']]
    atomic_json(root/'INPUT_BINDING.json',dict(receipt=receipt_pin,dcp=prior['routed_dcp'],archive=copy_pin,bindings=bindings))
    query=root/'source_archive/src/helix_isac/transport/constraints/p3_boundary_query.tcl'
    body=tcl_prologue(root,owner.epoch,standby_after_read=standby_after_read)
    body+=f'open_checkpoint {{{dcp}}}\nhelix_after_read\nhelix_phase before_boundary_query\nsource {{{query}}}\nhelix_phase complete\nexit 0\n'
    run=execute(owner,body,[*bindings,descriptor(query)])
    status=run['status'];failure=run['failure'];summary={}
    if status=='TOOL_COMPLETED':
        try:
            before=(root/'TX_BEFORE.tsv').read_bytes();after=(root/'TX_AFTER.tsv').read_bytes()
            if before!=after:raise ValueError('TX cell/type/INIT or outer nets changed during query')
            hierarchy=(root/'HIERARCHY.tsv').read_text().splitlines()[1:]
            pins=(root/'BOUNDARY_PINS.tsv').read_text().splitlines()[1:]
            if not hierarchy or not pins:raise ValueError('empty actual-DCP boundary discovery')
            summary=dict(nonprimitive_cells=len(hierarchy),boundary_pin_rows=len(pins),tx_inventory_rows=len(before.splitlines())-1,
                tx_before=descriptor(root/'TX_BEFORE.tsv'),tx_after=descriptor(root/'TX_AFTER.tsv'),tx_query_unchanged=True)
            status='PINNED_P3_BOUNDARY_QUERIED_PHYSICAL_UNQUALIFIED'
        except Exception as error:status='FAILED';failure=f'{type(error).__name__}: {error}'
    result=dict(schema='HELIX_P3_BOUNDARY_QUERY_V1',status=status,failure=failure,input_binding=descriptor(root/'INPUT_BINDING.json'),
        source_archive=descriptor(root/'SOURCE_ARCHIVE.json'),query_archive=descriptor(query),tool_execution=run,summary=summary,
        outputs=[descriptor(p) for p in sorted(root.glob('*')) if p.suffix in ['.rpt','.tsv','.txt']],
        scope='read-only query of an archived routed P3 DCP; no timing changes, linking, synthesis, checkpoint output or deployment',
        resynthesized=False,new_ip_generated=False,design_modified=False,checkpoint_written=False,hardware_accessed=False,
        rf_operations=0,deployment_operations=0,board_commands=0,current_deployed_boot_identity='UNKNOWN',
        physical_transport_qualified=False,rf_time_qualified=False,phase_coherence_qualified=False,owned_processes_after=owner.others())
    atomic_json(root/'P3_BOUNDARY_RECEIPT.json',result)
    owner.finish('PASS' if status=='PINNED_P3_BOUNDARY_QUERIED_PHYSICAL_UNQUALIFIED' else status,failure)
    from ..cli import save_current
    save_current()
    return status
