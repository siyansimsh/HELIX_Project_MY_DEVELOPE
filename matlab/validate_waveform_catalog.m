function report = validate_waveform_catalog(catalog_path, varargin)
%VALIDATE_WAVEFORM_CATALOG Offline semantic audit for HELIX TX artifacts.
%
% REPORT = VALIDATE_WAVEFORM_CATALOG(CATALOG_PATH) checks each normal-TX MAT
% reference against the catalog modulation, n_re, code_rate_x1024, and
% BW_MODE_HIGH/SCS=240 signature. It also constructs the nominal RX6 LDPC
% dimensions using nrDLSCHInfo. FPGA_INFO is cross-checked when present but is
% not required for higher-order QAM references. This does not exercise or
% establish support in the FPGA RX6 hardware demapper.
%
% Use 'OutputPath' to write a machine-readable validation report. Existing
% output is never overwritten unless 'Overwrite' is explicitly true.

parser = inputParser;
parser.FunctionName = mfilename;
addRequired(parser, 'catalog_path', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'OutputPath', '', ...
    @(x) ischar(x) || (isstring(x) && isscalar(x)));
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, catalog_path, varargin{:});

catalog_path = absolute_path(char(string(catalog_path)));
if ~isfile(catalog_path)
    error('HELIX:Catalog:NotFound', 'Catalog does not exist: %s', catalog_path);
end
catalog = jsondecode(fileread(catalog_path));
if ~isfield(catalog, 'schema_version') || catalog.schema_version ~= 1 || ...
        ~isfield(catalog, 'profiles')
    error('HELIX:Catalog:Schema', 'Unsupported waveform catalog schema.');
end

repo_root = fileparts(fileparts(mfilename('fullpath')));
profile_template = struct( ...
    'modulation', '', ...
    'n_re', 0, ...
    'active_subcarriers', 0, ...
    'code_rate', '', ...
    'code_rate_x1024', 0, ...
    'bandwidth_mode', '', ...
    'subcarrier_spacing_khz', [], ...
    'mat_reference', '', ...
    'mat_reference_sha256', '', ...
    'status', '', ...
    'error', '', ...
    'transport_block_bits', [], ...
    'expected_rx6_bytes', [], ...
    'rx6_hardware_decode_support', '', ...
    'ldpc_k', [], ...
    'ldpc_c', [], ...
    'ldpc_metadata_source', '');
profile_results = repmat(profile_template, numel(catalog.profiles), 1);

