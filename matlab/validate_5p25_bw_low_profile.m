function report = validate_5p25_bw_low_profile(varargin)
%VALIDATE_5P25_BW_LOW_PROFILE Host-only audit for an exact BW-low profile.
%
% This validates MAT semantics, byte-identical frequency-grid reuse, DM-RS
% and PT-RS equivalence, TBS/LDPC dimensions, and caller-supplied RF/path
% bounds. Defaults retain the original 5.25 GHz HFB/VERT2450 audit. It never
% opens a connection to the RFSoC.

parser = inputParser;
parser.FunctionName = mfilename;
addParameter(parser, 'SourceDirectory', ...
    fullfile(repo_root(), 'matlab', 'TX_data', 'QPSK', ...
             'N_RE_145_RATE_490'), @is_text_scalar);
addParameter(parser, 'ArtifactDirectory', ...
    fullfile(repo_root(), 'matlab', 'TX_data_BW_LOW_5P25', 'QPSK', ...
             'N_RE_145_RATE_490'), @is_text_scalar);
addParameter(parser, 'ProfileId', ...
    '5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6', @is_text_scalar);
addParameter(parser, 'MatProfileId', '', @is_text_scalar);
addParameter(parser, 'RxSplit', 'SPLIT6', @is_text_scalar);
addParameter(parser, 'RfProfile', '5p25-hfb-5to6', @is_text_scalar);
addParameter(parser, 'CenterFrequencyMhz', 5250, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x));
addParameter(parser, 'Xm655PathName', 'HFB-5TO6', @is_text_scalar);
addParameter(parser, 'Xm655PathMinMhz', 5000, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x));
addParameter(parser, 'Xm655PathMaxMhz', 6000, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x));
addParameter(parser, 'AntennaOperatingMinMhz', 5150, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x));
addParameter(parser, 'AntennaOperatingMaxMhz', 5350, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x));
addParameter(parser, 'AntennaModel', 'VERT2450', @is_text_scalar);
addParameter(parser, 'RequireAntennaFullGrid', true, ...
    @(x) islogical(x) && isscalar(x));
addParameter(parser, 'IntendedRfEnvironment', ...
    'controlled-indoor-ota', @is_text_scalar);
addParameter(parser, 'RfdcSampleRateMhz', 3932.16, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x) && x > 0);
addParameter(parser, 'PhysicalNyquistZone', 3, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x) && x >= 1 && fix(x) == x);
addParameter(parser, 'NyquistApiValue', 1, ...
    @(x) isnumeric(x) && isscalar(x) && any(x == [1, 2]));
addParameter(parser, 'DacNcoRequestMhz', 5250, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x));
addParameter(parser, 'AdcNcoRequestMhz', -5250, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x));
addParameter(parser, 'ExpectedDacNcoWordHex', ...
    '0x55CC00000000', @is_text_scalar);
addParameter(parser, 'ExpectedAdcNcoWordHex', ...
    '0xAA3400000000', @is_text_scalar);
addParameter(parser, 'EmitEnvironmentAndRfdcNcoMath', false, ...
    @(x) islogical(x) && isscalar(x));
addParameter(parser, 'OutputPath', '', @is_text_scalar);
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, varargin{:});

source_directory = absolute_path(char(string( ...
    parser.Results.SourceDirectory)));
artifact_directory = absolute_path(char(string( ...
    parser.Results.ArtifactDirectory)));
output_path = char(string(parser.Results.OutputPath));
profile_id = char(string(parser.Results.ProfileId));
mat_profile_id = char(string(parser.Results.MatProfileId));
if isempty(mat_profile_id)
    mat_profile_id = profile_id;
end
rx_split = upper(char(string(parser.Results.RxSplit)));
if ~ismember(rx_split, {'SPLIT6', 'SPLIT7_2X'})
    error('HELIX:BWLow:RxSplit', ...
        'Host validator supports only SPLIT6 or SPLIT7_2x.');
end
if strcmp(rx_split, 'SPLIT7_2X')
    rx_split = 'SPLIT7_2x';
end
rf_profile = char(string(parser.Results.RfProfile));
center_frequency_mhz = double(parser.Results.CenterFrequencyMhz);
xm655_path_name = char(string(parser.Results.Xm655PathName));
xm655_path_min_mhz = double(parser.Results.Xm655PathMinMhz);
xm655_path_max_mhz = double(parser.Results.Xm655PathMaxMhz);
antenna_operating_min_mhz = ...
    double(parser.Results.AntennaOperatingMinMhz);
