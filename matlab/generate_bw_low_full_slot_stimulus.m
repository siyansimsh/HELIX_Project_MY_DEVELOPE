function report = generate_bw_low_full_slot_stimulus(varargin)
%GENERATE_BW_LOW_FULL_SLOT_STIMULUS Build a host-only BW-low slot stimulus.
%
% This utility reconstructs the exact HELIX n_re=145 TX7.2x frequency
% grid, overlays the separately loaded SSB LBM payload in OFDM symbols
% 9--12, and performs a 2048-point, 30 kHz OFDM modulation.  It exists for
% the packet-sync timing simulation only; it never connects to RFSoC
% hardware and never transmits.

parser = inputParser;
parser.FunctionName = mfilename;
addParameter(parser, 'TxPath', fullfile(repo_root(), 'matlab', ...
    'TX_data_BW_LOW_2P4', 'QPSK', 'N_RE_145_RATE_490', ...
    'slotFR2_CH1_7.2x_TX1.txt'), @is_text_scalar);
addParameter(parser, 'SsbPath', fullfile(repo_root(), 'matlab', ...
    'TX_data_BW_LOW_2P4', 'QPSK', 'N_RE_145_RATE_490', ...
    'slotFR2_CH1_SSB_TX1.txt'), @is_text_scalar);
addParameter(parser, 'OutputPath', '', @is_text_scalar);
addParameter(parser, 'SummaryPath', '', @is_text_scalar);
addParameter(parser, 'RepeatSlots', 4, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x) && x == fix(x) && x >= 3);
addParameter(parser, 'PeakTarget', 14000, ...
    @(x) isnumeric(x) && isscalar(x) && isfinite(x) && x > 0 && x < 32768);
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, varargin{:});

tx_path = absolute_path(char(string(parser.Results.TxPath)));
ssb_path = absolute_path(char(string(parser.Results.SsbPath)));
output_path = absolute_path(char(string(parser.Results.OutputPath)));
summary_path = absolute_path(char(string(parser.Results.SummaryPath)));
repeat_slots = double(parser.Results.RepeatSlots);
peak_target = double(parser.Results.PeakTarget);

if isempty(char(string(parser.Results.OutputPath))) || ...
        isempty(char(string(parser.Results.SummaryPath)))
    error('HELIX:BWLowSlot:OutputRequired', ...
        'OutputPath and SummaryPath are required.');
end
if ~isfile(tx_path) || ~isfile(ssb_path)
    error('HELIX:BWLowSlot:MissingArtifact', ...
        'TX or SSB waveform artifact does not exist.');
end
refuse_overwrite(output_path, parser.Results.Overwrite);
refuse_overwrite(summary_path, parser.Results.Overwrite);

tx_raw = read_strict_int16_vector(tx_path, 145 * 12 * 14 * 2);
tx_words = reshape(double(tx_raw), 4, []);
tx_samples = complex( ...
    reshape(tx_words(1:2, :), [], 1), ...
    reshape(tx_words(3:4, :), [], 1));
active_grid = reshape(tx_samples, 145 * 12, 14);

ssb_raw = read_strict_int16_vector(ssb_path, 2016);
ssb_words = reshape(double(ssb_raw), 16, []);
ssb_samples = complex( ...
    reshape(flipud(ssb_words(1:8, :)), [], 1), ...
    reshape(flipud(ssb_words(9:16, :)), [], 1));
ssb_grid = reshape(ssb_samples, 252, 4);

% radio_control.cpp programs SSB_symbols={9,10,11,12}.  For odd n_re,
% offsetSSB=6 and the 252-wide SSB window occupies zero-based active-grid
% indices 744:995.  Verify the normal TX grid contains the complementary
% holes before overlaying it.
ssb_first_symbol_one_based = 9;
ssb_active_start_one_based = 745;
ssb_rows = ssb_active_start_one_based:(ssb_active_start_one_based + 251);
ssb_columns = ssb_first_symbol_one_based:(ssb_first_symbol_one_based + 3);
if any(active_grid(ssb_rows, ssb_columns) ~= 0 & ssb_grid == 0, 'all')
    error('HELIX:BWLowSlot:SSBOverlay', ...
        'TX7.2x SSB holes do not match the separate SSB artifact.');
end
active_grid(ssb_rows, ssb_columns) = ssb_grid;

nfft = 2048;
frequency_grid = complex(zeros(nfft, 14));
active_start = (nfft - size(active_grid, 1)) / 2 + 1;
frequency_grid(active_start:(active_start + size(active_grid, 1) - 1), :) = ...
    active_grid;
time_symbols = ifft(ifftshift(frequency_grid, 1), nfft, 1) * sqrt(nfft);

