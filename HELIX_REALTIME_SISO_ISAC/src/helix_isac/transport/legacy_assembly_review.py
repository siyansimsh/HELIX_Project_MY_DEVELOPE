"""Read only a new assembly resource DCP; original P3 is explicitly excluded."""
from pathlib import Path
import zipfile,xml.etree.ElementTree as ET
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from ..checkpoint import source_identity
from ..runner import admit,requested_stop
from .synthesis import execute,tcl_prologue
from .legacy_assembly_synthesis import mapping_tcl,LINKS


def run(root,*,entry,started_ns,receipt,standby=False):
    root=root.resolve();owner=admit(root,entry,started_ns=started_ns)
    if standby:owner.standby()
    failure=None;tool=None;qa=None;inputs=[]
    try:
        sources=source_identity();owner.archive(sources)
        pin=descriptor(receipt.resolve(strict=True));r=load(checked(pin));inputs.append(pin)
        assert r['schema']=='HELIX_LEGACY_ASSEMBLY_RESOURCE_PREFIX_V1'
        original=checked(r['resource_dcp'])
        assert original==PROJECT/'results/legacy_assembly_synth_001/legacy_return_assembly_candidate/candidate_synth.dcp'
        with zipfile.ZipFile(original)as archive:metadata=ET.fromstring(archive.read('dcp.xml'))
        assert metadata.find('Top').get('Name')=='legacy_return_assembly_candidate'
        target=root/'INPUT.dcp';atomic_bytes(target,original.read_bytes());copy=descriptor(target)
        assert copy['sha256']==r['resource_dcp']['sha256']
        binding=dict(resource_receipt=pin,original=r['resource_dcp'],copy=copy,original_p3_input=False)
        atomic_json(root/'INPUT_BINDING.json',binding)
        inputs.extend([r['resource_dcp'],copy,descriptor(root/'INPUT_BINDING.json')])
        body=tcl_prologue(root,owner.epoch)+f'set root {{{root}}}\nopen_checkpoint {{{target}}}\nhelix_after_read\n'
        body+=mapping_tcl(observe=True)
        body+='report_utilization -file REVIEW_UTILIZATION.rpt\nreport_timing_summary -file REVIEW_TIMING.rpt\n'
        body+='helix_phase complete\nexit 0\n'
        tool=execute(owner,body,inputs)
        if tool['status']!='TOOL_COMPLETED':raise RuntimeError(tool['failure']or tool['status'])
        rows=[line.split()for line in(root/'ASSEMBLY_CONNECTIONS.tsv').read_text().splitlines()[1:]]
        assert len(rows)==sum(x[3]for x in LINKS)and all(len(x)==7 for x in rows)
        atomic_json(root/'LEGACY_ASSEMBLY_OBSERVATIONS.json',dict(schema='HELIX_LEGACY_ASSEMBLY_OBSERVATIONS_V1',
            status='READONLY_MAPPED_ENDPOINT_OBSERVATIONS_REQUIRES_CLASSIFICATION',input=descriptor(root/'INPUT_BINDING.json'),
            link_rows=len(rows),nonshared=[r for r in rows if r[4]!='WIRE'],
            outputs=[descriptor(p)for p in sorted(root.iterdir())if p.suffix in ['.rpt','.tsv']],
            resynthesized=False,constraints_modified=False,checkpoint_written=False,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0))
        qa=descriptor(root/'LEGACY_ASSEMBLY_OBSERVATIONS.json');assert source_identity()==sources
    except BaseException as error:failure=f'{type(error).__name__}: {error}'
    finally:
        stopped=requested_stop(root,owner.epoch)
        status='STOPPED_BY_REQUEST'if stopped else'FAILED'if failure else'PASS'
        atomic_json(root/'LEGACY_ASSEMBLY_REVIEW_RECEIPT.json',dict(status=status,failure=failure,
            source_archive=descriptor(root/'SOURCE_ARCHIVE.json')if(root/'SOURCE_ARCHIVE.json').exists()else None,
            tool_execution=tool,compile_inputs=inputs,qa=qa,resynthesized=False,p3_dcp_opened=False,hardware_accessed=False,rf_operations=0))
        owner.finish(status,failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