antenna_operating_max_mhz = ...
    double(parser.Results.AntennaOperatingMaxMhz);
antenna_model = char(string(parser.Results.AntennaModel));
require_antenna_full_grid = parser.Results.RequireAntennaFullGrid;
intended_rf_environment = ...
    char(string(parser.Results.IntendedRfEnvironment));
rfdc_sample_rate_mhz = double(parser.Results.RfdcSampleRateMhz);
physical_nyquist_zone = double(parser.Results.PhysicalNyquistZone);
nyquist_api_value = double(parser.Results.NyquistApiValue);
dac_nco_request_mhz = double(parser.Results.DacNcoRequestMhz);
adc_nco_request_mhz = double(parser.Results.AdcNcoRequestMhz);
expected_dac_nco_word_hex = ...
    char(string(parser.Results.ExpectedDacNcoWordHex));
expected_adc_nco_word_hex = ...
    char(string(parser.Results.ExpectedAdcNcoWordHex));
emit_environment_and_rfdc_nco_math = ...
    parser.Results.EmitEnvironmentAndRfdcNcoMath;
if ~isempty(output_path)
    output_path = absolute_path(output_path);
end

source_ssb = fullfile(source_directory, 'slotFR2_CH1_SSB_TX1.txt');
source_tx = fullfile(source_directory, 'slotFR2_CH1_7.2x_TX1.txt');
source_mat = fullfile(source_directory, 'slotFR2_CH1_NRE145.mat');
target_ssb = fullfile(artifact_directory, 'slotFR2_CH1_SSB_TX1.txt');
target_tx = fullfile(artifact_directory, 'slotFR2_CH1_7.2x_TX1.txt');
target_mat = fullfile(artifact_directory, 'slotFR2_CH1_NRE145.mat');
paths = {source_ssb, source_tx, source_mat, ...
         target_ssb, target_tx, target_mat};
for index = 1:numel(paths)
    if ~isfile(paths{index})
        error('HELIX:BWLow:MissingArtifact', ...
            'Required file is missing: %s', paths{index});
    end
end

source = load(source_mat, 'simParameters', 'trBlk');
target = load(target_mat, 'simParameters', 'trBlk', 'artifact_metadata');
if ~isfield(target, 'simParameters') || ~isfield(target, 'trBlk') || ...
        ~isfield(target, 'artifact_metadata')
    error('HELIX:BWLow:ReferenceFields', ...
        'BW-low MAT lacks required minimal fields.');
end
if isfield(target, 'FPGA_INFO')
    error('HELIX:BWLow:StaleFPGAInfo', ...
        'BW-low MAT must not carry stale BW_MODE_HIGH FPGA_INFO.');
end

source_carrier = source.simParameters.Carrier;
source_pdsch = source.simParameters.PDSCH;
source_extension = source.simParameters.PDSCHExtension;
target_carrier = target.simParameters.Carrier;
target_pdsch = target.simParameters.PDSCH;
target_extension = target.simParameters.PDSCHExtension;

mat_semantics = ...
    double(source_carrier.SubcarrierSpacing) == 240 && ...
    double(target_carrier.SubcarrierSpacing) == 30 && ...
    double(target_carrier.NSizeGrid) == 145 && ...
    strcmp(normalize_modulation(target_pdsch.Modulation), 'QPSK') && ...
    numel(target_pdsch.PRBSet) == 145 && ...
    round(double(target_extension.TargetCodeRate) * 1024) == 490 && ...
    strcmp(char(string(target.artifact_metadata.bandwidth_mode)), ...
           'BW_MODE_LOW') && ...
    strcmp(char(string(target.artifact_metadata.profile_id)), mat_profile_id) && ...
    strcmp(char(string(target.artifact_metadata.hardware_validation_status)), ...
           'NOT_RUN');
assert(mat_semantics, 'HELIX:BWLow:MATSemantics', ...
    'BW-low MAT semantic signature is invalid.');

[source_pdsch_indices, source_info] = ...
    nrPDSCHIndices(source_carrier, source_pdsch);
[target_pdsch_indices, target_info] = ...
    nrPDSCHIndices(target_carrier, target_pdsch);
