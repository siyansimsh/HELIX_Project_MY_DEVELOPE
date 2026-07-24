function summary = analyze_runner_split6(result_or_manifest, varargin)
%ANALYZE_RUNNER_SPLIT6 Decode SPLIT6 packets from a HELIX runner result.
%
%   SUMMARY = ANALYZE_RUNNER_SPLIT6(RESULT_DIR) reads RESULT_DIR/manifest.json,
%   selects the TX reference MAT file that matches the manifest modulation,
%   n_re, and rate, and decodes every raw/Packet_*.bin file.
%
%   SUMMARY = ANALYZE_RUNNER_SPLIT6(MANIFEST_PATH) accepts the manifest path
%   directly. By default, reports are written below:
%
%       <result directory>/analysis/split6/
%           summary.json       machine-readable aggregate and packet results
%           packets.csv        machine-readable per-packet table
%           report.txt         concise human-readable report
%
%   ANALYZE_RUNNER_SPLIT6(..., 'OutputDir', DIR) writes the reports to DIR.
%   A zero-packet capture still writes a summary with BER=null,
%   delivery_complete=false, and strict_run_pass=false.
%
%   This function is intentionally standalone: it does not copy packets into
%   matlab/RX_data and does not run or modify the legacy decoding scripts.

parser = inputParser;
parser.FunctionName = mfilename;
addRequired(parser, 'result_or_manifest', @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'OutputDir', '', @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'Overwrite', false, @(x) islogical(x) && isscalar(x));
parse(parser, result_or_manifest, varargin{:});

matlab_root = fileparts(mfilename('fullpath'));
repo_root = fileparts(matlab_root);
[result_dir, manifest_path] = resolve_runner_input(char(string(result_or_manifest)));

manifest = jsondecode(fileread(manifest_path));
validate_manifest(manifest, manifest_path);

modulation = normalize_modulation(manifest.phy.modulation);
n_re = require_integer(manifest.phy.n_re, 'manifest.phy.n_re');
if isfield(manifest.phy, 'code_rate_x1024')
    code_rate_x1024 = require_integer( ...
        manifest.phy.code_rate_x1024, 'manifest.phy.code_rate_x1024');
elseif isfield(manifest.phy, 'rate_x1024')
    code_rate_x1024 = require_integer( ...
        manifest.phy.rate_x1024, 'manifest.phy.rate_x1024');
else
    code_rate_x1024 = round(double(manifest.phy.rate) * 1024);
end
manifest_code_rate = double(code_rate_x1024) / 1024;

[tx_mat_path, tx_info, tx_reference_source] = select_tx_reference( ...
    manifest, repo_root, matlab_root, modulation, n_re, code_rate_x1024);
decoder = build_split6_decoder(tx_info);

packet_files = collect_packet_files(result_dir, manifest, repo_root);

output_dir = char(string(parser.Results.OutputDir));
if isempty(output_dir)
    output_dir = fullfile(result_dir, 'analysis', 'split6');
else
    output_dir = absolute_path(output_dir);
end
if ~isfolder(output_dir)
    [made, message] = mkdir(output_dir);
    if ~made
        error('HELIX:Split6:OutputDirectory', ...
            'Could not create output directory %s: %s', output_dir, message);
    end
end

packet_template = struct( ...
    'packet_index', 0, ...
    'file', '', ...
    'status', '', ...
    'error', '', ...
    'bytes', 0, ...
    'uint16_words', 0, ...
    'encoded_bits', 0, ...
    'decoded_bits', 0, ...
    'wrong_bits', [], ...
    'ber', [], ...
    'crc_polynomial', decoder.crc_polynomial, ...
    'crc_remainder_decimal', [], ...
    'crc_remainder_hex', '', ...
    'crc_pass', false);
packet_results = repmat(packet_template, numel(packet_files), 1);

fprintf('HELIX SPLIT6 result analysis\n');
fprintf('  Manifest: %s\n', manifest_path);
fprintf('  TX reference: %s\n', tx_mat_path);
fprintf('  PHY: %s, n_re=%d (%d active subcarriers), code_rate=%d/1024\n', ...
    modulation, n_re, n_re * 12, code_rate_x1024);

