function digest = p0_sha256_file(path)
%P0_SHA256_FILE Return the lowercase SHA-256 digest of an immutable file.

% This helper intentionally hashes raw bytes.  It is shared by the frozen
% P0 prepare and RX6 decode gates so that neither path depends on shell
% quoting or text-mode newline conversion.

arguments
    path (1, 1) string
end

if ~isfile(path)
    error('HELIX:P0:MissingFile', 'File does not exist: %s', path);
end

file_id = fopen(path, 'rb');
if file_id == -1
    error('HELIX:P0:OpenFailed', 'Could not open file: %s', path);
end
cleanup = onCleanup(@() fclose(file_id));
bytes = fread(file_id, Inf, '*uint8');
clear cleanup

message_digest = java.security.MessageDigest.getInstance('SHA-256');
raw_digest = typecast(message_digest.digest(typecast(bytes(:), 'int8')), 'uint8');
digest = lower(string(reshape(dec2hex(raw_digest, 2).', 1, [])));
end
