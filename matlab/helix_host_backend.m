function helix_host_backend(job_path)
% Shared Host-only backend for operator communication and application flows.
% No radio, sockets, register access or application reference in the decoder.
j=jsondecode(fileread(job_path));
assert(strcmp(j.contract,'HELIX_HOST_JOB_V1'));
switch j.operation
 case 'resolve', resolve_phy(j);
 case 'prepare', prepare(j);
 case 'decode', decode(j);
 case 'media', media(j);
 case 'legacy_split6', analyze_runner_split6(j.input,'OutputDir',j.output);
 otherwise, error('Unknown Host-only operation');
end
end

function resolve_phy(j)
a=load(j.template_mat); p=load(j.public_source_mat,'simParameters');
assert(strcmp(a.simParameters.PDSCH.Modulation,j.modulation));
assert(numel(a.simParameters.PDSCH.PRBSet)==j.n_re);
simParameters=p.simParameters;
simParameters.Carrier.SubcarrierSpacing=j.scs;
assert(strcmp(simParameters.PDSCH.Modulation,j.modulation));
assert(numel(simParameters.PDSCH.PRBSet)==j.n_re);
assert(round(simParameters.PDSCHExtension.TargetCodeRate*1024)==j.rate);
c=simParameters.Carrier; d=simParameters.PDSCH; e=simParameters.PDSCHExtension;
[ind,info]=nrPDSCHIndices(c,d);
tbs=nrTBS(d.Modulation,d.NumLayers,numel(d.PRBSet),info.NREPerPRB,e.TargetCodeRate,e.XOverhead);
sch=nrDLSCHInfo(tbs,e.TargetCodeRate);
assert(numel(a.trBlk)==tbs);
assert(isequal(size(a.pdschGrid),[c.NSizeGrid*12 c.SymbolsPerSlot]));
% Same P0 encoder and fixed RE semantics, independently checked against golden grid.
encoder=build_encoder(e.TargetCodeRate,a.trBlk);
coded=encoder(d.Modulation,d.NumLayers,info.G,0);
assert(isequal(double(coded(:)),double(a.codedTrBlocks(:))));
symbols=nrPDSCH(c,d,coded);
assert(isequal(symbols,a.pdschGrid(ind)));
ptrsSymbols=a.pdschGrid(nrPDSCHPTRSIndices(c,d));
assert(isequal(nrPDSCHDMRS(c,d),a.pdschGrid(nrPDSCHDMRSIndices(c,d))));
save(fullfile(j.output,'public_phy.mat'),'simParameters','-v7');
save(fullfile(j.output,'ptrs.mat'),'ptrsSymbols','-v7');
template_grid=a.pdschGrid;
save(fullfile(j.output,'tx_model.mat'),'template_grid','-v7');
write_bytes(fullfile(j.output,'canonical.tb'),uint8(bit2int(double(a.trBlk(:)),8,true)));
packed=quantize_and_pack_tx7_2x(template_grid);
if ~isempty(j.golden_grid_text)
 f=fopen(j.golden_grid_text,'r');golden=fscanf(f,'%f');fclose(f);
 assert(isequal(double(packed(:)),golden(:)),'Golden TX grid quantization mismatch');
end
f=fopen(fullfile(j.output,'canonical_waveform.bin'),'w','ieee-le');fwrite(f,packed,'int16');fclose(f);
grid_bytes=numel(template_grid)*4;
switch j.rx_split
 case 'SPLIT7_2x', rx_bytes=grid_bytes;fmt='LE_int16_I0_I1_Q0_Q1';scale=1024;
 case 'SPLIT6', rx_bytes=sch.K*sch.C/8;fmt='RX6_LE_uint16_words_LSB_first_bits';scale=[];
 otherwise, rx_bytes=[];fmt='UNSUPPORTED_CONTRACT';scale=[];
