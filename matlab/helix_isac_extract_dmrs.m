function helix_isac_extract_dmrs(job_path)
% Host-only pilot extraction from saved RX7.2x grids. No TB decode or radio I/O.
job = jsondecode(fileread(job_path));
assert(strcmp(job.contract, 'HELIX_ISAC_DMRS_JOB_V1'));
assert(~isfile(job.output_summary));
assert(isfolder(job.output_dir));
public = load(job.public_phy, 'simParameters');
carrier = public.simParameters.Carrier;
pdsch = public.simParameters.PDSCH;
assert(carrier.SubcarrierSpacing == 30);
assert(numel(pdsch.PRBSet) == 145);
nsc = double(carrier.NSizeGrid) * 12;
nsym = double(carrier.SymbolsPerSlot);
assert(nsc == 1740 && nsym == 14);
pilot_indices = nrPDSCHDMRSIndices(carrier, pdsch);
pilot_reference = nrPDSCHDMRS(carrier, pdsch);
assert(numel(pilot_indices) == 580);
assert(all(abs(pilot_reference) > 0));
[subcarrier_one, symbol_one] = ind2sub([nsc nsym], pilot_indices);
pilotSubcarrierZeroBased = uint16(subcarrier_one(:) - 1);
pilotSymbolZeroBased = uint8(symbol_one(:) - 1);
pilotReference = pilot_reference(:);
rows = cell(numel(job.inputs), 1);
for k = 1:numel(job.inputs)
    entry = job.inputs(k);
    assert(strcmp(p0_sha256_file(entry.raw), entry.raw_sha256));
    info = dir(entry.raw);
    assert(info.bytes == 97440);
    file = fopen(entry.raw, 'rb', 'ieee-le');
    assert(file ~= -1);
    raw = double(fread(file, Inf, '*int16'));
    fclose(file);
    assert(numel(raw) == 48720);
    packed = reshape(raw, 4, []);
    iq = complex(packed(1:2, :), packed(3:4, :));
    rxGrid = reshape(iq(:) ./ 1024, nsc, nsym);
    pilotRx = rxGrid(pilot_indices);
    pilotCfr = pilotRx(:) ./ pilotReference;
    rawSha256 = entry.raw_sha256;
    acquisitionId = entry.acquisition_id;
    wireIndex = entry.wire_index;
    product = fullfile(job.output_dir, sprintf('Packet_%d_dmrs.mat', wireIndex));
    assert(~isfile(product));
    save(product, 'pilotCfr', 'pilotRx', 'pilotReference', ...
        'pilotSubcarrierZeroBased', 'pilotSymbolZeroBased', ...
        'rawSha256', 'acquisitionId', 'wireIndex', '-v7');
    rows{k} = struct('wire_index', wireIndex, ...
        'acquisition_id', acquisitionId, 'raw_sha256', rawSha256, ...
        'pilot_count', numel(pilotCfr), 'product', product, ...
        'product_sha256', p0_sha256_file(product));
end
result = struct('contract', 'HELIX_ISAC_DMRS_EXPORT_V1', ...
    'source', 'SAVED_RX72X_GRID', 'public_phy_sha256', ...
    p0_sha256_file(job.public_phy), 'grid_shape', [nsc nsym], ...
    'grid_scale', 1024, 'subcarrier_spacing_hz', 30000, ...
    'time_source', 'NONE_IN_GRID', 'cross_acquisition_phase_comparable', false, ...
    'tb_crc_required', false, 'rows', {rows});
file = fopen(job.output_summary, 'w');
assert(file ~= -1);
fwrite(file, [jsonencode(result, 'PrettyPrint', true), newline], 'char');
fclose(file);
end
