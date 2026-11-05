function helix_qam16_profile_generate(job_path)
% Only explicit pinned 16QAM resolve/prepare. Never decode, radio or live sync.
j=jsondecode(fileread(job_path));
assert(strcmp(j.contract,'HELIX_QAM16_GENERATION_JOB_V1'));
assert(strcmp(j.profile_id,'HELIX_RX72X_16QAM_GRID_GAIN_V1'));
assert(~j.execution_authorized && ~j.live_ready);
check_sources(j.source_identities); check_file(j.generator); check_file(j.backend_job);
assert(strcmp(j.generator.sha256,'e61af91483f6f7fb68c735c7ef9066c0b17c111c6e249420096179ce75cf07a0'));
assert(strcmp(j.source_identities.canonical_backend.sha256,'7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30'));
b=jsondecode(fileread(j.backend_job.path));
assert(strcmp(b.contract,'HELIX_HOST_JOB_V1'));
assert(any(strcmp(b.operation,{'resolve','prepare'})));
addpath(fileparts(j.generator.path),'-begin');
assert(strcmp(which('qam16_candidate_backend'),j.generator.path));
if strcmp(b.operation,'resolve')
 assert(strcmp(b.modulation,'16QAM') && b.n_re==145 && b.scs==30 && b.rate==490);
 assert(strcmp(b.tx_split,'SPLIT7_2x') && strcmp(b.rx_split,'SPLIT7_2x'));
 assert(strcmp(b.template_mat,j.source_identities.template.path));
 assert(strcmp(b.public_source_mat,j.source_identities.template.path));
 assert(~isempty(b.golden_grid_text) && strcmp(b.golden_grid_text,j.source_identities.golden_grid_text.path));
 qam16_candidate_backend(j.backend_job.path); % Mandatory original exact text gate remains.
 p=load(fullfile(b.output,'public_phy.mat'),'simParameters');p=p.simParameters;
 [ind,info]=nrPDSCHIndices(p.Carrier,p.PDSCH);
 e=p.PDSCHExtension;d=p.PDSCH;
 tbs=nrTBS(d.Modulation,d.NumLayers,numel(d.PRBSet),info.NREPerPRB,e.TargetCodeRate,e.XOverhead);
 sch=nrDLSCHInfo(tbs,e.TargetCodeRate);
 assert(tbs==43032 && info.G==87468 && sch.BGN==1 && sch.C==6 && sch.K==7744 && sch.Zc==352);
 result=struct('method','MATLAB nrPDSCHIndices / nrTBS / nrDLSCHInfo from this fresh public PHY', ...
  'matlab_version',version,'tbs_bits',tbs,'tbs_bytes',tbs/8,'G',info.G, ...
  'BGN',sch.BGN,'C',sch.C,'K',sch.K,'Zc',sch.Zc,'N',sch.N,'F',sch.F, ...
  'L',sch.L,'Lcb',sch.Lcb,'CRC',sch.CRC,'pdsch_re_count',numel(ind),'nre_per_prb',info.NREPerPRB, ...
  'xoverhead',e.XOverhead,'rv',0,'application_header_bytes',64,'application_payload_capacity',tbs/8-64, ...
  'decoder_method','Normalized min-sum','maximum_ldpc_iterations',10, ...
  'production_catalog_gate','BLOCKED_UNCHANGED','ssb_sync10392','UNQUALIFIED','rf_executed',false);
 target=fullfile(b.output,'DERIVATION.json');assert(~isfile(target));
 f=fopen(target,'w');assert(f~=-1);cleanup=onCleanup(@()fclose(f));
 fwrite(f,[jsonencode(result,'PrettyPrint',true),newline],'char');clear cleanup;
else
 check_file(j.profile_contract);
 c=jsondecode(fileread(j.profile_contract.path));
 assert(strcmp(c.contract,'HELIX_RX72X_16QAM_PROFILE_CONTRACT_V1'));
 assert(strcmp(c.profile_id,j.profile_id) && ~c.execution_authorized && ~c.capability.live_ready);
 assert(c.phy.tbs_bytes==5379 && c.phy.profile_grid_gain==sqrt(5)/3);
 assert(strcmp(b.profile_dir,fileparts(j.profile_contract.path)));
 names=fieldnames(c.artifacts);for n=1:numel(names),check_file(c.artifacts.(names{n}));end
 qam16_candidate_backend(j.backend_job.path);
end
check_sources(j.source_identities);check_file(j.generator);
fprintf('Explicit 16QAM %s complete; canonical/live/synchronization qualification unchanged.\n',b.operation);
end

function check_sources(s)
names=fieldnames(s);for n=1:numel(names),check_file(s.(names{n}));end
end

function check_file(d)
assert(isfile(d.path));info=dir(d.path);assert(info.bytes==d.size_bytes);
assert(strcmp(p0_sha256_file(d.path),d.sha256));
end