end
q=struct('modulation',j.modulation,'n_re',j.n_re,'active_subcarriers',c.NSizeGrid*12, ...
 'symbols_per_slot',c.SymbolsPerSlot,'grid_dimensions',[c.NSizeGrid*12 c.SymbolsPerSlot], ...
 'subcarrier_spacing_khz',c.SubcarrierSpacing,'bandwidth_mode','BW_MODE_LOW', ...
 'tx_split',j.tx_split,'rx_split',j.rx_split,'code_rate_x1024',j.rate,'code_rate',sprintf('%d/1024',j.rate), ...
 'tbs_bits',tbs,'tbs_bytes',tbs/8,'code_blocks',sch.C,'ldpc_K',sch.K, ...
 'grid_bytes',grid_bytes,'expected_rx_bytes',rx_bytes,'rx_format',fmt,'rx_scale',scale, ...
 'tx_scale',16384,'grid_format','LE_int16_I0_I1_Q0_Q1', ...
 'dmrs_re_count',numel(nrPDSCHDMRSIndices(c,d)),'ptrs_re_count',numel(ptrsSymbols), ...
 'pdsch_symbol_allocation',d.SymbolAllocation,'layers',d.NumLayers,'rnti',d.RNTI, ...
 'ncellid',c.NCellID,'canonical_generation_gate','PASS', ...
 'derivation','MATLAB nrTBS/nrDLSCHInfo from public simParameters; exact golden coded bits/grid/packing');
put(fullfile(j.output,'phy_contract.json'),q);
end

function prepare(j)
p=load(fullfile(j.profile_dir,'public_phy.mat'),'simParameters');
x=load(fullfile(j.profile_dir,'tx_model.mat'),'template_grid');
p=p.simParameters;[ind,info]=nrPDSCHIndices(p.Carrier,p.PDSCH);
q=jsondecode(fileread(fullfile(j.profile_dir,'phy_contract.json')));
items=cell(numel(j.inputs),1);
for k=1:numel(j.inputs)
 f=fopen(j.inputs(k).path,'r');raw=fread(f,Inf,'*uint8');fclose(f);
 assert(numel(raw)==q.tbs_bytes);
 bits=double(int2bit(raw,8,true));encoder=build_encoder(p.PDSCHExtension.TargetCodeRate,bits(:));
 coded=encoder(p.PDSCH.Modulation,p.PDSCH.NumLayers,info.G,0);
 grid=x.template_grid;grid(ind)=nrPDSCH(p.Carrier,p.PDSCH,coded);
 packed=quantize_and_pack_tx7_2x(grid);
 name=sprintf('Waveform_%d.bin',k-1);target=fullfile(j.output,name);assert(~isfile(target));
 f=fopen(target,'w','ieee-le');fwrite(f,packed,'int16');fclose(f);
 items{k}=struct('index',k-1,'path',name,'sha256',sha256_file(target),'size_bytes',numel(packed)*2);
end
put(fullfile(j.output,'waveforms.json'),struct('contract','HELIX_WAVEFORMS_V1','items',{items}));
end

function decode(j)
p=load(fullfile(j.public_dir,'public_phy.mat'),'simParameters');
q=j.phy;
decoder=build_decoder(p,j.public_dir,q.modulation,q.n_re,q.code_rate_x1024);
assert(decoder.transport_block_size==q.tbs_bits);
assert(decoder.num_subcarriers==q.active_subcarriers && decoder.symbols_per_slot==q.symbols_per_slot);
items=cell(numel(j.inputs),1);
mkdir(fullfile(j.output,'channel'));mkdir(fullfile(j.output,'decoded_tbs'));
for k=1:numel(j.inputs)
 entry=j.inputs(k); assert(strcmp(sha256_file(entry.path),entry.sha256));
 packet=struct('packet_index',entry.index,'attempt_id',entry.attempt_id,'status','error', ...
 'error','','expected_bytes',q.expected_rx_bytes,'raw_sha256',entry.sha256,'crc_pass',false);
 try
  [packet,bytes,products]=decode_received_grid(packet,entry.path,decoder);
  name=sprintf('Attempt_%d.tb',entry.index);target=fullfile(j.output,'decoded_tbs',name);
  write_bytes(target,bytes);
  packet.decoded_tb=struct('path',['decoded_tbs/' name],'sha256',sha256_file(target),'size_bytes',numel(bytes));
  channel=sprintf('Packet_%d_channel.mat',entry.index);save(fullfile(j.output,'channel',channel),'-struct','products','-v7');
  packet.channel_product=['channel/' channel];
 catch ex,packet.status='error';packet.error=ex.message;
 end
 items{k}=packet;
end
cfg=q;cfg.expected_grid_bytes=q.expected_rx_bytes;cfg.grid_scaling=q.rx_scale;
put(fullfile(j.output,'backend_summary.json'),struct('schema_version',1,'analyzer','helix_host_backend', ...
 'configuration',cfg,'packets',{items},'reference_payload_used_for_decoding',false));
end