for packet_number = 1:numel(packet_files)
    packet = packet_template;
    packet.packet_index = packet_files(packet_number).index;
    packet.file = relative_to_result(packet_files(packet_number).path, result_dir);

    try
        packet = decode_packet(packet, packet_files(packet_number).path, decoder);
        fprintf(['  Packet %d: %d bytes, BER %d/%d (%0.12g), ' ...
                 'CRC-%s remainder %s [%s]\n'], ...
            packet.packet_index, packet.bytes, packet.wrong_bits, ...
            packet.decoded_bits, packet.ber, packet.crc_polynomial, ...
            packet.crc_remainder_hex, pass_fail(packet.crc_pass));
    catch decode_error
        packet.status = 'error';
        packet.error = decode_error.message;
        fprintf('  Packet %d: ERROR - %s\n', packet.packet_index, packet.error);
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
else
    total_wrong_bits = sum([decoded_packets.wrong_bits]);
    total_decoded_bits = sum([decoded_packets.decoded_bits]);
    total_ber = total_wrong_bits / total_decoded_bits;
    crc_pass_packets = sum([decoded_packets.crc_pass]);
end

summary = struct;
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

summary.schema_version = 2;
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
    'code_rate', sprintf('%d/1024', code_rate_x1024), ...
    'code_rate_value', manifest_code_rate, ...
    'code_rate_x1024', code_rate_x1024, ...
    'legacy_rate', manifest_code_rate, ...
    'legacy_rate_x1024', code_rate_x1024, ...
    'tx_reference_mat', tx_mat_path, ...
    'tx_reference_source', tx_reference_source, ...
    'ldpc_metadata_source', decoder.ldpc_metadata_source, ...
    'transport_block_bits', numel(decoder.reference_bits), ...
    'ldpc_k', decoder.ldpc_info.K, ...
    'codewords', decoder.ldpc_info.C, ...
    'expected_packet_bits', decoder.expected_packet_bits, ...
    'expected_packet_bytes', decoder.expected_packet_bytes, ...
    'crc_polynomial', decoder.crc_polynomial);
summary.rf = struct( ...
    'profile', optional_text(manifest.rf, 'profile'), ...
    'center_frequency_mhz', optional_number(manifest.rf, 'center_frequency_mhz'), ...
    'environment', optional_text(manifest.rf, 'environment'), ...
    'attenuation_db', optional_number(manifest.rf, 'attenuation_db'), ...
    'attenuation_db_reported_to_runner', ...
        optional_number(manifest.rf, 'attenuation_db_reported_to_runner'), ...
    'attenuation_db_source', optional_text(manifest.rf, 'attenuation_db_source'), ...
    'attenuation_correction_note', ...
        optional_text(manifest.rf, 'attenuation_correction_note'), ...
    'attenuation_comparison_note', ...
        optional_text(manifest.rf, 'attenuation_comparison_note'), ...
    'causal_interpretation', optional_text(manifest.rf, 'causal_interpretation'), ...
    'program_passes', optional_number(manifest.rf, 'program_passes'), ...
    'settle_ms_after_each_stage', ...
        optional_number(manifest.rf, 'settle_ms_after_each_stage'));
summary.capture = struct( ...
    'manifest_status', optional_text(manifest.capture, 'status'), ...
    'requested_packets', requested_packets, ...
    'transmitted_waveforms', optional_number(manifest.capture, 'transmitted_waveforms'), ...
    'received_packets', received_packets, ...
    'missing_packets', missing_packets, ...
    'receive_failures', receive_failures, ...
    'warmup_packets', optional_number(manifest.capture, 'warmup_packets'), ...
    'rearm_rx_per_packet', optional_logical(manifest.capture, 'rearm_rx_per_packet'), ...
    'manifest_rx_bytes_per_packet', optional_number(manifest.capture, 'rx_bytes_per_packet'));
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
    'strict_run_pass', strict_run_pass);

json_summary = summary;
json_summary.packets = num2cell(packet_results);
summary_json_path = fullfile(output_dir, 'summary.json');
packets_csv_path = fullfile(output_dir, 'packets.csv');
report_path = fullfile(output_dir, 'report.txt');
if ~parser.Results.Overwrite && ...
        (isfile(summary_json_path) || isfile(packets_csv_path) || isfile(report_path))
    error('HELIX:Split6:RefuseOverwrite', ...
        'Refusing to overwrite an existing analysis below %s.', output_dir);
