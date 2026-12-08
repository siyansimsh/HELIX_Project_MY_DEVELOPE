function prepare_study
W=fileparts(mfilename('fullpath'));cd(W);
R='/home/lab609/HELIX_Project_My_Develope'; prod=fullfile(R,'matlab');addpath(prod);
addpath(fullfile(R,'research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/candidate_001'));
assert(strcmp(p0_sha256_file(which('qam16_candidate_backend')),'e61af91483f6f7fb68c735c7ef9066c0b17c111c6e249420096179ce75cf07a0'));
assert(strcmp(p0_sha256_file(which('helix_host_backend')),'7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30'));
qam16_candidate_backend('resolve.json');qam16_candidate_backend('prepare16.json');
qdir=fullfile(R,'HELIX_REALTIME_SISO_ISAC/results/camera_encode_001/plan/profile');q=load(fullfile(qdir,'public_phy.mat')).simParameters;
s=load(fullfile(W,'profile16/public_phy.mat')).simParameters;
cq=q.Carrier;dq=q.PDSCH;c=s.Carrier;d=s.PDSCH;
[ind,info]=nrPDSCHIndices(c,d); [indq,iq]=nrPDSCHIndices(cq,dq);
di=nrPDSCHDMRSIndices(c,d);pi=nrPDSCHPTRSIndices(c,d);qp=load(fullfile(qdir,'ptrs.mat'));sp=load(fullfile(W,'profile16/ptrs.mat'));
m=struct('version',version,'G',info.G,'QPSK_G',iq.G,'nre_per_prb',info.NREPerPRB,'NID',d.NID,'RNTI',d.RNTI,'xoh',s.PDSCHExtension.XOverhead,'tcr',s.PDSCHExtension.TargetCodeRate,'dmrs_count',numel(di),'ptrs_count',numel(pi),'data_count',numel(ind),'same_data_re',isequal(ind,indq),'same_dmrs_re',isequal(di,nrPDSCHDMRSIndices(cq,dq)),'same_dmrs',isequal(nrPDSCHDMRS(c,d),nrPDSCHDMRS(cq,dq)),'same_ptrs_re',isequal(pi,nrPDSCHPTRSIndices(cq,dq)),'same_ptrs_reference',isequal(qp.ptrsSymbols,sp.ptrsSymbols),'dmrs_type',d.DMRS.DMRSConfigurationType,'dmrs_add_pos',d.DMRS.DMRSAdditionalPosition,'ptrs_timedensity',d.PTRS.TimeDensity,'ptrs_freqdensity',d.PTRS.FrequencyDensity);
m.TBS=nrTBS(d.Modulation,d.NumLayers,numel(d.PRBSet),info.NREPerPRB,s.PDSCHExtension.TargetCodeRate,s.PDSCHExtension.XOverhead);
m.QPSK_TBS=nrTBS(dq.Modulation,dq.NumLayers,numel(dq.PRBSet),iq.NREPerPRB,q.PDSCHExtension.TargetCodeRate,q.PDSCHExtension.XOverhead);
sch=nrDLSCHInfo(m.TBS,s.PDSCHExtension.TargetCodeRate);m.C=sch.C;m.data_indices=reshape(find(ismember((1:1740*14)',ind)),[],1);
save(fullfile(W,'indices.mat'),'ind','indq','di','pi','-v7');
m=rmfield(m,'data_indices'); f=fopen(fullfile(W,'phy.json'),'w');fwrite(f,jsonencode(m,'PrettyPrint',true),'char');fclose(f);disp(m);
end
