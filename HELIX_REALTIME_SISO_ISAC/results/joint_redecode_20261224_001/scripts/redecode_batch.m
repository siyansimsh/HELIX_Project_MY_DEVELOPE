function redecode_batch(jobs_json, out_json)
% Decode every job of JOBS.json in this one MATLAB process with the unchanged matlab/helix_host_backend.m
% (the rolling worker's decode functions without its timing probes). Records wall time per call (tic/toc),
% which includes helix_host_backend's own load of public_phy.mat and build_decoder for every call.
assert(~isfile(out_json));
J = jsondecode(fileread(jobs_json)); jobs = J.jobs;
rows = cell(numel(jobs), 1);
for k = 1:numel(jobs)
    t = tic; err = '';
    try
        helix_host_backend(jobs(k).job);
    catch ex
        err = ex.message;
    end
    rows{k} = struct('name', jobs(k).name, 'seconds', toc(t), 'error', err);
end
f = fopen(out_json, 'w'); fwrite(f, jsonencode(struct('rows', {rows}))); fclose(f);
end
