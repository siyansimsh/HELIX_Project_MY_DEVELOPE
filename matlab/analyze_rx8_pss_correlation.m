function report = analyze_rx8_pss_correlation(result_or_manifest, varargin)
%ANALYZE_RX8_PSS_CORRELATION Host replay of the repository RX8 PSS front-end.
%
% This tool reads an existing RX8 raw packet and replays the checked-in
% HBF/8, PSS pre-filter, and three PSS correlators.  It writes a JSON report
% and a PNG correlation plot beside the RX8 visibility analysis.  It never
% accesses hardware and never claims to expose FPGA detector state.

parser = inputParser;
parser.FunctionName = mfilename;
addRequired(parser, 'result_or_manifest', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'PacketIndex', 0, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x) && x >= 0 && x == fix(x));
addParameter(parser, 'OutputDir', '', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, result_or_manifest, varargin{:});

result_input = char(string(result_or_manifest));
if isfolder(result_input)
    result_dir = absolute_path(result_input);
elseif isfile(result_input) && strcmpi(fileparts_name(result_input), 'manifest.json')
    result_dir = absolute_path(fileparts(result_input));
else
    error('HELIX:RX8PSS:Input', ...
        'Expected an RX8 result directory or manifest.json: %s', result_input);
end

manifest_path = fullfile(result_dir, 'manifest.json');
manifest = jsondecode(fileread(manifest_path));
if ~strcmpi(char(string(manifest.phy.rx_split)), 'SPLIT8')
    error('HELIX:RX8PSS:Split', 'Manifest must describe SPLIT8.');
end
expected_bytes = 123792;
if manifest.capture.expected_rx_bytes_per_packet ~= expected_bytes || ...
        manifest.capture.rx_bytes_per_packet ~= expected_bytes
    error('HELIX:RX8PSS:Bytes', ...
        'Manifest RX8 byte contract must be %d.', expected_bytes);
end

packet_index = double(parser.Results.PacketIndex);
packet_path = fullfile(result_dir, 'raw', ...
    sprintf('Packet_%d.bin', packet_index));
if ~isfile(packet_path)
    error('HELIX:RX8PSS:Packet', 'Missing RX8 packet: %s', packet_path);
end

output_dir = char(string(parser.Results.OutputDir));
if isempty(output_dir)
    output_dir = fullfile(result_dir, 'analysis', 'rx8_visibility');
else
    output_dir = absolute_path(output_dir);
end
if ~isfolder(output_dir)
    [made, message] = mkdir(output_dir);
    if ~made
        error('HELIX:RX8PSS:OutputDirectory', ...
            'Could not create %s: %s', output_dir, message);
    end
end
json_path = fullfile(output_dir, sprintf('Packet_%d_pss_correlation.json', packet_index));
plot_path = fullfile(output_dir, sprintf('Packet_%d_pss_correlation.png', packet_index));
if ~parser.Results.Overwrite && (isfile(json_path) || isfile(plot_path))
    error('HELIX:RX8PSS:RefuseOverwrite', ...
        'Refusing to overwrite existing PSS output below %s.', output_dir);
end

% RX8 packing: signed int16 I0 I1 Q0 Q1 per 64-bit beat.
file_id = fopen(packet_path, 'rb', 'ieee-le');
if file_id == -1
    error('HELIX:RX8PSS:Read', 'Could not open %s.', packet_path);
end
cleanup = onCleanup(@() fclose(file_id));
raw = double(fread(file_id, Inf, '*int16'));
clear cleanup
if numel(raw) ~= expected_bytes / 2 || mod(numel(raw), 4) ~= 0
    error('HELIX:RX8PSS:Shape', ...
        'Expected %d int16 words, received %d.', expected_bytes / 2, numel(raw));
end
lanes = reshape(raw, 4, []);
samples = complex(lanes(1:2, :), lanes(3:4, :));
samples = samples(:);

decoder_dir = fullfile(fileparts(fileparts(mfilename('fullpath'))), ...
    'matlab', 'decoding_functions', 'SSB_DECODING');
filter_data = load(fullfile(decoder_dir, 'HBF_64.mat'));
pre_filter_data = load(fullfile(decoder_dir, 'PSS_PRE_FILTER.mat'));
correlator_data = load(fullfile(decoder_dir, 'PSS_filter_coeff.mat'));
bandwidth_mode = char(string(manifest.phy.bandwidth_mode));
switch upper(bandwidth_mode)
    case 'BW_MODE_HIGH'
        required_halfbands = {'hb0a', 'hb0b', 'hb0c'};
        input_sample_rate_hz = 491.52e6;
        detector_sample_rate_hz = 61.44e6;
    case 'BW_MODE_LOW'
        required_halfbands = {'hb1', 'hb2', 'hb3'};
        input_sample_rate_hz = 61.44e6;
        detector_sample_rate_hz = 7.68e6;
    otherwise
        error('HELIX:RX8PSS:Bandwidth', ...
            'Unsupported manifest bandwidth_mode: %s', bandwidth_mode);
end
for index = 1:numel(required_halfbands)
    if ~isfield(filter_data, required_halfbands{index})
        error('HELIX:RX8PSS:FilterData', 'Missing %s in HBF_64.mat.', ...
            required_halfbands{index});
    end
end
if ~isfield(pre_filter_data, 'pssFilter') || ...
        ~isfield(correlator_data, 'PSS_filter_coeff')
    error('HELIX:RX8PSS:FilterData', 'PSS filter/correlator data is incomplete.');
