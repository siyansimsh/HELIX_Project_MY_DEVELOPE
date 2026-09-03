function report = audit_bw_high_ssb_pss_chain(varargin)
%AUDIT_BW_HIGH_SSB_PSS_CHAIN Host-only BW_HIGH PSS model audit.
%
% BW_HIGH uses the direct main RX stream at 491.52 MS/s and the SSB
% detector's single HBF_DS8 branch at 61.44 MS/s.  This audit therefore
% synthesizes the checked-in SSB artifact with the HIGH CP contract, runs
% hb0a/hb0b/hb0c once, and replays the repository PSS pre-filter and
% correlators.  It never accesses RFSoC hardware and never transmits.

parser = inputParser;
parser.FunctionName = mfilename;
addParameter(parser, 'SourcePath', fullfile(repo_root(), 'matlab', ...
    'TX_data', 'QPSK', 'N_RE_145_RATE_490', ...
    'slotFR2_CH1_SSB_TX1.txt'), @is_text_scalar);
addParameter(parser, 'OutputPath', '', @is_text_scalar);
addParameter(parser, 'PlotPath', '', @is_text_scalar);
addParameter(parser, 'Overwrite', false, @(x) islogical(x) && isscalar(x));
parse(parser, varargin{:});

source_path = absolute_path(char(string(parser.Results.SourcePath)));
output_path = char(string(parser.Results.OutputPath));
plot_path = char(string(parser.Results.PlotPath));
if ~isempty(output_path), output_path = absolute_path(output_path); end
if ~isempty(plot_path), plot_path = absolute_path(plot_path); end
if ~isfile(source_path)
    error('HELIX:BWHighPSS:MissingArtifact', ...
        'SSB artifact does not exist: %s', source_path);
end

raw = readmatrix(source_path, 'FileType', 'text');
if ~isvector(raw) || numel(raw) ~= 2016 || any(~isfinite(raw)) || ...
        any(raw ~= fix(raw)) || any(raw < -32768 | raw > 32767)
    error('HELIX:BWHighPSS:ArtifactShape', ...
        'SSB artifact must contain exactly 2016 signed int16 values.');
end
raw = double(raw(:));

% TX_BLOCK_TOP_v2 lane order: eight real lanes followed by eight imaginary
% lanes, with each group reversed before entering the grid builder.
dma_words = reshape(raw, 16, []);
ssb_stream = complex(flipud(dma_words(1:8, :)), ...
                     flipud(dma_words(9:16, :)));
ssb_stream = ssb_stream(:);
if numel(ssb_stream) ~= 1008
    error('HELIX:BWHighPSS:UnpackLength', ...
        'Unpacked SSB stream must contain 1008 complex samples.');
end
ssb_grid = reshape(ssb_stream, 252, 4);
pss_indices = 63:189;
pss_samples = ssb_grid(pss_indices, 1);
pss_corr = zeros(1, 3);
for nid2 = 0:2
    reference = double(nrPSS(nid2));
    pss_corr(nid2 + 1) = normalized_correlation(pss_samples, reference);
end
pss_exact = isequal(pss_samples, 16384 * double(nrPSS(0)));
artifact_ok = pss_exact && pss_corr(1) > 1 - 1e-12 && all(pss_corr(2:3) < 0.01);
assert(artifact_ok, 'HELIX:BWHighPSS:ArtifactSemantics', ...
    'SSB artifact packing or embedded NR PSS semantics are inconsistent.');

% BW_HIGH: 2048-point OFDM at 491.52 MS/s, with the radio-control CP
% contract (first CP=400, subsequent CP=144).  This is intentionally not
% the BW_LOW 30-kHz model, whose first-stage detector input is different.
nfft = 2048;
cp_lengths = [400, 144, 144, 144];
frequency_grid = complex(zeros(nfft, 4));
center_start = (nfft - size(ssb_grid, 1)) / 2 + 1;
frequency_grid(center_start:(center_start + size(ssb_grid, 1) - 1), :) = ssb_grid;
ofdm_symbols = ifft(ifftshift(frequency_grid, 1), nfft, 1) * sqrt(nfft);
with_cp = complex(zeros(sum(nfft + cp_lengths), 1));
cursor = 1;
for symbol_index = 1:4
    cp = cp_lengths(symbol_index);
    symbol = ofdm_symbols(:, symbol_index);
    with_cp(cursor:(cursor + cp - 1)) = symbol((end - cp + 1):end);
    cursor = cursor + cp;
    with_cp(cursor:(cursor + nfft - 1)) = symbol;
    cursor = cursor + nfft;
end
zero_pad_high_samples = 8192;
unquantized = [complex(zeros(zero_pad_high_samples, 1)); with_cp; ...
               complex(zeros(zero_pad_high_samples, 1))];