for idx = 1:numel(catalog.profiles)
    profile = catalog.profiles(idx);
    result = profile_template;
    result.modulation = normalize_modulation(profile.modulation);
    result.n_re = double(profile.n_re);
    result.active_subcarriers = result.n_re * 12;
    result.code_rate_x1024 = double(profile.code_rate_x1024);
    result.code_rate = sprintf('%d/1024', result.code_rate_x1024);
    result.bandwidth_mode = char(string(profile.expected_bandwidth_mode));
    if isfield(profile, 'rx6_hardware_decode_support')
        result.rx6_hardware_decode_support = ...
            char(string(profile.rx6_hardware_decode_support));
    else
        result.rx6_hardware_decode_support = 'UNKNOWN_NOT_CATALOGED';
    end

    if isempty(profile.normal_mat_reference)
        result.status = 'ACCELERATOR_ONLY_NOT_NORMAL_TX';
        profile_results(idx) = result;
        continue
    end

    try
        reference_rel = char(string(profile.normal_mat_reference.path));
        reference_path = fullfile(repo_root, reference_rel);
        result.mat_reference = absolute_path(reference_path);
        result.mat_reference_sha256 = ...
            char(string(profile.normal_mat_reference.sha256));
        verify_sha256(reference_path, result.mat_reference_sha256);

        tx_info = load(reference_path, 'simParameters', 'trBlk', 'FPGA_INFO');
        if ~isfield(tx_info, 'simParameters') || ~isfield(tx_info, 'trBlk')
            error('MAT lacks simParameters or trBlk.');
        end
        sim_parameters = tx_info.simParameters;
        if ~isfield(sim_parameters, 'Carrier') || ...
                ~isfield(sim_parameters, 'PDSCH') || ...
                ~isfield(sim_parameters, 'PDSCHExtension')
            error('MAT lacks Carrier, PDSCH, or PDSCHExtension.');
        end
        carrier = sim_parameters.Carrier;
        pdsch = sim_parameters.PDSCH;
        extension = sim_parameters.PDSCHExtension;

        actual_modulation = normalize_modulation(pdsch.Modulation);
        actual_n_re = numel(pdsch.PRBSet);
        actual_code_rate_x1024 = ...
            round(double(extension.TargetCodeRate) * 1024);
        actual_scs_khz = double(carrier.SubcarrierSpacing);
        result.subcarrier_spacing_khz = actual_scs_khz;
        if ~strcmp(actual_modulation, result.modulation)
            error('Modulation mismatch: catalog %s, MAT %s.', ...
                result.modulation, actual_modulation);
        end
        if actual_n_re ~= result.n_re
            error('n_re mismatch: catalog %d, MAT %d.', ...
                result.n_re, actual_n_re);
        end
        if actual_code_rate_x1024 ~= result.code_rate_x1024
            error('code_rate_x1024 mismatch: catalog %d, MAT %d.', ...
                result.code_rate_x1024, actual_code_rate_x1024);
        end
        if ~strcmp(result.bandwidth_mode, 'BW_MODE_HIGH') || actual_scs_khz ~= 240
            error('BW mismatch: normal catalog requires BW_MODE_HIGH/SCS=240 kHz.');
        end

        [~, pdsch_indices_info] = nrPDSCHIndices(carrier, pdsch);
        transport_block_size = nrTBS( ...
            pdsch.Modulation, pdsch.NumLayers, numel(pdsch.PRBSet), ...
            pdsch_indices_info.NREPerPRB, extension.TargetCodeRate, ...
            extension.XOverhead);
        ldpc_info = nrDLSCHInfo( ...
            transport_block_size, extension.TargetCodeRate);
        if numel(tx_info.trBlk) ~= transport_block_size
            error('trBlk has %d bits; nrTBS expects %d.', ...
                numel(tx_info.trBlk), transport_block_size);
        end
        expected_packet_bits = double(ldpc_info.K) * double(ldpc_info.C);
        if mod(expected_packet_bits, 8) ~= 0
            error('RX6 K*C=%d is not byte aligned.', expected_packet_bits);
        end

        metadata_source = 'nrDLSCHInfo';
        if isfield(tx_info, 'FPGA_INFO') && ...
                isfield(tx_info.FPGA_INFO, 'IP_LDPC') && ...
                isfield(tx_info.FPGA_INFO.IP_LDPC, 'K') && ...
                isfield(tx_info.FPGA_INFO.IP_LDPC, 'C')
            fpga_k = double(tx_info.FPGA_INFO.IP_LDPC.K);
            fpga_c = double(tx_info.FPGA_INFO.IP_LDPC.C);
            if fpga_k ~= ldpc_info.K || fpga_c ~= ldpc_info.C
                error('FPGA_INFO K/C disagree with nrDLSCHInfo.');
            end
            metadata_source = 'FPGA_INFO_cross_checked_with_nrDLSCHInfo';
        end

        result.transport_block_bits = transport_block_size;
        result.expected_rx6_bytes = expected_packet_bits / 8;
        result.ldpc_k = double(ldpc_info.K);
        result.ldpc_c = double(ldpc_info.C);
        if ~isfield(profile, 'host_rx6_model')
            error('Catalog lacks host_rx6_model for cross-validation.');
        end
        host_model = profile.host_rx6_model;
        if double(host_model.transport_block_bits) ~= transport_block_size || ...
                double(host_model.ldpc_k) ~= double(ldpc_info.K) || ...
                double(host_model.ldpc_c) ~= double(ldpc_info.C) || ...
                double(host_model.expected_rx6_bytes) ~= result.expected_rx6_bytes
            error('Host RX6 model disagrees with MAT/nrTBS/nrDLSCHInfo.');
        end
        result.ldpc_metadata_source = metadata_source;
        result.status = 'PASS';
    catch validation_error
        result.status = 'FAIL';
        result.error = validation_error.message;
    end
    profile_results(idx) = result;
