function summary = p0_decode_rx7_2x(bundle_root)
% Decode ONLY received grid bytes plus public PHY/pilot configuration.
% No application TB, original file, per-chunk reference or BER input is used.
% This entry point accepts offline synthetic bundles only; it is not a runner.
manifest_path = fullfile(bundle_root,'manifest.json');
manifest = jsondecode(fileread(manifest_path));
assert(strcmp(manifest.evidence_kind,'SYNTHETIC_DIGITAL_PATH_STIMULUS'));
assert(~manifest.hardware_accessed && manifest.tx_reservations == 0);
assert(strcmp(manifest.priming.mode,'RX_DISABLED_CONTROL_EVENT'));
assert(strcmp(manifest.priming.status,'NOT_EXECUTED_OFFLINE'));
assert(manifest.rf.center_frequency_mhz == 4900);
assert(strcmp(manifest.phy.bandwidth_mode,'BW_MODE_LOW'));
assert(strcmp(manifest.phy.rx_split,'SPLIT7_2x') && strcmp(manifest.phy.tx_split,'SPLIT7_2x'));
assert(manifest.control.runtime_ssb_delay == 10392);
source = which('analyze_runner_split7_2x');
assert(strcmp(p0_sha256_file(source),'69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d'));
analyzer_sha = p0_sha256_file(mfilename('fullpath') + ".m");
assert(strcmp(analyzer_sha, manifest.control.provenance.post_decoder_sha256));
reference = checked_file(bundle_root,manifest.inputs.public_phy);
checked_file(bundle_root,manifest.inputs.ptrs);
% Load only public configuration; deliberately do not load the trBlk variable.
tx_info = load(reference,'simParameters');
assert(tx_info.simParameters.Carrier.SubcarrierSpacing == 30);
decoder = build_decoder(tx_info,bundle_root,'QPSK',145,490);
assert(decoder.transport_block_size == 21504);
out = fullfile(bundle_root,'decode'); assert(~isfolder(out)); mkdir(out);
entries = manifest.inputs.grids;
packets = cell(numel(entries),1);
for k=1:numel(entries)
    entry=entries(k);
    assert(entry.attempt_index == k-1 && entry.analyzer_packet_index == k-1);
    path=checked_file(bundle_root,entry.grid);
    packet=struct('packet_index',entry.analyzer_packet_index, ...
        'attempt_id',entry.attempt_id,'expected_bytes',97440, ...
        'status','error','error','','raw_sha256',sha256_file(path), ...
        'crc_pass',false,'decoder_crc_error',true);
    try
        [packet,bytes]=decode_received_grid(packet,path,decoder);
        tb_name=sprintf('Attempt_%d.tb',entry.attempt_index);
        tb_path=fullfile(out,tb_name);
        f=fopen(tb_path,'w');assert(f~=-1);fwrite(f,bytes,'uint8');fclose(f);
        packet.decoded_tb=struct('path',['decode/' tb_name], ...
            'size_bytes',numel(bytes),'sha256',sha256_file(tb_path));
    catch e
        packet.status='error';packet.error=e.message;
    end
    packets{k}=packet;
end
success=cellfun(@(x) strcmp(x.status,'decoded') && x.crc_pass,packets);
summary=struct('schema_version',1,'analyzer','p0_decode_rx7_2x', ...
    'evidence_kind',manifest.evidence_kind,'hardware_accessed',false, ...
    'tx_reservations',0,'source_manifest_sha256',sha256_file(manifest_path), ...
    'reference_payload_used_for_decoding',false,'ber_reference_used',false);
summary.configuration=struct('rx_split','SPLIT7_2x','tx_split','SPLIT7_2x', ...
    'modulation','QPSK','n_re',145,'code_rate_x1024',490, ...
    'active_subcarriers',1740,'symbols_per_slot',14,'expected_grid_bytes',97440, ...
    'transport_block_bits',21504,'analyzer_sha256',analyzer_sha, ...
    'tx_reference_sha256',sha256_file(reference),'subcarrier_spacing_khz',30, ...
    'canonical_core_sha256',sha256_file(source),'cfo_search_performed',false, ...
    'ldpc_algorithm','Normalized min-sum','ldpc_max_iterations',10);
