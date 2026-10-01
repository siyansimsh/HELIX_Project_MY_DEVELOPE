function report = p0_prepare_sequence(profile_path, work_dir)
%P0_PREPARE_SEQUENCE Build the frozen HELIX P0 1+5 TX7.2x sequence.
%
% The caller must have already written the six immutable 2,688-byte TBs:
%
%   WORK_DIR/tb/Priming.bin
%   WORK_DIR/tb/Packet_0.bin ... Packet_4.bin
%
% This function is deliberately one MATLAB batch entry point.  It first
% proves that the pinned QPSK/n_re145/rate490 model reproduces the canonical
% coded bits, PDSCH symbols, 1740x14 grid and TX7.2x int16 stream exactly.
% Only after that gate passes does it encode the six supplied TBs.  The SSB,
% DM-RS, PTRS and every other non-PDSCH-data RE remain byte-for-byte pinned.

arguments
    profile_path (1, 1) string
    work_dir (1, 1) string
end

matlab_root = string(fileparts(mfilename('fullpath')));
repo_root = string(fileparts(matlab_root));
profile_path = resolve_input_path(profile_path, repo_root, pwd);
work_dir = resolve_work_path(work_dir, repo_root);

if ~isfile(profile_path)
    error('HELIX:P0Prepare:MissingProfile', ...
        'P0 profile does not exist: %s', profile_path);
end
if ~isfolder(work_dir)
    error('HELIX:P0Prepare:MissingWorkDir', ...
        'P0 work directory does not exist: %s', work_dir);
end

profile = jsondecode(fileread(profile_path));
validate_profile_shape(profile);
profile_sha256 = p0_sha256_file(profile_path);

canonical_mat = resolve_profile_source( ...
    profile.canonical.mat_path, profile_path, repo_root);
canonical_tx_text = resolve_profile_source( ...
    profile.canonical.tx7_2x_text_path, profile_path, repo_root);
canonical_ssb = resolve_profile_source( ...
    profile.canonical.ssb_path, profile_path, repo_root);

verify_pinned_file(canonical_mat, profile.canonical.mat_sha256, ...
    profile.canonical.mat_size_bytes, 'canonical MAT');
verify_pinned_file(canonical_tx_text, ...
    profile.canonical.tx7_2x_text_sha256, ...
    profile.canonical.tx7_2x_text_size_bytes, 'canonical TX7.2x text');
verify_pinned_file(canonical_ssb, profile.canonical.ssb_sha256, ...
    profile.canonical.ssb_size_bytes, 'canonical SSB text');

tb_bytes_expected = require_positive_integer( ...
    profile.protocol.transport_block_size_bytes, ...
    'profile.protocol.transport_block_size_bytes');
waveform_bytes_expected = require_positive_integer( ...
    profile.quantization.tx7_2x_waveform_bytes, ...
    'profile.quantization.tx7_2x_waveform_bytes');
if tb_bytes_expected ~= 2688
    error('HELIX:P0Prepare:TbContract', ...
        'Frozen P0 TB size must be 2688 bytes, not %d.', tb_bytes_expected);
end
if waveform_bytes_expected ~= 97440 || ...
        require_positive_integer( ...
        profile.canonical.tx7_2x_binary_size_bytes, ...
        'profile.canonical.tx7_2x_binary_size_bytes') ~= 97440
    error('HELIX:P0Prepare:WaveformContract', ...
        'Frozen TX7.2x waveform size must be 97440 bytes.');
end

gate_path = fullfile(work_dir, 'canonical_tx_gate.json');
manifest_path = fullfile(work_dir, 'sequence_manifest.json');
if isfile(gate_path) || isfile(manifest_path)
    error('HELIX:P0Prepare:RefuseOverwrite', ...
        'Refusing to overwrite an existing P0 gate or sequence manifest.');
end

waveform_dir = fullfile(work_dir, 'waveforms');
if ~isfolder(waveform_dir)
    [made, message] = mkdir(waveform_dir);
    if ~made
        error('HELIX:P0Prepare:OutputDirectory', ...
            'Could not create %s: %s', waveform_dir, message);
    end
end

roles = ["priming", repmat("measured", 1, 5)];
names = ["Priming", "Packet_0", "Packet_1", "Packet_2", ...
    "Packet_3", "Packet_4"];
capture_names = names + ".bin";
for index = 1:numel(names)
    if isfile(fullfile(waveform_dir, capture_names(index)))
        error('HELIX:P0Prepare:RefuseOverwrite', ...
            'Refusing to overwrite waveform: %s', capture_names(index));
    end
