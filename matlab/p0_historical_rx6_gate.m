function report = p0_historical_rx6_gate(profile_path, output_report)
%P0_HISTORICAL_RX6_GATE Prove the frozen RX6 decode chain on pinned data.
%
% One MATLAB process decodes the profile-pinned, 2,904-byte historical
% strict-pass capture.  The gate requires K=7744, C=3, all code-block CRCs
% clear, NR TB CRC-24A clear, 21,504 decoded bits and 2,688 bytes exactly
% equal to the canonical MAT transport block.  OUTPUT_REPORT is finalized by
% an atomic rename and is never overwritten.

arguments
    profile_path (1, 1) string
    output_report (1, 1) string
end

matlab_root = string(fileparts(mfilename('fullpath')));
repo_root = string(fileparts(matlab_root));
profile_path = resolve_input_path(profile_path, repo_root);
output_report = resolve_output_path(output_report, repo_root);
if isfile(output_report)
    error('HELIX:P0Historical:RefuseOverwrite', ...
        'Refusing to overwrite historical gate report: %s', output_report);
end

profile = jsondecode(fileread(profile_path));
[batch, decoded_tbs] = p0_decode_rx6_batch( ...
    profile_path, "", "", 'Mode', 'historical');
if numel(batch.records) ~= 1 || numel(decoded_tbs) ~= 1
    error('HELIX:P0Historical:BatchShape', ...
        'Historical RX6 batch must contain exactly one capture.');
end
record = batch.records(1);
decoded_bytes = uint8(decoded_tbs{1}(:));

canonical_mat = resolve_profile_source( ...
    profile.canonical.mat_path, profile_path, repo_root);
reference = load(canonical_mat, 'trBlk');
if ~isfield(reference, 'trBlk')
    error('HELIX:P0Historical:CanonicalVariable', ...
        'Canonical MAT lacks trBlk.');
end
reference_bits = uint8(reference.trBlk(:));
reference_bytes = uint8(bit2int( ...
    reshape(reference_bits, 8, []), 8, true));
reference_bytes = reference_bytes(:);

expected_capture_bytes = double(profile.historical_rx6.capture_size_bytes);
expected_tb_bits = double(profile.historical_rx6.decoded_tb_bits);
expected_tb_bytes = double(profile.historical_rx6.decoded_tb_bytes);
expected_tb_sha256 = string(profile.historical_rx6.canonical_tb_sha256);

checks = struct;
checks.capture_size_2904 = record.capture_size_bytes == 2904 && ...
    record.capture_size_bytes == expected_capture_bytes;
checks.ldpc_k_7744 = batch.decoder_dimensions.ldpc_k == 7744;
checks.code_blocks_3 = batch.decoder_dimensions.code_blocks == 3;
checks.code_block_crc_all_pass = ...
    all(record.code_block_crc_errors == 0);
checks.transport_block_crc_pass = record.transport_block_crc_pass && ...
    record.transport_block_crc_remainder == 0;
checks.decoded_21504_bits = record.decoded_tb_bits == 21504 && ...
    record.decoded_tb_bits == expected_tb_bits;
checks.decoded_2688_bytes = record.decoded_tb_bytes == 2688 && ...
    record.decoded_tb_bytes == expected_tb_bytes;
checks.canonical_bits_exact = isequal( ...
    decoded_bytes_to_bits(decoded_bytes), reference_bits);
checks.canonical_bytes_exact = isequal(decoded_bytes, reference_bytes);
checks.canonical_tb_sha256 = strcmpi( ...
    string(record.decoded_tb_sha256), expected_tb_sha256) && ...
    strcmpi(p0_sha256_bytes(reference_bytes), expected_tb_sha256);

check_values = struct2cell(checks);
if ~all(cellfun(@(x) islogical(x) && isscalar(x) && x, check_values))
    error('HELIX:P0Historical:GateFailed', ...
        'Historical RX6 canonical decode gate failed.');
end

report = struct;
report.schema_version = 1;
report.gate = 'HELIX_P0_HISTORICAL_RX6_DECODE';
report.status = 'PASS';
report.profile = struct( ...
    'path', portable_source_path(profile_path, repo_root), ...
    'sha256', char(p0_sha256_file(profile_path)));
