function [report, decoded_tbs] = p0_decode_rx6_batch( ...
    profile_path, capture_dir, output_dir, varargin)
%P0_DECODE_RX6_BATCH Decode the frozen RX6 P0 capture set in one process.
%
% Live use (after separately authorized RF capture):
%
%   p0_decode_rx6_batch(PROFILE, CAPTURE_DIR, OUTPUT_DIR)
%
% CAPTURE_DIR must contain exactly the fixed P0 names Priming.bin and
% Packet_0.bin ... Packet_4.bin.  OUTPUT_DIR must not already exist.  Valid
% NR-TB captures are written with the same names and decode_batch.json is
% emitted beside them.  Protocol identity/classification remains the job of
% the frozen P0 validator; this function only performs the RX6 code-block
% desegmentation and NR TB CRC layer.
%
% Historical gate use is intentionally narrow:
%
%   [REPORT,TBS] = p0_decode_rx6_batch(PROFILE,"","", ...
%       'Mode','historical')
%
% It decodes the single capture pinned by profile.historical_rx6 without
% writing decoded data.  p0_historical_rx6_gate performs the exact canonical
% comparison and atomically writes the gate report.
%
% Transition diagnostic use is also fixed rather than general-purpose:
%
%   p0_decode_rx6_batch(PROFILE,CAPTURE_DIR,OUTPUT_DIR, ...
%       'Mode','transition-diagnostic')
%
% It decodes Priming.bin, Transition.bin, and Packet_0.bin ... Packet_4.bin
% in one MATLAB process.  Priming and Transition NR-CRC failures are
% diagnostic; the five measured packets remain the only strict decode gate.
% Protocol identity and assembler exclusion are enforced by the independent
% host-side transition diagnostic gate.

