function helix_isac_stream_worker(config_path)
% Finite stream adapter. Canonical DSP functions below are copied unchanged
% from helix_persistent_decode_worker; this wrapper accepts jobs after READY.
% A CRC-failed TB is a gap, while identity/DSP/worker failures stop the run.
global HELIX_PERSISTENT_EVENTS
HELIX_PERSISTENT_EVENTS={};
helix_persistent_mark('worker.enter',-1);
root='';ordinal=-1;job_id='';attempt_count=0;accepted_count=0;
worker_started_ns=monotonic_ns();
try
 config=jsondecode(fileread(config_path));
 assert(strcmp(config.contract,'HELIX_ISAC_STREAM_WORKER_V1'));
 root=absolute_path(config.root);assert(isfolder(root));
 ipc=fullfile(root,'ipc');assert(isfolder(ipc));
 addpath(config.production_matlab);
 assert(strcmp(sha256_file(fullfile(config.production_matlab,'helix_host_backend.m')),'7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30'));
 assert(strcmp(sha256_file(fullfile(config.production_matlab,'p0_sha256_file.m')),'537e96bac1a877d81f0e0908d280fee94739743ed722216accdbacf63f16c588'));
 assert(isscalar(config.max_jobs) && config.max_jobs==fix(config.max_jobs) && config.max_jobs>=1 && config.max_jobs<=12);
 jobs=config.expected_jobs;assert(numel(jobs)>=1 && numel(jobs)<=config.max_jobs);
 job_timeout=bounded_timeout(config,'job_timeout_seconds',30,3600);
 ack_timeout=bounded_timeout(config,'ack_timeout_seconds',30,300);
 worker_timeout=bounded_timeout(config,'worker_timeout_seconds',300,7200);
 worker_deadline=worker_started_ns+int64(worker_timeout*1e9);
 assert(numel(unique({jobs.job_id}))==numel(jobs));
 assert(numel(unique({jobs.job_path}))==numel(jobs));
 assert(numel(unique({jobs.output}))==numel(jobs));
 for k=1:numel(jobs)
  assert(jobs(k).ordinal==k-1);
  assert(strcmp(absolute_path(jobs(k).job_path),absolute_path(fullfile(ipc,sprintf('JOB_%03d.json',k-1)))));
  assert(is_inside(jobs(k).output,fullfile(root,'jobs')),'HELIX:Persistent:OutputPath','Output must be inside root/jobs.');
  assert(ischar(jobs(k).acquisition_id) && ~isempty(jobs(k).acquisition_id));
  if isfield(jobs(k),'job_sha256')
   assert(ischar(jobs(k).job_sha256) && numel(jobs(k).job_sha256)==64);
  end
 end
 atomic_put(fullfile(root,'READY_BEFORE_INIT.json'),struct('status','READY_BEFORE_INIT', ...
  'clock','java.lang.System.nanoTime; process-local only','monotonic_ns',ns_text(monotonic_ns()), ...
  'max_jobs',config.max_jobs,'expected_jobs',numel(jobs),'hardware_accessed',false));
 helix_persistent_mark('init.begin',-1);
 profiles=config.profiles;assert(numel(profiles)>=1);
 assert(numel(unique({profiles.id}))==numel(profiles));
 public_equivalence=cell(numel(profiles),1);
 for k=1:numel(profiles)
  profile=profiles(k);
  phy_path=fullfile(profile.public_dir,'public_phy.mat');ptrs_path=fullfile(profile.public_dir,'ptrs.mat');
  assert(strcmp(sha256_file(phy_path),profile.public_phy_sha256));
  assert(strcmp(sha256_file(ptrs_path),profile.ptrs_sha256));
  public=load(phy_path,'simParameters');ptrs=load(ptrs_path,'ptrsSymbols');
  assert(isfield(public,'simParameters') && isfield(ptrs,'ptrsSymbols'));
  snapshot=public_snapshot(public.simParameters);
  if k==1
   first_public=public;first_snapshot=snapshot;first_ptrs=ptrs.ptrsSymbols;q=profile.phy;
  else
   assert(isequaln(snapshot,first_snapshot),'HELIX:Persistent:PublicMismatch','Loaded simParameters differ across profiles.');
   assert(isequaln(ptrs.ptrsSymbols,first_ptrs),'HELIX:Persistent:PTRSMismatch','Loaded PTRS values differ across profiles.');
   assert(isequaln(public_snapshot(profile.phy),public_snapshot(q)),'HELIX:Persistent:PhyMismatch','PHY contracts differ across profiles.');
  end
  public_equivalence{k}=struct('id',profile.id,'public_phy',describe(phy_path),'ptrs',describe(ptrs_path), ...
   'simParameters_equal',true,'ptrsSymbols_equal',true,'phy_contract_equal',true);
 end
 % The original build_decoder struct is immutable and shared; decode_received_grid
 % still creates a fresh nrDLSCHDecoder object per packet, exactly as canonical.
 decoder=build_decoder(first_public,profiles(1).public_dir,q.modulation,q.n_re,q.code_rate_x1024);
 assert(decoder.transport_block_size==q.tbs_bits);
 assert(decoder.num_subcarriers==q.active_subcarriers && decoder.symbols_per_slot==q.symbols_per_slot);
 helix_persistent_mark('init.end',-1);
 write_events(fullfile(root,'INIT_EVENTS.json'),HELIX_PERSISTENT_EVENTS);
 atomic_put(fullfile(root,'READY.json'),struct('status','READY', ...
  'decoder_initializations',1,'public_equivalence',{public_equivalence}, ...
  'cached_profile_id',profiles(1).id,'version',version,'release',version('-release'), ...
  'events',describe(fullfile(root,'INIT_EVENTS.json')),'hardware_accessed',false));
 for k=1:numel(jobs)
  spec=jobs(k);ordinal=spec.ordinal;job_id=spec.job_id;
  await_file(spec.job_path,job_timeout,worker_deadline,'JOB',root);
  if isfield(spec,'job_sha256')
   assert(strcmp(sha256_file(spec.job_path),spec.job_sha256),'HELIX:ISAC:JobIdentity','Published job hash differs from finite schedule.');
  end
  j=jsondecode(fileread(spec.job_path));
  allowed={'contract','operation','ordinal','job_id','profile_id','public_dir','phy','inputs','output'};
  assert(isempty(setdiff(fieldnames(j),allowed)),'HELIX:Persistent:JobFields','Unexpected job fields.');
  assert(strcmp(j.contract,'HELIX_HOST_JOB_V1') && strcmp(j.operation,'decode'));
  assert(j.ordinal==ordinal && strcmp(j.job_id,job_id));
  assert(strcmp(absolute_path(j.output),absolute_path(spec.output)));
  assert(is_inside(j.output,fullfile(root,'jobs')),'HELIX:Persistent:OutputPath','Output must be inside root/jobs.');
  assert(numel(j.inputs)==1);
  profile_index=find(strcmp({profiles.id},j.profile_id));assert(numel(profile_index)==1);
  profile=profiles(profile_index);
  assert(isequaln(public_snapshot(j.phy),public_snapshot(profile.phy)));
  assert(strcmp(sha256_file(fullfile(j.public_dir,'public_phy.mat')),profile.public_phy_sha256));
  assert(strcmp(sha256_file(fullfile(j.public_dir,'ptrs.mat')),profile.ptrs_sha256));
  entry=j.inputs(1);
  assert(isempty(setdiff(fieldnames(entry),{'index','attempt_id','path','sha256'})));
  assert(isscalar(entry.index) && entry.index>=0 && entry.index==fix(entry.index));
  assert(strcmp(entry.attempt_id,spec.acquisition_id),'HELIX:ISAC:AcquisitionIdentity','Job does not belong to this acquisition.');
  assert(is_inside(entry.path,fullfile(j.output,'receiver')),'HELIX:Persistent:InputPath','Input must be inside job output/receiver.');
  assert(strcmp(sha256_file(entry.path),entry.sha256));
  assert(~isfile(fullfile(j.output,'backend_summary.json')));
  if ~isfolder(j.output),mkdir(j.output);end
  mkdir(fullfile(j.output,'channel'));mkdir(fullfile(j.output,'decoded_tbs'));
  dmrs_dir=fullfile(j.output,'dmrs');mkdir(dmrs_dir);
  dmrs_summary=fullfile(j.output,'DMRS_EXPORT.json');
  dmrs_job=struct('contract','HELIX_ISAC_DMRS_JOB_V1', ...
   'public_phy',fullfile(profile.public_dir,'public_phy.mat'), ...
   'output_dir',dmrs_dir,'output_summary',dmrs_summary, ...
   'inputs',struct('wire_index',entry.index,'acquisition_id',entry.attempt_id, ...
   'raw',entry.path,'raw_sha256',entry.sha256));
  put(fullfile(j.output,'dmrs_job.json'),dmrs_job);
  helix_isac_extract_dmrs(fullfile(j.output,'dmrs_job.json'));
  HELIX_PERSISTENT_EVENTS={};
  helix_persistent_mark('job.begin',entry.index);
  packet=struct('packet_index',entry.index,'attempt_id',entry.attempt_id,'status','error', ...
   'error','','expected_bytes',q.expected_rx_bytes,'raw_sha256',entry.sha256,'crc_pass',false);
  assert(attempt_count<config.max_jobs);
  attempt_count=attempt_count+1;
  try
   [packet,bytes,products]=decode_received_grid(packet,entry.path,decoder);
   helix_persistent_mark('save.begin',entry.index);
   packet_ok=strcmp(packet.status,'decoded') && packet.crc_pass && packet.nr_tb_crc_pass && ...
    all(packet.code_block_crc_errors==0);
   if packet_ok
    name=sprintf('Attempt_%d.tb',entry.index);target=fullfile(j.output,'decoded_tbs',name);
    write_bytes(target,bytes);
    packet.decoded_tb=struct('path',['decoded_tbs/' name],'sha256',sha256_file(target),'size_bytes',numel(bytes));
   end
   channel=sprintf('Packet_%d_channel.mat',entry.index);save(fullfile(j.output,'channel',channel),'-struct','products','-v7');
   packet.channel_product=['channel/' channel];
   helix_persistent_mark('save.end',entry.index);
  catch packet_error
   packet.status='error';packet.error=getReport(packet_error,'extended','hyperlinks','off');
  end
  items={packet};cfg=q;cfg.expected_grid_bytes=q.expected_rx_bytes;cfg.grid_scaling=q.rx_scale;
  helix_persistent_mark('summary.begin',entry.index);
  put(fullfile(j.output,'backend_summary.json'),struct('schema_version',1,'analyzer','helix_host_backend', ...
   'configuration',cfg,'packets',{items},'reference_payload_used_for_decoding',false));
  helix_persistent_mark('summary.end',entry.index);
  helix_persistent_mark('job.end',entry.index);
  events_path=fullfile(j.output,'PERSISTENT_EVENTS.json');write_events(events_path,HELIX_PERSISTENT_EVENTS);
  passed=strcmp(packet.status,'decoded') && packet.crc_pass && packet.nr_tb_crc_pass && ...
   all(packet.code_block_crc_errors==0);
  crc_gap=strcmp(packet.status,'decoded') && ~passed && ...
   (~packet.crc_pass || ~packet.nr_tb_crc_pass || any(packet.code_block_crc_errors~=0));
  if passed,status='JOB_DECODE_PASS';elseif crc_gap,status='JOB_CRC_FAIL';else,status='JOB_DECODE_FAILED';end
  done_path=fullfile(ipc,sprintf('DONE_%03d.json',ordinal));
  atomic_put(done_path,struct('status',status,'ordinal',ordinal,'job_id',job_id,'profile_id',j.profile_id, ...
   'attempt_count',attempt_count,'backend_summary',describe(fullfile(j.output,'backend_summary.json')), ...
   'events',describe(events_path),'dmrs_export',describe(dmrs_summary), ...
   'error',packet.error,'no_reference_used_for_decoding',true,'hardware_accessed',false));
  assert(passed || crc_gap,'HELIX:ISAC:DecodeFailed','Backend error; stop without advancing.');
  ack_path=fullfile(ipc,sprintf('ACK_%03d.json',ordinal));
  await_file(ack_path,ack_timeout,worker_deadline,'ACK',root);
  ack=jsondecode(fileread(ack_path));
  assert(ack.ordinal==ordinal && strcmp(ack.job_id,job_id));
  assert(strcmp(ack.done_sha256,sha256_file(done_path)),'HELIX:Persistent:AckIdentity','ACK does not bind the completed job.');
  expected_decision='ACCEPT';if crc_gap,expected_decision='RECORD_CRC_GAP';end
  assert(strcmp(ack.decision,expected_decision),'HELIX:ISAC:AckRejected','Python post-decode gate rejected this job.');
  accepted_count=accepted_count+1;
 end
 atomic_put(fullfile(root,'WORKER_EXIT.json'),struct('status','COMPLETE','exit_code',0, ...
  'attempt_count',attempt_count,'accepted_count',accepted_count,'decoder_initializations',1, ...
  'last_ordinal',ordinal,'last_job_id',job_id,'monotonic_ns',ns_text(monotonic_ns()),'hardware_accessed',false));