model_input = complex(double(int16_saturate(real(unquantized))), ...
                      double(int16_saturate(imag(unquantized))));
clipping_count = nnz(real(unquantized) > 32767 | real(unquantized) < -32768 | ...
                     imag(unquantized) > 32767 | imag(unquantized) < -32768);

decoder_directory = fullfile(repo_root(), 'matlab', ...
    'decoding_functions', 'SSB_DECODING');
filter_data = load(fullfile(decoder_directory, 'HBF_64.mat'));
pre_filter_data = load(fullfile(decoder_directory, 'PSS_PRE_FILTER.mat'));
correlator_data = load(fullfile(decoder_directory, 'PSS_filter_coeff.mat'));
required = {'hb0a', 'hb0b', 'hb0c'};
for index = 1:numel(required)
    if ~isfield(filter_data, required{index})
        error('HELIX:BWHighPSS:FilterData', 'HBF_64.mat lacks %s.', required{index});
    end
end
if ~isfield(pre_filter_data, 'pssFilter') || ...
        ~isfield(correlator_data, 'PSS_filter_coeff')
    error('HELIX:BWHighPSS:FilterData', 'PSS filter/correlator data is incomplete.');
end

% The checked-in split8 host model includes Delay(6) before hb0a/b/c.  Run
% both variants and report the peak; the delay is a model-alignment choice,
% not FPGA detector telemetry.
variants = struct('name', {'no_explicit_delay', 'repository_delay6'}, ...
                  'delay_samples', {0, 6});
for variant_index = 1:numel(variants)
    if variants(variant_index).delay_samples == 0
        ddc = dsp.FilterCascade(filter_data.hb0a, filter_data.hb0b, filter_data.hb0c);
    else
        ddc = dsp.FilterCascade(dsp.Delay(6), filter_data.hb0a, ...
            filter_data.hb0b, filter_data.hb0c);
    end
    detector_input = ddc(model_input);
    filtered = pre_filter_data.pssFilter(detector_input);
    if numel(filtered) > 64, filtered = filtered(64:end); end
    correlation_power = zeros(numel(filtered), 3);
    addpath(decoder_directory);
    cleanup_path = onCleanup(@() rmpath(decoder_directory));
    for nid2_index = 1:3
        correlation = PSS_CORRELATION_FCN(double(filtered), ...
            correlator_data.PSS_filter_coeff(:, nid2_index));
        correlation_power(:, nid2_index) = 2 * abs(correlation).^2;
    end
    clear cleanup_path

    hard_threshold = 128 * (2^-12)^2;
    energy_filter = repmat([0; 1], 128, 1);
    energy = 2 * filter(energy_filter, 1, abs(double(filtered)).^2);
    threshold = (10^(-6/10)) * energy;
    threshold(threshold < hard_threshold) = hard_threshold;
    peak_power = max(correlation_power, [], 1);
    peak_index = zeros(1, 3);
    peak_ratio = zeros(1, 3);
    for nid2_index = 1:3
        [~, peak_index(nid2_index)] = max(correlation_power(:, nid2_index));
        peak_ratio(nid2_index) = correlation_power(peak_index(nid2_index), nid2_index) / ...
            threshold(peak_index(nid2_index));
    end
    [~, selected] = max(peak_power);
    variants(variant_index).detected_nid2 = selected - 1;
    variants(variant_index).peak_power = peak_power;
    variants(variant_index).peak_index_one_based = peak_index;
    variants(variant_index).peak_to_dynamic_threshold_ratio = peak_ratio;
    variants(variant_index).sample_count_after_prefilter = numel(filtered);
    variants(variant_index).model_pass = selected == 1 && peak_ratio(1) > 1 && ...
        peak_power(1) > max(peak_power(2:3));
    if variant_index == 1
        plot_power = correlation_power;
        plot_threshold = threshold;
    end
end

% The first PSS correlation peak should be near the end of the first HIGH
% SSB symbol in the 61.44-MS/s detector domain (CP1/8 + 256 samples), with
% filter implementation latency reported separately rather than hidden.
expected_peak_without_filter_latency = zero_pad_high_samples / 8 + ...
    cp_lengths(1) / 8 + nfft / 8;
timing_window = [expected_peak_without_filter_latency - 96, ...
                 expected_peak_without_filter_latency + 96];
timing_ok = all([variants.model_pass]) && ...
    variants(1).peak_index_one_based(1) >= timing_window(1) && ...
    variants(1).peak_index_one_based(1) <= timing_window(2);

report = struct;
report.schema_version = 1;
report.status = ternary(timing_ok, 'PASS', 'REVIEW');
report.scope = ['host-only BW_HIGH SSB artifact, 240-kHz OFDM/CP synthesis, ', ...
    '491.52-to-61.44-MS/s HBF_DS8-equivalent path, PSS pre-filter and ', ...
    'correlator replay; no RFSoC connection and no analog-RF claim'];
