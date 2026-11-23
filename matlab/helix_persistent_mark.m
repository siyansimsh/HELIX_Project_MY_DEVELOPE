function helix_persistent_mark(label, chunk_index)
% Timing only. The generated DSP core has no algorithm/settings edits.
global HELIX_PERSISTENT_EVENTS
HELIX_PERSISTENT_EVENTS{end+1}=struct('label',label,'chunk_index',chunk_index, ...
    'monotonic_ns',sprintf('%d',int64(java.lang.System.nanoTime())));
end
