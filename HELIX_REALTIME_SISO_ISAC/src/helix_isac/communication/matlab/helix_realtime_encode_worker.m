function helix_realtime_encode_worker(config_path)
% Finite Host-only persistent-process wrapper. Canonical encoding is called,
% not copied. No sockets, register access, RFDC or hardware control here.
root='';accepted=0;last_admission='';total_tbs=0;
try
 c=jsondecode(fileread(config_path));
 dynamic=strcmp(c.contract,'HELIX_REALTIME_ENCODER_V2');
 assert(dynamic || strcmp(c.contract,'HELIX_REALTIME_ENCODER_V1'));
 root=absolute(c.root);assert(isfolder(root));
 job_limit=12;
 if dynamic && isfield(c,'tdm_stream') && isequal(c.tdm_stream,true),job_limit=1024;end
 assert(numel(c.jobs)>=1 && numel(c.jobs)<=job_limit);
 addpath(c.production_matlab);
 assert(strcmp(p0_sha256_file(fullfile(c.production_matlab,'helix_host_backend.m')),c.backend_sha256));
 profile=absolute(c.profile_dir);
 for k=1:numel(c.profile_artifacts)
  a=c.profile_artifacts(k);assert(strcmp(p0_sha256_file(a.path),a.sha256));
 end
 q=jsondecode(fileread(fullfile(profile,'phy_contract.json')));
 assert(strcmp(q.modulation,'QPSK') && q.n_re==145 && q.code_rate_x1024==490);
 assert(q.active_subcarriers==1740 && q.symbols_per_slot==14 && q.tbs_bytes==2688);
 put(fullfile(root,'READY.json'),struct('status','READY','worker_initializations',1,'hardware_accessed',false));
 for k=1:numel(c.jobs)
  spec=c.jobs(k);assert(spec.ordinal==k-1);
  if dynamic
   assert(strcmp(absolute(spec.admission_path),fullfile(root,'ipc',sprintf('ADMIT_%03d.json',k-1))));
   assert(strcmp(absolute(spec.job_path),fullfile(root,'ipc',sprintf('JOB_%03d.json',k-1))));
   assert(strcmp(absolute(spec.output),fullfile(root,'jobs',sprintf('JOB_%03d',k-1))));
   if await_admission(spec.admission_path,root,120,k-1,config_path,last_admission),break;end
   a=jsondecode(fileread(spec.admission_path));
   assert(strcmp(a.schema,'HELIX_ENCODER_ADMISSION_V1') && a.ordinal==k-1);
   assert(strcmp(a.config_sha256,p0_sha256_file(config_path)));
   assert(strcmp(absolute(a.job.path),spec.job_path));
   d=dir(a.job.path);assert(d.bytes==a.job.size_bytes);
   assert(strcmp(p0_sha256_file(a.job.path),a.job.sha256));
   spec.job_sha256=a.job.sha256;spec.inputs=a.inputs;
   last_admission=p0_sha256_file(spec.admission_path);
  end
  await(spec.job_path,root,120);
  assert(strcmp(p0_sha256_file(spec.job_path),spec.job_sha256));
  j=jsondecode(fileread(spec.job_path));
  assert(strcmp(j.contract,'HELIX_HOST_JOB_V1') && strcmp(j.operation,'prepare'));
  assert(strcmp(absolute(j.profile_dir),profile));
  assert(startsWith(absolute(j.output),[root filesep 'jobs' filesep]));
  if dynamic,assert(strcmp(absolute(j.output),spec.output));end
  assert(numel(j.inputs)>=1 && numel(j.inputs)<=64);
  assert(numel(j.inputs)==numel(spec.inputs));
  if dynamic
   total_tbs=total_tbs+numel(j.inputs);
   assert(c.max_tbs>=1 && c.max_tbs<=job_limit && total_tbs<=c.max_tbs);
  end
  for n=1:numel(j.inputs)
   assert(startsWith(absolute(j.inputs(n).path),[root filesep 'inputs' filesep]));
   if dynamic
    expected=fullfile(root,'inputs',sprintf('F%03d',k-1),sprintf('TB_%03d.tb',n-1));
    assert(strcmp(absolute(j.inputs(n).path),expected) && strcmp(absolute(spec.inputs(n).path),expected));
   end
   assert(strcmp(p0_sha256_file(j.inputs(n).path),spec.inputs(n).sha256));
   d=dir(j.inputs(n).path);assert(d.bytes==2688);
  end
  started=java.lang.System.nanoTime();
  helix_host_backend(spec.job_path);
  finished=java.lang.System.nanoTime();
  product=fullfile(j.output,'waveforms.json');
  done=fullfile(root,'ipc',sprintf('DONE_%03d.json',k-1));
  put(done,struct('status','ENCODE_PASS','ordinal',k-1,'product',product, ...
   'product_sha256',p0_sha256_file(product),'canonical_encode_ms',double(finished-started)/1e6, ...
   'hardware_accessed',false));
  ack_path=fullfile(root,'ipc',sprintf('ACK_%03d.json',k-1));await(ack_path,root,60);
  ack=jsondecode(fileread(ack_path));
  assert(ack.ordinal==k-1 && strcmp(ack.decision,'ACCEPT'));
  assert(strcmp(ack.done_sha256,p0_sha256_file(done)));
  accepted=accepted+1;
 end
 if dynamic
  assert(await_admission(fullfile(root,'ipc',sprintf('ADMIT_%03d.json',accepted)),root,120,accepted,config_path,last_admission));
 end
 put(fullfile(root,'WORKER_EXIT.json'),struct('status','COMPLETE','accepted_count',accepted, ...
  'worker_initializations',1,'hardware_accessed',false));
