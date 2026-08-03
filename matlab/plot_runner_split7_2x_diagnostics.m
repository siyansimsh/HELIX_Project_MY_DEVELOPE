function report = plot_runner_split7_2x_diagnostics(result_or_manifest, varargin)
%PLOT_RUNNER_SPLIT7_2X_DIAGNOSTICS Plot preserved RX7.2x analysis products.
%
% REPORT = PLOT_RUNNER_SPLIT7_2X_DIAGNOSTICS(RESULT_DIR) reads the existing
% canonical analyze_runner_split7_2x products and writes one diagnostic
% figure per decoded packet below:
%
%   RESULT_DIR/analysis/split7_2x/diagnostic_plots/
%
% The function does not access hardware, decode packets, or overwrite the
% canonical summary/channel products. Existing output is rejected unless
% 'Overwrite' is explicitly true.

parser = inputParser;
parser.FunctionName = mfilename;
addRequired(parser, 'result_or_manifest', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'OutputDir', '', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, result_or_manifest, varargin{:});

result_input = char(string(result_or_manifest));
if isfolder(result_input)
    result_dir = absolute_path(result_input);
elseif isfile(result_input) && strcmpi( ...
        string(fileparts_name(result_input)), "manifest.json")
    result_dir = absolute_path(fileparts(result_input));
else
    error('HELIX:Split7_2xPlot:Input', ...
        'Expected a runner result directory or manifest.json: %s', ...
        result_input);
end

canonical_dir = fullfile(result_dir, 'analysis', 'split7_2x');
summary_path = fullfile(canonical_dir, 'summary.json');
if ~isfile(summary_path)
    error('HELIX:Split7_2xPlot:MissingCanonicalAnalysis', ...
        ['Canonical analysis is missing. Run ' ...
         'analyze_runner_split7_2x(''%s'') first.'], result_dir);
end
summary = jsondecode(fileread(summary_path));
if ~isfield(summary, 'analyzer') || ...
        ~strcmp(char(string(summary.analyzer)), ...
                'analyze_runner_split7_2x')
    error('HELIX:Split7_2xPlot:CanonicalAnalyzer', ...
        'summary.json is not an analyze_runner_split7_2x product.');
end
if ~strcmpi(char(string(summary.configuration.rx_split)), 'SPLIT7_2x')
    error('HELIX:Split7_2xPlot:Split', ...
        'Expected canonical RX split SPLIT7_2x.');
end

output_dir = char(string(parser.Results.OutputDir));
if isempty(output_dir)
    output_dir = fullfile(canonical_dir, 'diagnostic_plots');
else
    output_dir = absolute_path(output_dir);
end
report_path = fullfile(output_dir, 'plot_summary.json');
if isfolder(output_dir) && ~parser.Results.Overwrite
    existing_png = dir(fullfile(output_dir, 'Packet_*_diagnostics.png'));
    if isfile(report_path) || ~isempty(existing_png)
        error('HELIX:Split7_2xPlot:RefuseOverwrite', ...
            'Refusing to overwrite diagnostic plots below %s.', output_dir);
    end
end
if ~isfolder(output_dir)
    [created, message] = mkdir(output_dir);
    if ~created
        error('HELIX:Split7_2xPlot:OutputDirectory', ...
            'Could not create %s: %s', output_dir, message);
    end
end

packets = summary.packets;
plot_records = repmat(struct( ...
    'packet_index', 0, ...
    'channel_product', '', ...
    'plot', '', ...
    'snr_db_unit_signal_assumption', [], ...
    'mean_abs_cpe_rad', [], ...
    'mean_equalized_symbol_power', []), 0, 1);
ideal = ideal_modulation_points( ...
    char(string(summary.configuration.modulation)));