end

normal_mask = ~strcmp({profile_results.status}, ...
    'ACCELERATOR_ONLY_NOT_NORMAL_TX');
normal_results = profile_results(normal_mask);
all_normal_profiles_pass = ~isempty(normal_results) && ...
    all(strcmp({normal_results.status}, 'PASS'));

report = struct;
report.schema_version = 1;
report.validator = mfilename;
report.generated_utc = char(datetime('now', 'TimeZone', 'UTC', ...
    'Format', 'yyyy-MM-dd''T''HH:mm:ss.SSSXXX'));
report.catalog_path = catalog_path;
report.validation_scope = [ ...
    'offline MAT semantics and nominal RX6 K/C construction; no FPGA ', ...
    'demapper execution and no hardware-support claim'];
report.all_normal_profiles_pass = all_normal_profiles_pass;
report.normal_profile_count = sum(normal_mask);
report.pass_count = sum(strcmp({normal_results.status}, 'PASS'));
report.fail_count = sum(strcmp({normal_results.status}, 'FAIL'));
report.profiles = num2cell(profile_results);

output_path = char(string(parser.Results.OutputPath));
if ~isempty(output_path)
    output_path = absolute_path(output_path);
    if isfile(output_path) && ~parser.Results.Overwrite
        error('HELIX:Catalog:RefuseOverwrite', ...
            'Refusing to overwrite existing report: %s', output_path);
    end
    output_dir = fileparts(output_path);
    if ~isfolder(output_dir)
        [made, message] = mkdir(output_dir);
        if ~made
            error('HELIX:Catalog:OutputDirectory', ...
                'Could not create %s: %s', output_dir, message);
        end
    end
    write_text(output_path, ...
        [jsonencode(report, 'PrettyPrint', true), newline]);
end

fprintf('Waveform catalog validation: %d/%d normal profiles PASS\n', ...
    report.pass_count, report.normal_profile_count);
if ~all_normal_profiles_pass
    error('HELIX:Catalog:ValidationFailed', ...
        '%d normal profiles failed offline validation.', report.fail_count);
end
end

function verify_sha256(path, expected)
[status, output] = system(sprintf('sha256sum -- %s', shell_quote(path)));
if status ~= 0
    error('Could not hash %s: %s', path, strtrim(output));
end
tokens = regexp(strtrim(output), '^([0-9a-fA-F]{64})', 'tokens', 'once');
if isempty(tokens) || ~strcmpi(tokens{1}, expected)
    error('SHA-256 mismatch for %s.', path);
end
end

function quoted = shell_quote(value)
value = char(value);
if contains(value, '''')
    error('Paths containing single quotes are not supported by this validator.');
end
quoted = ['''', value, ''''];
end

function value = normalize_modulation(value)
value = upper(regexprep(char(string(value)), '[^A-Za-z0-9]', ''));
end

function write_text(path, content)
file_id = fopen(path, 'w');
if file_id == -1
    error('Could not open %s for writing.', path);
end
cleanup = onCleanup(@() fclose(file_id));
count = fwrite(file_id, char(content), 'char');
if count ~= numel(char(content))
    error('Short write to %s.', path);
end
clear cleanup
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
tf = startsWith(path, filesep) || ...
    ~isempty(regexp(path, '^[A-Za-z]:[\\/]', 'once'));
end
