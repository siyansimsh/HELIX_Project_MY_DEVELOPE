function report = p0_prepare_rx7_sequence(work_dir)
% Host-only wrapper around the existing 1+5 supplied-TB generator.
% The LOW reference stores public PHY settings and trBlk only. Reuse the
% archived full model's grid/coded-bit golden products, verify the LOW text
% stream is bit-exact, and never update either archived MAT or waveform.
repo = fileparts(fileparts(mfilename('fullpath')));
cfg = jsondecode(fileread(fullfile(repo, ...
    'experiments/p0/p0_fresh016_rx7_2x_offline.json')));
profile_path = fullfile(repo, cfg.canonical_profile);
assert(strcmp(p0_sha256_file(profile_path), cfg.canonical_profile_sha256));
low_profile = jsondecode(fileread(profile_path));
legacy = jsondecode(fileread(fullfile(repo, cfg.legacy_p0_profile)));
source = fullfile(repo, legacy.canonical.mat_path);
assert(strcmp(p0_sha256_file(source), legacy.canonical.mat_sha256));
low_mat = fullfile(fileparts(profile_path), low_profile.artifacts.mat_reference.path);
assert(strcmp(p0_sha256_file(low_mat), low_profile.artifacts.mat_reference.sha256));
full = load(source, 'simParameters','trBlk','codedTrBlocks', ...
    'pdschSymbols','pdschGrid','Tx','ind');
low = load(low_mat, 'simParameters','trBlk');
assert(isequal(full.trBlk, low.trBlk));
assert(low.simParameters.Carrier.SubcarrierSpacing == 30);
% Keep the established canonical priming waveform. No HLXPRMV1 capture is
% required or invented for RX-disabled priming.
priming_path=fullfile(work_dir,'tb','Priming.bin');assert(~isfile(priming_path));
f=fopen(priming_path,'w');assert(f~=-1);
fwrite(f,uint8(bit2int(double(low.trBlk(:)),8,true)),'uint8');fclose(f);
assert(strcmp(p0_sha256_file(priming_path), ...
    'abb6c05f86e9dc5c8817f54997396c9ee68895d5f41e35ba34a5877f501c1e1b'));
full.simParameters = low.simParameters;
derived = fullfile(work_dir, 'generation_reference.mat');
assert(~isfile(derived), 'Refusing to overwrite derived reference.');
save(derived, '-struct', 'full', '-v7');
recipe = rmfield(legacy, {'historical_rx6','validated_boot'});
recipe.profile_id = 'P0_FRESH016_RX7_2X_OFFLINE_GENERATION';
recipe.scope = 'OFFLINE_ONLY_NOT_RF_VALIDATED';
recipe.priming = struct('mode','RX_DISABLED_CONTROL_EVENT', ...
    'payload_source','unchanged canonical trBlk', ...
    'assembler_eligible',false,'capture_expected',false);
recipe.phy = low_profile.phy;
recipe.phy.rf_center_mhz = 4900;
recipe.canonical.mat_path = derived;
recipe.canonical.mat_sha256 = p0_sha256_file(derived);
info = dir(derived); recipe.canonical.mat_size_bytes = info.bytes;
recipe.canonical.tx7_2x_text_path = fullfile(fileparts(profile_path), low_profile.artifacts.tx.path);
recipe.canonical.tx7_2x_text_sha256 = low_profile.artifacts.tx.sha256;
recipe.canonical.tx7_2x_text_size_bytes = low_profile.artifacts.tx.file_size_bytes;
recipe.canonical.ssb_path = fullfile(fileparts(profile_path), low_profile.artifacts.ssb.path);
recipe.canonical.ssb_sha256 = low_profile.artifacts.ssb.sha256;
recipe.canonical.ssb_size_bytes = low_profile.artifacts.ssb.file_size_bytes;
recipe.lineage = struct('full_model_sha256',p0_sha256_file(source), ...
    'low_phy_reference_sha256',p0_sha256_file(low_mat), ...
    'canonical_profile_sha256',p0_sha256_file(profile_path), ...
    'hardware_accessed',false,'tx_reservations',0);
recipe_path = fullfile(work_dir, 'generation_profile.json');
assert(~isfile(recipe_path)); f=fopen(recipe_path,'w'); assert(f~=-1);
fwrite(f,[jsonencode(recipe,'PrettyPrint',true),newline],'char'); fclose(f);
report = p0_prepare_sequence(recipe_path, work_dir);
assert(strcmp(p0_sha256_file(fullfile(work_dir,'waveforms','Priming.bin')), ...
    legacy.canonical.tx7_2x_binary_sha256));
end