end
summary.files = struct( ...
    'summary_json', summary_json_path, ...
    'packets_csv', packets_csv_path, ...
    'report_txt', report_path);
json_summary.files = summary.files;
write_text(summary_json_path, [jsonencode(json_summary, 'PrettyPrint', true), newline]);
write_packet_csv(packets_csv_path, packet_results);
write_human_report(report_path, summary);

fprintf('  Total BER: %d/%d', total_wrong_bits, total_decoded_bits);
if isfinite(total_ber)
    fprintf(' (%0.12g)', total_ber);
end
fprintf(', delivery %s/%s, strict run pass=%s', ...
    display_optional_number(received_packets), ...
    display_optional_number(requested_packets), logical_text(strict_run_pass));
fprintf('\n  Reports: %s\n', output_dir);
end

function validate_manifest(manifest, manifest_path)
required_top = {'rf', 'phy', 'capture'};
for idx = 1:numel(required_top)
    if ~isfield(manifest, required_top{idx})
        error('HELIX:Split6:ManifestField', ...
            'Manifest %s is missing field %s.', manifest_path, required_top{idx});
    end
end

required_phy = {'rx_split', 'modulation', 'n_re'};
for idx = 1:numel(required_phy)
    if ~isfield(manifest.phy, required_phy{idx})
        error('HELIX:Split6:ManifestField', ...
            'Manifest %s is missing phy.%s.', manifest_path, required_phy{idx});
    end
end

if ~isfield(manifest.phy, 'code_rate_x1024') && ...
        ~isfield(manifest.phy, 'rate_x1024') && ...
        ~isfield(manifest.phy, 'rate')
    error('HELIX:Split6:ManifestField', ...
        ['Manifest %s must contain phy.code_rate_x1024 or a legacy ' ...
         'phy.rate_x1024/phy.rate field.'], manifest_path);
end

if ~strcmpi(char(string(manifest.phy.rx_split)), 'SPLIT6')
    error('HELIX:Split6:WrongSplit', ...
        'This analyzer only accepts SPLIT6 results; manifest has %s.', ...
        char(string(manifest.phy.rx_split)));
end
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
    error('HELIX:Split6:InputNotFound', ...
        'Result directory or manifest does not exist: %s', input_path);
end

if ~isfile(manifest_path)
    error('HELIX:Split6:ManifestNotFound', ...
        'Runner manifest does not exist: %s', manifest_path);
end
manifest_path = absolute_path(manifest_path);
result_dir = absolute_path(result_dir);
end

function [tx_mat_path, selected, source] = select_tx_reference( ...
    manifest, repo_root, matlab_root, modulation, n_re, code_rate_x1024)
if isfield(manifest, 'waveforms') && ...
        isfield(manifest.waveforms, 'mat_reference')
    manifest_reference = char(string(manifest.waveforms.mat_reference));
    if ~isempty(manifest_reference)
        if is_absolute(manifest_reference)
            tx_mat_path = absolute_path(manifest_reference);
        else
            tx_mat_path = absolute_path(fullfile(repo_root, manifest_reference));
        end
        if ~isfile(tx_mat_path)
            error('HELIX:Split6:ManifestTxMatMissing', ...
                'Manifest-selected TX MAT does not exist: %s', tx_mat_path);
        end
        if isfield(manifest, 'control') && ...
                isfield(manifest.control, 'provenance') && ...
                isfield(manifest.control.provenance, 'mat_reference_sha256')
            expected_hash = char(string( ...
                manifest.control.provenance.mat_reference_sha256));
            if ~isempty(expected_hash)
                verify_sha256(tx_mat_path, expected_hash);
            end
        end
        selected = load(tx_mat_path, 'simParameters', 'trBlk', 'FPGA_INFO');
        [selected_modulation, selected_n_re, selected_code_rate_x1024] = ...
            tx_reference_signature(selected);
        if ~strcmp(selected_modulation, modulation) || ...
                selected_n_re ~= n_re || ...
                selected_code_rate_x1024 ~= code_rate_x1024
            error('HELIX:Split6:ManifestTxMatMismatch', ...
                ['Manifest-selected TX MAT does not match modulation=%s, ' ...
                 'n_re=%d, code_rate_x1024=%d.'], ...
                modulation, n_re, code_rate_x1024);
        end
        source = 'manifest.waveforms.mat_reference';
        return
    end