end

reference = load(canonical_mat, 'simParameters', 'trBlk', ...
    'codedTrBlocks', 'pdschSymbols', 'pdschGrid', 'Tx', 'ind');
required_variables = {'simParameters', 'trBlk', 'codedTrBlocks', ...
    'pdschSymbols', 'pdschGrid', 'Tx', 'ind'};
for index = 1:numel(required_variables)
    if ~isfield(reference, required_variables{index})
        error('HELIX:P0Prepare:CanonicalVariable', ...
            'Canonical MAT lacks %s.', required_variables{index});
    end
end

carrier = reference.simParameters.Carrier;
pdsch = reference.simParameters.PDSCH;
extension = reference.simParameters.PDSCHExtension;
validate_frozen_phy(carrier, pdsch, extension, reference.trBlk, profile);

[pdsch_indices, pdsch_info] = nrPDSCHIndices(carrier, pdsch);
dmrs_indices = nrPDSCHDMRSIndices(carrier, pdsch);
dmrs_symbols = nrPDSCHDMRS(carrier, pdsch);
ptrs_indices = nrPDSCHPTRSIndices(carrier, pdsch);
ptrs_symbols = nrPDSCHPTRS(carrier, pdsch);

canonical_encoder = build_encoder(extension.TargetCodeRate, reference.trBlk);
canonical_coded = canonical_encoder( ...
    pdsch.Modulation, pdsch.NumLayers, pdsch_info.G, 0);
canonical_coded_equal = isequal( ...
    double(canonical_coded(:)), double(reference.codedTrBlocks(:)));
if ~canonical_coded_equal
    error('HELIX:P0Prepare:CanonicalCodedBits', ...
        'Canonical LDPC/rate-matched bits are not bit exact.');
end

canonical_pdsch = nrPDSCH(carrier, pdsch, canonical_coded);
canonical_pdsch_equal = isequal(canonical_pdsch, reference.pdschSymbols);
if ~canonical_pdsch_equal
    error('HELIX:P0Prepare:CanonicalPDSCH', ...
        'Canonical PDSCH symbols are not bit exact.');
end

rebuilt_grid = nrResourceGrid(carrier, 1);
rebuilt_grid(pdsch_indices) = canonical_pdsch;
rebuilt_grid(dmrs_indices) = dmrs_symbols;
rebuilt_grid(ptrs_indices) = ptrs_symbols;
ssb_rows = double(reference.ind.firstSSBCarrier) + ...
    (1:size(reference.Tx.ssbSymbols, 1));
ssb_columns = double(reference.ind.ssbInfo.OccupiedSymbols);
rebuilt_grid(ssb_rows, ssb_columns) = reference.Tx.ssbSymbols;

canonical_grid_equal = isequal(rebuilt_grid, reference.pdschGrid);
if ~canonical_grid_equal || ~isequal(size(rebuilt_grid), [1740, 14])
    error('HELIX:P0Prepare:CanonicalGrid', ...
        'Canonical 1740x14 resource grid is not bit exact.');
end

fixed_mask = true(size(rebuilt_grid));
fixed_mask(pdsch_indices) = false;
dmrs_exact = isequal( ...
    rebuilt_grid(dmrs_indices), reference.pdschGrid(dmrs_indices));
ptrs_exact = isequal( ...
    rebuilt_grid(ptrs_indices), reference.pdschGrid(ptrs_indices));
ssb_exact = isequal( ...
    rebuilt_grid(ssb_rows, ssb_columns), ...
    reference.pdschGrid(ssb_rows, ssb_columns));
fixed_re_exact = isequal( ...
    rebuilt_grid(fixed_mask), reference.pdschGrid(fixed_mask));
if ~dmrs_exact || ~ptrs_exact || ~ssb_exact || ~fixed_re_exact
    error('HELIX:P0Prepare:CanonicalFixedRE', ...
        'Canonical DM-RS/PTRS/SSB/fixed RE are not exact.');
end
canonical_packed = quantize_and_pack_tx7_2x(rebuilt_grid);
canonical_text_values = read_strict_int16_text( ...
    canonical_tx_text, numel(canonical_packed));
canonical_int16_equal = isequal(canonical_packed, canonical_text_values);
if ~canonical_int16_equal
    error('HELIX:P0Prepare:CanonicalInt16', ...
        'Frozen quantization/packing is not exact against canonical TX7.2x.');
end

