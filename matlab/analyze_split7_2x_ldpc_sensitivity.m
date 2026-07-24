function report = analyze_split7_2x_ldpc_sensitivity(result_dir, varargin)
%ANALYZE_SPLIT7_2X_LDPC_SENSITIVITY Host-only LDPC/LLR diagnostic.
%
% This diagnostic consumes the immutable RX7.2x channel products created by
% analyze_runner_split7_2x. It never rewrites the canonical analyzer output.
% The original unweighted, 10-iteration, scale-1 result must reproduce the
% canonical BER/CRC summary exactly before any sensitivity result is trusted.

parser = inputParser;
parser.FunctionName = mfilename;
addRequired(parser, 'result_dir', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'IterationCounts', [5 10 25 50], ...
    @(x) isnumeric(x) && isvector(x) && all(isfinite(x)) && ...
    all(x > 0) && all(fix(x) == x));
addParameter(parser, 'LlrScales', [0.25 0.5 1 2 4], ...
    @(x) isnumeric(x) && isvector(x) && all(isfinite(x)) && all(x > 0));
addParameter(parser, 'PacketIndices', [], ...
    @(x) isnumeric(x) && isvector(x) && all(isfinite(x)) && ...
    all(x >= 0) && all(fix(x) == x) && numel(unique(x)) == numel(x));