end

tx_root = fullfile(matlab_root, 'TX_data');
if isfield(manifest, 'waveforms') && isfield(manifest.waveforms, 'tx_data_root')
    configured_root = char(string(manifest.waveforms.tx_data_root));
    if is_absolute(configured_root)
        tx_root = configured_root;
    else
        tx_root = fullfile(repo_root, configured_root);
    end
end

exact_dir = fullfile(tx_root, modulation, ...
    sprintf('N_RE_%d_RATE_%d', n_re, code_rate_x1024));
candidates = dir(fullfile(exact_dir, '*.mat'));
if isempty(candidates)
    candidates = dir(fullfile(tx_root, modulation, '**', '*.mat'));
end
if isempty(candidates)
    error('HELIX:Split6:NoTxMat', ...
        'No TX MAT candidates found below %s.', fullfile(tx_root, modulation));
end

match_template = struct('path', '', 'data', struct, 'score', 0);
matches = repmat(match_template, numel(candidates), 1);
match_count = 0;
for idx = 1:numel(candidates)
    if contains(candidates(idx).name, 'HW_ACCEL', 'IgnoreCase', true)
        continue
    end
    candidate_path = fullfile(candidates(idx).folder, candidates(idx).name);
    try
        data = load(candidate_path, 'simParameters', 'trBlk', 'FPGA_INFO');
        [candidate_modulation, candidate_n_re, candidate_code_rate_x1024] = ...
            tx_reference_signature(data);
    catch
        continue
    end
    if strcmp(candidate_modulation, modulation) && ...
            candidate_n_re == n_re && ...
            candidate_code_rate_x1024 == code_rate_x1024
        score = 0;
        if strcmp(candidates(idx).name, 'slotFR2_CH1.mat')
            score = score + 100;
        elseif strcmp(candidates(idx).name, ...
                sprintf('slotFR2_CH1_NRE%d.mat', n_re))
            score = score + 90;
        end
        if strcmp(absolute_path(candidates(idx).folder), absolute_path(exact_dir))
            score = score + 10;
        end
        match_count = match_count + 1;
        matches(match_count) = struct( ...
            'path', absolute_path(candidate_path), 'data', data, 'score', score);
    end
end
matches = matches(1:match_count);

if isempty(matches)
    error('HELIX:Split6:NoMatchingTxMat', ...
        ['No TX MAT matches modulation=%s, n_re=%d, code_rate_x1024=%d. ' ...
         'Searched below %s.'], modulation, n_re, code_rate_x1024, tx_root);
end

[~, selected_index] = max([matches.score]);
tx_mat_path = matches(selected_index).path;
selected = matches(selected_index).data;
source = 'legacy_semantic_search';
end

function verify_sha256(path, expected)
[status, output] = system(sprintf('sha256sum -- %s', shell_quote(path)));
if status ~= 0
    error('HELIX:Split6:HashFailure', ...
        'Could not hash %s: %s', path, strtrim(output));
end
tokens = regexp(strtrim(output), '^([0-9a-fA-F]{64})', 'tokens', 'once');
if isempty(tokens) || ~strcmpi(tokens{1}, expected)
    error('HELIX:Split6:HashMismatch', ...
        'TX MAT SHA-256 mismatch for %s.', path);
end
end