catch worker_error
 if ~isempty(root) && isfolder(root) && ~isfile(fullfile(root,'WORKER_EXIT.json'))
  atomic_put(fullfile(root,'WORKER_EXIT.json'),struct('status','STOP_FAILED','exit_code',1, ...
   'attempt_count',attempt_count,'accepted_count',accepted_count,'last_ordinal',ordinal,'last_job_id',job_id, ...
   'error_identifier',worker_error.identifier,'error',getReport(worker_error,'extended','hyperlinks','off'), ...
   'monotonic_ns',ns_text(monotonic_ns()),'hardware_accessed',false));
 end
 rethrow(worker_error);
end
end

function timeout=bounded_timeout(config,name,default_value,maximum)
if isfield(config,name),timeout=config.(name);else,timeout=default_value;end
assert(isscalar(timeout) && isfinite(timeout) && timeout>0 && timeout<=maximum);
end

function await_file(path,seconds,worker_deadline,kind,root)
deadline=min(monotonic_ns()+int64(seconds*1e9),worker_deadline);
while true
 abort_path=fullfile(root,'ABORT.json');
 if isfile(abort_path)
  error('HELIX:Persistent:AbortRequested','Python requested stop via %s: %s',abort_path,fileread(abort_path));
 end
 if isfile(path),break;end
 if monotonic_ns()>=deadline
  error('HELIX:Persistent:Deadline','%s file deadline expired: %s',kind,path);
 end
 pause(0.01);
