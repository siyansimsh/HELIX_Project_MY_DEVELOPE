function ring_worker(root,wrapper,production)
% One warm MATLAB process. A slot may be reused only after release for its generation.
addpath(production); addpath(wrapper);
publish(fullfile(root,'READY.json'),struct('status','READY'));
generation=0;
while true
    if isfile(fullfile(root,'END.json')), return; end
    slot=mod(generation,2);
    request=fullfile(root,sprintf('REQUEST_%d.json',slot));
    if ~isfile(request), pause(.025); continue; end
    job=jsondecode(fileread(request));
    if job.generation<generation, pause(.025); continue; end
    assert(job.generation==generation && job.slot==slot);
    config=fullfile(root,sprintf('generation_%08d',generation),'WORKER_CONFIG.json');
    assert(strcmp(job.config.path,config) && strcmp(p0_sha256_file(config),job.config.sha256));
    helix_realtime_encode_worker(config);
    exit_path=fullfile(fileparts(config),'WORKER_EXIT.json');
    publish(fullfile(root,sprintf('RELEASE_%d.json',slot)),struct('generation',generation, ...
        'slot',slot,'config_sha256',job.config.sha256,'exit_sha256',p0_sha256_file(exit_path)));
    generation=generation+1;
end
end
function publish(path,data)
tmp=[path '.tmp']; f=fopen(tmp,'w'); assert(f>=0);
fwrite(f,jsonencode(data),'char'); assert(fclose(f)==0); [ok,msg]=movefile(tmp,path,'f'); assert(ok,msg);
end