source_dmrs = nrPDSCHDMRS(source_carrier, source_pdsch);
target_dmrs = nrPDSCHDMRS(target_carrier, target_pdsch);
source_dmrs_indices = nrPDSCHDMRSIndices(source_carrier, source_pdsch);
target_dmrs_indices = nrPDSCHDMRSIndices(target_carrier, target_pdsch);
source_ptrs = nrPDSCHPTRS(source_carrier, source_pdsch);
target_ptrs = nrPDSCHPTRS(target_carrier, target_pdsch);
source_ptrs_indices = nrPDSCHPTRSIndices(source_carrier, source_pdsch);
target_ptrs_indices = nrPDSCHPTRSIndices(target_carrier, target_pdsch);

frequency_grid_equivalence = ...
    isequal(source_pdsch_indices, target_pdsch_indices) && ...
    isequal(source_info, target_info);
dmrs_equivalence = isequal(source_dmrs, target_dmrs) && ...
    isequal(source_dmrs_indices, target_dmrs_indices);
ptrs_equivalence = isequal(source_ptrs, target_ptrs) && ...
    isequal(source_ptrs_indices, target_ptrs_indices);
assert(frequency_grid_equivalence, ...
    'HELIX:BWLow:GridEquivalence', 'PDSCH grid mapping changed.');
assert(dmrs_equivalence, ...
    'HELIX:BWLow:DMRSEquivalence', 'DM-RS mapping changed.');
assert(ptrs_equivalence, ...
    'HELIX:BWLow:PTRSEquivalence', 'PT-RS mapping changed.');

source_artifacts_unchanged = ...
    strcmp(sha256_file(source_ssb), sha256_file(target_ssb)) && ...
    strcmp(sha256_file(source_tx), sha256_file(target_tx)) && ...
    count_strict_int16_lines(target_ssb) == 2016 && ...
    count_strict_int16_lines(target_tx) == 145 * 12 * 14 * 2;
assert(source_artifacts_unchanged, ...
    'HELIX:BWLow:ArtifactReuse', ...
    'Copied frequency-grid artifacts changed or have the wrong shape.');

transport_block_size = nrTBS( ...
    target_pdsch.Modulation, target_pdsch.NumLayers, ...
    numel(target_pdsch.PRBSet), target_info.NREPerPRB, ...
    target_extension.TargetCodeRate, target_extension.XOverhead);
ldpc_info = nrDLSCHInfo( ...
    transport_block_size, target_extension.TargetCodeRate);
expected_rx6_bytes = double(ldpc_info.K) * double(ldpc_info.C) / 8;
expected_rx7_2x_bytes = double(target_carrier.NSizeGrid) * 12 * 14 * 2 * 2;
rx7_2x_grid_byte_contract = expected_rx7_2x_bytes == 97440;
if strcmp(rx_split, 'SPLIT7_2x')
    expected_rx_bytes = expected_rx7_2x_bytes;
else
    expected_rx_bytes = expected_rx6_bytes;
end
tbs_ldpc_dimensions = ...
    isequal(source.trBlk(:), target.trBlk(:)) && ...
    numel(target.trBlk) == transport_block_size && ...
    expected_rx6_bytes == 2904;
assert(tbs_ldpc_dimensions, ...
    'HELIX:BWLow:LDPCDimensions', ...
    'TBS, trBlk, or RX6 K*C dimensions are inconsistent.');

nominal_bandwidth_mhz = 145 * 12 * 0.030;
lower_edge_mhz = center_frequency_mhz - nominal_bandwidth_mhz / 2;
upper_edge_mhz = center_frequency_mhz + nominal_bandwidth_mhz / 2;
xm655_path_edges = lower_edge_mhz >= xm655_path_min_mhz && ...
    upper_edge_mhz <= xm655_path_max_mhz;
antenna_operating_band_edges = ...
    lower_edge_mhz >= antenna_operating_min_mhz && ...
    upper_edge_mhz <= antenna_operating_max_mhz;
rf_band_edges = xm655_path_edges && ...
    (~require_antenna_full_grid || antenna_operating_band_edges);
assert(rf_band_edges, 'HELIX:BWLow:RFBandEdges', ...
    'Nominal grid exceeds the selected XM655 or required antenna band.');

half_sample_rate_mhz = rfdc_sample_rate_mhz / 2;
zone_lower_mhz = (physical_nyquist_zone - 1) * half_sample_rate_mhz;
zone_upper_mhz = physical_nyquist_zone * half_sample_rate_mhz;
expected_api_value = 2 - mod(physical_nyquist_zone, 2);
dac_effective_nco_mhz = folded_nco_mhz( ...
    dac_nco_request_mhz, nyquist_api_value, rfdc_sample_rate_mhz);
