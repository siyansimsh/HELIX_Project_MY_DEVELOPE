function helix_realtime_encode_worker(config_path)
% Finite Host-only persistent-process wrapper. Canonical encoding is called,
% not copied. No sockets, register access, RFDC or hardware control here.
root='';accepted=0;
try
 c=jsondecode(fileread(config_path));
 assert(strcmp(c.contract,'HELIX_REALTIME_ENCODER_V1'));
 root=absolute(c.root);assert(isfolder(root));
 assert(numel(c.jobs)>=1 && numel(c.jobs)<=12);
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
  await(spec.job_path,root,120);
  assert(strcmp(p0_sha256_file(spec.job_path),spec.job_sha256));
  j=jsondecode(fileread(spec.job_path));
  assert(strcmp(j.contract,'HELIX_HOST_JOB_V1') && strcmp(j.operation,'prepare'));
  assert(strcmp(absolute(j.profile_dir),profile));
  assert(startsWith(absolute(j.output),[root filesep 'jobs' filesep]));
  assert(numel(j.inputs)>=1 && numel(j.inputs)<=64);
  for n=1:numel(j.inputs)
   assert(startsWith(absolute(j.inputs(n).path),[root filesep 'inputs' filesep]));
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
 put(fullfile(root,'WORKER_EXIT.json'),struct('status','COMPLETE','accepted_count',accepted, ...
  'worker_initializations',1,'hardware_accessed',false));
catch problem
 if ~isempty(root) && ~isfile(fullfile(root,'WORKER_EXIT.json'))
  put(fullfile(root,'WORKER_EXIT.json'),struct('status','STOP_FAILED','accepted_count',accepted, ...
   'error',getReport(problem,'extended','hyperlinks','off'),'hardware_accessed',false));
 end
 rethrow(problem);
end
end

function await(path,root,timeout)
deadline=tic;
while ~isfile(path)
 assert(~isfile(fullfile(root,'ABORT.json')),'Cooperative encoder abort');
 assert(toc(deadline)<timeout,'Host encoder IPC deadline');pause(.01);
end
assert(~isfile(fullfile(root,'ABORT.json')),'Cooperative encoder abort');
end

function p=absolute(p),p=char(java.io.File(p).getCanonicalPath());end

function put(path,value)
assert(~isfile(path));
temporary=[path '.tmp.' char(java.util.UUID.randomUUID())];
f=fopen(temporary,'w');assert(f~=-1);
fwrite(f,[jsonencode(value,'PrettyPrint',true) newline],'char');fclose(f);
[ok,message]=movefile(temporary,path);assert(ok,message);
end