end
assert(monotonic_ns()<worker_deadline,'HELIX:Persistent:WorkerDeadline','Worker finite deadline expired.');
end

function yes=is_inside(path,parent)
yes=startsWith(absolute_path(path),[absolute_path(parent) filesep]);
end

function t=monotonic_ns(),t=int64(java.lang.System.nanoTime());end
function t=ns_text(t),t=sprintf('%d',t);end

function atomic_put(path,value)
assert(~isfile(path));
temporary=[path '.tmp.' char(java.util.UUID.randomUUID())];
put(temporary,value);
[ok,message]=movefile(temporary,path);assert(ok,message);
end

function item=describe(path)
info=dir(path);assert(numel(info)==1 && ~info.isdir);
item=struct('path',absolute_path(path),'sha256',sha256_file(path),'size_bytes',info.bytes);
end

function write_events(path,events)
atomic_put(path,struct('contract','HELIX_PERF_MONOTONIC_EVENTS_V1', ...
 'clock','java.lang.System.nanoTime; process-local duration comparisons only','events',{events}));
end

function result=public_snapshot(value)
% Compare loaded public values, not MAT container bytes or object handles.
% Only public configuration properties are observed; no values are changed.
if isnumeric(value) || islogical(value) || ischar(value) || isstring(value)
 result=struct('kind','value','class',class(value),'size',size(value),'value',value);
