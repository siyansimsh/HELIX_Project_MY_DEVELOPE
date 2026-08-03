function report = audit_bw_low_ssb_pss_chain(varargin)
%AUDIT_BW_LOW_SSB_PSS_CHAIN Host-only audit of the HELIX BW-low PSS path.
%
% The audit reproduces the SSB LBM lane ordering implemented by
% TX_BLOCK_TOP_v2, verifies the embedded NR PSS sequence, synthesizes the
% four SSB OFDM symbols at 61.44 MS/s, and runs the repository's x8
% downsampler, PSS pre-filter, and three PSS correlators. It never opens an
% RFSoC connection and never transmits.

parser = inputParser;
parser.FunctionName = mfilename;
addParameter(parser, 'SourcePath', fullfile(repo_root(), 'matlab', ...
    'TX_data_BW_LOW_5P25', 'QPSK', 'N_RE_145_RATE_490', ...
    'slotFR2_CH1_SSB_TX1.txt'), @is_text_scalar);
addParameter(parser, 'OutputPath', '', @is_text_scalar);
addParameter(parser, 'PlotPath', '', @is_text_scalar);
addParameter(parser, 'RtlStimulusPath', '', @is_text_scalar);
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, varargin{:});

source_path = absolute_path(char(string(parser.Results.SourcePath)));
output_path = char(string(parser.Results.OutputPath));
plot_path = char(string(parser.Results.PlotPath));
rtl_stimulus_path = char(string(parser.Results.RtlStimulusPath));
if ~isempty(output_path)
    output_path = absolute_path(output_path);
end
if ~isempty(plot_path)
    plot_path = absolute_path(plot_path);
end
if ~isempty(rtl_stimulus_path)
    rtl_stimulus_path = absolute_path(rtl_stimulus_path);
end
if ~isfile(source_path)
    error('HELIX:BWLowPSS:MissingArtifact', ...
        'SSB artifact does not exist: %s', source_path);
end

raw = readmatrix(source_path, 'FileType', 'text');
if ~isvector(raw) || numel(raw) ~= 2016 || any(~isfinite(raw)) || ...
        any(raw ~= fix(raw)) || any(raw < -32768 | raw > 32767)
    error('HELIX:BWLowPSS:ArtifactShape', ...
        'SSB artifact must contain exactly 2016 signed int16 values.');
end
raw = double(raw(:));

% Each DMA word contains eight real samples followed by eight imaginary
% samples. TX_BLOCK_TOP_v2 maps input lane ii to b0_data_{re,im}(7-ii),
% then emits b0_data(0), b0_data(1), ...; therefore each group of eight
% lanes is reversed before the complex stream reaches txBuildGrid.
dma_words = reshape(raw, 16, []);
real_lanes = flipud(dma_words(1:8, :));
imag_lanes = flipud(dma_words(9:16, :));
ssb_stream = complex(real_lanes(:), imag_lanes(:));
if numel(ssb_stream) ~= 1008
    error('HELIX:BWLowPSS:UnpackLength', ...
        'Unpacked SSB stream must contain 1008 complex samples.');
end

% n_re=145 is odd, so radio_control adds six guard samples to each side of
% every 240-subcarrier SSB symbol. The LBM payload is therefore 4*252.
ssb_grid = reshape(ssb_stream, 252, 4);
nonzero_counts = sum(ssb_grid ~= 0, 1);
first_nonzero = zeros(1, 4);
last_nonzero = zeros(1, 4);
for symbol_index = 1:4
    occupied = find(ssb_grid(:, symbol_index) ~= 0);
    first_nonzero(symbol_index) = occupied(1);
    last_nonzero(symbol_index) = occupied(end);
end

pss_indices = 63:189;
pss_samples = ssb_grid(pss_indices, 1);
pss_correlations = zeros(1, 3);
for nid2 = 0:2
    reference = double(nrPSS(nid2));
    pss_correlations(nid2 + 1) = normalized_correlation( ...
        pss_samples, reference);
end
expected_pss = 16384 * double(nrPSS(0));
pss_exact_match = isequal(pss_samples, expected_pss);

artifact_checks = ...
    isequal(nonzero_counts, [127, 240, 223, 240]) && ...
    isequal(first_nonzero, [63, 7, 7, 7]) && ...
    isequal(last_nonzero, [189, 246, 246, 246]) && ...
    pss_exact_match && ...
    abs(pss_correlations(1) - 1.0) < 1e-12 && ...
    all(pss_correlations(2:3) < 0.01);
assert(artifact_checks, 'HELIX:BWLowPSS:ArtifactSemantics', ...
    'SSB artifact packing or embedded PSS semantics are inconsistent.');