for packet_number = 1:numel(packets)
    packet = packets(packet_number);
    if ~strcmp(char(string(packet.status)), 'decoded') || ...
            isempty(char(string(packet.channel_product)))
        continue
    end

    channel_product = char(string(packet.channel_product));
    if is_absolute_path(channel_product)
        channel_path = channel_product;
    else
        channel_path = fullfile(result_dir, channel_product);
    end
    if ~isfile(channel_path)
        error('HELIX:Split7_2xPlot:MissingChannelProduct', ...
            'Missing channel product: %s', channel_path);
    end
    products = load(channel_path);
    required = {'estChannelGrid', 'cpeRadians', ...
        'equalizedPDSCH'};
    for field_number = 1:numel(required)
        if ~isfield(products, required{field_number})
            error('HELIX:Split7_2xPlot:ChannelProductField', ...
                'Missing %s in %s.', required{field_number}, channel_path);
        end
    end

    num_subcarriers = double(summary.configuration.active_subcarriers);
    symbols_per_slot = double(summary.configuration.symbols_per_slot);
    packet_file = char(string(packet.file));
    if is_absolute_path(packet_file)
        packet_path = packet_file;
    else
        packet_path = fullfile(result_dir, packet_file);
    end
    rx_grid = load_raw_grid( ...
        packet_path, num_subcarriers, symbols_per_slot, ...
        double(summary.configuration.grid_scaling));
    channel_grid = squeeze(products.estChannelGrid);
    if ~isequal(size(channel_grid, 1), num_subcarriers) || ...
            ~isequal(size(channel_grid, 2), symbols_per_slot)
        error('HELIX:Split7_2xPlot:ChannelShape', ...
            'Unexpected CFR shape in %s.', channel_path);
    end

    packet_index = double(packet.packet_index);
    plot_path = fullfile(output_dir, sprintf( ...
        'Packet_%d_diagnostics.png', packet_index));
    if isfile(plot_path) && ~parser.Results.Overwrite
        error('HELIX:Split7_2xPlot:RefuseOverwrite', ...
            'Refusing to overwrite %s.', plot_path);
    end

    figure_handle = figure( ...
        'Visible', 'off', 'Color', 'white', ...
        'Position', [100, 100, 1800, 1050]);
    cleanup = onCleanup(@() close(figure_handle));
    layout = tiledlayout(figure_handle, 2, 3, ...
        'TileSpacing', 'compact', 'Padding', 'compact');

    nexttile(layout);
    imagesc(0:symbols_per_slot - 1, ...
        0:num_subcarriers - 1, ...
        20 * log10(abs(rx_grid) + eps));
    axis xy;
    colorbar;
    xlabel('OFDM symbol');
    ylabel('Active subcarrier');
    title('Raw frequency-grid magnitude (dB)');

    nexttile(layout);
    imagesc(0:symbols_per_slot - 1, ...
        0:num_subcarriers - 1, ...
        20 * log10(abs(channel_grid) + eps));
    axis xy;
    colorbar;
    xlabel('OFDM symbol');
    ylabel('Active subcarrier');
    title('CFR magnitude (dB)');

    nexttile(layout);
    imagesc(0:symbols_per_slot - 1, ...
        0:num_subcarriers - 1, angle(channel_grid));
    axis xy;
    colorbar;
    clim([-pi, pi]);
    xlabel('OFDM symbol');
    ylabel('Active subcarrier');
    title('CFR phase (rad)');

    nexttile(layout);
    cpe = double(products.cpeRadians(:));
    if isempty(cpe)
        plot(nan, nan);
        text(0.5, 0.5, 'CPE unavailable', ...
            'HorizontalAlignment', 'center');
        xlim([0, 1]);
        ylim([-pi, pi]);
    else
        plot(0:numel(cpe) - 1, cpe, '-o', ...
            'LineWidth', 1.2, 'MarkerSize', 4);
        ylim([-pi, pi]);
    end
    grid on;
    xlabel('OFDM symbol');
    ylabel('CPE (rad)');
    title('CPE per OFDM symbol');

    nexttile(layout);
    equalized = products.equalizedPDSCH(:);
    max_points = 30000;
    if numel(equalized) > max_points
        sample_indices = round(linspace(1, numel(equalized), max_points));
        equalized = equalized(sample_indices);
    end
    scatter(real(equalized), imag(equalized), 4, ...
        [0.10, 0.45, 0.80], 'filled', ...
        'MarkerFaceAlpha', 0.20);
    hold on;
    plot(real(ideal), imag(ideal), 'rx', ...
        'LineWidth', 2, 'MarkerSize', 10);
    hold off;
    axis equal;
    grid on;
    xlabel('In-phase');
    ylabel('Quadrature');
    title('Equalized constellation');

    nexttile(layout);
    mean_channel = mean(channel_grid, 2);
    plot(real(mean_channel), imag(mean_channel), '.', ...
        'MarkerSize', 7);
    axis equal;
    grid on;
    xlabel('Real(CFR)');
    ylabel('Imag(CFR)');
    title('Complex CFR, symbol-mean per subcarrier');

    title(layout, sprintf( ...
        ['RX7.2x Packet %d | SNR* %.3f dB | ' ...
         'mean |CPE| %.4f rad'], ...
        packet_index, ...
        double(packet.snr_db_unit_signal_assumption), ...
        optional_number(packet, 'mean_abs_cpe_rad')));
    exportgraphics(figure_handle, plot_path, 'Resolution', 150);
    clear cleanup

    record = struct;
    record.packet_index = packet_index;
    record.channel_product = channel_path;
    record.plot = plot_path;
    record.snr_db_unit_signal_assumption = ...
        double(packet.snr_db_unit_signal_assumption);
    record.mean_abs_cpe_rad = optional_number( ...
        packet, 'mean_abs_cpe_rad');
    record.mean_equalized_symbol_power = optional_number( ...
        packet, 'mean_equalized_symbol_power');
    plot_records(end + 1, 1) = record; %#ok<AGROW>
