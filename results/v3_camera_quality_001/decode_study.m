function decode_study
W=fileparts(mfilename('fullpath'));
addpath('/home/lab609/HELIX_Project_My_Develope/matlab');
assert(strcmp(p0_sha256_file(which('helix_host_backend')),'7b717c8a8dc474398f18216d26f04e529a5fe3cb1d55cd7452d7c9278e014e30'));
groups=jsondecode(fileread(fullfile(W,'order.json')));
for i=1:numel(groups)
 tag=groups{i}; d=fullfile(W,tag);
 if isfile(fullfile(d,'elapsed.txt')), continue; end
 t=tic; helix_host_backend(fullfile(d,'job.json')); secs=toc(t);
 f=fopen(fullfile(d,'elapsed.txt'),'w');fprintf(f,'%.9f\n',secs);fclose(f);
 disp([tag ' ' num2str(secs) ' seconds']);drawnow;
end
end