end

filter_path = onCleanup(@() rmpath(decoder_dir));
addpath(decoder_dir);
if strcmpi(bandwidth_mode, 'BW_MODE_HIGH')
    % The checked-in split8 host model uses this six-sample alignment delay
    % before the single HIGH detector HBF_DS8-equivalent chain.
    detector_ddc = dsp.FilterCascade(dsp.Delay(6), filter_data.hb0a, ...
        filter_data.hb0b, filter_data.hb0c);
else
    detector_ddc = dsp.FilterCascade(filter_data.hb1, filter_data.hb2, ...
        filter_data.hb3);
end
detector_input = detector_ddc(samples);
filtered = pre_filter_data.pssFilter(detector_input);
if numel(filtered) > 64
    filtered = filtered(64:end);
end

correlation_power = zeros(numel(filtered), 3);
coefficients = correlator_data.PSS_filter_coeff;
for nid2_index = 1:3
    correlation = PSS_CORRELATION_FCN(double(filtered), ...
        coefficients(:, nid2_index));
    correlation_power(:, nid2_index) = 2 * abs(correlation).^2;
end

hard_threshold = 128 * (2^-12)^2;
energy_filter = repmat([0; 1], 128, 1);
energy = 2 * filter(energy_filter, 1, abs(double(filtered)).^2);
dynamic_threshold = (10^(-6/10)) * energy;
dynamic_threshold(dynamic_threshold < hard_threshold) = hard_threshold;

peak_power = max(correlation_power, [], 1);
peak_index = zeros(1, 3);
peak_ratio = zeros(1, 3);
for nid2_index = 1:3
    [~, peak_index(nid2_index)] = max(correlation_power(:, nid2_index));
    peak_ratio(nid2_index) = correlation_power(peak_index(nid2_index), nid2_index) / ...
        dynamic_threshold(peak_index(nid2_index));
end
[~, selected] = max(peak_power);
detected_nid2 = selected - 1;

figure_handle = figure('Visible', 'off', 'Color', 'white', ...
    'Position', [100, 100, 1400, 700]);
cleanup_figure = onCleanup(@() close(figure_handle));
plot(correlation_power(:, 1), 'LineWidth', 1.1);
hold on;
plot(correlation_power(:, 2), 'LineWidth', 1.1);
plot(correlation_power(:, 3), 'LineWidth', 1.1);
plot(dynamic_threshold, '--k', 'LineWidth', 1.0);
grid on;
xlabel(sprintf('Host replay detector sample index (%.2f MS/s model)', ...
    detector_sample_rate_hz / 1e6));
ylabel('Correlation power');
title(sprintf('RX8 Packet %d host-derived PSS replay | selected NID2=%d', ...
    packet_index, detected_nid2));
legend('NID2=0', 'NID2=1', 'NID2=2', 'dynamic threshold', ...
    'Location', 'best');
exportgraphics(figure_handle, plot_path, 'Resolution', 150);
clear cleanup_figure

report = struct;
report.schema_version = 1;
report.analyzer = mfilename;
report.hardware_accessed = false;
report.detector_state_source = 'host replay from saved RX8 raw I/Q; not FPGA telemetry';
report.result_dir = result_dir;
report.manifest = manifest_path;
report.packet_index = packet_index;
report.packet_path = packet_path;
report.packet_bytes = expected_bytes;
report.packing = 'signed int16 I0 I1 Q0 Q1 per 64-bit beat';
report.model = struct( ...
    'bandwidth_mode', bandwidth_mode, ...
    'assumed_input_sample_rate_hz', input_sample_rate_hz, ...
    'detector_sample_rate_hz', detector_sample_rate_hz, ...
    'filter_source', fullfile(decoder_dir, 'HBF_64.mat'), ...
    'prefilter_source', fullfile(decoder_dir, 'PSS_PRE_FILTER.mat'), ...
    'correlator_source', fullfile(decoder_dir, 'PSS_filter_coeff.mat'));
report.peak_power = peak_power;
report.peak_index_one_based = peak_index;
report.peak_to_dynamic_threshold_ratio = peak_ratio;
report.selected_nid2 = detected_nid2;
report.correlation_plot = plot_path;
report.interpretation = ...
    'Host-derived replay can show correlation consistency in saved RX8 samples; it does not prove the FPGA detector used the same peak or threshold.';
write_text(json_path, [jsonencode(report, 'PrettyPrint', true), newline]);
fprintf('RX8 host-derived PSS replay: selected NID2=%d, peak/threshold=%.3f; plot=%s\n', ...
    detected_nid2, peak_ratio(selected), plot_path);
clear filter_path
end

function name = fileparts_name(path)
[~, base, extension] = fileparts(path);
name = [base, extension];
end

function path = absolute_path(path)
path = char(string(path));
[ok, attributes] = fileattrib(path);
if ok
    path = attributes.Name;
elseif ~startsWith(path, filesep)
    path = fullfile(pwd, path);
end
end

function write_text(path, text)
file_id = fopen(path, 'w');
if file_id == -1
    error('HELIX:RX8PSS:Write', 'Could not open %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
count = fwrite(file_id, char(text), 'char');
if count ~= numel(char(text))
    error('HELIX:RX8PSS:Write', 'Short write to %s.', path);
end
clear cleanup
end