elseif isstruct(value)
 names=sort(fieldnames(value));elements=cell(size(value));
 for k=1:numel(value)
  members=cell(numel(names),2);
  for n=1:numel(names),members{n,1}=names{n};members{n,2}=public_snapshot(value(k).(names{n}));end
  elements{k}=members;
 end
 result=struct('kind','struct','size',size(value),'elements',{elements});
elseif iscell(value)
 elements=cell(size(value));for k=1:numel(value),elements{k}=public_snapshot(value{k});end
 result=struct('kind','cell','size',size(value),'elements',{elements});
elseif isobject(value)
 names=sort(properties(value));elements=cell(size(value));
 for k=1:numel(value)
  members=cell(numel(names),2);
  for n=1:numel(names),members{n,1}=names{n};members{n,2}=public_snapshot(value(k).(names{n}));end
  elements{k}=members;
 end
 result=struct('kind','object','class',class(value),'size',size(value),'elements',{elements});
else
 error('HELIX:Persistent:PublicType','Unsupported public configuration value class %s.',class(value));
end
end

% HELIX_CANONICAL_CORE_BEGIN
function put(path,value)
assert(~isfile(path));f=fopen(path,'w');assert(f~=-1);fwrite(f,[jsonencode(value,'PrettyPrint',true),newline],'char');fclose(f);
end
function write_bytes(path,bytes)
assert(~isfile(path));f=fopen(path,'w');assert(f~=-1);fwrite(f,bytes,'uint8');fclose(f);
end
function v=normalize_modulation(v),v=upper(char(string(v)));end
function p=absolute_path(p),p=char(java.io.File(p).getCanonicalPath());end
function h=sha256_file(p),h=p0_sha256_file(p);end