parser = inputParser;
parser.FunctionName = mfilename;
addRequired(parser, 'profile_path', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addRequired(parser, 'capture_dir', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addRequired(parser, 'output_dir', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'Mode', 'live', ...
    @(x) any(strcmpi(string(x), ...
        ["live", "historical", "transition-diagnostic"])));
parse(parser, profile_path, capture_dir, output_dir, varargin{:});

mode = lower(string(parser.Results.Mode));
matlab_root = string(fileparts(mfilename('fullpath')));
repo_root = string(fileparts(matlab_root));
profile_path = resolve_input_path(string(profile_path), repo_root);
if ~isfile(profile_path)
    error('HELIX:P0RX6:MissingProfile', ...
        'P0 profile does not exist: %s', profile_path);
end
profile = jsondecode(fileread(profile_path));
validate_profile(profile);

canonical_mat = resolve_profile_source( ...
    profile.canonical.mat_path, profile_path, repo_root);
verify_pinned_file(canonical_mat, profile.canonical.mat_sha256, ...
    profile.canonical.mat_size_bytes, 'canonical MAT');
reference = load(canonical_mat, 'simParameters', 'trBlk', 'FPGA_INFO');
decoder = build_decoder(reference);

if decoder.transport_block_bits ~= double(profile.historical_rx6.decoded_tb_bits) || ...
        decoder.transport_block_bits / 8 ~= ...
        double(profile.historical_rx6.decoded_tb_bytes)
    error('HELIX:P0RX6:ProfileDimensions', ...
        'Profile decoded TB dimensions disagree with canonical MAT.');
end

if mode == "historical"
    historical_capture = resolve_profile_source( ...
        profile.historical_rx6.capture_path, profile_path, repo_root);
    verify_pinned_file(historical_capture, ...
        profile.historical_rx6.capture_sha256, ...
        profile.historical_rx6.capture_size_bytes, 'historical RX6 capture');
    specs = struct( ...
        'role', 'historical', ...
        'measured_index', -1, ...
        'capture_name', char(string(profile.historical_rx6.capture_path)), ...
        'path', char(historical_capture));
    write_outputs = false;
    output_dir = "";
else
    capture_dir = resolve_directory(string(capture_dir), repo_root);
    output_dir = resolve_directory(string(output_dir), repo_root);
    if ~isfolder(capture_dir)
        error('HELIX:P0RX6:CaptureDirectory', ...
            'Capture directory does not exist: %s', capture_dir);
    end
    if isfolder(output_dir) || isfile(output_dir)
        error('HELIX:P0RX6:RefuseOverwrite', ...
            'Live RX6 output path already exists: %s', output_dir);
    end
    if mode == "transition-diagnostic"
        names = ["Priming.bin", "Transition.bin", "Packet_0.bin", ...
            "Packet_1.bin", "Packet_2.bin", "Packet_3.bin", ...
            "Packet_4.bin"];
        roles = ["priming", "transition", repmat("measured", 1, 5)];
        measured_indices = [-1, -1, 0, 1, 2, 3, 4];
    else
        % Keep the frozen standard live contract exactly 1 priming + 5
        % measured captures.  Transition.bin is not part of this mode.
        names = ["Priming.bin", "Packet_0.bin", "Packet_1.bin", ...
            "Packet_2.bin", "Packet_3.bin", "Packet_4.bin"];
        roles = ["priming", repmat("measured", 1, 5)];
        measured_indices = [-1, 0, 1, 2, 3, 4];
    end
    spec_template = struct( ...
        'role', '', 'measured_index', -1, 'capture_name', '', 'path', '');
    specs = repmat(spec_template, numel(names), 1);
    for index = 1:numel(names)
        path = fullfile(capture_dir, names(index));
        if ~isfile(path)
            error('HELIX:P0RX6:MissingCapture', ...
                'Missing fixed P0 capture: %s', path);
        end
        specs(index) = struct( ...
            'role', char(roles(index)), ...
            'measured_index', measured_indices(index), ...
            'capture_name', char(names(index)), ...
            'path', char(path));
    end
    [made, message] = mkdir(output_dir);
    if ~made
        error('HELIX:P0RX6:OutputDirectory', ...
            'Could not create %s: %s', output_dir, message);
    end
    write_outputs = true;
end

record_template = struct( ...
    'role', '', ...
    'measured_index', -1, ...
    'capture_name', '', ...
    'capture_path', '', ...
    'capture_sha256', '', ...
    'capture_size_bytes', 0, ...
    'uint16_words', 0, ...
    'encoded_bits', 0, ...
    'code_block_crc_errors', [], ...
    'transport_block_crc_remainder', -1, ...
    'transport_block_crc_pass', false, ...
    'decoded_tb_bits', 0, ...
    'decoded_tb_bytes', 0, ...
    'decoded_tb_sha256', '', ...
    'decoded_output', '', ...
    'status', '');
records = repmat(record_template, numel(specs), 1);
decoded_tbs = cell(numel(specs), 1);

for index = 1:numel(specs)
    [record, decoded_bytes] = decode_one(specs(index), decoder);
    nr_crc_pass = record_nr_crc_pass(record);
    if ~nr_crc_pass
        diagnostic_capture = strcmp(record.role, 'priming') || ...
            (mode == "transition-diagnostic" && ...
            strcmp(record.role, 'transition'));
        if mode ~= "historical" && diagnostic_capture
            % Sacrificial priming/transition transport remains separately
            % visible, but an NR CRC failure is diagnostic only.
            % Wire identity is deliberately not inferred here; a successfully
            % decoded TB is classified later by the protocol validator.
            record.status = 'NR_CRC_FAIL_DIAGNOSTIC';
        else
            record.status = 'NR_CRC_FAIL';
        end
    else
        record.status = 'DECODED';
        if write_outputs
            destination = fullfile(output_dir, specs(index).capture_name);
            write_uint8_atomic(destination, decoded_bytes);
            record.decoded_output = char(specs(index).capture_name);
        end
    end
    records(index) = record;
    decoded_tbs{index} = decoded_bytes;
end

if mode == "historical"
    overall_decode_pass = isscalar(records) && ...
        record_nr_crc_pass(records(1));
else
    measured_mask = strcmp({records.role}, 'measured');
    overall_decode_pass = sum(measured_mask) == 5 && ...
        all(arrayfun(@record_nr_crc_pass, records(measured_mask)));
end
report = struct;
report.schema_version = 1;
report.decoder = 'p0_decode_rx6_batch';
report.mode = char(mode);
report.status = pass_fail(overall_decode_pass);
report.profile = struct( ...
    'path', portable_source_path(profile_path, repo_root), ...
    'sha256', char(p0_sha256_file(profile_path)));
report.canonical_mat = struct( ...
    'path', portable_source_path(canonical_mat, repo_root), ...
    'sha256', char(p0_sha256_file(canonical_mat)));
report.decoder_dimensions = struct( ...
    'transport_block_bits', decoder.transport_block_bits, ...
    'ldpc_base_graph', decoder.ldpc_info.BGN, ...
    'ldpc_k', decoder.ldpc_info.K, ...
    'code_blocks', decoder.ldpc_info.C, ...
    'expected_capture_bits', decoder.expected_capture_bits, ...
    'expected_capture_bytes', decoder.expected_capture_bytes, ...
    'tb_crc_polynomial', decoder.ldpc_info.CRC);
report.records = records;
if mode == "historical"
    report.counts = struct( ...
        'captures', numel(records), ...
        'decoded', sum(strcmp({records.status}, 'DECODED')), ...
        'crc_failed', sum(strcmp({records.status}, 'NR_CRC_FAIL')));
elseif mode == "transition-diagnostic"
    priming_mask = strcmp({records.role}, 'priming');
    transition_mask = strcmp({records.role}, 'transition');
    measured_mask = strcmp({records.role}, 'measured');
    report.counts = struct( ...
        'priming_transport', struct( ...
            'captures_present', sum(priming_mask), ...
            'expected_capture_bytes', decoder.expected_capture_bytes), ...
        'transition_transport', struct( ...
            'captures_present', sum(transition_mask), ...
            'expected_capture_bytes', decoder.expected_capture_bytes), ...
        'priming_decode', diagnostic_decode_counts(records(priming_mask)), ...
        'transition_decode', ...
            diagnostic_decode_counts(records(transition_mask)), ...
        'measured_decode', struct( ...
            'planned', 5, ...
            'decoded', sum(strcmp( ...
                {records(measured_mask).status}, 'DECODED')), ...
            'crc_failed', sum(strcmp( ...
                {records(measured_mask).status}, 'NR_CRC_FAIL'))));
else
    priming_mask = strcmp({records.role}, 'priming');
    measured_mask = strcmp({records.role}, 'measured');
    report.counts = struct( ...
        'priming_transport', struct( ...
            'captures_present', sum(priming_mask), ...
            'expected_capture_bytes', decoder.expected_capture_bytes), ...
        'priming_decode', struct( ...
            'planned', 1, ...
            'decoded', sum(strcmp( ...
                {records(priming_mask).status}, 'DECODED')), ...
            'crc_failed_diagnostic', sum(strcmp( ...
                {records(priming_mask).status}, ...
                'NR_CRC_FAIL_DIAGNOSTIC'))), ...
        'measured_decode', struct( ...
            'planned', 5, ...
            'decoded', sum(strcmp( ...
                {records(measured_mask).status}, 'DECODED')), ...
            'crc_failed', sum(strcmp( ...
                {records(measured_mask).status}, 'NR_CRC_FAIL'))));
end

if write_outputs
    report_path = fullfile(output_dir, 'decode_batch.json');
    atomic_write_json(report_path, report);
    report.output_report = char(report_path);
end

fprintf('HELIX P0 RX6 %s batch: %s (%d capture(s))\n', ...
    mode, report.status, numel(records));
end

function passed = record_nr_crc_pass(record)
passed = record.transport_block_crc_pass && ...
    all(record.code_block_crc_errors == 0);
end

function counts = diagnostic_decode_counts(records)
counts = struct( ...
    'planned', 1, ...
    'decoded', sum(strcmp({records.status}, 'DECODED')), ...
    'crc_failed_diagnostic', sum(strcmp( ...
        {records.status}, 'NR_CRC_FAIL_DIAGNOSTIC')));
end

function decoder = build_decoder(reference)
if ~isfield(reference, 'simParameters') || ~isfield(reference, 'trBlk')
    error('HELIX:P0RX6:CanonicalVariable', ...
        'Canonical MAT lacks simParameters or trBlk.');
end
carrier = reference.simParameters.Carrier;
pdsch = reference.simParameters.PDSCH;
extension = reference.simParameters.PDSCHExtension;
[~, pdsch_info] = nrPDSCHIndices(carrier, pdsch);
transport_block_bits = nrTBS( ...
    pdsch.Modulation, pdsch.NumLayers, numel(pdsch.PRBSet), ...
    pdsch_info.NREPerPRB, extension.TargetCodeRate, extension.XOverhead);
ldpc_info = nrDLSCHInfo(transport_block_bits, extension.TargetCodeRate);

if transport_block_bits ~= 21504 || ldpc_info.K ~= 7744 || ldpc_info.C ~= 3
    error('HELIX:P0RX6:FrozenDimensions', ...
        'Canonical RX6 dimensions are not TBS=21504, K=7744, C=3.');
end
if isfield(reference, 'FPGA_INFO') && ...
        isfield(reference.FPGA_INFO, 'IP_LDPC') && ...
        (double(reference.FPGA_INFO.IP_LDPC.K) ~= ldpc_info.K || ...
        double(reference.FPGA_INFO.IP_LDPC.C) ~= ldpc_info.C)
    error('HELIX:P0RX6:FPGADimensions', ...
        'Canonical FPGA_INFO disagrees with nrDLSCHInfo.');
end

decoder = struct( ...
    'transport_block_bits', transport_block_bits, ...
    'ldpc_info', ldpc_info, ...
    'expected_capture_bits', ldpc_info.K * ldpc_info.C, ...
    'expected_capture_bytes', ldpc_info.K * ldpc_info.C / 8);
end

function [record, decoded_bytes] = decode_one(spec, decoder)
info = dir(spec.path);
if isempty(info) || info.bytes ~= decoder.expected_capture_bytes
    error('HELIX:P0RX6:CaptureSize', ...
        '%s must be exactly %d bytes.', ...
        spec.path, decoder.expected_capture_bytes);
end

file_id = fopen(spec.path, 'rb', 'ieee-le');
if file_id == -1
    error('HELIX:P0RX6:OpenFailed', 'Could not open %s.', spec.path);
end
cleanup = onCleanup(@() fclose(file_id));
words = fread(file_id, Inf, '*uint16');
clear cleanup

encoded_bits = double(int2bit(words, 16, false));
if numel(encoded_bits) ~= decoder.expected_capture_bits
    error('HELIX:P0RX6:EncodedBits', ...
        '%s contains %d encoded bits; expected %d.', ...
        spec.path, numel(encoded_bits), decoder.expected_capture_bits);
end
code_blocks = reshape(encoded_bits, decoder.ldpc_info.K, decoder.ldpc_info.C);
[desegmented, code_block_errors] = nrCodeBlockDesegmentLDPC( ...
    code_blocks, decoder.ldpc_info.BGN, ...
    decoder.transport_block_bits + decoder.ldpc_info.L);
[decoded_bits, tb_crc_remainder] = nrCRCDecode( ...
    desegmented, decoder.ldpc_info.CRC);
decoded_bits = uint8(decoded_bits(:));
if numel(decoded_bits) ~= decoder.transport_block_bits
    error('HELIX:P0RX6:DecodedBits', ...
        '%s decoded to %d bits; expected %d.', ...
        spec.path, numel(decoded_bits), decoder.transport_block_bits);
end
decoded_bytes = uint8(bit2int( ...
    reshape(decoded_bits, 8, []), 8, true));
decoded_bytes = decoded_bytes(:);

record = struct( ...
    'role', spec.role, ...
    'measured_index', spec.measured_index, ...
    'capture_name', spec.capture_name, ...
    'capture_path', spec.path, ...
    'capture_sha256', char(p0_sha256_file(string(spec.path))), ...
    'capture_size_bytes', info.bytes, ...
    'uint16_words', numel(words), ...
    'encoded_bits', numel(encoded_bits), ...
    'code_block_crc_errors', double(code_block_errors(:).'), ...
    'transport_block_crc_remainder', double(tb_crc_remainder), ...
    'transport_block_crc_pass', isscalar(tb_crc_remainder) && ...
        tb_crc_remainder == 0, ...
    'decoded_tb_bits', numel(decoded_bits), ...
    'decoded_tb_bytes', numel(decoded_bytes), ...
    'decoded_tb_sha256', char(sha256_bytes(decoded_bytes)), ...
    'decoded_output', '', ...
    'status', '');
end

function validate_profile(profile)
if ~isfield(profile, 'canonical') || ~isfield(profile, 'historical_rx6')
    error('HELIX:P0RX6:ProfileField', ...
        'P0 profile lacks canonical or historical_rx6.');
end
canonical_fields = {'mat_path', 'mat_sha256', 'mat_size_bytes'};
historical_fields = {'capture_path', 'capture_sha256', ...
    'capture_size_bytes', 'decoded_tb_bits', 'decoded_tb_bytes', ...
    'canonical_tb_sha256'};
for index = 1:numel(canonical_fields)
    if ~isfield(profile.canonical, canonical_fields{index})
        error('HELIX:P0RX6:ProfileField', ...
            'Profile canonical section lacks %s.', canonical_fields{index});
    end
end
for index = 1:numel(historical_fields)
    if ~isfield(profile.historical_rx6, historical_fields{index})
        error('HELIX:P0RX6:ProfileField', ...
            'Profile historical_rx6 section lacks %s.', historical_fields{index});
    end
end
end

function verify_pinned_file(path, expected_hash, expected_size, label)
if ~isfile(path)
    error('HELIX:P0RX6:MissingArtifact', ...
        'Pinned %s does not exist: %s', label, path);
end
info = dir(path);
if info.bytes ~= double(expected_size)
    error('HELIX:P0RX6:ArtifactSize', ...
        'Pinned %s size mismatch.', label);
end
if ~strcmpi(p0_sha256_file(path), string(expected_hash))
    error('HELIX:P0RX6:ArtifactHash', ...
        'Pinned %s SHA-256 mismatch.', label);
end
end

function write_uint8_atomic(path, bytes)
if isfile(path)
    error('HELIX:P0RX6:RefuseOverwrite', ...
        'Refusing to overwrite %s.', path);
end
parent = string(fileparts(path));
temporary = string(tempname(parent));
temporary_cleanup = onCleanup(@() delete_if_file(temporary));
file_id = fopen(temporary, 'wb');
if file_id == -1
    error('HELIX:P0RX6:OpenFailed', ...
        'Could not create temporary decoded TB below %s.', parent);
end
file_cleanup = onCleanup(@() fclose(file_id));
written = fwrite(file_id, bytes, 'uint8');
if written ~= numel(bytes)
    error('HELIX:P0RX6:WriteFailed', 'Short write for %s.', path);
end
clear file_cleanup
[moved, message] = movefile(temporary, path);
if ~moved
    error('HELIX:P0RX6:AtomicRename', ...
        'Could not finalize %s: %s', path, message);
end
clear temporary_cleanup
end

function atomic_write_json(path, value)
if isfile(path)
    error('HELIX:P0RX6:RefuseOverwrite', ...
        'Refusing to overwrite %s.', path);
end
parent = string(fileparts(path));
temporary = string(tempname(parent));
temporary_cleanup = onCleanup(@() delete_if_file(temporary));
file_id = fopen(temporary, 'wt');
if file_id == -1
    error('HELIX:P0RX6:OpenFailed', ...
        'Could not create temporary report below %s.', parent);
end
file_cleanup = onCleanup(@() fclose(file_id));
payload = [jsonencode(value, 'PrettyPrint', true), newline];
written = fwrite(file_id, payload, 'char');
if written ~= strlength(string(payload))
    error('HELIX:P0RX6:WriteFailed', 'Short JSON write for %s.', path);
end
clear file_cleanup
[moved, message] = movefile(temporary, path);
if ~moved
    error('HELIX:P0RX6:AtomicRename', ...
        'Could not finalize %s: %s', path, message);
end
clear temporary_cleanup
end

function digest = sha256_bytes(bytes)
message_digest = java.security.MessageDigest.getInstance('SHA-256');
raw_digest = typecast(message_digest.digest(typecast(uint8(bytes(:)), 'int8')), 'uint8');
digest = lower(string(reshape(dec2hex(raw_digest, 2).', 1, [])));
end

function path = resolve_input_path(path, repo_root)
if ~is_absolute_path(path)
    repo_candidate = fullfile(repo_root, path);
    if isfile(repo_candidate) || isfolder(repo_candidate)
        path = repo_candidate;
    else
        path = fullfile(string(pwd), path);
    end
end
end

function path = resolve_directory(path, repo_root)
if strlength(path) == 0
    return
end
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

function result = pass_fail(value)
if value
    result = 'PASS';
else
    result = 'FAIL';
end
end

function delete_if_file(path)
if isfile(path)
    delete(path);
end
end