catch problem
 if ~isempty(root) && ~isfile(fullfile(root,'WORKER_EXIT.json'))
  put(fullfile(root,'WORKER_EXIT.json'),struct('status','STOP_FAILED','accepted_count',accepted, ...
   'error_identifier',problem.identifier,'error',getReport(problem,'extended','hyperlinks','off'),'hardware_accessed',false));
 end
 rethrow(problem);
end
end

function await(path,root,timeout)
deadline=tic;
while ~isfile(path)
 assert(~isfile(fullfile(root,'ABORT.json')),'HELIX:Encoder:AbortRequested','Cooperative encoder abort');
 assert(toc(deadline)<timeout,'Host encoder IPC deadline');pause(.01);
end
assert(~isfile(fullfile(root,'ABORT.json')),'HELIX:Encoder:AbortRequested','Cooperative encoder abort');
end

function finished=await_admission(path,root,timeout,ordinal,config_path,last_admission)
deadline=tic;finished=false;
while true
 assert(~isfile(fullfile(root,'ABORT.json')),'HELIX:Encoder:AbortRequested','Cooperative encoder abort');
 ending=fullfile(root,'END_INPUT.json');
 if isfile(ending)
  e=jsondecode(fileread(ending));assert(strcmp(e.schema,'HELIX_ENCODER_END_V1'));
  assert(strcmp(e.config_sha256,p0_sha256_file(config_path)) && e.jobs>=ordinal && e.jobs==fix(e.jobs));
  if e.jobs==ordinal
   assert(~isfile(path) && strcmp(e.last_admission_sha256,last_admission));finished=true;return;
  end
 end
 if isfile(path),return;end
 assert(toc(deadline)<timeout,'HELIX:Encoder:Deadline','Runtime encoder admission deadline');pause(.01);
end
end

function p=absolute(p),p=char(java.io.File(p).getCanonicalPath());end

function put(path,value)
assert(~isfile(path));
temporary=[path '.tmp.' char(java.util.UUID.randomUUID())];
f=fopen(temporary,'w');assert(f~=-1);
fwrite(f,[jsonencode(value,'PrettyPrint',true) newline],'char');fclose(f);
[ok,message]=movefile(temporary,path);assert(ok,message);
end