% Synthesize the exact four frequency-domain SSB symbols through a
% 2048-point, 30 kHz OFDM modulator at 61.44 MS/s. The four SSB symbols use
% the regular 144-sample CP. Zero padding lets the model filters settle.
nfft = 2048;
cp_length = 144;
center_start = (nfft - size(ssb_grid, 1)) / 2 + 1;
frequency_grid = complex(zeros(nfft, 4));
frequency_grid(center_start:(center_start + size(ssb_grid, 1) - 1), :) = ...
    ssb_grid;
ofdm_symbols = ifft(ifftshift(frequency_grid, 1), nfft, 1) * sqrt(nfft);
with_cp = [ofdm_symbols((end - cp_length + 1):end, :); ofdm_symbols];
unquantized_model_input = [complex(zeros(8192, 1)); with_cp(:); ...
                           complex(zeros(8192, 1))];
model_input = complex( ...
    double(int16_saturate(real(unquantized_model_input))), ...
    double(int16_saturate(imag(unquantized_model_input))));
input_clipping_count = nnz( ...
    real(unquantized_model_input) > 32767 | ...
    real(unquantized_model_input) < -32768 | ...
    imag(unquantized_model_input) > 32767 | ...
    imag(unquantized_model_input) < -32768);

decoder_directory = fullfile(repo_root(), 'matlab', ...
    'decoding_functions', 'SSB_DECODING');
filter_data = load(fullfile(decoder_directory, 'HBF_64.mat'));
pre_filter_data = load(fullfile(decoder_directory, 'PSS_PRE_FILTER.mat'));
correlator_data = load(fullfile(decoder_directory, ...
    'PSS_filter_coeff.mat'));
required_halfbands = {'hb1', 'hb2', 'hb3'};
for index = 1:numel(required_halfbands)
    if ~isfield(filter_data, required_halfbands{index})
        error('HELIX:BWLowPSS:FilterData', ...
            'HBF_64.mat lacks %s.', required_halfbands{index});
    end
end
if ~isfield(pre_filter_data, 'pssFilter') || ...
        ~isfield(correlator_data, 'PSS_filter_coeff')
    error('HELIX:BWLowPSS:FilterData', ...
        'Repository PSS filter data is incomplete.');
end

ddc2 = dsp.FilterCascade(filter_data.hb1, filter_data.hb2, ...
    filter_data.hb3);
downsampled = ddc2(model_input);
filtered = pre_filter_data.pssFilter(downsampled);

addpath(decoder_directory);
path_cleanup = onCleanup(@() rmpath(decoder_directory));
correlation_power = zeros(numel(filtered), 3);
for nid2 = 1:3
    correlation = PSS_CORRELATION_FCN(double(filtered), ...
        correlator_data.PSS_filter_coeff(:, nid2));
    correlation_power(:, nid2) = 2 * abs(correlation).^2;
end

hard_threshold = 128 * (2^-12)^2;
energy_filter = repmat([0; 1], 128, 1);
energy = 2 * filter(energy_filter, 1, abs(double(filtered)).^2);
dynamic_threshold = (10^(-6/10)) * energy;
dynamic_threshold(dynamic_threshold < hard_threshold) = hard_threshold;

peak_power = max(correlation_power, [], 1);
peak_index = zeros(1, 3);
peak_to_threshold = zeros(1, 3);
for nid2 = 1:3
    [~, peak_index(nid2)] = max(correlation_power(:, nid2));
    peak_to_threshold(nid2) = correlation_power(peak_index(nid2), nid2) / ...
        dynamic_threshold(peak_index(nid2));
end
[~, detected_nid2_one_based] = max(peak_power);
detected_nid2 = detected_nid2_one_based - 1;
detector_pass = detected_nid2 == 0 && peak_to_threshold(1) > 1 && ...
    peak_power(1) > max(peak_power(2:3));
assert(detector_pass, 'HELIX:BWLowPSS:DetectorModel', ...
    'Repository BW-low PSS model did not detect NID2=0.');

report = struct;
report.schema_version = 1;
report.status = 'PASS';
report.scope = ['host-only SSB LBM unpack, NR PSS semantic check, ', ...
    'ideal OFDM synthesis, x8 DDC, PSS pre-filter, and correlator model; ', ...
    'no RFSoC connection and no analog-RF claim'];
report.hardware_tx_executed = false;
report.source_path = source_path;
report.source_sha256 = sha256_file(source_path);
report.raw_int16_count = numel(raw);
report.unpacked_complex_count = numel(ssb_stream);
report.grid_shape = [size(ssb_grid, 1), size(ssb_grid, 2)];
report.nonzero_count_per_symbol = nonzero_counts;
report.first_nonzero_index_one_based = first_nonzero;
report.last_nonzero_index_one_based = last_nonzero;
report.pss_symbol_one_based = 1;
report.pss_subcarrier_range_one_based = [pss_indices(1), pss_indices(end)];
report.pss_exact_nid2_0_match = pss_exact_match;
report.pss_normalized_correlation = struct( ...
    'nid2_0', pss_correlations(1), ...
    'nid2_1', pss_correlations(2), ...
    'nid2_2', pss_correlations(3));