function quoted = shell_quote(value)
value = char(value);
if contains(value, '''')
    error('HELIX:Split6:UnsupportedPath', ...
        'Paths containing single quotes are not supported.');
end
quoted = ['''', value, ''''];
end

function [modulation, n_re, code_rate_x1024] = tx_reference_signature(tx_info)
if ~isfield(tx_info, 'simParameters') || ~isfield(tx_info, 'trBlk')
    error('HELIX:Split6:InvalidTxMat', ...
        'TX MAT lacks simParameters or trBlk.');
end
if ~isfield(tx_info.simParameters, 'PDSCH') || ...
        ~isfield(tx_info.simParameters, 'PDSCHExtension')
    error('HELIX:Split6:InvalidTxMat', ...
        'TX MAT lacks PDSCH configuration.');
end

pdsch = tx_info.simParameters.PDSCH;
extension = tx_info.simParameters.PDSCHExtension;
modulation = normalize_modulation(pdsch.Modulation);
n_re = numel(pdsch.PRBSet);
code_rate_x1024 = round(double(extension.TargetCodeRate) * 1024);
end

function decoder = build_split6_decoder(tx_info)
[~, ~, ~] = tx_reference_signature(tx_info);
sim_parameters = tx_info.simParameters;
pdsch = sim_parameters.PDSCH;
carrier = sim_parameters.Carrier;
extension = sim_parameters.PDSCHExtension;

[~, pdsch_indices_info] = nrPDSCHIndices(carrier, pdsch);
transport_block_size = nrTBS( ...
    pdsch.Modulation, pdsch.NumLayers, numel(pdsch.PRBSet), ...
    pdsch_indices_info.NREPerPRB, extension.TargetCodeRate, extension.XOverhead);
ldpc_info = nrDLSCHInfo(transport_block_size, extension.TargetCodeRate);

ldpc_metadata_source = 'nrDLSCHInfo';
if isfield(tx_info, 'FPGA_INFO') && ...
        isfield(tx_info.FPGA_INFO, 'IP_LDPC') && ...
        isfield(tx_info.FPGA_INFO.IP_LDPC, 'K') && ...
        isfield(tx_info.FPGA_INFO.IP_LDPC, 'C')
    fpga_k = double(tx_info.FPGA_INFO.IP_LDPC.K);
    fpga_c = double(tx_info.FPGA_INFO.IP_LDPC.C);
    if fpga_k ~= ldpc_info.K || fpga_c ~= ldpc_info.C
        error('HELIX:Split6:LdpcMetadataMismatch', ...
            ['TX MAT FPGA LDPC dimensions K=%d, C=%d disagree with ' ...
             'nrDLSCHInfo K=%d, C=%d.'], ...
            fpga_k, fpga_c, ldpc_info.K, ldpc_info.C);
    end
    ldpc_metadata_source = 'FPGA_INFO_cross_checked_with_nrDLSCHInfo';
end

expected_packet_bits = ldpc_info.K * ldpc_info.C;
if mod(expected_packet_bits, 8) ~= 0
    error('HELIX:Split6:NonBytePacket', ...
        'Expected SPLIT6 payload size %d bits is not byte aligned.', ...
        expected_packet_bits);
end

decoder = struct;
decoder.reference_bits = double(tx_info.trBlk(:));
decoder.transport_block_size = transport_block_size;
decoder.target_code_rate = double(extension.TargetCodeRate);
decoder.ldpc_info = ldpc_info;
decoder.ldpc_metadata_source = ldpc_metadata_source;
decoder.expected_packet_bits = expected_packet_bits;
decoder.expected_packet_bytes = expected_packet_bits / 8;
decoder.crc_polynomial = ldpc_info.CRC;
decoder.crc_hex_digits = ceil(ldpc_info.L / 4);
end

function packet = decode_packet(packet, packet_path, decoder)
file_info = dir(packet_path);
if isempty(file_info)
    error('Packet file does not exist: %s', packet_path);
end
packet.bytes = file_info.bytes;
if packet.bytes ~= decoder.expected_packet_bytes
    error('Expected %d bytes for K=%d, C=%d, but packet has %d bytes.', ...
        decoder.expected_packet_bytes, decoder.ldpc_info.K, ...
        decoder.ldpc_info.C, packet.bytes);
end
if mod(packet.bytes, 2) ~= 0
    error('Packet byte count %d is not uint16 aligned.', packet.bytes);
end

file_id = fopen(packet_path, 'rb', 'ieee-le');
if file_id == -1
    error('Could not open packet file: %s', packet_path);
end
cleanup = onCleanup(@() fclose(file_id));
words = double(fread(file_id, Inf, '*uint16'));
clear cleanup

packet.uint16_words = numel(words);
bits = int2bit(words, 16, false);
bits = double(bits(:));
packet.encoded_bits = numel(bits);
if packet.encoded_bits ~= decoder.expected_packet_bits
    error('Expected %d encoded bits, but read %d.', ...
        decoder.expected_packet_bits, packet.encoded_bits);
end

code_blocks = reshape(bits, decoder.ldpc_info.K, decoder.ldpc_info.C);
desegmented = nrCodeBlockDesegmentLDPC( ...
    code_blocks, decoder.ldpc_info.BGN, ...
    decoder.transport_block_size + decoder.ldpc_info.L);
[decoded_bits, crc_remainder] = nrCRCDecode( ...
    desegmented, decoder.crc_polynomial);
decoded_bits = double(decoded_bits(:));
if numel(decoded_bits) ~= numel(decoder.reference_bits)
    error('Decoded %d bits, but TX reference contains %d bits.', ...
        numel(decoded_bits), numel(decoder.reference_bits));
end
if ~isscalar(crc_remainder)
    error('Expected one transport-block CRC remainder, received %d.', ...
        numel(crc_remainder));
end

packet.status = 'decoded';
packet.decoded_bits = numel(decoded_bits);
packet.wrong_bits = sum(decoder.reference_bits ~= decoded_bits);
packet.ber = packet.wrong_bits / packet.decoded_bits;
packet.crc_remainder_decimal = double(crc_remainder);
packet.crc_remainder_hex = sprintf('0x%0*X', ...
    decoder.crc_hex_digits, uint64(crc_remainder));
packet.crc_pass = (crc_remainder == 0);
end

function packet_files = collect_packet_files(result_dir, manifest, repo_root)
packet_template = struct('index', 0, 'path', '');
raw_files = dir(fullfile(result_dir, 'raw', 'Packet_*.bin'));
packet_files = repmat(packet_template, numel(raw_files), 1);
packet_count = 0;
for idx = 1:numel(raw_files)
    token = regexp(raw_files(idx).name, '^Packet_(\d+)\.bin$', 'tokens', 'once');
    if isempty(token)
        continue
    end
    packet_count = packet_count + 1;
    packet_files(packet_count) = struct( ...
        'index', str2double(token{1}), ...
        'path', absolute_path(fullfile(raw_files(idx).folder, raw_files(idx).name)));
end
packet_files = packet_files(1:packet_count);

if isempty(packet_files) && isfield(manifest, 'files') && ...
        isfield(manifest.files, 'packets')
    listed_packets = manifest.files.packets;
    if ischar(listed_packets) || isstring(listed_packets)
        listed_packets = cellstr(listed_packets);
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
        token = regexp([name, extension], '^Packet_(\d+)\.bin$', 'tokens', 'once');
        if isempty(token)
            continue
        end
        packet_count = packet_count + 1;
        packet_files(packet_count) = struct( ...
            'index', str2double(token{1}), 'path', absolute_path(listed_path));
    end
    packet_files = packet_files(1:packet_count);
end

if ~isempty(packet_files)
    [~, order] = sort([packet_files.index]);
    packet_files = packet_files(order);
end
end

function write_packet_csv(path, packets)
file_id = fopen(path, 'w');
if file_id == -1
    error('HELIX:Split6:WriteFailed', 'Could not write %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
fprintf(file_id, ['packet_index,file,status,bytes,uint16_words,encoded_bits,' ...
    'decoded_bits,wrong_bits,ber,crc_polynomial,crc_remainder_decimal,' ...
    'crc_remainder_hex,crc_pass,error\n']);
for idx = 1:numel(packets)
    packet = packets(idx);
    fprintf(file_id, '%d,%s,%s,%d,%d,%d,%d,%s,%s,%s,%s,%s,%s,%s\n', ...
        packet.packet_index, csv_text(packet.file), csv_text(packet.status), ...
        packet.bytes, packet.uint16_words, packet.encoded_bits, ...
        packet.decoded_bits, optional_csv_number(packet.wrong_bits), ...
        optional_csv_number(packet.ber), csv_text(packet.crc_polynomial), ...
        optional_csv_number(packet.crc_remainder_decimal), ...
        csv_text(packet.crc_remainder_hex), logical_csv(packet.crc_pass), ...
        csv_text(packet.error));
end
clear cleanup
end

function write_human_report(path, summary)
lines = {
    'HELIX SPLIT6 analysis report'
    sprintf('Manifest: %s', summary.manifest_path)
    sprintf('TX reference: %s', summary.configuration.tx_reference_mat)
    sprintf('Configuration: %s, n_re=%d (%d active subcarriers), code_rate=%s', ...
        summary.configuration.modulation, summary.configuration.n_re, ...
        summary.configuration.n_re * 12, summary.configuration.code_rate)
    sprintf('LDPC metadata source: %s', ...
        summary.configuration.ldpc_metadata_source)
    sprintf('Expected packet: %d bytes (%d bits)', ...
        summary.configuration.expected_packet_bytes, ...
        summary.configuration.expected_packet_bits)
    ''
    };
packet_lines = cell(numel(summary.packets), 1);
for idx = 1:numel(summary.packets)
    packet = summary.packets(idx);
    if strcmp(packet.status, 'decoded')
        packet_lines{idx} = sprintf( ...
            'Packet %d: BER %d/%d (%0.12g), CRC-%s remainder %s (%s)', ...
            packet.packet_index, packet.wrong_bits, packet.decoded_bits, ...
            packet.ber, packet.crc_polynomial, packet.crc_remainder_hex, ...
            pass_fail(packet.crc_pass));
    else
        packet_lines{idx} = sprintf( ...
            'Packet %d: ERROR - %s', packet.packet_index, packet.error);
    end
end
lines = [lines; packet_lines; {
    ''
    sprintf('Total BER: %d/%d', ...
        summary.totals.total_wrong_bits, summary.totals.total_decoded_bits)
    sprintf('CRC pass/fail packets: %d/%d', ...
        summary.totals.crc_pass_packets, summary.totals.crc_fail_packets)
    sprintf('Delivery complete: %s', logical_text(summary.totals.delivery_complete))
    sprintf('Strict run pass: %s', logical_text(summary.totals.strict_run_pass))
    }];
write_text(path, [strjoin(lines, newline), newline]);
end

function write_text(path, content)
file_id = fopen(path, 'w');
if file_id == -1
    error('HELIX:Split6:WriteFailed', 'Could not write %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
payload = char(content);
count = fwrite(file_id, payload, 'char');
if count ~= numel(payload)
    error('HELIX:Split6:WriteFailed', 'Short write while writing %s.', path);
end
clear cleanup
end

function value = normalize_modulation(value)
value = upper(regexprep(char(string(value)), '[^A-Za-z0-9]', ''));
end

function value = require_integer(value, field_name)
value = double(value);
if ~isscalar(value) || ~isfinite(value) || value ~= round(value)
    error('HELIX:Split6:ManifestValue', '%s must be an integer.', field_name);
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
    'protocol', '', ...
    'ab_cell', '', ...
    'replicate_id', '', ...
    'sequence_position', [], ...
    'fresh_boot_confirmed', [], ...
    'boot_session_id', '', ...
    'attenuator_id', '', ...
    'boot_image_sha256', '', ...
    'run_note', '');
if isfield(manifest, 'control') && isstruct(manifest.control)
    control.protocol = optional_text(manifest.control, 'protocol');
    control.ab_cell = optional_text(manifest.control, 'ab_cell');
    control.replicate_id = optional_text(manifest.control, 'replicate_id');
    control.sequence_position = optional_number(manifest.control, 'sequence_position');
    control.fresh_boot_confirmed = ...
        optional_logical(manifest.control, 'fresh_boot_confirmed');
    control.boot_session_id = optional_text(manifest.control, 'boot_session_id');
    control.attenuator_id = optional_text(manifest.control, 'attenuator_id');
    control.boot_image_sha256 = optional_text(manifest.control, 'boot_image_sha256');
    control.run_note = optional_text(manifest.control, 'run_note');
else
    control.ab_cell = optional_text(manifest.rf, 'ab_cell');
    control.run_note = optional_text(manifest.rf, 'run_note');
end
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

function text = display_optional_number(value)
if isempty(value) || ~isscalar(value) || ~isfinite(value)
    text = 'N/A';
else
    text = sprintf('%g', value);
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