canonical_binary_bytes = int16_to_little_endian_bytes(canonical_packed);
canonical_binary_sha256 = sha256_bytes(canonical_binary_bytes);
if numel(canonical_binary_bytes) ~= waveform_bytes_expected || ...
        ~strcmpi(canonical_binary_sha256, ...
        string(profile.canonical.tx7_2x_binary_sha256))
    error('HELIX:P0Prepare:CanonicalBinary', ...
        'Canonical TX7.2x binary size or SHA-256 mismatch.');
end
quantization_edges_pass = validate_quantization_edges();

canonical_gate = struct;
canonical_gate.schema_version = 1;
canonical_gate.gate = 'HELIX_P0_CANONICAL_TX7_2X_BIT_EXACT';
canonical_gate.status = 'PASS';
canonical_gate.profile = struct( ...
    'path', portable_source_path(profile_path, repo_root), ...
    'sha256', char(profile_sha256));
canonical_gate.canonical = struct( ...
    'mat_path', portable_source_path(canonical_mat, repo_root), ...
    'mat_sha256', char(p0_sha256_file(canonical_mat)), ...
    'tx7_2x_text_path', portable_source_path(canonical_tx_text, repo_root), ...
    'tx7_2x_text_sha256', char(p0_sha256_file(canonical_tx_text)), ...
    'tx7_2x_binary_sha256', char(canonical_binary_sha256), ...
    'ssb_path', portable_source_path(canonical_ssb, repo_root), ...
    'ssb_sha256', char(p0_sha256_file(canonical_ssb)));
canonical_gate.dimensions = struct( ...
    'transport_block_bits', numel(reference.trBlk), ...
    'coded_bits', numel(canonical_coded), ...
    'pdsch_symbols', numel(canonical_pdsch), ...
    'active_subcarriers', size(rebuilt_grid, 1), ...
    'ofdm_symbols', size(rebuilt_grid, 2), ...
    'tx7_2x_int16_values', numel(canonical_packed), ...
    'tx7_2x_binary_bytes', numel(canonical_binary_bytes));
canonical_gate.checks = struct( ...
    'ldpc_coded_bits_exact', canonical_coded_equal, ...
    'pdsch_symbols_exact', canonical_pdsch_equal, ...
    'dmrs_exact', dmrs_exact, ...
    'ptrs_exact', ptrs_exact, ...
    'ssb_exact', ssb_exact, ...
    'fixed_re_exact', fixed_re_exact, ...
    'grid_exact', canonical_grid_equal, ...
    'quantization_rounding_saturation_edges', quantization_edges_pass, ...
    'quantization_and_packing_exact', canonical_int16_equal, ...
    'binary_size_97440', numel(canonical_binary_bytes) == 97440);
atomic_write_json(gate_path, canonical_gate);

entry_template = struct( ...
    'sequence_position', 0, ...
    'role', '', ...
    'packet_index', NaN, ...
    'capture_name', '', ...
    'tb', struct('path', '', 'sha256', '', 'size_bytes', 0), ...
    'waveform', struct('path', '', 'sha256', '', 'size_bytes', 0, ...
        'format', 'raw_little_endian_signed_int16_I0_I1_Q0_Q1'));
entries = repmat(entry_template, numel(names), 1);
tb_hashes = strings(numel(names), 1);
waveform_hashes = strings(numel(names), 1);

