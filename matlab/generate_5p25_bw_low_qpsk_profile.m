function summary = generate_5p25_bw_low_qpsk_profile(varargin)
%GENERATE_5P25_BW_LOW_QPSK_PROFILE Build an isolated SCS=30 kHz reference.
%
% This host-only generator never changes matlab/TX_data. TX7.2x and SSB are
% frequency-domain inputs to the existing FPGA grid/OFDM chain, so the
% validated high-bandwidth source text is copied byte-for-byte into a
% bandwidth-specific root. The MAT reference is rebuilt with Carrier SCS=30
% kHz and deliberately omits stale BW_MODE_HIGH/time-domain metadata.
%
% Existing output files are never overwritten unless Overwrite=true.

parser = inputParser;
parser.FunctionName = mfilename;
addParameter(parser, 'SourceDirectory', ...
    fullfile(repo_root(), 'matlab', 'TX_data', 'QPSK', ...
             'N_RE_145_RATE_490'), @is_text_scalar);
addParameter(parser, 'OutputDirectory', ...
    fullfile(repo_root(), 'matlab', 'TX_data_BW_LOW_5P25', 'QPSK', ...
             'N_RE_145_RATE_490'), @is_text_scalar);
addParameter(parser, 'ProfileId', ...
    '5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6', @is_text_scalar);
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, varargin{:});

source_directory = absolute_path(char(string( ...
    parser.Results.SourceDirectory)));
output_directory = absolute_path(char(string( ...
    parser.Results.OutputDirectory)));
overwrite = parser.Results.Overwrite;
profile_id = char(string(parser.Results.ProfileId));
if isempty(strtrim(profile_id))
    error('HELIX:BWLow:ProfileId', 'ProfileId must not be empty.');
end

source_ssb = fullfile(source_directory, 'slotFR2_CH1_SSB_TX1.txt');
source_tx = fullfile(source_directory, 'slotFR2_CH1_7.2x_TX1.txt');
source_mat = fullfile(source_directory, 'slotFR2_CH1_NRE145.mat');
require_file(source_ssb);
require_file(source_tx);
require_file(source_mat);

if ~isfolder(output_directory)
    [made, message] = mkdir(output_directory);
    if ~made
        error('HELIX:BWLow:OutputDirectory', ...
            'Could not create %s: %s', output_directory, message);
    end
end

target_ssb = fullfile(output_directory, 'slotFR2_CH1_SSB_TX1.txt');
target_tx = fullfile(output_directory, 'slotFR2_CH1_7.2x_TX1.txt');
target_mat = fullfile(output_directory, 'slotFR2_CH1_NRE145.mat');
targets = {target_ssb, target_tx, target_mat};
if ~overwrite
    existing = targets(cellfun(@isfile, targets));
    if ~isempty(existing)
        error('HELIX:BWLow:RefuseOverwrite', ...
            'Refusing to overwrite existing artifact: %s', existing{1});
    end
end

source = load(source_mat, 'simParameters', 'trBlk');
if ~isfield(source, 'simParameters') || ~isfield(source, 'trBlk')
    error('HELIX:BWLow:SourceReference', ...
        'Source MAT lacks simParameters or trBlk.');
end
required = {'Carrier', 'PDSCH', 'PDSCHExtension'};
for index = 1:numel(required)
    if ~isfield(source.simParameters, required{index})
        error('HELIX:BWLow:SourceReference', ...
            'Source MAT lacks simParameters.%s.', required{index});
    end
end

source_carrier = source.simParameters.Carrier;
source_pdsch = source.simParameters.PDSCH;
source_extension = source.simParameters.PDSCHExtension;
if double(source_carrier.SubcarrierSpacing) ~= 240 || ...
        double(source_carrier.NSizeGrid) ~= 145 || ...
        ~strcmp(normalize_modulation(source_pdsch.Modulation), 'QPSK') || ...
        numel(source_pdsch.PRBSet) ~= 145 || ...
        round(double(source_extension.TargetCodeRate) * 1024) ~= 490
    error('HELIX:BWLow:SourceSignature', ...
        'Source MAT is not QPSK/n_re145/rate490/SCS240.');
end

low_carrier = source_carrier;
low_carrier.SubcarrierSpacing = 30;

