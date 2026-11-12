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


def rolling_decoder_worker(root):
    """Dynamic requests over reusable slots; no finite job schedule or DSP fork."""
    origin=REPO/'matlab/helix_isac_stream_worker.m'
    if sha256(origin)!=WORKER_SHA:raise ValueError('canonical decoder changed; review rolling IPC overlay')
    original=origin.read_text();candidate=original
    begin=candidate.index(' assert(isscalar(config.max_jobs)')
    end=candidate.index(" atomic_put(fullfile(root,'READY_BEFORE_INIT.json')")
    candidate=candidate[:begin]+""" assert(isscalar(config.slot_count) && config.slot_count>=2 && config.slot_count<=4 && config.slot_count==fix(config.slot_count));
 assert(~isempty(regexp(config.session_id,'^[A-Za-z0-9_]{8,64}$','once')));
 assert(~isfield(config,'max_jobs') && ~isfield(config,'expected_jobs'));
 ack_timeout=bounded_timeout(config,'ack_timeout_seconds',30,300);
 worker_timeout=bounded_timeout(config,'worker_timeout_seconds',300,7200);
 worker_deadline=worker_started_ns+int64(worker_timeout*1e9);
 last_request_sha='';
"""+candidate[end:]
    replacements=[
        ('function helix_isac_stream_worker(config_path)','function helix_isac_rolling_worker(config_path)'),
        ("assert(strcmp(config.contract,'HELIX_ISAC_STREAM_WORKER_V1'));","assert(strcmp(config.contract,'HELIX_ROLLING_DECODER_WORKER_V1'));"),
        ("'max_jobs',config.max_jobs,'expected_jobs',numel(jobs)","'slot_count',config.slot_count,'prebound_jobs',0"),
        ("'decoder_initializations',1,'public_equivalence'","'decoder_initializations',1,'slot_count',config.slot_count,'stream_contract',config.contract,'public_equivalence'"),
        (" for k=1:numel(jobs)\n  spec=jobs(k);ordinal=spec.ordinal;job_id=spec.job_id;\n  await_file(spec.job_path,job_timeout,worker_deadline,'JOB',root);",
         " ordinal=0;\n while true\n  [finished,spec]=await_rolling(root,config,config_path,ordinal,last_request_sha,worker_deadline);\n  if finished,ordinal=accepted_count-1;break;end\n  last_request_sha=spec.request_sha256;job_id=spec.job_id;"),
        ("  assert(attempt_count<config.max_jobs);","  assert(attempt_count<9007199254740991);"),
        ("  done_path=fullfile(ipc,sprintf('DONE_%03d.json',ordinal));","  done_path=fullfile(spec.slot_root,'DONE.json');"),
        ("  ack_path=fullfile(ipc,sprintf('ACK_%03d.json',ordinal));","  ack_path=fullfile(spec.slot_root,'ACK.json');"),
        ("  accepted_count=accepted_count+1;", """  assert(strcmp(ack.request_sha256,spec.request_sha256));
  assert(strcmp(absolute_path(ack.commit.path),fullfile(spec.slot_root,'COMMIT.json')));
  assert(strcmp(sha256_file(ack.commit.path),ack.commit.sha256));
  committed=jsondecode(fileread(ack.commit.path));
  assert(strcmp(committed.schema,'HELIX_ROLLING_COMMIT_V1') && committed.ordinal==ordinal);
  assert(strcmp(committed.done_sha256,sha256_file(done_path)) && strcmp(committed.request_sha256,spec.request_sha256));
  assert(strcmp(committed.config_sha256,sha256_file(config_path)));
  accepted_count=accepted_count+1;
  atomic_put(fullfile(ipc,sprintf('CONSUMED_%02d.json',spec.slot)),struct('status','SLOT_RELEASED', ...
   'ordinal',ordinal,'slot',spec.slot,'config_sha256',sha256_file(config_path), ...
   'request_sha256',spec.request_sha256,'done_sha256',sha256_file(done_path), ...
   'ack_sha256',sha256_file(ack_path),'commit_sha256',ack.commit.sha256));
  ordinal=ordinal+1;"""),
        ("  helix_isac_extract_dmrs(fullfile(j.output,'dmrs_job.json'));\n  HELIX_PERSISTENT_EVENTS={};",
         "  HELIX_PERSISTENT_EVENTS={};\n  helix_persistent_mark('dmrs.begin',entry.index);\n  helix_isac_extract_dmrs(fullfile(j.output,'dmrs_job.json'));\n  helix_persistent_mark('dmrs.end',entry.index);"),
        ("  'attempt_count',attempt_count,'accepted_count',accepted_count,'decoder_initializations',1, ...",
         "  'attempt_count',attempt_count,'accepted_count',accepted_count,'decoder_initializations',1, ...\n  'stream_contract',config.contract,'last_request_sha256',last_request_sha, ...")]
    for before,after in replacements:
        if candidate.count(before)!=1:raise ValueError('rolling decoder transformation shape changed: '+before[:60])
        candidate=candidate.replace(before,after)
    helper="""
function [finished,spec]=await_rolling(root,c,config_path,ordinal,last_request,worker_deadline)
deadline=worker_deadline;finished=false;spec=struct;
assert(ordinal>=0 && ordinal<9007199254740991 && ordinal==fix(ordinal));
slot=mod(ordinal,c.slot_count);path=fullfile(root,'ipc',sprintf('REQUEST_%02d.json',slot));
while true
 assert(~isfile(fullfile(root,'ABORT.json')),'HELIX:Persistent:AbortRequested','Python requested rolling decoder stop');
 ending=fullfile(root,'END_INPUT.json');
 if isfile(ending)
  e=jsondecode(fileread(ending));assert(strcmp(e.schema,'HELIX_ROLLING_END_V1'));
  assert(strcmp(e.config_sha256,sha256_file(config_path)) && e.jobs>=ordinal && e.jobs==fix(e.jobs));
  if e.jobs==ordinal
   assert(strcmp(e.last_request_sha256,last_request));
   if isfile(path),r=jsondecode(fileread(path));assert(r.ordinal<ordinal);end
   finished=true;return;
  end
 end
 if isfile(path)
  r=jsondecode(fileread(path));
  assert(strcmp(r.schema,'HELIX_ROLLING_REQUEST_V1') && strcmp(r.session_id,c.session_id));
  assert(strcmp(r.config_sha256,sha256_file(config_path)) && r.slot==slot && r.ordinal==fix(r.ordinal));
  assert(r.ordinal<=ordinal,'HELIX:Rolling:FutureOrdinal','Rolling request skipped a job');
  if r.ordinal==ordinal
   assert(strcmp(r.previous_request_sha256,last_request));
   slot_root=fullfile(root,'jobs',sprintf('SLOT_%02d',slot));job_path=fullfile(slot_root,'JOB.json');
   assert(strcmp(absolute_path(r.job.path),job_path) && strcmp(sha256_file(job_path),r.job.sha256));
   info=dir(job_path);assert(info.bytes==r.job.size_bytes);
   assert(~isfile(fullfile(root,'ipc',sprintf('CONSUMED_%02d.json',slot))));
   spec=struct('ordinal',ordinal,'slot',slot,'slot_root',slot_root,'job_path',job_path, ...
    'job_sha256',r.job.sha256,'output',fullfile(slot_root,'analysis','split7_2x'), ...
    'job_id',sprintf('JOB_%016.0f',ordinal),'acquisition_id',sprintf('%s_J%016.0f',c.session_id,ordinal), ...
    'request_sha256',sha256_file(path));
   return;
  end
 end
 assert(monotonic_ns()<deadline,'HELIX:Persistent:Deadline','Rolling request deadline');pause(.01);
end
end
"""
    candidate+=helper;anchor='function decoder = build_decoder'
    assert candidate.split(anchor,1)[1].split(helper,1)[0]==original.split(anchor,1)[1]
    root=Path(root);root.mkdir(parents=True,exist_ok=False);target=root/'helix_isac_rolling_worker.m'
    atomic_bytes(target,candidate.encode())
    patch=root/'ROLLING_OVERLAY.patch'
    atomic_bytes(patch,''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),fromfile=str(origin),tofile=str(target))).encode())
    atomic_json(root/'OVERLAY_RECEIPT.json',dict(status='PASS',scope='dynamic rolling IPC; canonical DSP body byte-identical; no native/RF counter change',
        canonical_worker=descriptor(origin),generated_worker=descriptor(target),patch=descriptor(patch),adapter=descriptor(Path(__file__)),hardware_accessed=False,rf_operations=0))
    return target