function decoder = build_decoder( ...
    tx_info, matlab_root, modulation, n_re, code_rate_x1024)
if ~isfield(tx_info, 'simParameters')
    error('HELIX:Split7_2x:InvalidReference', ...
        'TX MAT lacks simParameters or trBlk.');
end
sim_parameters = tx_info.simParameters;
required = {'Carrier', 'PDSCH', 'PDSCHExtension'};
for idx = 1:numel(required)
    if ~isfield(sim_parameters, required{idx})
        error('HELIX:Split7_2x:InvalidReference', ...
            'TX MAT lacks simParameters.%s.', required{idx});
    end
end
carrier = sim_parameters.Carrier;
pdsch = sim_parameters.PDSCH;
extension = sim_parameters.PDSCHExtension;
reference_modulation = normalize_modulation(pdsch.Modulation);
reference_n_re = numel(pdsch.PRBSet);
reference_rate = round(double(extension.TargetCodeRate) * 1024);
if ~strcmp(reference_modulation, modulation) || ...
        reference_n_re ~= n_re || reference_rate ~= code_rate_x1024
    error('HELIX:Split7_2x:ReferenceSignature', ...
        ['TX MAT signature %s/n_re%d/r%d does not match manifest ' ...
         '%s/n_re%d/r%d.'], reference_modulation, reference_n_re, ...
        reference_rate, modulation, n_re, code_rate_x1024);
end

[pdsch_indices, pdsch_indices_info] = nrPDSCHIndices(carrier, pdsch);
dmrs_symbols = nrPDSCHDMRS(carrier, pdsch);
dmrs_indices = nrPDSCHDMRSIndices(carrier, pdsch);
ptrs_indices = nrPDSCHPTRSIndices(carrier, pdsch);
ptrs_reference_path = fullfile(matlab_root, 'ptrs.mat');
if ~isfile(ptrs_reference_path)
    error('HELIX:Split7_2x:PTRSReference', ...
        'Fixed HELIX PTRS reference is missing: %s', ptrs_reference_path);
end
ptrs_data = load(ptrs_reference_path, 'ptrsSymbols');
if ~isfield(ptrs_data, 'ptrsSymbols') || ...
        numel(ptrs_data.ptrsSymbols) < numel(ptrs_indices)
    error('HELIX:Split7_2x:PTRSReference', ...
        'Fixed HELIX PTRS reference is too short for this profile.');
end

transport_block_size = nrTBS( ...
    pdsch.Modulation, pdsch.NumLayers, numel(pdsch.PRBSet), ...
    pdsch_indices_info.NREPerPRB, extension.TargetCodeRate, ...
    extension.XOverhead);
decoder = struct;
decoder.carrier = carrier;
decoder.pdsch = pdsch;
decoder.extension = extension;
decoder.transport_block_size = transport_block_size;
decoder.pdsch_indices = pdsch_indices;
decoder.pdsch_indices_info = pdsch_indices_info;
decoder.dmrs_symbols = dmrs_symbols;
decoder.dmrs_indices = dmrs_indices;
decoder.ptrs_symbols = ptrs_data.ptrsSymbols(:);
decoder.ptrs_indices = ptrs_indices;
decoder.ptrs_reference_path = absolute_path(ptrs_reference_path);
decoder.ptrs_reference_sha256 = sha256_file(ptrs_reference_path);
decoder.num_subcarriers = double(carrier.NSizeGrid) * 12;
decoder.symbols_per_slot = double(carrier.SymbolsPerSlot);
decoder.grid_scaling = 2^10;
decoder.maximum_ldpc_iterations = 10;
end