addParameter(parser, 'OutputRoot', '', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
parse(parser, result_dir, varargin{:});

result_dir = absolute_path(char(string(result_dir)));
manifest_path = fullfile(result_dir, 'manifest.json');
canonical_summary_path = fullfile( ...
    result_dir, 'analysis', 'split7_2x', 'summary.json');
channel_dir = fullfile(result_dir, 'analysis', 'split7_2x', 'channel');
if ~isfile(manifest_path) || ~isfile(canonical_summary_path) || ...
        ~isfolder(channel_dir)
    error('HELIX:Sensitivity:Input', ...
        'Result lacks manifest, canonical summary, or channel products: %s', ...
        result_dir);
end

manifest = jsondecode(fileread(manifest_path));
canonical = jsondecode(fileread(canonical_summary_path));
validate_input(manifest, canonical);

matlab_root = fileparts(mfilename('fullpath'));
repo_root = fileparts(matlab_root);
reference_path = resolve_reference( ...
    char(string(manifest.waveforms.mat_reference)), repo_root);
reference_sha256 = sha256_file(reference_path);
expected_reference_sha256 = char(string( ...
    manifest.control.provenance.mat_reference_sha256));
if ~strcmpi(reference_sha256, expected_reference_sha256)
    error('HELIX:Sensitivity:ReferenceHash', ...
        'MAT reference SHA-256 differs from the manifest pin.');
end
tx_info = load(reference_path, 'simParameters', 'trBlk');
[carrier, pdsch, extension, reference_bits, transport_block_size] = ...
    build_reference(tx_info, manifest);

packet_files = dir(fullfile(channel_dir, 'Packet_*_channel.mat'));
packet_indices = zeros(numel(packet_files), 1);
for idx = 1:numel(packet_files)
    token = regexp(packet_files(idx).name, ...
        '^Packet_(\d+)_channel\.mat$', 'tokens', 'once');
    if isempty(token)
        error('HELIX:Sensitivity:ChannelName', ...
            'Unexpected channel product name: %s', packet_files(idx).name);
    end
    packet_indices(idx) = str2double(token{1});
end
[packet_indices, order] = sort(packet_indices);
packet_files = packet_files(order);
if numel(packet_files) ~= canonical.totals.packets_decoded
    error('HELIX:Sensitivity:ChannelCount', ...
        'Found %d channel products; canonical summary decoded %d packets.', ...
        numel(packet_files), canonical.totals.packets_decoded);
end
requested_packet_indices = double(parser.Results.PacketIndices(:).');
if ~isempty(requested_packet_indices)
    [selected, selected_positions] = ismember( ...
        requested_packet_indices, packet_indices);
    if ~all(selected)
        error('HELIX:Sensitivity:PacketSelection', ...
            'Requested packet indices are absent: %s.', ...
            mat2str(requested_packet_indices(~selected)));
    end
    packet_indices = packet_indices(selected_positions);
    packet_files = packet_files(selected_positions);
end

base_llrs = cell(numel(packet_files), 1);
csi_weights = cell(numel(packet_files), 1);
for idx = 1:numel(packet_files)
    product = load(fullfile(packet_files(idx).folder, packet_files(idx).name), ...
        'equalizedPDSCH', 'noiseVariance', 'csi');
    required = {'equalizedPDSCH', 'noiseVariance', 'csi'};
    for field_idx = 1:numel(required)
        if ~isfield(product, required{field_idx})
            error('HELIX:Sensitivity:ChannelField', ...
                '%s lacks %s.', packet_files(idx).name, required{field_idx});
        end
    end
    [llrs, ~] = nrPDSCHDecode( ...
        carrier, pdsch, product.equalizedPDSCH, product.noiseVariance);
    if ~iscell(llrs)
        llrs = {llrs};
    end
    base_llrs{idx} = llrs;
    csi_by_codeword = nrLayerDemap(product.csi);
    if ~iscell(csi_by_codeword)
        csi_by_codeword = {csi_by_codeword};
    end
    if numel(csi_by_codeword) ~= numel(llrs)
        error('HELIX:Sensitivity:CSI', ...
            'CSI/codeword count mismatch for packet %d.', packet_indices(idx));
    end
    expanded = cell(size(llrs));
    for cw = 1:numel(llrs)
        if mod(numel(llrs{cw}), numel(csi_by_codeword{cw})) ~= 0
            error('HELIX:Sensitivity:CSI', ...
                'LLR/CSI length mismatch for packet %d codeword %d.', ...
                packet_indices(idx), cw);
        end
        qm = numel(llrs{cw}) / numel(csi_by_codeword{cw});
        weights = repmat(csi_by_codeword{cw}.', qm, 1);
        expanded{cw} = weights(:);
    end
    csi_weights{idx} = expanded;
end

iteration_counts = unique(double(parser.Results.IterationCounts(:).'), 'stable');
llr_scales = unique(double(parser.Results.LlrScales(:).'), 'stable');
weight_modes = {'unweighted', 'csi_weighted'};
row_template = struct( ...
    'weight_mode', '', 'iterations', 0, 'llr_scale', 0, ...
    'packet_index', 0, 'wrong_bits', 0, 'decoded_bits', 0, ...
    'ber', 0, 'crc_pass', false);
rows = repmat(row_template, ...
    numel(weight_modes) * numel(iteration_counts) * ...
    numel(llr_scales) * numel(packet_files), 1);
row_index = 0;

for mode_idx = 1:numel(weight_modes)
    for iteration_idx = 1:numel(iteration_counts)
        for scale_idx = 1:numel(llr_scales)
            for packet_idx = 1:numel(packet_files)
                llrs = base_llrs{packet_idx};
                for cw = 1:numel(llrs)
                    if strcmp(weight_modes{mode_idx}, 'csi_weighted')
                        llrs{cw} = llrs{cw} .* csi_weights{packet_idx}{cw};
                    end
                    llrs{cw} = llrs{cw} .* llr_scales(scale_idx);
                end
                [decoded_bits, crc_pass] = decode_transport_block( ...
                    llrs, pdsch, extension, transport_block_size, ...
                    iteration_counts(iteration_idx));
                wrong_bits = sum(reference_bits ~= decoded_bits);
                row_index = row_index + 1;
                rows(row_index) = struct( ...
                    'weight_mode', weight_modes{mode_idx}, ...
                    'iterations', iteration_counts(iteration_idx), ...
                    'llr_scale', llr_scales(scale_idx), ...
                    'packet_index', packet_indices(packet_idx), ...
                    'wrong_bits', wrong_bits, ...
                    'decoded_bits', numel(decoded_bits), ...
                    'ber', wrong_bits / numel(decoded_bits), ...
                    'crc_pass', crc_pass);
            end
        end
    end
end

config_template = struct( ...
    'weight_mode', '', 'iterations', 0, 'llr_scale', 0, ...
    'crc_pass_packets', 0, 'total_wrong_bits', 0, ...
    'total_decoded_bits', 0, 'ber', 0, 'strict_pass', false);
config_count = numel(weight_modes) * numel(iteration_counts) * ...
    numel(llr_scales);
configs = repmat(config_template, config_count, 1);
config_index = 0;
for mode_idx = 1:numel(weight_modes)
    for iteration_idx = 1:numel(iteration_counts)
        for scale_idx = 1:numel(llr_scales)
            mask = strcmp({rows.weight_mode}, weight_modes{mode_idx}) & ...
                [rows.iterations] == iteration_counts(iteration_idx) & ...
                [rows.llr_scale] == llr_scales(scale_idx);
            selected = rows(mask);
            config_index = config_index + 1;
            configs(config_index) = struct( ...
                'weight_mode', weight_modes{mode_idx}, ...
                'iterations', iteration_counts(iteration_idx), ...
                'llr_scale', llr_scales(scale_idx), ...
                'crc_pass_packets', sum([selected.crc_pass]), ...
                'total_wrong_bits', sum([selected.wrong_bits]), ...
                'total_decoded_bits', sum([selected.decoded_bits]), ...
                'ber', sum([selected.wrong_bits]) / ...
                    sum([selected.decoded_bits]), ...
                'strict_pass', all([selected.crc_pass]) && ...
                    sum([selected.wrong_bits]) == 0);
        end
    end
end

baseline_mask = strcmp({configs.weight_mode}, 'unweighted') & ...
    [configs.iterations] == 10 & [configs.llr_scale] == 1;
if sum(baseline_mask) ~= 1
    error('HELIX:Sensitivity:BaselineConfig', ...
        'Sensitivity grid must include unweighted/10 iterations/scale 1.');
end
baseline = configs(baseline_mask);
canonical_selected = repmat(canonical.packets(1), numel(packet_indices), 1);
for packet_idx = 1:numel(packet_indices)
    canonical_selected(packet_idx) = canonical_packet_by_index( ...
        canonical, packet_indices(packet_idx));
end
expected_crc_pass_packets = sum([canonical_selected.crc_pass]);
expected_total_wrong_bits = sum([canonical_selected.wrong_bits]);
expected_total_decoded_bits = sum([canonical_selected.decoded_bits]);
baseline_matches = ...
    baseline.crc_pass_packets == expected_crc_pass_packets && ...
    baseline.total_wrong_bits == expected_total_wrong_bits && ...
    baseline.total_decoded_bits == expected_total_decoded_bits;
if ~baseline_matches
    error('HELIX:Sensitivity:BaselineMismatch', ...
        ['Sensitivity baseline does not reproduce canonical summary: ' ...
         'CRC %d/%d versus %d/%d; wrong bits %d versus %d.'], ...
        baseline.crc_pass_packets, numel(packet_files), ...
        expected_crc_pass_packets, numel(packet_files), ...
        baseline.total_wrong_bits, expected_total_wrong_bits);
end

ranking = [[configs.crc_pass_packets].', -[configs.total_wrong_bits].'];
[~, ranking_order] = sortrows(ranking, [-1 -2]);
best = configs(ranking_order(1));

output_root = char(string(parser.Results.OutputRoot));
if isempty(output_root)
    output_root = fullfile(result_dir, 'analysis', ...
        'split7_2x_ldpc_sensitivity');
elseif ~is_absolute(output_root)
    output_root = fullfile(repo_root, output_root);
end
timestamp = char(datetime('now', 'Format', 'yyyyMMdd_HHmmss_SSS'));
output_dir = fullfile(output_root, [timestamp, '_ldpc_llr_sensitivity']);
if isfolder(output_dir) || isfile(output_dir)
    error('HELIX:Sensitivity:RefuseOverwrite', ...
        'Refusing to reuse sensitivity output: %s', output_dir);
end
make_directory(output_dir);

report = struct;
report.schema_version = 1;
report.analyzer = mfilename;
report.generated_utc = char(datetime('now', 'TimeZone', 'UTC', ...
    'Format', 'yyyy-MM-dd''T''HH:mm:ss.SSSXXX'));
report.hardware_accessed = false;
report.result_dir = result_dir;
report.manifest_path = manifest_path;
report.manifest_sha256 = sha256_file(manifest_path);
report.canonical_summary_path = canonical_summary_path;
report.canonical_summary_sha256 = sha256_file(canonical_summary_path);
report.reference_path = reference_path;
report.reference_sha256 = reference_sha256;
report.profile = struct( ...
    'modulation', char(string(manifest.phy.modulation)), ...
    'n_re', double(manifest.phy.n_re), ...
    'code_rate', char(string(manifest.phy.code_rate)), ...
    'transport_block_bits', transport_block_size, ...
    'packets', numel(packet_files), ...
    'packet_indices_zero_based', packet_indices(:).');
report.iteration_counts = iteration_counts;
report.llr_scales = llr_scales;
report.weight_modes = weight_modes;
report.baseline_reproduced = baseline_matches;
report.baseline = baseline;
report.best = best;
report.any_strict_pass = any([configs.strict_pass]);
report.configurations = configs;
report.packet_results = rows;
report.metric_notes = struct( ...
    'llr_scale', ['Uniform floating-point LLR scaling can be invariant for ' ...
                  'normalized min-sum; this sweep verifies that behavior.'], ...
    'csi_weighted', ['Per-RE post-equalizer CSI is layer-demapped and ' ...
                     'expanded per modulation bit before LDPC decoding.'], ...
    'scope', ['Host-only decoder diagnostic; it does not change the ' ...
              'canonical capture, analyzer summary, or campaign status.']);
report.output_dir = output_dir;

json_path = fullfile(output_dir, 'sensitivity_summary.json');
csv_path = fullfile(output_dir, 'sensitivity_configurations.csv');
write_text(json_path, [jsonencode(report, 'PrettyPrint', true), newline]);
write_config_csv(csv_path, configs);
report.summary_json = json_path;
report.configurations_csv = csv_path;

fprintf('RX7.2x LDPC/LLR sensitivity complete (host only)\n');
fprintf('  Baseline reproduced: true (CRC %d/%d, wrong bits %d)\n', ...
    baseline.crc_pass_packets, numel(packet_files), ...
    baseline.total_wrong_bits);
fprintf(['  Best: mode=%s, iterations=%d, scale=%g, CRC %d/%d, ' ...
         'wrong bits=%d, strict=%s\n'], ...
    best.weight_mode, best.iterations, best.llr_scale, ...
    best.crc_pass_packets, numel(packet_files), best.total_wrong_bits, ...
    logical_text(best.strict_pass));
fprintf('  Any strict pass: %s\n', logical_text(report.any_strict_pass));
fprintf('  Report: %s\n', json_path);
end

function packet = canonical_packet_by_index(canonical, packet_index)
indices = arrayfun(@(item) double(item.packet_index), canonical.packets);
match = find(indices == packet_index, 1);
if isempty(match)
    error('HELIX:Sensitivity:CanonicalPacket', ...
        'Canonical summary lacks packet index %d.', packet_index);
end
packet = canonical.packets(match);
end

function validate_input(manifest, canonical)
if double(manifest.schema_version) < 5 || ...
        ~strcmp(char(string(manifest.phy.rx_split)), 'SPLIT7_2x')
    error('HELIX:Sensitivity:Manifest', ...
        'Sensitivity requires a schema-5 RX7.2x manifest.');
end
if ~strcmp(char(string(manifest.capture.status)), 'complete') || ...
        double(manifest.capture.received_packets) ~= ...
        double(manifest.capture.requested_packets)
    error('HELIX:Sensitivity:Capture', ...
        'Sensitivity requires a transport-complete capture.');
end
if ~isfield(canonical, 'totals') || ...
        double(canonical.totals.packets_decoded) <= 0
    error('HELIX:Sensitivity:Canonical', ...
        'Canonical analyzer summary has no decoded packets.');
end
end

function [carrier, pdsch, extension, reference_bits, transport_block_size] = ...
        build_reference(tx_info, manifest)
if ~isfield(tx_info, 'simParameters') || ~isfield(tx_info, 'trBlk')
    error('HELIX:Sensitivity:Reference', ...
        'MAT reference lacks simParameters or trBlk.');
end
carrier = tx_info.simParameters.Carrier;
pdsch = tx_info.simParameters.PDSCH;
extension = tx_info.simParameters.PDSCHExtension;
reference_rate = round(double(extension.TargetCodeRate) * 1024);
manifest_rate = double(manifest.phy.code_rate_x1024);
reference_modulation = strrep(char(string(pdsch.Modulation)), '-', '');
manifest_modulation = strrep( ...
    char(string(manifest.phy.modulation)), '-', '');
if reference_rate ~= manifest_rate || ...
        ~strcmpi(reference_modulation, manifest_modulation) || ...
        numel(pdsch.PRBSet) ~= double(manifest.phy.n_re)
    error('HELIX:Sensitivity:ReferenceSignature', ...
        'MAT reference signature differs from the manifest.');
end
[~, pdsch_info] = nrPDSCHIndices(carrier, pdsch);
transport_block_size = nrTBS( ...
    pdsch.Modulation, pdsch.NumLayers, numel(pdsch.PRBSet), ...
    pdsch_info.NREPerPRB, extension.TargetCodeRate, extension.XOverhead);
reference_bits = double(tx_info.trBlk(:));
if numel(reference_bits) ~= transport_block_size
    error('HELIX:Sensitivity:TBS', ...
        'MAT trBlk and nrTBS differ (%d versus %d).', ...
        numel(reference_bits), transport_block_size);
end
end

function [decoded_bits, crc_pass] = decode_transport_block( ...
        llrs, pdsch, extension, transport_block_size, iterations)
decoder = nrDLSCHDecoder;
decoder.TargetCodeRate = extension.TargetCodeRate;
decoder.LDPCDecodingAlgorithm = 'Normalized min-sum';
decoder.MaximumLDPCIterationCount = iterations;
decoder.TransportBlockLength = transport_block_size;
decoder_input = llrs;
[decoded_bits, block_error] = decoder( ...
    decoder_input, pdsch.Modulation, pdsch.NumLayers, 0);
if iscell(decoded_bits)
    if numel(decoded_bits) ~= 1
        error('HELIX:Sensitivity:Codewords', ...
            'Expected one decoded codeword; got %d.', numel(decoded_bits));
    end
    decoded_bits = decoded_bits{1};
end
decoded_bits = double(decoded_bits(:));
crc_pass = all(~logical(block_error(:)));
end

function reference_path = resolve_reference(reference, repo_root)
candidate = string(reference);
if is_absolute(char(candidate))
    reference_path = char(candidate);
else
    reference_path = fullfile(repo_root, char(candidate));
end
reference_path = absolute_path(reference_path);
if ~isfile(reference_path)
    error('HELIX:Sensitivity:Reference', ...
        'MAT reference is missing: %s', reference_path);
end
end

function path = absolute_path(path)
path = char(java.io.File(path).getCanonicalPath());
end

function tf = is_absolute(path)
tf = startsWith(path, filesep) || ...
    ~isempty(regexp(path, '^[A-Za-z]:[\\/]', 'once'));
end

function hash = sha256_file(path)
[status, output] = system(sprintf('sha256sum -- %s', shell_quote(path)));
if status ~= 0
    error('HELIX:Sensitivity:SHA256', ...
        'Could not hash %s.', path);
end
parts = strsplit(strtrim(output));
hash = lower(parts{1});
end

function quoted = shell_quote(value)
quoted = ['''', strrep(char(value), '''', '''"''"'''), ''''];
end

function make_directory(path)
[made, message] = mkdir(path);
if ~made
    error('HELIX:Sensitivity:Directory', ...
        'Could not create %s: %s', path, message);
end
end

function write_text(path, text)
file_id = fopen(path, 'wt');
if file_id == -1
    error('HELIX:Sensitivity:Write', 'Could not write %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
count = fwrite(file_id, text, 'char');
if count ~= strlength(string(text))
    error('HELIX:Sensitivity:Write', ...
        'Short write while creating %s.', path);
end
clear cleanup
end

function write_config_csv(path, configs)
file_id = fopen(path, 'wt');
if file_id == -1
    error('HELIX:Sensitivity:Write', 'Could not write %s.', path);
end
cleanup = onCleanup(@() fclose(file_id));
fprintf(file_id, ['weight_mode,iterations,llr_scale,crc_pass_packets,' ...
    'total_wrong_bits,total_decoded_bits,ber,strict_pass\n']);
for idx = 1:numel(configs)
    item = configs(idx);
    fprintf(file_id, '%s,%d,%.12g,%d,%d,%d,%.12g,%s\n', ...
        item.weight_mode, item.iterations, item.llr_scale, ...
        item.crc_pass_packets, item.total_wrong_bits, ...
        item.total_decoded_bits, item.ber, ...
        logical_text(item.strict_pass));
end
clear cleanup
end

function text = logical_text(value)
if value
    text = 'true';
else
    text = 'false';
end
end