report.canonical_mat = batch.canonical_mat;
report.capture = struct( ...
    'path', portable_source_path(string(record.capture_path), repo_root), ...
    'sha256', record.capture_sha256, ...
    'size_bytes', record.capture_size_bytes);
report.decoder_dimensions = batch.decoder_dimensions;
report.decode = struct( ...
    'uint16_words', record.uint16_words, ...
    'encoded_bits', record.encoded_bits, ...
    'code_block_crc_errors', record.code_block_crc_errors, ...
    'transport_block_crc_remainder', ...
        record.transport_block_crc_remainder, ...
    'decoded_tb_bits', record.decoded_tb_bits, ...
    'decoded_tb_bytes', record.decoded_tb_bytes, ...
    'decoded_tb_sha256', record.decoded_tb_sha256, ...
    'byte_bit_order', 'bit7_to_bit0_MSB_first');
report.checks = checks;
atomic_write_json(output_report, report);

fprintf('HELIX P0 historical RX6 gate PASS\n');
fprintf('  Capture: %s\n', record.capture_path);
fprintf('  Decoded TB SHA-256: %s\n', record.decoded_tb_sha256);
fprintf('  Report: %s\n', output_report);
end

function bits = decoded_bytes_to_bits(bytes)
bits = uint8(int2bit(uint8(bytes(:)), 8, true));
bits = bits(:);
end

function digest = p0_sha256_bytes(bytes)
message_digest = java.security.MessageDigest.getInstance('SHA-256');
raw_digest = typecast(message_digest.digest(typecast(uint8(bytes(:)), 'int8')), 'uint8');
digest = lower(string(reshape(dec2hex(raw_digest, 2).', 1, [])));
end

function atomic_write_json(path, value)
parent = string(fileparts(path));
if ~isfolder(parent)
    [made, message] = mkdir(parent);
    if ~made
        error('HELIX:P0Historical:OutputDirectory', ...
            'Could not create %s: %s', parent, message);
    end
end
temporary = string(tempname(parent));
temporary_cleanup = onCleanup(@() delete_if_file(temporary));
file_id = fopen(temporary, 'wt');
if file_id == -1
    error('HELIX:P0Historical:OpenFailed', ...
        'Could not create temporary report below %s.', parent);
end
file_cleanup = onCleanup(@() fclose(file_id));
payload = [jsonencode(value, 'PrettyPrint', true), newline];
written = fwrite(file_id, payload, 'char');
if written ~= strlength(string(payload))
    error('HELIX:P0Historical:WriteFailed', ...
        'Short JSON write for %s.', path);
end
clear file_cleanup
[moved, message] = movefile(temporary, path);
if ~moved
    error('HELIX:P0Historical:AtomicRename', ...
        'Could not finalize %s: %s', path, message);
end
clear temporary_cleanup
end

function path = resolve_input_path(path, repo_root)
if ~is_absolute_path(path)
    repo_candidate = fullfile(repo_root, path);
    if isfile(repo_candidate)
        path = repo_candidate;
    else
        path = fullfile(string(pwd), path);
    end
end
if ~isfile(path)
    error('HELIX:P0Historical:MissingProfile', ...
        'Profile does not exist: %s', path);
end
end

function path = resolve_output_path(path, repo_root)
if ~is_absolute_path(path)
    path = fullfile(repo_root, path);
end
end

function path = resolve_profile_source(value, profile_path, repo_root)
path = string(value);
if is_absolute_path(path)
    return
end
repo_candidate = fullfile(repo_root, path);
profile_candidate = fullfile(string(fileparts(profile_path)), path);
if isfile(repo_candidate)
    path = repo_candidate;
elseif isfile(profile_candidate)
    path = profile_candidate;
else
    path = repo_candidate;
end
end

function tf = is_absolute_path(path)
tf = startsWith(path, filesep) || ...
    ~isempty(regexp(char(path), '^[A-Za-z]:[\\/]', 'once'));
end

function path = portable_source_path(path, repo_root)
path = string(path);
repo_prefix = repo_root + filesep;
if startsWith(path, repo_prefix)
    path = extractAfter(path, strlength(repo_prefix));
end
path = char(replace(path, '\', '/'));
end

function delete_if_file(path)
if isfile(path)
    delete(path);
end
end