% Numerology changes OFDM time scaling, not the indexed frequency-grid
% symbols for this fixed carrier/PDSCH allocation. Prove the exact mapping
% before copying the frequency-domain payloads.
[source_pdsch_indices, source_pdsch_info] = ...
    nrPDSCHIndices(source_carrier, source_pdsch);
[low_pdsch_indices, low_pdsch_info] = ...
    nrPDSCHIndices(low_carrier, source_pdsch);
source_dmrs = nrPDSCHDMRS(source_carrier, source_pdsch);
low_dmrs = nrPDSCHDMRS(low_carrier, source_pdsch);
source_dmrs_indices = nrPDSCHDMRSIndices(source_carrier, source_pdsch);
low_dmrs_indices = nrPDSCHDMRSIndices(low_carrier, source_pdsch);
source_ptrs = nrPDSCHPTRS(source_carrier, source_pdsch);
low_ptrs = nrPDSCHPTRS(low_carrier, source_pdsch);
source_ptrs_indices = nrPDSCHPTRSIndices(source_carrier, source_pdsch);
low_ptrs_indices = nrPDSCHPTRSIndices(low_carrier, source_pdsch);

assert(isequal(source_pdsch_indices, low_pdsch_indices), ...
    'HELIX:BWLow:PDSCHIndices', 'PDSCH indices changed with SCS.');
assert(isequal(source_pdsch_info, low_pdsch_info), ...
    'HELIX:BWLow:PDSCHInfo', 'PDSCH index metadata changed with SCS.');
assert(isequal(source_dmrs, low_dmrs), ...
    'HELIX:BWLow:DMRS', 'DM-RS symbols changed with SCS.');
assert(isequal(source_dmrs_indices, low_dmrs_indices), ...
    'HELIX:BWLow:DMRSIndices', 'DM-RS indices changed with SCS.');
assert(isequal(source_ptrs, low_ptrs), ...
    'HELIX:BWLow:PTRS', 'PT-RS symbols changed with SCS.');
assert(isequal(source_ptrs_indices, low_ptrs_indices), ...
    'HELIX:BWLow:PTRSIndices', 'PT-RS indices changed with SCS.');

transport_block_size = nrTBS( ...
    source_pdsch.Modulation, source_pdsch.NumLayers, ...
    numel(source_pdsch.PRBSet), low_pdsch_info.NREPerPRB, ...
    source_extension.TargetCodeRate, source_extension.XOverhead);
ldpc_info = nrDLSCHInfo( ...
    transport_block_size, source_extension.TargetCodeRate);
expected_rx6_bytes = double(ldpc_info.K) * double(ldpc_info.C) / 8;
if numel(source.trBlk) ~= transport_block_size || ...
        expected_rx6_bytes ~= 2904
    error('HELIX:BWLow:LDPCDimensions', ...
        'Unexpected TBS/LDPC dimensions for QPSK/n_re145/rate490.');
end

copy_checked(source_ssb, target_ssb, overwrite);
copy_checked(source_tx, target_tx, overwrite);
if count_strict_int16_lines(target_ssb) ~= 2016
    error('HELIX:BWLow:SSBSamples', ...
        'Expected 2016 int16 values in the SSB frequency-grid payload.');
end
if count_strict_int16_lines(target_tx) ~= 145 * 12 * 14 * 2
    error('HELIX:BWLow:TXSamples', ...
        'TX7.2x payload is not one 1740x14 complex frequency grid.');
end

simParameters = struct; %#ok<NASGU>
simParameters.Carrier = low_carrier;
simParameters.PDSCH = source_pdsch;
simParameters.PDSCHExtension = source_extension;
if isfield(source.simParameters, 'NFrames')
    simParameters.NFrames = source.simParameters.NFrames;
end
if isfield(source.simParameters, 'NTxAnts')
    simParameters.NTxAnts = source.simParameters.NTxAnts;
end
if isfield(source.simParameters, 'NRxAnts')
    simParameters.NRxAnts = source.simParameters.NRxAnts;
end
trBlk = source.trBlk; %#ok<NASGU>

artifact_metadata = struct; %#ok<NASGU>
artifact_metadata.schema_version = 1;
artifact_metadata.profile_id = profile_id;
artifact_metadata.bandwidth_mode = 'BW_MODE_LOW';
artifact_metadata.subcarrier_spacing_khz = 30;
artifact_metadata.frequency_grid_reuse = [ ...
    'byte-identical source frequency-grid payloads; FPGA BW_MODE_LOW ', ...
    'selects the low-bandwidth OFDM/filter timing'];