adc_effective_nco_mhz = folded_nco_mhz( ...
    adc_nco_request_mhz, nyquist_api_value, rfdc_sample_rate_mhz);
dac_nco_word_hex = expected_nco_word_hex( ...
    dac_nco_request_mhz, nyquist_api_value, rfdc_sample_rate_mhz);
adc_nco_word_hex = expected_nco_word_hex( ...
    adc_nco_request_mhz, nyquist_api_value, rfdc_sample_rate_mhz);
rfdc_nco_math = ...
    center_frequency_mhz >= zone_lower_mhz && ...
    center_frequency_mhz <= zone_upper_mhz && ...
    nyquist_api_value == expected_api_value && ...
    abs(abs(dac_nco_request_mhz) - center_frequency_mhz) < 1e-9 && ...
    abs(abs(adc_nco_request_mhz) - center_frequency_mhz) < 1e-9 && ...
    sign(dac_nco_request_mhz) == 1 && ...
    sign(adc_nco_request_mhz) == -1 && ...
    abs(dac_effective_nco_mhz) <= half_sample_rate_mhz && ...
    abs(adc_effective_nco_mhz) <= half_sample_rate_mhz && ...
    strcmpi(dac_nco_word_hex, expected_dac_nco_word_hex) && ...
    strcmpi(adc_nco_word_hex, expected_adc_nco_word_hex);
assert(rfdc_nco_math, 'HELIX:BWLow:RFDCNcoMath', ...
    'RFDC zone, request signs, folding, or expected 48-bit NCO words differ.');
if nyquist_api_value == 1
    nyquist_parity = 'odd';
else
    nyquist_parity = 'even';
end

report = struct;
report.schema_version = 1;
report.profile_id = profile_id;
report.status = 'PASS';
if emit_environment_and_rfdc_nco_math
    report.validation_scope = [ ...
        'host-only artifact, MATLAB semantic, grid-equivalence, and ', ...
        'nominal band-edge/RFDC-NCO math checks; no RFSoC connection ', ...
        'and no analog-RF claim'];
else
    report.validation_scope = [ ...
        'host-only artifact, MATLAB semantic, grid-equivalence, and ', ...
        'nominal band-edge checks; no RFSoC connection and no ', ...
        'analog-RF claim'];
end
report.hardware_tx_executed = false;
report.rx_split = rx_split;
report.rf_profile = rf_profile;
report.center_frequency_mhz = center_frequency_mhz;
report.path = xm655_path_name;
report.antenna_model = antenna_model;
report.antenna_operating_band_mhz = ...
    [antenna_operating_min_mhz, antenna_operating_max_mhz];
if emit_environment_and_rfdc_nco_math
    report.antenna_full_grid_coverage_required = require_antenna_full_grid;
    report.intended_rf_environment = intended_rf_environment;
    report.matlab_release = version('-release');
    report.matlab_version = version;
    report.rfdc_sample_rate_mhz = rfdc_sample_rate_mhz;
    report.physical_nyquist_zone = physical_nyquist_zone;
    report.nyquist_api_value = nyquist_api_value;
    report.nyquist_parity = nyquist_parity;
    report.dac_nco_request_mhz = dac_nco_request_mhz;
    report.adc_nco_request_mhz = adc_nco_request_mhz;
    report.dac_effective_nco_mhz = dac_effective_nco_mhz;
    report.adc_effective_nco_mhz = adc_effective_nco_mhz;
    report.expected_dac_nco_word_hex = dac_nco_word_hex;
    report.expected_adc_nco_word_hex = adc_nco_word_hex;
end
report.nominal_bandwidth_mhz = nominal_bandwidth_mhz;
report.lower_edge_mhz = lower_edge_mhz;
report.upper_edge_mhz = upper_edge_mhz;
report.transport_block_bits = transport_block_size;
report.ldpc_k = double(ldpc_info.K);
report.ldpc_c = double(ldpc_info.C);
report.expected_rx6_bytes = expected_rx6_bytes;
report.expected_rx_bytes = expected_rx_bytes;
if strcmp(rx_split, 'SPLIT7_2x')
    report.source_mat_profile_id = mat_profile_id;
    report.expected_rx7_2x_bytes = expected_rx7_2x_bytes;
    report.rx_grid_contract = struct( ...
        'active_subcarriers', double(target_carrier.NSizeGrid) * 12, ...
        'symbols_per_slot', 14, ...
        'complex_components', 2, ...
        'bytes_per_component', 2, ...
        'expected_bytes', expected_rx7_2x_bytes, ...
        'udp_payload_bytes', 8192, ...
        'expected_udp_datagrams', ceil(expected_rx7_2x_bytes / 8192), ...
        'full_udp_datagrams', floor(expected_rx7_2x_bytes / 8192), ...
        'last_udp_datagram_bytes', mod(expected_rx7_2x_bytes, 8192));