report.hardware_tx_executed = false;
report.detector_state_source = 'host model; not FPGA telemetry';
report.source_path = source_path;
report.source_sha256 = sha256_file(source_path);
report.artifact = struct('raw_int16_count', numel(raw), ...
    'unpacked_complex_count', numel(ssb_stream), ...
    'pss_exact_nid2_0_match', pss_exact, ...
    'pss_normalized_correlation', pss_corr);
report.model = struct('input_sample_rate_hz', 491.52e6, ...
    'detector_input_sample_rate_hz', 61.44e6, ...
    'subcarrier_spacing_hz', 240e3, ...
    'ofdm_fft_length', nfft, 'cp_lengths_samples', cp_lengths, ...
    'zero_pad_before_ssb_samples', zero_pad_high_samples, ...
    'input_clipping_count', clipping_count, ...
    'expected_peak_without_filter_latency', expected_peak_without_filter_latency, ...
    'timing_window_one_based', timing_window);
report.variants = variants;
report.checks = struct('artifact_semantics', artifact_ok, ...
    'coefficient_and_nid2', all([variants.model_pass]), ...
    'timing_window', timing_ok);

if ~isempty(plot_path)
    refuse_overwrite(plot_path, parser.Results.Overwrite);
    ensure_parent_directory(plot_path);
    figure_handle = figure('Visible', 'off', 'Color', 'white');
    plot(plot_power(:, 1), 'LineWidth', 1.0); hold on;
    plot(plot_power(:, 2), 'LineWidth', 1.0);
    plot(plot_power(:, 3), 'LineWidth', 1.0);
    plot(plot_threshold, '--k', 'LineWidth', 1.0); grid on;
    xlabel('BW_HIGH host replay detector sample index (61.44 MS/s)');
    ylabel('Correlation power');
    title(sprintf('BW_HIGH host PSS replay | NID2=%d | status=%s', ...
        variants(1).detected_nid2, report.status));
    legend('NID2=0', 'NID2=1', 'NID2=2', 'dynamic threshold', 'Location', 'best');
    exportgraphics(figure_handle, plot_path, 'Resolution', 150);
    close(figure_handle);
    report.plot_path = plot_path;
end
if ~isempty(output_path)
    refuse_overwrite(output_path, parser.Results.Overwrite);
    ensure_parent_directory(output_path);
    write_text(output_path, [jsonencode(report, 'PrettyPrint', true), newline]);
end
fprintf('BW_HIGH host PSS audit: status=%s, NID2=%d, peak/threshold=%.3f, peak index=%d\n', ...
    report.status, variants(1).detected_nid2, ...
    variants(1).peak_to_dynamic_threshold_ratio(1), ...
    variants(1).peak_index_one_based(1));
end

function value = int16_saturate(value)
value = round(value);
value(value > 32767) = 32767;
value(value < -32768) = -32768;
value = int16(value);
end

function value = normalized_correlation(samples, reference)
denominator = norm(samples) * norm(reference);
if denominator == 0, value = 0; else, value = abs(reference' * samples) / denominator; end
end

function digest = sha256_file(path)
[status, output] = system(sprintf('sha256sum -- %s', shell_quote(path)));
if status ~= 0, error('Could not hash %s: %s', path, strtrim(output)); end
tokens = regexp(strtrim(output), '^([0-9a-fA-F]{64})', 'tokens', 'once');
if isempty(tokens), error('Could not parse SHA-256 for %s.', path); end
digest = lower(tokens{1});
end

function quoted = shell_quote(value)
value = char(value);
if contains(value, ''''), error('Paths containing single quotes are not supported.'); end
quoted = ['''', value, ''''];
end

function refuse_overwrite(path, overwrite)
if (isfile(path) || isfolder(path)) && ~overwrite
    error('HELIX:BWHighPSS:RefuseOverwrite', 'Refusing to overwrite %s.', path);
end
end

function ensure_parent_directory(path)
directory = fileparts(path);
if ~isempty(directory) && ~isfolder(directory)
    [made, message] = mkdir(directory);
    if ~made, error('Could not create %s: %s', directory, message); end
end
end

function write_text(path, content)
file_id = fopen(path, 'w');
if file_id == -1, error('Could not open %s.', path); end
cleanup = onCleanup(@() fclose(file_id));
if fwrite(file_id, char(content), 'char') ~= numel(char(content))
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
if ok, path = attributes.Name;
elseif ~startsWith(path, filesep), path = fullfile(pwd, path); end
end

function value = ternary(condition, when_true, when_false)
if condition, value = when_true; else, value = when_false; end
end