artifact_metadata.source_ssb_sha256 = sha256_file(source_ssb);
artifact_metadata.source_tx_sha256 = sha256_file(source_tx);
artifact_metadata.source_mat_sha256 = sha256_file(source_mat);
artifact_metadata.expected_rx6_bytes = expected_rx6_bytes;
artifact_metadata.hardware_validation_status = 'NOT_RUN';
save(target_mat, 'simParameters', 'trBlk', 'artifact_metadata', '-v7');

summary = struct;
summary.schema_version = 1;
summary.profile_id = artifact_metadata.profile_id;
summary.output_directory = output_directory;
summary.ssb_sha256 = sha256_file(target_ssb);
summary.tx_sha256 = sha256_file(target_tx);
summary.mat_reference_sha256 = sha256_file(target_mat);
summary.ssb_sample_count_int16 = count_strict_int16_lines(target_ssb);
summary.tx_sample_count_int16 = count_strict_int16_lines(target_tx);
summary.transport_block_bits = transport_block_size;
summary.ldpc_k = double(ldpc_info.K);
summary.ldpc_c = double(ldpc_info.C);
summary.expected_rx6_bytes = expected_rx6_bytes;
summary.hardware_tx_executed = false;

fprintf(['Generated isolated BW_MODE_LOW artifacts for %s: ', ...
    '%s (no hardware TX)\n'], profile_id, output_directory);
end

function copy_checked(source, target, overwrite)
if isfile(target) && ~overwrite
    error('HELIX:BWLow:RefuseOverwrite', ...
        'Refusing to overwrite existing artifact: %s', target);
end
[copied, message] = copyfile(source, target, 'f');
if ~copied
    error('HELIX:BWLow:Copy', ...
        'Could not copy %s to %s: %s', source, target, message);
end
if ~strcmp(sha256_file(source), sha256_file(target))
    error('HELIX:BWLow:CopyHash', ...
        'Copied artifact differs from its source: %s', target);
end
end

function count = count_strict_int16_lines(path)
file_id = fopen(path, 'r');
if file_id == -1
    error('Could not open %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
count = 0;
line_number = 0;
while true
    line = fgetl(file_id);
    if ~ischar(line)
        break
    end
    line_number = line_number + 1;
    text = strtrim(line);
    if isempty(regexp(text, '^[+-]?\d+$', 'once'))
        error('HELIX:BWLow:Int16Text', ...
            '%s:%d is not one integer.', path, line_number);
    end
    value = str2double(text);
    if ~isfinite(value) || value < -32768 || value > 32767 || ...
            fix(value) ~= value
        error('HELIX:BWLow:Int16Text', ...
            '%s:%d is outside int16.', path, line_number);
    end
    count = count + 1;
end
clear cleanup
if count == 0
    error('HELIX:BWLow:Int16Text', '%s is empty.', path);
end
end

function digest = sha256_file(path)
[status, output] = system(sprintf('sha256sum -- %s', shell_quote(path)));
if status ~= 0
    error('Could not hash %s: %s', path, strtrim(output));
end
tokens = regexp(strtrim(output), '^([0-9a-fA-F]{64})', 'tokens', 'once');
if isempty(tokens)
    error('Could not parse SHA-256 for %s.', path);
end
digest = lower(tokens{1});
end

function quoted = shell_quote(value)
value = char(value);
if contains(value, '''')
    error('Paths containing single quotes are not supported.');
end
quoted = ['''', value, ''''];
end

function require_file(path)
if ~isfile(path)
    error('HELIX:BWLow:MissingSource', 'Source file is missing: %s', path);
end
end

function value = normalize_modulation(value)
value = upper(regexprep(char(string(value)), '[^A-Za-z0-9]', ''));
end

function tf = is_text_scalar(value)
tf = ischar(value) || (isstring(value) && isscalar(value));
end

function path = repo_root()
path = fileparts(fileparts(mfilename('fullpath')));
end

function path = absolute_path(path)
path = char(string(path));
[ok, attributes] = fileattrib(path);
if ok
    path = attributes.Name;
elseif ~is_absolute(path)
    path = fullfile(pwd, path);
end
end

function tf = is_absolute(path)
tf = startsWith(path, filesep) || ...
    ~isempty(regexp(path, '^[A-Za-z]:[\\/]', 'once'));
end