function [packet,bytes,products]=decode_received_grid(packet,packet_path,decoder)
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('unpack.begin',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
file_info = dir(packet_path);
if isempty(file_info)
    error('Packet file does not exist: %s', packet_path);
end
packet.bytes = file_info.bytes;
if packet.bytes ~= packet.expected_bytes
    error('Expected %d grid bytes, but packet has %d.', ...
        packet.expected_bytes, packet.bytes);
end
packet.raw_sha256 = sha256_file(packet_path);

file_id = fopen(packet_path, 'rb', 'ieee-le');
if file_id == -1
    error('Could not open packet file: %s', packet_path);
end
cleanup = onCleanup(@() fclose(file_id));
raw = double(fread(file_id, Inf, '*int16'));
clear cleanup
if mod(numel(raw), 4) ~= 0
    error('Grid int16 count %d is not a multiple of four.', numel(raw));
end
packed = reshape(raw, 4, []);
i_samples = packed(1:2, :);
q_samples = packed(3:4, :);
iq_samples = complex(i_samples(:), q_samples(:));
packet.complex_samples = numel(iq_samples);
expected_complex_samples = decoder.num_subcarriers * ...
    decoder.symbols_per_slot;
if packet.complex_samples ~= expected_complex_samples
    error('Expected %d complex grid samples, received %d.', ...
        expected_complex_samples, packet.complex_samples);
end
rx_grid = reshape(iq_samples ./ decoder.grid_scaling, ...
    decoder.num_subcarriers, decoder.symbols_per_slot);
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('unpack.end',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END

% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('ce_eq_ptrs.begin',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
[est_channel_grid, noise_variance] = nrChannelEstimate( ...
    decoder.carrier, rx_grid, decoder.dmrs_indices, ...
    decoder.dmrs_symbols, 'CDMLengths', ...
    decoder.pdsch.DMRS.CDMLengths);
[pdsch_rx, pdsch_hest] = nrExtractResources( ...
    decoder.pdsch_indices, rx_grid, est_channel_grid);
[pdsch_eq, csi] = nrEqualizeMMSE( ...
    pdsch_rx, pdsch_hest, noise_variance);

cpe_radians = [];
if ~isempty(decoder.ptrs_indices)
    temp_grid = nrResourceGrid( ...
        decoder.carrier, decoder.pdsch.NumLayers);
    [ptrs_rx, ptrs_hest, ~, ~, ~, ptrs_layer_indices] = ...
        nrExtractResources(decoder.ptrs_indices, rx_grid, ...
        est_channel_grid, temp_grid);
    ptrs_eq = nrEqualizeMMSE(ptrs_rx, ptrs_hest, noise_variance);
    temp_grid(ptrs_layer_indices) = ptrs_eq;
    cpe_estimate = nrChannelEstimate( ...
        temp_grid, decoder.ptrs_indices, ...
        decoder.ptrs_symbols(1:numel(decoder.ptrs_indices)));
    cpe_radians = angle(sum(cpe_estimate, [1 3 4]));
    temp_grid(decoder.pdsch_indices) = pdsch_eq;
    ptrs_symbol_set = decoder.pdsch_indices_info.PTRSSymbolSet;
    if ~isempty(ptrs_symbol_set)
        symbol_locations = ptrs_symbol_set(1) + 1:ptrs_symbol_set(end) + 1;
        temp_grid(:, symbol_locations, :) = ...
            temp_grid(:, symbol_locations, :) .* ...
            exp(-1i * cpe_radians(symbol_locations));
    end
    pdsch_eq = temp_grid(decoder.pdsch_indices);
end
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('ce_eq_ptrs.end',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END

% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('demap.begin',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
[dlsch_llrs, rx_symbols] = nrPDSCHDecode( ...
    decoder.carrier, decoder.pdsch, pdsch_eq, noise_variance);
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('demap.end',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('ldpc_highlevel.begin',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
decode_dlsch = nrDLSCHDecoder;
decode_dlsch.TargetCodeRate = decoder.extension.TargetCodeRate;
decode_dlsch.LDPCDecodingAlgorithm = 'Normalized min-sum';
decode_dlsch.MaximumLDPCIterationCount = ...
    decoder.maximum_ldpc_iterations;
decode_dlsch.TransportBlockLength = decoder.transport_block_size;
[decoded_bits, block_error] = decode_dlsch( ...
    dlsch_llrs, decoder.pdsch.Modulation, ...
    decoder.pdsch.NumLayers, 0);
if iscell(decoded_bits)
    if numel(decoded_bits) ~= 1
        error('Expected one codeword, decoded %d.', numel(decoded_bits));
    end
    decoded_bits = decoded_bits{1};
end
decoded_bits = double(decoded_bits(:));
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('ldpc_highlevel.end',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END

% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('ldpc_crosscheck.begin',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
assert(numel(decoded_bits)==decoder.transport_block_size);
llrs=dlsch_llrs;
if iscell(llrs), assert(numel(llrs)==1);llrs=llrs{1};end
info=nrDLSCHInfo(decoder.transport_block_size,decoder.extension.TargetCodeRate);
recovered=nrRateRecoverLDPC(llrs,decoder.transport_block_size, ...
    decoder.extension.TargetCodeRate,0,decoder.pdsch.Modulation, ...
    decoder.pdsch.NumLayers,info.C,decode_dlsch.LimitedBufferSize);
[cbs,iterations,parity]=nrLDPCDecode(double(recovered),info.BGN, ...
    decoder.maximum_ldpc_iterations,'Algorithm',decode_dlsch.LDPCDecodingAlgorithm, ...
    'ScalingFactor',decode_dlsch.ScalingFactor,'Offset',decode_dlsch.Offset);
[desegmented,cb_errors]=nrCodeBlockDesegmentLDPC(cbs,info.BGN, ...
    decoder.transport_block_size+info.L);
[low_bits,tb_error]=nrCRCDecode(desegmented,info.CRC);
assert(isequal(decoded_bits,double(low_bits(:))));
assert(logical(block_error)==any(tb_error~=0));
assert(numel(cb_errors)==info.C);
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('ldpc_crosscheck.end',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('metrics.begin',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
packet.status='decoded';packet.decoded_bits=numel(decoded_bits);
packet.code_block_crc_errors=double(cb_errors(:).');
packet.nr_tb_crc_remainder=double(tb_error);
packet.nr_tb_crc_pass=~any(tb_error~=0);
packet.decoder_crc_error=any(logical(block_error(:)));
packet.crc_pass=~packet.decoder_crc_error && all(cb_errors==0);
packet.ldpc_iterations=double(iterations(:).');
packet.final_parity_check_errors=sum(parity(:)~=0);
packet.ber=[]; % Evaluator selects a per-chunk reference AFTER decoding.
bytes=uint8(bit2int(decoded_bits,8,true));bytes=bytes(:);
assert(numel(bytes)==decoder.transport_block_size/8);
products=struct('schema_version',1,'packet_index',packet.packet_index, ...
 'estChannelGrid',est_channel_grid,'noiseVariance',noise_variance, ...
 'snrDbUnitSignalAssumption',-10*log10(max(real(noise_variance),realmin)), ...
 'cpeRadians',cpe_radians,'equalizedPDSCH',pdsch_eq,'csi',csi,'rxSymbols',{rx_symbols});
packet.snr_db_unit_signal_assumption=products.snrDbUnitSignalAssumption;
packet.dmrs_correlation=abs(sum(rx_grid(decoder.dmrs_indices).*conj(decoder.dmrs_symbols)))/ ...
 sqrt(sum(abs(rx_grid(decoder.dmrs_indices)).^2)*sum(abs(decoder.dmrs_symbols).^2));
% Decision-directed EVM: reference points reconstructed from decoded hard decisions.
% This is not the historical known-TX EVM definition.
hard=nrSymbolDemodulate(pdsch_eq,decoder.pdsch.Modulation,'DecisionType','hard');
ideal=nrSymbolModulate(hard,decoder.pdsch.Modulation);
packet.evm_rms_percent=100*sqrt(mean(abs(pdsch_eq-ideal).^2)/mean(abs(ideal).^2));
packet.evm_stage='MMSE+PTRS equalized PDSCH, decision-directed RMS';
% HELIX_PERSISTENT_PROBE_BEGIN
helix_persistent_mark('metrics.end',packet.packet_index);
% HELIX_PERSISTENT_PROBE_END
end


% HELIX_CANONICAL_CORE_END