summary.packets=packets;
summary.totals=struct('packets_decoded',sum(success), ...
    'packets_failed',numel(success)-sum(success), ...
    'all_decoded_crc_pass',all(success),'delivery_complete',all(success), ...
    'ber',[],'strict_run_pass',false,'rf_live_pass',false);
f=fopen(fullfile(out,'summary.json'),'w');assert(f~=-1);
fwrite(f,[jsonencode(summary,'PrettyPrint',true),newline],'char');fclose(f);
fprintf('P0 offline RX7.2x decoder: %d/%d CRC pass; no RF claim\n',sum(success),numel(success));
end

function path=checked_file(root,descriptor)
relative=char(descriptor.path);
assert(~startsWith(relative,'/') && ~contains(relative,'..'));
path=fullfile(root,relative); info=dir(path);
assert(~isempty(info) && ~info.isdir && info.bytes==descriptor.size_bytes);
assert(strcmp(sha256_file(path),descriptor.sha256));
end

function value=normalize_modulation(value)
value=upper(char(string(value)));
end

function value=absolute_path(value)
value=char(java.io.File(value).getCanonicalPath());
end

function value=sha256_file(path)
value=p0_sha256_file(path);
end

function decoder = build_decoder( ...
    tx_info, matlab_root, modulation, n_re, code_rate_x1024)
if ~isfield(tx_info, 'simParameters')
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
ptrs_reference_path = fullfile(matlab_root, 'provenance', 'ptrs.mat');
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
decoder = struct;
decoder.carrier = carrier;
decoder.pdsch = pdsch;
decoder.extension = extension;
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

function [packet,bytes]=decode_received_grid(packet,packet_path,decoder)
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

assert(numel(decoded_bits)==decoder.transport_block_size);
llrs=dlsch_llrs;
if iscell(llrs), assert(numel(llrs)==1);llrs=llrs{1};end
info=nrDLSCHInfo(decoder.transport_block_size,decoder.extension.TargetCodeRate);
recovered=nrRateRecoverLDPC(llrs,decoder.transport_block_size, ...
    decoder.extension.TargetCodeRate,0,decoder.pdsch.Modulation, ...
    decoder.pdsch.NumLayers,info.C,decode_dlsch.LimitedBufferSize);
[cbs,iterations,parity]=nrLDPCDecode(double(recovered),info.BGN, ...
    decoder.maximum_ldpc_iterations,'Algorithm',decode_dlsch.LDPCDecodingAlgorithm, ...
    'ScalingFactor',decode_dlsch.ScalingFactor,'Offset',decode_dlsch.Offset);
[desegmented,cb_errors]=nrCodeBlockDesegmentLDPC(cbs,info.BGN, ...
    decoder.transport_block_size+info.L);
[low_bits,tb_error]=nrCRCDecode(desegmented,info.CRC);
assert(isequal(decoded_bits,double(low_bits(:))));
assert(logical(block_error)==any(tb_error~=0));
assert(numel(cb_errors)==3);
packet.status='decoded';packet.decoded_bits=numel(decoded_bits);
packet.code_block_crc_errors=double(cb_errors(:).');
packet.nr_tb_crc_remainder=double(tb_error);
packet.nr_tb_crc_pass=~any(tb_error~=0);
packet.decoder_crc_error=any(logical(block_error(:)));
packet.crc_pass=~packet.decoder_crc_error && all(cb_errors==0);
packet.ldpc_iterations=double(iterations(:).');
packet.final_parity_checks=double(parity(:).');
packet.ber=[]; % Evaluator selects a per-chunk reference AFTER decoding.
bytes=uint8(bit2int(decoded_bits,8,true));bytes=bytes(:);
assert(numel(bytes)==2688);
end