function media(j)
try
 v=VideoReader(j.input);count=0;
 while hasFrame(v),im=readFrame(v);assert(all(size(im,1:2)>0));count=count+1;end
 assert(count>0);
 out=struct('status','PASS','backend','MATLAB VideoReader','frames_decoded',count, ...
 'width',v.Width,'height',v.Height,'duration_seconds',v.Duration,'scope','complete video-frame decode; audio not tested', ...
 'ffprobe','SKIP_DEPENDENCY_UNAVAILABLE','audio_decode','NOT_TESTED','manual_playback','NOT_RUN');
catch e,out=struct('status','FAIL','backend','MATLAB VideoReader','error',e.message);end
put(j.output,out);
end

function put(path,value)
assert(~isfile(path));f=fopen(path,'w');assert(f~=-1);fwrite(f,[jsonencode(value,'PrettyPrint',true),newline],'char');fclose(f);
end
function write_bytes(path,bytes)
assert(~isfile(path));f=fopen(path,'w');assert(f~=-1);fwrite(f,bytes,'uint8');fclose(f);
end
function v=normalize_modulation(v),v=upper(char(string(v)));end
function p=absolute_path(p),p=char(java.io.File(p).getCanonicalPath());end
function h=sha256_file(p),h=p0_sha256_file(p);end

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
ptrs_reference_path = fullfile(matlab_root, 'ptrs.mat');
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


function [packet,bytes,products]=decode_received_grid(packet,packet_path,decoder)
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
assert(numel(cb_errors)==info.C);
packet.status='decoded';packet.decoded_bits=numel(decoded_bits);
packet.code_block_crc_errors=double(cb_errors(:).');
packet.nr_tb_crc_remainder=double(tb_error);
packet.nr_tb_crc_pass=~any(tb_error~=0);
packet.decoder_crc_error=any(logical(block_error(:)));
packet.crc_pass=~packet.decoder_crc_error && all(cb_errors==0);
packet.ldpc_iterations=double(iterations(:).');
packet.final_parity_check_errors=sum(parity(:)~=0);
packet.ber=[]; % Evaluator selects a per-chunk reference AFTER decoding.
bytes=uint8(bit2int(decoded_bits,8,true));bytes=bytes(:);
assert(numel(bytes)==decoder.transport_block_size/8);
products=struct('schema_version',1,'packet_index',packet.packet_index, ...
 'estChannelGrid',est_channel_grid,'noiseVariance',noise_variance, ...
 'snrDbUnitSignalAssumption',-10*log10(max(real(noise_variance),realmin)), ...
 'cpeRadians',cpe_radians,'equalizedPDSCH',pdsch_eq,'csi',csi,'rxSymbols',{rx_symbols});
packet.snr_db_unit_signal_assumption=products.snrDbUnitSignalAssumption;
packet.dmrs_correlation=abs(sum(rx_grid(decoder.dmrs_indices).*conj(decoder.dmrs_symbols)))/ ...
 sqrt(sum(abs(rx_grid(decoder.dmrs_indices)).^2)*sum(abs(decoder.dmrs_symbols).^2));
% Decision-directed EVM: reference points reconstructed from decoded hard decisions.
% This is not the historical known-TX EVM definition.
hard=nrSymbolDemodulate(pdsch_eq,decoder.pdsch.Modulation,'DecisionType','hard');
ideal=nrSymbolModulate(hard,decoder.pdsch.Modulation);
packet.evm_rms_percent=100*sqrt(mean(abs(pdsch_eq-ideal).^2)/mean(abs(ideal).^2));
packet.evm_stage='MMSE+PTRS equalized PDSCH, decision-directed RMS';
end

function encoder = build_encoder(target_code_rate, transport_block)
encoder = nrDLSCH;
encoder.MultipleHARQProcesses = false;
encoder.TargetCodeRate = double(target_code_rate);
setTransportBlock(encoder, double(transport_block(:)));
end

function packed = quantize_and_pack_tx7_2x(grid)
samples = grid(:);
if mod(numel(samples), 2) ~= 0
    error('HELIX:P0Prepare:OddGrid', ...
        'TX7.2x grid must contain an even number of complex samples.');
end
pairs = reshape(samples, 2, []);
components = [real(pairs); imag(pairs)];
scaled = components * 16384.0;
clamped = round_and_clamp_scaled(scaled);
packed = int16(clamped(:));
end

function clamped = round_and_clamp_scaled(scaled)
rounded = sign(scaled) .* floor(abs(scaled) + 0.5);
clamped = min(32767, max(-32768, rounded));
end
