"""Generate an isolated IPC overlay; canonical MATLAB DSP has one source."""
import difflib
from pathlib import Path
from ..storage import REPO,atomic_bytes,atomic_json,descriptor,sha256

WORKER_SHA='a74f7cc0dabb1bcbc4ea171c03d43c98b7009b33150a2b35c85f62106c0eef6f'


def dynamic_decoder_worker(root):
    origin=REPO/'matlab/helix_isac_stream_worker.m'
    if sha256(origin)!=WORKER_SHA:raise ValueError('canonical decoder worker changed; review IPC overlay')
    original=origin.read_text();candidate=original
    replacements=[
        ('function helix_isac_stream_worker(config_path)','function helix_isac_dynamic_worker(config_path)'),
        ("assert(strcmp(config.contract,'HELIX_ISAC_STREAM_WORKER_V1'));",
         "assert(strcmp(config.contract,'HELIX_ISAC_RUNTIME_WORKER_V1'));"),
        ("  await_file(spec.job_path,job_timeout,worker_deadline,'JOB',root);",
         "  if await_runtime(spec.job_path,job_timeout,worker_deadline,root,ordinal,config_path),break;end"),
        (" atomic_put(fullfile(root,'WORKER_EXIT.json'),struct('status','COMPLETE','exit_code',0, ...",
         " assert(await_runtime(fullfile(ipc,sprintf('JOB_%03d.json',accepted_count)),job_timeout,worker_deadline,root,accepted_count,config_path));\n atomic_put(fullfile(root,'WORKER_EXIT.json'),struct('status','COMPLETE','exit_code',0, ..."),
        ("  helix_isac_extract_dmrs(fullfile(j.output,'dmrs_job.json'));\n  HELIX_PERSISTENT_EVENTS={};",
         "  HELIX_PERSISTENT_EVENTS={};\n  helix_persistent_mark('dmrs.begin',entry.index);\n  helix_isac_extract_dmrs(fullfile(j.output,'dmrs_job.json'));\n  helix_persistent_mark('dmrs.end',entry.index);")]
    for before,after in replacements:
        if candidate.count(before)!=1:raise ValueError('decoder IPC transformation shape changed')
        candidate=candidate.replace(before,after)
    helper="""
function finished=await_runtime(path,seconds,worker_deadline,root,ordinal,config_path)
deadline=min(monotonic_ns()+int64(seconds*1e9),worker_deadline);finished=false;
while true
 if isfile(fullfile(root,'ABORT.json'))
  error('HELIX:Persistent:AbortRequested','Python requested runtime decoder stop');
 end
 ending=fullfile(root,'END_INPUT.json');
 if isfile(ending)
  e=jsondecode(fileread(ending));assert(strcmp(e.schema,'HELIX_DECODER_END_V1'));
  assert(strcmp(e.config_sha256,sha256_file(config_path)) && e.jobs>=ordinal && e.jobs==fix(e.jobs));
  if e.jobs==ordinal,assert(~isfile(path));finished=true;return;end
 end
 if isfile(path),return;end
 assert(monotonic_ns()<deadline,'HELIX:Persistent:Deadline','Runtime decoder job deadline');pause(.01);
end
end
"""
    candidate+=helper
    # The generated candidate never modifies the canonical DSP implementation.
    anchor='function decoder = build_decoder'
    assert original.count(anchor)==1
    assert candidate.split(anchor,1)[1].split(helper,1)[0]==original.split(anchor,1)[1]
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    target=root/'helix_isac_dynamic_worker.m'
    atomic_bytes(target,candidate.encode())
    atomic_bytes(root/'IPC_OVERLAY.patch',''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),
        fromfile=str(origin),tofile=str(target))).encode())
    atomic_json(root/'OVERLAY_RECEIPT.json',dict(status='PASS',scope='generated bounded IPC overlay; canonical DSP body byte-identical',
        canonical_worker=descriptor(origin),generated_worker=descriptor(target),patch=descriptor(root/'IPC_OVERLAY.patch'),
        adapter=descriptor(Path(__file__)),hardware_accessed=False,rf_operations=0))
    return target
