function prepare_grids()
% Run in the temporary directory created by reproduce.py.
repo = fileparts(fileparts(fileparts(mfilename('fullpath'))));
addpath(fullfile(repo, 'matlab'));
profile = fullfile(pwd, 'profile');
products = fullfile(pwd, 'grids');
mkdir(profile);
mkdir(products);
gold = fullfile(repo, 'matlab', 'TX_data', 'QPSK', 'N_RE_145_RATE_490');
low = fullfile(repo, 'matlab', 'TX_data_BW_LOW_4P9', 'QPSK', 'N_RE_145_RATE_490');
reference = 'slotFR2_CH1_NRE145.mat';
job = struct('contract', 'HELIX_HOST_JOB_V1', 'operation', 'resolve', ...
    'template_mat', fullfile(gold, reference), 'public_source_mat', fullfile(low, reference), ...
    'golden_grid_text', fullfile(gold, 'slotFR2_CH1_7.2x_TX1.txt'), ...
    'modulation', 'QPSK', 'n_re', 145, 'rate', 490, 'scs', 30, ...
    'tx_split', 'SPLIT7_2x', 'rx_split', 'SPLIT7_2x', 'output', profile);
write_json('resolve.json', job);
helix_host_backend('resolve.json');
inputs = arrayfun(@(k) struct('path', fullfile(pwd, sprintf('%02d.tb', k))), 0:31);
job = struct('contract', 'HELIX_HOST_JOB_V1', 'operation', 'prepare', ...
    'profile_dir', profile, 'output', products, 'inputs', inputs);
write_json('prepare.json', job);
helix_host_backend('prepare.json');

p = load(fullfile(profile, 'public_phy.mat')).simParameters;
c = p.Carrier;
d = p.PDSCH;
[ind, info] = nrPDSCHIndices(c, d);
assert(d.NumCodewords == 1 && d.NumLayers == 1 && d.NID == 225 && d.RNTI == 1);
[prbs, seed] = nrPDSCHPRBS(d.NID, d.RNTI, 0, info.G);
encoder = nrDLSCH;
encoder.MultipleHARQProcesses = false;
encoder.TargetCodeRate = p.PDSCHExtension.TargetCodeRate;
setTransportBlock(encoder, zeros(21504, 1));
coded = encoder(d.Modulation, d.NumLayers, info.G, 0);
assert(~any(coded) && info.G == 43734);
symbols = nrPDSCH(c, d, coded);
assert(isequal(symbols, nrSymbolModulate(xor(coded, prbs), d.Modulation)));

% Form the control by replacing only PDSCH data RE in the production zero grid.
fid = fopen(fullfile(products, 'Waveform_0.bin'), 'rb', 'ieee-le');
words = fread(fid, [4, inf], 'int16');
fclose(fid);
grid = reshape(complex(words(1:2,:), words(3:4,:)), 1740, 14);
assert(isequal(grid(ind), round(16384 * symbols)));
grid(ind) = round(16384 * nrSymbolModulate(coded, d.Modulation));
pairs = reshape(grid, 2, []);
fid = fopen(fullfile(products, 'zero_unscrambled.bin'), 'wb', 'ieee-le');
assert(fwrite(fid, [real(pairs); imag(pairs)], 'int16') == 48720);
fclose(fid);
write_json('scrambling.json', struct('nid', d.NID, 'ncellid', c.NCellID, ...
    'rnti', d.RNTI, 'codeword', 0, 'c_init', seed, 'c_init_hex', sprintf('0x%04X',seed), ...
    'coded_bits', info.G, 'zero_coded_ones', nnz(coded), 'zero_scrambled_ones', nnz(prbs)));
end

function write_json(path, value)
fid = fopen(path, 'w');
assert(fid ~= -1);
fwrite(fid, jsonencode(value), 'char');
fclose(fid);
end