end
report.artifacts = struct( ...
    'ssb_sha256', sha256_file(target_ssb), ...
    'tx_sha256', sha256_file(target_tx), ...
    'mat_reference_sha256', sha256_file(target_mat));
report.checks = struct( ...
    'mat_semantics', mat_semantics, ...
    'source_artifacts_unchanged', source_artifacts_unchanged, ...
    'frequency_grid_equivalence', frequency_grid_equivalence, ...
    'dmrs_equivalence', dmrs_equivalence, ...
    'ptrs_equivalence', ptrs_equivalence, ...
    'tbs_ldpc_dimensions', tbs_ldpc_dimensions, ...
    'xm655_path_edges', xm655_path_edges, ...
    'antenna_operating_band_edges', antenna_operating_band_edges, ...
    'rf_band_edges', rf_band_edges);
if emit_environment_and_rfdc_nco_math
    report.checks.rfdc_nco_math = rfdc_nco_math;
    if ~require_antenna_full_grid
        report.checks = rmfield( ...
            report.checks, 'antenna_operating_band_edges');
        report.checks.antenna_operating_band_status = ...
            'NOT_APPLICABLE_CONDUCTED';
    end
end
if strcmp(rx_split, 'SPLIT7_2x')
    report.checks.rx7_2x_grid_byte_contract = ...
        rx7_2x_grid_byte_contract;
end

if ~isempty(output_path)
    if isfile(output_path) && ~parser.Results.Overwrite
        error('HELIX:BWLow:RefuseOverwrite', ...
            'Refusing to overwrite validation report: %s', output_path);
    end
    output_directory = fileparts(output_path);
    if ~isempty(output_directory) && ~isfolder(output_directory)
        [made, message] = mkdir(output_directory);
        if ~made
            error('HELIX:BWLow:OutputDirectory', ...
                'Could not create %s: %s', output_directory, message);
        end
    end
    write_text(output_path, ...
        [jsonencode(report, 'PrettyPrint', true), newline]);
end

fprintf(['%.3f GHz BW_MODE_LOW validation PASS: %.4f-%.4f MHz, ', ...
    '%s=%d bytes (host-only; no TX)\n'], ...
    center_frequency_mhz / 1000, lower_edge_mhz, upper_edge_mhz, ...
    rx_split, expected_rx_bytes);
end

function effective_mhz = folded_nco_mhz( ...
        requested_mhz, nyquist_api_value, sample_rate_mhz)
half_sample_rate_mhz = sample_rate_mhz / 2;
needs_folding = requested_mhz < -half_sample_rate_mhz || ...
    requested_mhz > half_sample_rate_mhz;
effective_mhz = requested_mhz;
while effective_mhz < -half_sample_rate_mhz
    effective_mhz = effective_mhz + sample_rate_mhz;
end
while effective_mhz > half_sample_rate_mhz
    effective_mhz = effective_mhz - sample_rate_mhz;
end
if needs_folding && nyquist_api_value == 2 && effective_mhz ~= 0
    effective_mhz = -effective_mhz;
end
end

function word_hex = expected_nco_word_hex( ...
        requested_mhz, nyquist_api_value, sample_rate_mhz)
effective_mhz = folded_nco_mhz( ...
    requested_mhz, nyquist_api_value, sample_rate_mhz);
scaled = effective_mhz * 2^48 / sample_rate_mhz;
word = mod(fix(scaled), 2^48);
word_hex = ['0x', upper(dec2hex(word, 12))];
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

function write_text(path, content)
file_id = fopen(path, 'w');
if file_id == -1
    error('Could not open %s for writing.', path);
end
cleanup = onCleanup(@() fclose(file_id));
count = fwrite(file_id, char(content), 'char');
if count ~= numel(char(content))
    error('Short write to %s.', path);
end
clear cleanup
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
