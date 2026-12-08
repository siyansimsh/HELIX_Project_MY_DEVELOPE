function extra_study
W=fileparts(mfilename('fullpath'));addpath('/home/lab609/HELIX_Project_My_Develope/matlab');
addpath('/home/lab609/HELIX_Project_My_Develope/research/HELIX_MP4_THREE_CHUNK_AV_HOST_INTEGRATION_001/qam16/candidate_001');
G=jsondecode(fileread(fullfile(W,'order_extra.json')));
for i=1:numel(G)
 d=fullfile(W,G{i});t=tic;helix_host_backend(fullfile(d,'job.json'));s=toc(t);write_s(d,s);
 disp([G{i} ' ' num2str(s)]);
end
B=jsondecode(fileread(fullfile(W,'enctests.json')));
for i=1:numel(B)
 d=fullfile(W,B(i).name);j=fullfile(d,'job.json'); t=tic;
 if strcmp(B(i).mod,'Q'),helix_host_backend(j);else,qam16_candidate_backend(j);end
 write_s(d,toc(t));
end
end
function write_s(d,s)
 f=fopen(fullfile(d,'elapsed.txt'),'w');fprintf(f,'%.9f\n',s);fclose(f);
end