for index = 1:numel(names)
    tb_relative = fullfile('tb', capture_names(index));
    waveform_relative = fullfile('waveforms', capture_names(index));
    tb_path = fullfile(work_dir, tb_relative);
    waveform_path = fullfile(work_dir, waveform_relative);

    if ~isfile(tb_path)
        error('HELIX:P0Prepare:MissingTB', ...
            'Missing frozen P0 TB: %s', tb_path);
    end
    tb_info = dir(tb_path);
    if tb_info.bytes ~= tb_bytes_expected
        error('HELIX:P0Prepare:TBSize', ...
            '%s must be exactly %d bytes.', tb_path, tb_bytes_expected);
    end
    tb_hashes(index) = p0_sha256_file(tb_path);
    tb_bytes = read_binary_uint8(tb_path);
    tb_bits = double(int2bit(tb_bytes, 8, true));
    tb_bits = tb_bits(:);
    if numel(tb_bits) ~= numel(reference.trBlk)
        error('HELIX:P0Prepare:TBBits', ...
            '%s maps to %d bits, expected %d.', ...
            tb_path, numel(tb_bits), numel(reference.trBlk));
    end

    encoder = build_encoder(extension.TargetCodeRate, tb_bits);
    coded_bits = encoder(pdsch.Modulation, pdsch.NumLayers, pdsch_info.G, 0);
    pdsch_symbols = nrPDSCH(carrier, pdsch, coded_bits);
    generated_grid = rebuilt_grid;
    generated_grid(pdsch_indices) = pdsch_symbols;
    if ~isequal(generated_grid(fixed_mask), rebuilt_grid(fixed_mask))
        error('HELIX:P0Prepare:FixedRE', ...
            'SSB/DM-RS/PTRS/fixed RE changed for %s.', capture_names(index));
    end

    packed = quantize_and_pack_tx7_2x(generated_grid);
    write_int16_binary_atomic(waveform_path, packed);
    waveform_info = dir(waveform_path);
    if waveform_info.bytes ~= waveform_bytes_expected
        error('HELIX:P0Prepare:WaveformSize', ...
            '%s is %d bytes, expected %d.', ...
            waveform_path, waveform_info.bytes, waveform_bytes_expected);
    end
    waveform_hashes(index) = p0_sha256_file(waveform_path);

    packet_index = index - 2;
    if index == 1
        packet_index = NaN;
    end
    entries(index) = struct( ...
        'sequence_position', index - 1, ...
        'role', char(roles(index)), ...
        'packet_index', packet_index, ...
        'capture_name', char(capture_names(index)), ...
        'tb', struct( ...
            'path', normalize_manifest_path(tb_relative), ...
            'sha256', char(tb_hashes(index)), ...
            'size_bytes', tb_info.bytes), ...
        'waveform', struct( ...
            'path', normalize_manifest_path(waveform_relative), ...
            'sha256', char(waveform_hashes(index)), ...
            'size_bytes', waveform_info.bytes, ...
            'format', 'raw_little_endian_signed_int16_I0_I1_Q0_Q1'));
end

if numel(unique(tb_hashes)) ~= numel(tb_hashes)
    error('HELIX:P0Prepare:DuplicateTB', ...
        'Priming and five measured TB hashes must all be distinct.');
end
if numel(unique(waveform_hashes)) ~= numel(waveform_hashes)
    error('HELIX:P0Prepare:DuplicateWaveform', ...
        'Priming and five measured waveform hashes must all be distinct.');
end

sequence_manifest = struct;
sequence_manifest.schema_version = 1;
sequence_manifest.profile = struct( ...
    'path', portable_source_path(profile_path, repo_root), ...
    'sha256', char(profile_sha256));
ssb_info = dir(canonical_ssb);
sequence_manifest.ssb = struct( ...
    'path', portable_source_path(canonical_ssb, repo_root), ...
    'sha256', char(p0_sha256_file(canonical_ssb)), ...
    'size_bytes', ssb_info.bytes);
sequence_manifest.planned = struct( ...
    'priming', 1, 'measured', 5, 'transmitted_waveforms', 6);
sequence_manifest.canonical_gate = struct( ...
    'path', 'canonical_tx_gate.json', ...
    'sha256', char(p0_sha256_file(gate_path)), ...
    'status', 'PASS');
sequence_manifest.entries = entries;
atomic_write_json(manifest_path, sequence_manifest);

report = struct( ...
    'status', 'PASS', ...
    'profile_sha256', char(profile_sha256), ...
    'canonical_gate_path', char(gate_path), ...
    'canonical_gate_sha256', char(p0_sha256_file(gate_path)), ...
    'sequence_manifest_path', char(manifest_path), ...
    'sequence_manifest_sha256', char(p0_sha256_file(manifest_path)), ...
    'priming_entries', 1, ...
    'measured_entries', 5, ...
    'waveforms_created', 6);

fprintf('HELIX P0 sequence prepare PASS\n');
fprintf('  Canonical gate: %s\n', gate_path);
fprintf('  Sequence manifest: %s\n', manifest_path);
fprintf('  Sequence SHA-256: %s\n', report.sequence_manifest_sha256);
end

function validate_profile_shape(profile)
required_top = {'protocol', 'quantization', 'canonical'};
for index = 1:numel(required_top)
    if ~isfield(profile, required_top{index})
        error('HELIX:P0Prepare:ProfileField', ...
            'Profile lacks %s.', required_top{index});
    end
end
required_canonical = {'mat_path', 'mat_sha256', 'mat_size_bytes', ...
    'tx7_2x_text_path', 'tx7_2x_text_sha256', ...
    'tx7_2x_text_size_bytes', 'tx7_2x_binary_size_bytes', ...
    'tx7_2x_binary_sha256', 'ssb_path', 'ssb_sha256', 'ssb_size_bytes'};
