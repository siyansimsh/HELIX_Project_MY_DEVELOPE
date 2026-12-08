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
    exited=jsondecode(fileread(exit_path));
    release=struct('generation',generation,'slot',slot,'config_sha256',job.config.sha256, ...
        'exit_sha256',p0_sha256_file(exit_path),'accepted_count',exited.accepted_count);
    % The two slot summaries are for archive readers. Only this worker owns the
    % fresh generation directory; its immutable record is the Host handoff.
    publish(fullfile(root,sprintf('RELEASE_%d.json',slot)),release);
    publish(fullfile(fileparts(config),'WORKER_RELEASE.json'),release,true);
    generation=generation+1;
end
end
function publish(path,data,immutable)
tmp=[path '.tmp']; payload=jsonencode(data);
source=java.io.File(tmp); target=java.io.File(path);
if nargin==3 && immutable
    % Claim the staging name exclusively before checking the final name. A
    % duplicate publisher can never replace a completed generation receipt.
    assert(source.createNewFile(),'generation release staging file already exists');
    if target.exists()
        assert(source.delete());
        error('generation release already published: %s',path);
    end
end
f=fopen(tmp,'w'); assert(f>=0);
count=fwrite(f,payload,'char'); assert(fclose(f)==0 && count==numel(payload));
% Linux NIO uses same-filesystem rename. Fail if atomic move is unsupported.
options=javaArray('java.nio.file.CopyOption',1);
options(1)=java.nio.file.StandardCopyOption.ATOMIC_MOVE;
java.nio.file.Files.move(source.toPath(),target.toPath(),options);
end