report.model = struct( ...
    'input_sample_rate_hz', 61.44e6, ...
    'detector_sample_rate_hz', 7.68e6, ...
    'subcarrier_spacing_hz', 30e3, ...
    'input_quantization', 'signed int16, round-to-nearest, saturating', ...
    'input_clipping_count', input_clipping_count, ...
    'ofdm_fft_length', nfft, ...
    'detector_fft_equivalent_length', 256, ...
    'detected_nid2', detected_nid2, ...
    'correlation_peak_index_one_based', peak_index, ...
    'correlation_peak_power', peak_power, ...
    'peak_to_dynamic_threshold_ratio', peak_to_threshold, ...
    'pass', detector_pass);
report.checks = struct( ...
    'artifact_semantics', artifact_checks, ...
    'repository_detector_model', detector_pass);

if ~isempty(plot_path)
    refuse_overwrite(plot_path, parser.Results.Overwrite);
    ensure_parent_directory(plot_path);
    figure_handle = figure('Visible', 'off');
    plot(correlation_power(:, 1), 'LineWidth', 1.0);
    hold on
    plot(correlation_power(:, 2), 'LineWidth', 1.0);
    plot(correlation_power(:, 3), 'LineWidth', 1.0);
    plot(dynamic_threshold, '--k', 'LineWidth', 1.0);
    grid on
    xlabel('7.68 MS/s sample index');
    ylabel('Correlation power');
    title('HELIX BW-low host-only PSS detector audit');
    legend('NID2=0', 'NID2=1', 'NID2=2', 'Dynamic threshold', ...
        'Location', 'best');
    exportgraphics(figure_handle, plot_path);
    close(figure_handle);
    report.plot_path = plot_path;
end

if ~isempty(rtl_stimulus_path)
    refuse_overwrite(rtl_stimulus_path, parser.Results.Overwrite);
    ensure_parent_directory(rtl_stimulus_path);
    write_iq_stimulus(rtl_stimulus_path, model_input);
    report.rtl_stimulus_path = rtl_stimulus_path;
    report.rtl_stimulus_samples = numel(model_input);
end

if ~isempty(output_path)
    refuse_overwrite(output_path, parser.Results.Overwrite);
    ensure_parent_directory(output_path);
    write_text(output_path, ...
        [jsonencode(report, 'PrettyPrint', true), newline]);
end

fprintf(['BW-low SSB/PSS chain PASS: artifact NID2=0 corr=%.6f, ', ...
    'model peak/threshold=%.3f (host-only; no TX)\n'], ...
    pss_correlations(1), peak_to_threshold(1));
clear path_cleanup
end

function values = int16_saturate(values)
values = round(values);
values(values > 32767) = 32767;
values(values < -32768) = -32768;
values = int16(values);
end

function write_iq_stimulus(path, samples)
file_id = fopen(path, 'w');
if file_id == -1
    error('Could not open %s for writing.', path);
end
cleanup = onCleanup(@() fclose(file_id));
for index = 1:numel(samples)
    count = fprintf(file_id, '%d %d\n', ...
        int16(real(samples(index))), int16(imag(samples(index))));
    if count <= 0
        error('Short write to %s at sample %d.', path, index);
    end
end
clear cleanup
end

function value = normalized_correlation(samples, reference)
denominator = norm(samples) * norm(reference);
if denominator == 0
    value = 0;
else
    value = abs(reference' * samples) / denominator;
end
end

function digest = sha256_file(path)
[status, output] = system(sprintf('sha256sum -- %s', shell_quote(path)));
if status ~= 0
    error('Could not hash %s: %s', path, strtrim(output));
end
tokens = regexp(strtrim(output), '^([0-9a-fA-F]{64})', ...
    'tokens', 'once');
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

function refuse_overwrite(path, overwrite)
if (isfile(path) || isfolder(path)) && ~overwrite
    error('HELIX:BWLowPSS:RefuseOverwrite', ...
        'Refusing to overwrite existing output: %s', path);
end
end

function ensure_parent_directory(path)
directory = fileparts(path);
if ~isempty(directory) && ~isfolder(directory)
    [made, message] = mkdir(directory);
    if ~made
        error('HELIX:BWLowPSS:OutputDirectory', ...
            'Could not create %s: %s', directory, message);
    end
end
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