for index = 1:numel(required_canonical)
    if ~isfield(profile.canonical, required_canonical{index})
        error('HELIX:P0Prepare:ProfileField', ...
            'Profile canonical section lacks %s.', required_canonical{index});
    end
end
if ~isfield(profile.protocol, 'transport_block_size_bytes') || ...
        ~isfield(profile.quantization, 'tx7_2x_waveform_bytes')
    error('HELIX:P0Prepare:ProfileField', ...
        'Profile protocol section lacks fixed byte sizes.');
end
end

function validate_frozen_phy(carrier, pdsch, extension, tr_blk, profile)
% Legacy BW_HIGH remains 240 kHz; LOW is an explicit profile, never inferred.
expected_scs = 240;
if isfield(profile, 'phy') && ...
        strcmp(profile.phy.bandwidth_mode, 'BW_MODE_LOW')
    assert(profile.phy.subcarrier_spacing_khz == 30 && ...
        strcmp(profile.phy.rx_split, 'SPLIT7_2x') && ...
        strcmp(profile.phy.tx_split, 'SPLIT7_2x'), ...
        'HELIX:P0Prepare:LowProfile', 'Invalid explicit BW_LOW profile.');
    expected_scs = 30;
elseif ~isfield(profile, 'phy') || ...
        ~strcmp(profile.phy.bandwidth_mode, 'BW_MODE_HIGH')
    error('HELIX:P0Prepare:Bandwidth', 'Explicit supported bandwidth required.');
end
if carrier.NSizeGrid ~= 145 || carrier.SubcarrierSpacing ~= expected_scs || ...
        ~strcmpi(char(pdsch.Modulation), 'QPSK') || ...
        numel(pdsch.PRBSet) ~= 145 || pdsch.NumLayers ~= 1 || ...
        abs(double(extension.TargetCodeRate) - 490 / 1024) > eps || ...
        numel(tr_blk) ~= 21504
    error('HELIX:P0Prepare:FrozenPHY', ...
        'Canonical MAT is not QPSK/n_re145/rate490/21504-bit P0.');
end
end

function encoder = build_encoder(target_code_rate, transport_block)
encoder = nrDLSCH;
encoder.MultipleHARQProcesses = false;
encoder.TargetCodeRate = double(target_code_rate);
setTransportBlock(encoder, double(transport_block(:)));
end

function packed = quantize_and_pack_tx7_2x(grid)
samples = grid(:);
if mod(numel(samples), 2) ~= 0
    error('HELIX:P0Prepare:OddGrid', ...
        'TX7.2x grid must contain an even number of complex samples.');
end
pairs = reshape(samples, 2, []);
components = [real(pairs); imag(pairs)];
scaled = components * 16384.0;
clamped = round_and_clamp_scaled(scaled);
packed = int16(clamped(:));
end

function passed = validate_quantization_edges()
scaled = [-40000, -32768.5, -32767.5, -0.5, -0.49, ...
    0, 0.49, 0.5, 32766.5, 32767.5, 40000];
expected = int16([-32768, -32768, -32768, -1, 0, ...
    0, 0, 1, 32767, 32767, 32767]);
actual = int16(round_and_clamp_scaled(scaled));
passed = isequal(actual, expected);
if ~passed
    error('HELIX:P0Prepare:QuantizationEdges', ...
        'Frozen half-away-from-zero rounding or int16 saturation failed.');
end
end

function clamped = round_and_clamp_scaled(scaled)
rounded = sign(scaled) .* floor(abs(scaled) + 0.5);
clamped = min(32767, max(-32768, rounded));
end