cp_lengths = [400, repmat(144, 1, 13)];
slot = complex(zeros(sum(cp_lengths) + 14 * nfft, 1));
write_offset = 0;
for symbol_index = 1:14
    cp = cp_lengths(symbol_index);
    symbol = time_symbols(:, symbol_index);
    with_cp = [symbol((end - cp + 1):end); symbol];
    slot((write_offset + 1):(write_offset + numel(with_cp))) = with_cp;
    write_offset = write_offset + numel(with_cp);
end
assert(numel(slot) == 30944, ...
    'HELIX:BWLowSlot:SlotLength', 'Unexpected OFDM slot length.');

unscaled_peak = max([abs(real(slot)); abs(imag(slot))]);
scale = peak_target / unscaled_peak;
quantized_slot = complex( ...
    double(int16_saturate(real(slot) * scale)), ...
    double(int16_saturate(imag(slot) * scale)));
stimulus = repmat(quantized_slot, repeat_slots, 1);

ensure_parent_directory(output_path);
file_id = fopen(output_path, 'w');
if file_id == -1
    error('HELIX:BWLowSlot:Open', 'Could not open %s.', output_path);
end
cleanup = onCleanup(@() fclose(file_id));
fprintf(file_id, '%d %d\n', ...
    [int16(real(stimulus)).'; int16(imag(stimulus)).']);
clear cleanup

report = struct;
report.schema_version = 1;
report.status = 'PASS';
report.scope = ['host-only full-slot TX7.2x + SSB OFDM synthesis for ', ...
    'source-level packet-sync simulation; no RFSoC connection and no TX'];
report.hardware_tx_executed = false;
report.tx_path = tx_path;
report.tx_sha256 = sha256_file(tx_path);
report.ssb_path = ssb_path;
report.ssb_sha256 = sha256_file(ssb_path);
report.active_subcarriers = 1740;
report.ofdm_symbols = 14;
report.ssb_symbol_positions_one_based = ssb_columns;
report.ssb_active_window_one_based = [ssb_rows(1), ssb_rows(end)];
report.fft_length = nfft;
report.cp_lengths = cp_lengths;
report.slot_samples = numel(quantized_slot);
report.repeat_slots = repeat_slots;
report.total_stimulus_samples = numel(stimulus);
report.unscaled_peak = unscaled_peak;
report.quantization_scale = scale;
report.quantized_peak = max([abs(real(quantized_slot)); ...
    abs(imag(quantized_slot))]);
report.output_path = output_path;
report.output_sha256 = sha256_file(output_path);

ensure_parent_directory(summary_path);
file_id = fopen(summary_path, 'w');
if file_id == -1
    error('HELIX:BWLowSlot:SummaryOpen', ...
        'Could not open %s.', summary_path);
end
cleanup = onCleanup(@() fclose(file_id));
fprintf(file_id, '%s\n', jsonencode(report, 'PrettyPrint', true));
clear cleanup

fprintf(['BW-low full-slot stimulus PASS: %d slots x %d samples, ', ...
    'peak=%d (host-only; no TX)\n'], repeat_slots, numel(quantized_slot), ...
    report.quantized_peak);
end

function values = read_strict_int16_vector(path, expected_count)
values = readmatrix(path, 'FileType', 'text');
if ~isvector(values) || numel(values) ~= expected_count || ...
        any(~isfinite(values)) || any(values ~= fix(values)) || ...
        any(values < -32768 | values > 32767)
    error('HELIX:BWLowSlot:ArtifactShape', ...
        '%s is not a %d-element signed-int16 text vector.', ...
        path, expected_count);
end
values = int16(values(:));
end

function values = int16_saturate(values)
values = round(values);
values(values > 32767) = 32767;
values(values < -32768) = -32768;
values = int16(values);
end

function refuse_overwrite(path, overwrite)
if isfile(path) && ~overwrite
    error('HELIX:BWLowSlot:RefuseOverwrite', ...
        'Refusing to overwrite %s.', path);
end
end

function ensure_parent_directory(path)
parent = fileparts(path);
if ~isempty(parent) && ~isfolder(parent)
    mkdir(parent);
end
end

function value = is_text_scalar(input)
value = ischar(input) || (isstring(input) && isscalar(input));
end

function path = absolute_path(path)
if isempty(path)
    return
end
if ~startsWith(path, filesep)
    path = fullfile(repo_root(), path);
end
path = char(java.io.File(path).getCanonicalPath());
end

function root = repo_root()
root = fileparts(fileparts(mfilename('fullpath')));
end

function digest = sha256_file(path)
command = sprintf('sha256sum %s', shell_quote(path));
[status, output] = system(command);
if status ~= 0
    error('HELIX:BWLowSlot:SHA256', ...
        'sha256sum failed for %s.', path);
end
parts = split(strtrim(string(output)));
digest = char(parts(1));
end

function value = shell_quote(value)
value = char(string(value));
value = ['''', strrep(value, '''', '''"''"'''), ''''];
end
