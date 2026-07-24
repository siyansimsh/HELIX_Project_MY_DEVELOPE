function summary = analyze_runner_split7_2x(result_or_manifest, varargin)
%ANALYZE_RUNNER_SPLIT7_2X Decode a manifest-pinned RX7.2x grid capture.
%
% SUMMARY = ANALYZE_RUNNER_SPLIT7_2X(RESULT_DIR) verifies the runner
% manifest, its exact TX MAT reference and SHA-256, then decodes each
% raw/Packet_*.bin frequency-domain grid with the MATLAB 5G Toolbox.
%
% Reports are written below RESULT_DIR/analysis/split7_2x by default.
% Existing reports and channel products are never overwritten unless
% 'Overwrite' is explicitly true. No hardware is accessed.

parser = inputParser;
parser.FunctionName = mfilename;
addRequired(parser, 'result_or_manifest', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'OutputDir', '', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
addParameter(parser, 'SaveChannelProducts', true, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, result_or_manifest, varargin{:});

matlab_root = fileparts(mfilename('fullpath'));
repo_root = fileparts(matlab_root);
[result_dir, manifest_path] = resolve_runner_input( ...
    char(string(result_or_manifest)));
manifest = jsondecode(fileread(manifest_path));
validate_manifest(manifest, manifest_path);
analyzer_path = absolute_path(which(mfilename));
analyzer_sha256 = sha256_file(analyzer_path);
expected_analyzer_sha256 = char(string( ...
    manifest.control.provenance.post_decoder_sha256));
if ~strcmpi(analyzer_sha256, expected_analyzer_sha256)
    error('HELIX:Split7_2x:AnalyzerHash', ...
        'Analyzer SHA-256 does not match the manifest pin.');
end

modulation = normalize_modulation(manifest.phy.modulation);
n_re = require_integer(manifest.phy.n_re, 'manifest.phy.n_re');
code_rate_x1024 = manifest_code_rate_x1024(manifest.phy);
[tx_mat_path, tx_info, tx_mat_sha256] = load_manifest_reference( ...
    manifest, repo_root);
decoder = build_decoder( ...
    tx_info, matlab_root, modulation, n_re, code_rate_x1024);

expected_grid_bytes = decoder.num_subcarriers * ...
    decoder.symbols_per_slot * 2 * 2;
manifest_expected_grid_bytes = optional_number( ...
    manifest.capture, 'expected_rx_bytes_per_packet');
if isempty(manifest_expected_grid_bytes) || ...
        manifest_expected_grid_bytes ~= expected_grid_bytes
    error('HELIX:Split7_2x:ManifestExpectedGridBytes', ...
        ['manifest.capture.expected_rx_bytes_per_packet must pin %d for ' ...
         '%d active subcarriers, %d symbols, complex int16.'], ...
        expected_grid_bytes, decoder.num_subcarriers, ...
        decoder.symbols_per_slot);
end
manifest_grid_bytes = optional_number( ...
    manifest.capture, 'rx_bytes_per_packet');
if isempty(manifest_grid_bytes) || manifest_grid_bytes ~= expected_grid_bytes
    error('HELIX:Split7_2x:ManifestGridBytes', ...
        ['manifest.capture.rx_bytes_per_packet must be %d for %d active ' ...
         'subcarriers, %d symbols, complex int16.'], ...
        expected_grid_bytes, decoder.num_subcarriers, ...
        decoder.symbols_per_slot);
end

packet_files = collect_packet_files(result_dir, manifest, repo_root);
output_dir = char(string(parser.Results.OutputDir));
if isempty(output_dir)
    output_dir = fullfile(result_dir, 'analysis', 'split7_2x');
else
    output_dir = absolute_path(output_dir);
end
summary_json_path = fullfile(output_dir, 'summary.json');
packets_csv_path = fullfile(output_dir, 'packets.csv');
report_path = fullfile(output_dir, 'report.txt');
channel_dir = fullfile(output_dir, 'channel');
assert_output_available( ...
    output_dir, summary_json_path, packets_csv_path, report_path, ...
    channel_dir, parser.Results.Overwrite);

if ~isfolder(output_dir)
    make_directory(output_dir, 'HELIX:Split7_2x:OutputDirectory');
end
if parser.Results.SaveChannelProducts && ~isfolder(channel_dir)
    make_directory(channel_dir, 'HELIX:Split7_2x:ChannelDirectory');
end

packet_template = struct( ...
    'packet_index', 0, ...
    'file', '', ...
    'raw_sha256', '', ...
    'status', '', ...
    'error', '', ...
    'bytes', 0, ...
    'expected_bytes', expected_grid_bytes, ...
    'complex_samples', 0, ...
    'decoded_bits', 0, ...
    'wrong_bits', [], ...
    'ber', [], ...
    'decoder_crc_error', true, ...
    'crc_pass', false, ...
    'noise_variance', [], ...
    'snr_db_unit_signal_assumption', [], ...
    'mean_equalized_symbol_power', [], ...
    'mean_abs_cpe_rad', [], ...
    'channel_product', '');
packet_results = repmat(packet_template, numel(packet_files), 1);

fprintf('HELIX SPLIT7.2x grid analysis\n');
fprintf('  Manifest: %s\n', manifest_path);
fprintf('  TX reference: %s\n', tx_mat_path);
fprintf('  PHY: %s, n_re=%d (%d active subcarriers), code_rate=%d/1024\n', ...
    modulation, n_re, n_re * 12, code_rate_x1024);
fprintf('  Expected grid packet: %d bytes\n', expected_grid_bytes);

for packet_number = 1:numel(packet_files)
    packet = packet_template;
    packet.packet_index = packet_files(packet_number).index;
    packet.file = relative_to_result( ...
        packet_files(packet_number).path, result_dir);
    try
        [packet, products] = decode_grid_packet( ...
            packet, packet_files(packet_number).path, decoder);
        if parser.Results.SaveChannelProducts
            channel_path = fullfile(channel_dir, sprintf( ...
                'Packet_%d_channel.mat', packet.packet_index));
            if isfile(channel_path) && ~parser.Results.Overwrite
                error('HELIX:Split7_2x:RefuseOverwrite', ...
                    'Refusing to overwrite %s.', channel_path);
            end
            save(channel_path, '-struct', 'products', '-v7');
            packet.channel_product = relative_to_result( ...
                channel_path, result_dir);
        end
        fprintf(['  Packet %d: %d bytes, BER %d/%d (%0.12g), ' ...
                 'CRC %s, SNR* %0.4f dB\n'], ...
            packet.packet_index, packet.bytes, packet.wrong_bits, ...
            packet.decoded_bits, packet.ber, pass_fail(packet.crc_pass), ...
            packet.snr_db_unit_signal_assumption);
    catch decode_error
        packet.status = 'error';
        packet.error = decode_error.message;
        fprintf('  Packet %d: ERROR - %s\n', ...
            packet.packet_index, packet.error);
    end
    packet_results(packet_number) = packet;
end

decoded_mask = strcmp({packet_results.status}, 'decoded');
decoded_packets = packet_results(decoded_mask);
if isempty(decoded_packets)
    total_wrong_bits = 0;
    total_decoded_bits = 0;
    total_ber = NaN;
    crc_pass_packets = 0;
    mean_snr_db = NaN;
else
    total_wrong_bits = sum([decoded_packets.wrong_bits]);
    total_decoded_bits = sum([decoded_packets.decoded_bits]);
    total_ber = total_wrong_bits / total_decoded_bits;
    crc_pass_packets = sum([decoded_packets.crc_pass]);
    mean_snr_db = mean([decoded_packets.snr_db_unit_signal_assumption]);
end

requested_packets = optional_number(manifest.capture, 'requested_packets');
received_packets = optional_number(manifest.capture, 'received_packets');
receive_failures = optional_number(manifest.capture, 'receive_failures');
if ~isempty(requested_packets) && ~isempty(received_packets)
    missing_packets = requested_packets - received_packets;
else
    missing_packets = [];
end
delivery_complete = ~isempty(requested_packets) && requested_packets > 0 && ...
    ~isempty(received_packets) && received_packets == requested_packets && ...
    numel(packet_results) == requested_packets;
all_decoded_crc_pass = ~isempty(decoded_packets) && ...
    all([decoded_packets.crc_pass]);
strict_run_pass = delivery_complete && ...
    sum(decoded_mask) == requested_packets && ...
    sum(~decoded_mask) == 0 && ...
    crc_pass_packets == requested_packets && ...
    total_wrong_bits == 0 && isfinite(total_ber) && total_ber == 0 && ...
    (isempty(receive_failures) || receive_failures == 0) && ...
    strcmp(optional_text(manifest.capture, 'status'), 'complete');

summary = struct;
summary.schema_version = 1;
summary.analyzer = mfilename;
summary.generated_utc = char(datetime('now', 'TimeZone', 'UTC', ...
    'Format', 'yyyy-MM-dd''T''HH:mm:ss.SSSXXX'));
summary.manifest_path = manifest_path;
summary.result_dir = result_dir;
summary.output_dir = output_dir;
summary.control = control_summary(manifest);
summary.configuration = struct( ...
    'rx_split', char(string(manifest.phy.rx_split)), ...
    'tx_split', optional_text(manifest.phy, 'tx_split'), ...
    'modulation', modulation, ...
    'mod_order', optional_number(manifest.phy, 'mod_order'), ...
    'n_re', n_re, ...
    'active_subcarriers', n_re * 12, ...
    'code_rate', sprintf('%d/1024', code_rate_x1024), ...
    'code_rate_x1024', code_rate_x1024, ...
    'tx_reference_mat', tx_mat_path, ...
    'tx_reference_sha256', tx_mat_sha256, ...
    'analyzer_path', analyzer_path, ...
    'analyzer_sha256', analyzer_sha256, ...
    'decoder_self_test_sha256', optional_text( ...
        manifest.control.provenance, 'decoder_self_test_sha256'), ...
    'ptrs_reference_mat', decoder.ptrs_reference_path, ...
    'ptrs_reference_sha256', decoder.ptrs_reference_sha256, ...
    'transport_block_bits', decoder.transport_block_size, ...
    'expected_grid_bytes', expected_grid_bytes, ...
    'grid_dtype', 'complex int16, I0 I1 Q0 Q1 per 64-bit beat', ...
    'grid_scaling', decoder.grid_scaling, ...
    'symbols_per_slot', decoder.symbols_per_slot);
summary.rf = struct( ...
    'profile', optional_text(manifest.rf, 'profile'), ...
    'center_frequency_mhz', ...
        optional_number(manifest.rf, 'center_frequency_mhz'), ...
    'environment', optional_text(manifest.rf, 'environment'), ...
    'attenuation_db', optional_number(manifest.rf, 'attenuation_db'), ...
    'attenuation_db_source', ...
        optional_text(manifest.rf, 'attenuation_db_source'));
summary.capture = struct( ...
    'manifest_status', optional_text(manifest.capture, 'status'), ...
    'requested_packets', requested_packets, ...
    'transmitted_waveforms', ...
        optional_number(manifest.capture, 'transmitted_waveforms'), ...
    'received_packets', received_packets, ...
    'missing_packets', missing_packets, ...
    'receive_failures', receive_failures, ...
    'warmup_packets', optional_number(manifest.capture, 'warmup_packets'), ...
    'rearm_rx_per_packet', ...
        optional_logical(manifest.capture, 'rearm_rx_per_packet'), ...
    'manifest_expected_rx_bytes_per_packet', ...
        manifest_expected_grid_bytes, ...
    'manifest_rx_bytes_per_packet', manifest_grid_bytes);
summary.metric_notes = struct( ...
    'snr', ['SNR*= -10log10(DM-RS channel-estimator noise variance), ' ...
            'assuming unit normalized signal power; not calibrated RF SNR'], ...
    'cfo', ['CFO is not estimated from a single frequency-domain grid; ' ...
            'use runner CFO metadata or an RX8 time-domain capture'], ...
    'channel', ['Saved complex estChannelGrid is the DM-RS interpolated ' ...
                'per-slot channel estimate/CFR product']);
summary.packets = packet_results;
summary.totals = struct( ...
    'packets_discovered', numel(packet_results), ...
    'packets_decoded', sum(decoded_mask), ...
    'packets_failed', sum(~decoded_mask), ...
    'total_wrong_bits', total_wrong_bits, ...
    'total_decoded_bits', total_decoded_bits, ...
    'ber', total_ber, ...
    'crc_pass_packets', crc_pass_packets, ...
    'crc_fail_packets', sum(decoded_mask) - crc_pass_packets, ...
    'all_decoded_crc_pass', all_decoded_crc_pass, ...
    'delivery_complete', delivery_complete, ...
    'all_crc_pass', delivery_complete && all_decoded_crc_pass, ...
    'mean_snr_db_unit_signal_assumption', mean_snr_db, ...
    'strict_run_pass', strict_run_pass);
summary.files = struct( ...
    'summary_json', summary_json_path, ...
    'packets_csv', packets_csv_path, ...
    'report_txt', report_path, ...
    'channel_dir', channel_dir);

json_summary = summary;
json_summary.packets = num2cell(packet_results);
write_text(summary_json_path, ...
    [jsonencode(json_summary, 'PrettyPrint', true), newline]);
write_packet_csv(packets_csv_path, packet_results);
write_human_report(report_path, summary);

fprintf('  Total BER: %d/%d', total_wrong_bits, total_decoded_bits);
if isfinite(total_ber)
    fprintf(' (%0.12g)', total_ber);
end
fprintf(', CRC %d/%d, strict run pass=%s\n', ...
    crc_pass_packets, numel(packet_results), logical_text(strict_run_pass));
fprintf('  Reports: %s\n', output_dir);
end

function validate_manifest(manifest, manifest_path)
required_top = {'schema_version', 'rf', 'phy', 'capture', ...
    'waveforms', 'control'};
for idx = 1:numel(required_top)
    if ~isfield(manifest, required_top{idx})
        error('HELIX:Split7_2x:ManifestField', ...
            'Manifest %s is missing field %s.', ...
            manifest_path, required_top{idx});
    end
end
if double(manifest.schema_version) < 5
    error('HELIX:Split7_2x:ManifestSchema', ...
        'Manifest schema %g is older than required schema 5.', ...
        double(manifest.schema_version));
end
required_phy = {'rx_split', 'tx_split', 'modulation', 'n_re'};
for idx = 1:numel(required_phy)
    if ~isfield(manifest.phy, required_phy{idx})
        error('HELIX:Split7_2x:ManifestField', ...
            'Manifest %s is missing phy.%s.', ...
            manifest_path, required_phy{idx});
    end
end
if ~strcmpi(char(string(manifest.phy.rx_split)), 'SPLIT7_2x')
    error('HELIX:Split7_2x:WrongSplit', ...
        'This analyzer only accepts SPLIT7_2x; manifest has %s.', ...
        char(string(manifest.phy.rx_split)));
end
if ~isfield(manifest.waveforms, 'mat_reference') || ...
        isempty(char(string(manifest.waveforms.mat_reference)))
    error('HELIX:Split7_2x:ManifestReference', ...
        'Manifest must pin waveforms.mat_reference.');
end
if ~isfield(manifest.control, 'provenance') || ...
        ~isfield(manifest.control.provenance, 'mat_reference_sha256') || ...
        isempty(char(string( ...
            manifest.control.provenance.mat_reference_sha256)))
    error('HELIX:Split7_2x:ManifestReferenceHash', ...
        'Manifest must pin control.provenance.mat_reference_sha256.');
end
if ~isfield(manifest.control.provenance, 'post_decoder_sha256') || ...
        isempty(char(string( ...
            manifest.control.provenance.post_decoder_sha256)))
    error('HELIX:Split7_2x:ManifestAnalyzerHash', ...
        'Manifest must pin control.provenance.post_decoder_sha256.');
end
manifest_code_rate_x1024(manifest.phy);
end

function [result_dir, manifest_path] = resolve_runner_input(input_path)
input_path = absolute_path(input_path);
if isfolder(input_path)
    result_dir = input_path;
    manifest_path = fullfile(result_dir, 'manifest.json');
elseif isfile(input_path)
    manifest_path = input_path;
    result_dir = fileparts(manifest_path);
else
    error('HELIX:Split7_2x:InputNotFound', ...
        'Result directory or manifest does not exist: %s', input_path);
end
if ~isfile(manifest_path)
    error('HELIX:Split7_2x:ManifestNotFound', ...
        'Runner manifest does not exist: %s', manifest_path);
end
manifest_path = absolute_path(manifest_path);
result_dir = absolute_path(result_dir);
end

function code_rate_x1024 = manifest_code_rate_x1024(phy)
if isfield(phy, 'code_rate_x1024')
    code_rate_x1024 = require_integer( ...
        phy.code_rate_x1024, 'manifest.phy.code_rate_x1024');
elseif isfield(phy, 'rate_x1024')
    code_rate_x1024 = require_integer( ...
        phy.rate_x1024, 'manifest.phy.rate_x1024');
else
    error('HELIX:Split7_2x:CodeRate', ...
        'Manifest requires phy.code_rate_x1024.');
end
end

function [path, tx_info, actual_hash] = load_manifest_reference( ...
    manifest, repo_root)
path = char(string(manifest.waveforms.mat_reference));
if ~is_absolute(path)
    path = fullfile(repo_root, path);
end
path = absolute_path(path);
if ~isfile(path)
    error('HELIX:Split7_2x:ReferenceMissing', ...
        'Manifest-selected TX MAT does not exist: %s', path);
end
expected_hash = char(string( ...
    manifest.control.provenance.mat_reference_sha256));
actual_hash = sha256_file(path);
if ~strcmpi(actual_hash, expected_hash)
    error('HELIX:Split7_2x:ReferenceHash', ...
        'TX MAT SHA-256 mismatch for %s.', path);
end
tx_info = load(path, 'simParameters', 'trBlk');
end

function decoder = build_decoder( ...
    tx_info, matlab_root, modulation, n_re, code_rate_x1024)
if ~isfield(tx_info, 'simParameters') || ~isfield(tx_info, 'trBlk')
    error('HELIX:Split7_2x:InvalidReference', ...
        'TX MAT lacks simParameters or trBlk.');
end
sim_parameters = tx_info.simParameters;
required = {'Carrier', 'PDSCH', 'PDSCHExtension'};
for idx = 1:numel(required)
    if ~isfield(sim_parameters, required{idx})
        error('HELIX:Split7_2x:InvalidReference', ...
            'TX MAT lacks simParameters.%s.', required{idx});
    end
end
carrier = sim_parameters.Carrier;
pdsch = sim_parameters.PDSCH;
extension = sim_parameters.PDSCHExtension;
reference_modulation = normalize_modulation(pdsch.Modulation);
reference_n_re = numel(pdsch.PRBSet);
reference_rate = round(double(extension.TargetCodeRate) * 1024);
if ~strcmp(reference_modulation, modulation) || ...
        reference_n_re ~= n_re || reference_rate ~= code_rate_x1024
    error('HELIX:Split7_2x:ReferenceSignature', ...
        ['TX MAT signature %s/n_re%d/r%d does not match manifest ' ...
         '%s/n_re%d/r%d.'], reference_modulation, reference_n_re, ...
        reference_rate, modulation, n_re, code_rate_x1024);
end

[pdsch_indices, pdsch_indices_info] = nrPDSCHIndices(carrier, pdsch);
dmrs_symbols = nrPDSCHDMRS(carrier, pdsch);
dmrs_indices = nrPDSCHDMRSIndices(carrier, pdsch);
ptrs_indices = nrPDSCHPTRSIndices(carrier, pdsch);
ptrs_reference_path = fullfile( ...
    matlab_root, 'decoding_functions', 'Dmrs_Ptrs_Ssb_symbs.mat');
if ~isfile(ptrs_reference_path)
    error('HELIX:Split7_2x:PTRSReference', ...
        'Fixed HELIX PTRS reference is missing: %s', ptrs_reference_path);
end
ptrs_data = load(ptrs_reference_path, 'ptrsSymbols');
if ~isfield(ptrs_data, 'ptrsSymbols') || ...
        numel(ptrs_data.ptrsSymbols) < numel(ptrs_indices)
    error('HELIX:Split7_2x:PTRSReference', ...
        'Fixed HELIX PTRS reference is too short for this profile.');
end

transport_block_size = nrTBS( ...
    pdsch.Modulation, pdsch.NumLayers, numel(pdsch.PRBSet), ...
    pdsch_indices_info.NREPerPRB, extension.TargetCodeRate, ...
    extension.XOverhead);
if numel(tx_info.trBlk) ~= transport_block_size
    error('HELIX:Split7_2x:ReferenceTransportBlock', ...
        'TX MAT trBlk has %d bits; nrTBS expects %d.', ...
        numel(tx_info.trBlk), transport_block_size);
end

decoder = struct;
decoder.carrier = carrier;
decoder.pdsch = pdsch;
decoder.extension = extension;
decoder.reference_bits = double(tx_info.trBlk(:));
decoder.transport_block_size = transport_block_size;
decoder.pdsch_indices = pdsch_indices;
decoder.pdsch_indices_info = pdsch_indices_info;
decoder.dmrs_symbols = dmrs_symbols;
decoder.dmrs_indices = dmrs_indices;
decoder.ptrs_symbols = ptrs_data.ptrsSymbols(:);
decoder.ptrs_indices = ptrs_indices;
decoder.ptrs_reference_path = absolute_path(ptrs_reference_path);
decoder.ptrs_reference_sha256 = sha256_file(ptrs_reference_path);
decoder.num_subcarriers = double(carrier.NSizeGrid) * 12;
decoder.symbols_per_slot = double(carrier.SymbolsPerSlot);
decoder.grid_scaling = 2^10;
decoder.maximum_ldpc_iterations = 10;
end

function [packet, products] = decode_grid_packet( ...
    packet, packet_path, decoder)
file_info = dir(packet_path);
if isempty(file_info)
    error('Packet file does not exist: %s', packet_path);
end
packet.bytes = file_info.bytes;
if packet.bytes ~= packet.expected_bytes
    error('Expected %d grid bytes, but packet has %d.', ...
        packet.expected_bytes, packet.bytes);
end
packet.raw_sha256 = sha256_file(packet_path);

file_id = fopen(packet_path, 'rb', 'ieee-le');
if file_id == -1
    error('Could not open packet file: %s', packet_path);
end
cleanup = onCleanup(@() fclose(file_id));
raw = double(fread(file_id, Inf, '*int16'));
clear cleanup
if mod(numel(raw), 4) ~= 0
    error('Grid int16 count %d is not a multiple of four.', numel(raw));
end
packed = reshape(raw, 4, []);
i_samples = packed(1:2, :);
q_samples = packed(3:4, :);
iq_samples = complex(i_samples(:), q_samples(:));
packet.complex_samples = numel(iq_samples);
expected_complex_samples = decoder.num_subcarriers * ...
    decoder.symbols_per_slot;
if packet.complex_samples ~= expected_complex_samples
    error('Expected %d complex grid samples, received %d.', ...
        expected_complex_samples, packet.complex_samples);
end
rx_grid = reshape(iq_samples ./ decoder.grid_scaling, ...
    decoder.num_subcarriers, decoder.symbols_per_slot);

[est_channel_grid, noise_variance] = nrChannelEstimate( ...
    decoder.carrier, rx_grid, decoder.dmrs_indices, ...
    decoder.dmrs_symbols, 'CDMLengths', ...
    decoder.pdsch.DMRS.CDMLengths);
[pdsch_rx, pdsch_hest] = nrExtractResources( ...
    decoder.pdsch_indices, rx_grid, est_channel_grid);
[pdsch_eq, csi] = nrEqualizeMMSE( ...
    pdsch_rx, pdsch_hest, noise_variance);

cpe_radians = [];
if ~isempty(decoder.ptrs_indices)
    temp_grid = nrResourceGrid( ...
        decoder.carrier, decoder.pdsch.NumLayers);
    [ptrs_rx, ptrs_hest, ~, ~, ~, ptrs_layer_indices] = ...
        nrExtractResources(decoder.ptrs_indices, rx_grid, ...
        est_channel_grid, temp_grid);
    ptrs_eq = nrEqualizeMMSE(ptrs_rx, ptrs_hest, noise_variance);
    temp_grid(ptrs_layer_indices) = ptrs_eq;
    cpe_estimate = nrChannelEstimate( ...
        temp_grid, decoder.ptrs_indices, ...
        decoder.ptrs_symbols(1:numel(decoder.ptrs_indices)));
    cpe_radians = angle(sum(cpe_estimate, [1 3 4]));
    temp_grid(decoder.pdsch_indices) = pdsch_eq;
    ptrs_symbol_set = decoder.pdsch_indices_info.PTRSSymbolSet;
    if ~isempty(ptrs_symbol_set)
        symbol_locations = ptrs_symbol_set(1) + 1:ptrs_symbol_set(end) + 1;
        temp_grid(:, symbol_locations, :) = ...
            temp_grid(:, symbol_locations, :) .* ...
            exp(-1i * cpe_radians(symbol_locations));
    end
    pdsch_eq = temp_grid(decoder.pdsch_indices);
end

[dlsch_llrs, rx_symbols] = nrPDSCHDecode( ...
    decoder.carrier, decoder.pdsch, pdsch_eq, noise_variance);
decode_dlsch = nrDLSCHDecoder;
decode_dlsch.TargetCodeRate = decoder.extension.TargetCodeRate;
decode_dlsch.LDPCDecodingAlgorithm = 'Normalized min-sum';
decode_dlsch.MaximumLDPCIterationCount = ...
    decoder.maximum_ldpc_iterations;
decode_dlsch.TransportBlockLength = decoder.transport_block_size;
[decoded_bits, block_error] = decode_dlsch( ...
    dlsch_llrs, decoder.pdsch.Modulation, ...
    decoder.pdsch.NumLayers, 0);
if iscell(decoded_bits)
    if numel(decoded_bits) ~= 1
        error('Expected one codeword, decoded %d.', numel(decoded_bits));
    end
    decoded_bits = decoded_bits{1};
end
decoded_bits = double(decoded_bits(:));
if numel(decoded_bits) ~= numel(decoder.reference_bits)
    error('Decoded %d bits; reference contains %d.', ...
        numel(decoded_bits), numel(decoder.reference_bits));
end

noise_variance = double(real(noise_variance));
if ~isscalar(noise_variance) || ~isfinite(noise_variance) || ...
        noise_variance < 0
    error('Invalid DM-RS noise variance returned by nrChannelEstimate.');
end
snr_db = -10 * log10(max(noise_variance, realmin('double')));
if isempty(cpe_radians)
    mean_abs_cpe = [];
else
    mean_abs_cpe = mean(abs(double(cpe_radians(:))));
end

packet.status = 'decoded';
packet.decoded_bits = numel(decoded_bits);
packet.wrong_bits = sum(decoder.reference_bits ~= decoded_bits);
packet.ber = packet.wrong_bits / packet.decoded_bits;
packet.decoder_crc_error = any(logical(block_error(:)));
packet.crc_pass = ~packet.decoder_crc_error;
packet.noise_variance = noise_variance;
packet.snr_db_unit_signal_assumption = snr_db;
packet.mean_equalized_symbol_power = mean(abs(pdsch_eq(:)).^2);
packet.mean_abs_cpe_rad = mean_abs_cpe;

products = struct;
products.schema_version = 1;
products.packet_index = packet.packet_index;
products.estChannelGrid = est_channel_grid;
products.noiseVariance = noise_variance;
products.snrDbUnitSignalAssumption = snr_db;
products.cpeRadians = cpe_radians;
products.equalizedPDSCH = pdsch_eq;
products.csi = csi;
products.rxSymbols = rx_symbols;
end

function packet_files = collect_packet_files(result_dir, manifest, repo_root)
packet_template = struct('index', 0, 'path', '');
raw_files = dir(fullfile(result_dir, 'raw', 'Packet_*.bin'));
packet_files = repmat(packet_template, numel(raw_files), 1);
packet_count = 0;
for idx = 1:numel(raw_files)
    token = regexp(raw_files(idx).name, ...
        '^Packet_(\d+)\.bin$', 'tokens', 'once');
    if isempty(token)
        continue
    end
    packet_count = packet_count + 1;
    packet_files(packet_count) = struct( ...
        'index', str2double(token{1}), ...
        'path', absolute_path(fullfile( ...
            raw_files(idx).folder, raw_files(idx).name)));
end
packet_files = packet_files(1:packet_count);

if isempty(packet_files) && isfield(manifest, 'files') && ...
        isfield(manifest.files, 'packets')
    listed_packets = manifest.files.packets;
    if ischar(listed_packets) || isstring(listed_packets)
        listed_packets = cellstr(listed_packets);
    elseif isstruct(listed_packets)
        listed_packets = struct2cell(listed_packets);
    end
    packet_files = repmat(packet_template, numel(listed_packets), 1);
    packet_count = 0;
    for idx = 1:numel(listed_packets)
        listed_path = char(string(listed_packets{idx}));
        if ~is_absolute(listed_path)
            listed_path = fullfile(repo_root, listed_path);
        end
        if ~isfile(listed_path)
            continue
        end
        [~, name, extension] = fileparts(listed_path);
        token = regexp([name, extension], ...
            '^Packet_(\d+)\.bin$', 'tokens', 'once');
        if isempty(token)
            continue
        end
        packet_count = packet_count + 1;
        packet_files(packet_count) = struct( ...
            'index', str2double(token{1}), ...
            'path', absolute_path(listed_path));
    end
    packet_files = packet_files(1:packet_count);
end
if ~isempty(packet_files)
    [~, order] = sort([packet_files.index]);
    packet_files = packet_files(order);
end
end

function assert_output_available( ...
    output_dir, summary_path, csv_path, report_path, channel_dir, overwrite)
if overwrite
    return
end
if isfile(summary_path) || isfile(csv_path) || isfile(report_path)
    error('HELIX:Split7_2x:RefuseOverwrite', ...
        'Refusing to overwrite existing analysis below %s.', output_dir);
end
if isfolder(channel_dir)
    existing = dir(fullfile(channel_dir, 'Packet_*_channel.mat'));
    if ~isempty(existing)
        error('HELIX:Split7_2x:RefuseOverwrite', ...
            'Refusing to overwrite existing channel products below %s.', ...
            channel_dir);
    end
end
end

function write_packet_csv(path, packets)
file_id = fopen(path, 'w');
if file_id == -1
    error('HELIX:Split7_2x:WriteFailed', 'Could not write %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
fprintf(file_id, ['packet_index,file,raw_sha256,status,bytes,' ...
    'expected_bytes,complex_samples,decoded_bits,wrong_bits,ber,' ...
    'decoder_crc_error,crc_pass,noise_variance,' ...
    'snr_db_unit_signal_assumption,mean_equalized_symbol_power,' ...
    'mean_abs_cpe_rad,channel_product,error\n']);
for idx = 1:numel(packets)
    packet = packets(idx);
    fprintf(file_id, ...
        ['%d,%s,%s,%s,%d,%d,%d,%d,%s,%s,%s,%s,%s,%s,' ...
         '%s,%s,%s,%s\n'], ...
        packet.packet_index, csv_text(packet.file), ...
        csv_text(packet.raw_sha256), csv_text(packet.status), ...
        packet.bytes, packet.expected_bytes, packet.complex_samples, ...
        packet.decoded_bits, optional_csv_number(packet.wrong_bits), ...
        optional_csv_number(packet.ber), ...
        logical_csv(packet.decoder_crc_error), ...
        logical_csv(packet.crc_pass), ...
        optional_csv_number(packet.noise_variance), ...
        optional_csv_number(packet.snr_db_unit_signal_assumption), ...
        optional_csv_number(packet.mean_equalized_symbol_power), ...
        optional_csv_number(packet.mean_abs_cpe_rad), ...
        csv_text(packet.channel_product), csv_text(packet.error));
end
clear cleanup
end

function write_human_report(path, summary)
lines = {
    'HELIX SPLIT7.2x grid analysis report'
    sprintf('Manifest: %s', summary.manifest_path)
    sprintf('TX reference: %s', summary.configuration.tx_reference_mat)
    sprintf('Configuration: %s, n_re=%d, code_rate=%s', ...
        summary.configuration.modulation, summary.configuration.n_re, ...
        summary.configuration.code_rate)
    sprintf('Expected frequency-grid packet: %d bytes', ...
        summary.configuration.expected_grid_bytes)
    'SNR*: DM-RS noise-derived estimate under unit-power normalization'
    ''
    };
packet_lines = cell(numel(summary.packets), 1);
for idx = 1:numel(summary.packets)
    packet = summary.packets(idx);
    if strcmp(packet.status, 'decoded')
        packet_lines{idx} = sprintf( ...
            'Packet %d: BER %d/%d, CRC %s, SNR* %.4f dB', ...
            packet.packet_index, packet.wrong_bits, packet.decoded_bits, ...
            pass_fail(packet.crc_pass), ...
            packet.snr_db_unit_signal_assumption);
    else
        packet_lines{idx} = sprintf( ...
            'Packet %d: ERROR - %s', ...
            packet.packet_index, packet.error);
    end
end
lines = [lines; packet_lines; {
    ''
    sprintf('Total BER: %d/%d', ...
        summary.totals.total_wrong_bits, summary.totals.total_decoded_bits)
    sprintf('CRC pass/fail packets: %d/%d', ...
        summary.totals.crc_pass_packets, ...
        summary.totals.crc_fail_packets)
    sprintf('Delivery complete: %s', ...
        logical_text(summary.totals.delivery_complete))
    sprintf('Strict run pass: %s', ...
        logical_text(summary.totals.strict_run_pass))
    }];
write_text(path, [strjoin(lines, newline), newline]);
end

function make_directory(path, identifier)
[made, message] = mkdir(path);
if ~made
    error(identifier, 'Could not create %s: %s', path, message);
end
end

function hash = sha256_file(path)
[status, output] = system(sprintf('sha256sum -- %s', shell_quote(path)));
if status ~= 0
    error('HELIX:Split7_2x:HashFailure', ...
        'Could not hash %s: %s', path, strtrim(output));
end
tokens = regexp(strtrim(output), ...
    '^([0-9a-fA-F]{64})', 'tokens', 'once');
if isempty(tokens)
    error('HELIX:Split7_2x:HashFailure', ...
        'Could not parse SHA-256 for %s.', path);
end
hash = lower(tokens{1});
end

function quoted = shell_quote(value)
value = char(value);
if contains(value, '''')
    error('HELIX:Split7_2x:UnsupportedPath', ...
        'Paths containing single quotes are not supported.');
end
quoted = ['''', value, ''''];
end

function value = normalize_modulation(value)
value = upper(regexprep(char(string(value)), '[^A-Za-z0-9]', ''));
end

function value = require_integer(value, field_name)
value = double(value);
if ~isscalar(value) || ~isfinite(value) || value ~= round(value)
    error('HELIX:Split7_2x:ManifestValue', ...
        '%s must be an integer.', field_name);
end
value = round(value);
end

function value = optional_text(structure, field_name)
if isfield(structure, field_name)
    value = char(string(structure.(field_name)));
else
    value = '';
end
end

function value = optional_number(structure, field_name)
if isfield(structure, field_name)
    value = double(structure.(field_name));
else
    value = [];
end
end

function value = optional_logical(structure, field_name)
if isfield(structure, field_name)
    value = logical(structure.(field_name));
else
    value = [];
end
end

function control = control_summary(manifest)
control = struct( ...
    'protocol', optional_text(manifest.control, 'protocol'), ...
    'replicate_id', optional_text(manifest.control, 'replicate_id'), ...
    'sequence_position', ...
        optional_number(manifest.control, 'sequence_position'), ...
    'fresh_boot_confirmed', ...
        optional_logical(manifest.control, 'fresh_boot_confirmed'), ...
    'boot_session_id', ...
        optional_text(manifest.control, 'boot_session_id'), ...
    'attenuator_id', optional_text(manifest.control, 'attenuator_id'), ...
    'boot_image_sha256', ...
        optional_text(manifest.control, 'boot_image_sha256'), ...
    'run_note', optional_text(manifest.control, 'run_note'));
end

function write_text(path, content)
file_id = fopen(path, 'w');
if file_id == -1
    error('HELIX:Split7_2x:WriteFailed', 'Could not write %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
payload = char(content);
count = fwrite(file_id, payload, 'char');
if count ~= numel(payload)
    error('HELIX:Split7_2x:WriteFailed', ...
        'Short write while writing %s.', path);
end
clear cleanup
end

function text = optional_csv_number(value)
if isempty(value)
    text = '';
else
    text = sprintf('%.17g', double(value));
end
end

function text = csv_text(value)
text = char(string(value));
text = strrep(text, '"', '""');
text = ['"', text, '"'];
end

function text = logical_csv(value)
if value
    text = 'true';
else
    text = 'false';
end
end

function text = logical_text(value)
if value
    text = 'true';
else
    text = 'false';
end
end

function text = pass_fail(value)
if value
    text = 'PASS';
else
    text = 'FAIL';
end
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
path = char(string(path));
tf = startsWith(path, filesep) || ...
    ~isempty(regexp(path, '^[A-Za-z]:[\\/]', 'once'));
end

function relative = relative_to_result(path, result_dir)
path = absolute_path(path);
result_prefix = [absolute_path(result_dir), filesep];
if startsWith(path, result_prefix)
    relative = path(numel(result_prefix) + 1:end);
else
    relative = path;
end
end