function values = read_strict_int16_text(path, expected_count)
file_id = fopen(path, 'rt');
if file_id == -1
    error('HELIX:P0Prepare:OpenFailed', 'Could not open %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
tokens = textscan(file_id, '%f', 'Whitespace', ' \b\t\r\n');
clear cleanup
raw = tokens{1};
if numel(raw) ~= expected_count || any(~isfinite(raw)) || ...
        any(raw ~= fix(raw)) || any(raw < -32768 | raw > 32767)
    error('HELIX:P0Prepare:Int16Text', ...
        '%s is not the expected strict signed-int16 vector.', path);
end
values = int16(raw(:));
end

function bytes = read_binary_uint8(path)
file_id = fopen(path, 'rb');
if file_id == -1
    error('HELIX:P0Prepare:OpenFailed', 'Could not open %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
bytes = fread(file_id, Inf, '*uint8');
clear cleanup
end

function bytes = int16_to_little_endian_bytes(values)
unsigned = typecast(int16(values(:)), 'uint16');
low = uint8(bitand(unsigned, uint16(255)));
high = uint8(bitshift(unsigned, -8));
bytes = reshape([low(:).'; high(:).'], [], 1);
end

function digest = sha256_bytes(bytes)
message_digest = java.security.MessageDigest.getInstance('SHA-256');
raw_digest = typecast(message_digest.digest(typecast(uint8(bytes(:)), 'int8')), 'uint8');
digest = lower(string(reshape(dec2hex(raw_digest, 2).', 1, [])));
end

function write_int16_binary_atomic(path, values)
if isfile(path)
    error('HELIX:P0Prepare:RefuseOverwrite', ...
        'Refusing to overwrite %s.', path);
end
parent = string(fileparts(path));
temporary = string(tempname(parent));
temporary_cleanup = onCleanup(@() delete_if_file(temporary));
file_id = fopen(temporary, 'wb', 'ieee-le');
if file_id == -1
    error('HELIX:P0Prepare:OpenFailed', ...
        'Could not create temporary waveform below %s.', parent);
end
file_cleanup = onCleanup(@() fclose(file_id));
written = fwrite(file_id, values, 'int16');
if written ~= numel(values)
    error('HELIX:P0Prepare:WriteFailed', ...
        'Short write while creating %s.', path);
end
clear file_cleanup
[moved, message] = movefile(temporary, path);
if ~moved
    error('HELIX:P0Prepare:AtomicRename', ...
        'Could not atomically finalize %s: %s', path, message);
end
clear temporary_cleanup
end

function atomic_write_json(path, value)
if isfile(path)
    error('HELIX:P0Prepare:RefuseOverwrite', ...
        'Refusing to overwrite %s.', path);
end
parent = string(fileparts(path));
if ~isfolder(parent)
    [made, message] = mkdir(parent);
    if ~made
        error('HELIX:P0Prepare:OutputDirectory', ...
            'Could not create %s: %s', parent, message);
    end
end
temporary = string(tempname(parent));
temporary_cleanup = onCleanup(@() delete_if_file(temporary));
file_id = fopen(temporary, 'wt');
if file_id == -1
    error('HELIX:P0Prepare:OpenFailed', ...
        'Could not create temporary JSON below %s.', parent);
end
file_cleanup = onCleanup(@() fclose(file_id));
payload = [jsonencode(value, 'PrettyPrint', true), newline];
written = fwrite(file_id, payload, 'char');
if written ~= strlength(string(payload))
    error('HELIX:P0Prepare:WriteFailed', ...
        'Short JSON write for %s.', path);
end
clear file_cleanup
[moved, message] = movefile(temporary, path);
if ~moved
    error('HELIX:P0Prepare:AtomicRename', ...
        'Could not atomically finalize %s: %s', path, message);
end
clear temporary_cleanup
end

function verify_pinned_file(path, expected_hash, expected_size, label)
if ~isfile(path)
    error('HELIX:P0Prepare:MissingArtifact', ...
        'Pinned %s does not exist: %s', label, path);
end
info = dir(path);
if info.bytes ~= require_positive_integer(expected_size, label + " size")
    error('HELIX:P0Prepare:ArtifactSize', ...
        'Pinned %s size mismatch.', label);
end
if ~strcmpi(p0_sha256_file(path), string(expected_hash))
    error('HELIX:P0Prepare:ArtifactHash', ...
        'Pinned %s SHA-256 mismatch.', label);
end
end

function value = require_positive_integer(value, label)
value = double(value);
if ~isscalar(value) || ~isfinite(value) || value <= 0 || value ~= fix(value)
    error('HELIX:P0Prepare:Integer', '%s must be a positive integer.', label);
end
end

function path = resolve_input_path(path, repo_root, fallback_root)
path = string(path);
if is_absolute_path(path)
    return
end
repo_candidate = fullfile(repo_root, path);
if isfile(repo_candidate) || isfolder(repo_candidate)
    path = repo_candidate;
else
    path = fullfile(string(fallback_root), path);
end
end

function path = resolve_work_path(path, repo_root)
path = string(path);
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
path = normalize_manifest_path(path);
end

function path = normalize_manifest_path(path)
path = char(replace(string(path), '\', '/'));
end

function delete_if_file(path)
if isfile(path)
    delete(path);
end
end