end

report = struct;
report.schema_version = 1;
report.tool = mfilename;
report.hardware_accessed = false;
report.canonical_summary = summary_path;
report.result_dir = result_dir;
report.output_dir = output_dir;
report.packet_plots = num2cell(plot_records);
report.metric_notes = struct( ...
    'snr', 'SNR* is noise-derived under unit-power normalization, not calibrated RF SNR', ...
    'cfr_phase', 'Absolute phase should not be compared across independent boot sessions', ...
    'constellation', 'Equalized PDSCH symbols from the canonical analyzer');
write_text(report_path, ...
    [jsonencode(report, 'PrettyPrint', true), newline]);
fprintf('RX7.2x diagnostic plots: %d packet(s) -> %s\n', ...
    numel(plot_records), output_dir);
end

function value = optional_number(parent, field)
if isfield(parent, field) && ~isempty(parent.(field))
    value = double(parent.(field));
else
    value = NaN;
end
end

function points = ideal_modulation_points(modulation)
switch upper(strrep(modulation, '-', ''))
    case 'QPSK'
        bits_per_symbol = 2;
    case '16QAM'
        bits_per_symbol = 4;
    case '64QAM'
        bits_per_symbol = 6;
    case '256QAM'
        bits_per_symbol = 8;
    otherwise
        error('HELIX:Split7_2xPlot:Modulation', ...
            'Unsupported modulation: %s', modulation);
end
patterns = dec2bin(0:(2^bits_per_symbol - 1), bits_per_symbol) - '0';
points = nrSymbolModulate(reshape(patterns.', [], 1), modulation);
end

function grid = load_raw_grid(path, num_subcarriers, symbols_per_slot, scale)
if ~isfile(path)
    error('HELIX:Split7_2xPlot:MissingRawPacket', ...
        'Missing raw frequency-grid packet: %s', path);
end
file_id = fopen(path, 'rb', 'ieee-le');
if file_id == -1
    error('HELIX:Split7_2xPlot:RawPacketRead', ...
        'Could not open %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
raw = double(fread(file_id, Inf, '*int16'));
clear cleanup
if mod(numel(raw), 4) ~= 0
    error('HELIX:Split7_2xPlot:RawPacketShape', ...
        'Raw int16 count is not divisible by four: %s', path);
end
packed = reshape(raw, 4, []);
samples = complex(packed(1:2, :), packed(3:4, :));
samples = samples(:) ./ scale;
expected_samples = num_subcarriers * symbols_per_slot;
if numel(samples) ~= expected_samples
    error('HELIX:Split7_2xPlot:RawPacketShape', ...
        'Expected %d complex samples, got %d: %s', ...
        expected_samples, numel(samples), path);
end
grid = reshape(samples, num_subcarriers, symbols_per_slot);
end

function name = fileparts_name(path)
[~, base, extension] = fileparts(path);
name = [base, extension];
end

function tf = is_absolute_path(path)
if ispc
    tf = ~isempty(regexp(path, '^[A-Za-z]:[\\/]', 'once')) || ...
        startsWith(path, '\\');
else
    tf = startsWith(path, '/');
end
end

function path = absolute_path(path)
path = char(java.io.File(path).getCanonicalPath());
end

function write_text(path, text)
file_id = fopen(path, 'w');
if file_id == -1
    error('HELIX:Split7_2xPlot:WriteFailed', ...
        'Could not open %s for writing.', path);
end
cleanup = onCleanup(@() fclose(file_id));
count = fwrite(file_id, text, 'char');
if count ~= numel(text)
    error('HELIX:Split7_2xPlot:WriteFailed', ...
        'Short write to %s.', path);
end
clear cleanup
end
