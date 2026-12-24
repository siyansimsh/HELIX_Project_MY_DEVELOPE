function export_dmrs(public_phy, out_json)
% Public DM-RS positions and reference symbols of the QPSK 490 profile (no received data, no TB).
% Same carrier / PDSCH as matlab/helix_isac_extract_dmrs.m.
assert(~isfile(out_json));
public = load(public_phy, 'simParameters');
carrier = public.simParameters.Carrier; pdsch = public.simParameters.PDSCH;
nsc = double(carrier.NSizeGrid) * 12; nsym = double(carrier.SymbolsPerSlot);
assert(nsc == 1740 && nsym == 14);
ind = nrPDSCHDMRSIndices(carrier, pdsch); ref = nrPDSCHDMRS(carrier, pdsch);
assert(numel(ind) == 580);
[sc, sy] = ind2sub([nsc nsym], ind);
s = struct('schema', 'HELIX_DMRS_PUBLIC_V1', 'public_phy', public_phy, 'public_phy_sha256', p0_sha256_file(public_phy), ...
    'subcarrier0', sc(:)' - 1, 'symbol0', sy(:)' - 1, 're', real(ref(:))', 'im', imag(ref(:))');
f = fopen(out_json, 'w'); fwrite(f, jsonencode(s)); fclose(f);
end
