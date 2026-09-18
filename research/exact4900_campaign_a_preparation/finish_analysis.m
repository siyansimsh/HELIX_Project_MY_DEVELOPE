function receipt = finish_analysis(result_dir, output_dir)
% Offline only. No runner invocation, retry, RF, overwrite, or threshold fit.
root = '/home/lab609/HELIX_Project_My_Develope';
addpath(fullfile(root, 'matlab'));
assert(~isfolder(output_dir) && ~isfile(output_dir), 'Refuse analysis output reuse');
mkdir(output_dir);
diary(fullfile(output_dir, 'matlab.log'));
cleanup = onCleanup(@() diary('off'));
receipt = struct('hardware_access', false, 'rf_transmission', false, ...
    'live_retry', false, 'live_acceptance', false, 'matlab_version', version);
try
    decoder = fullfile(root, 'matlab/analyze_runner_split7_2x.m');
    metrics = fullfile(root, 'matlab/analyze_rx7_2x_b1_metrics_v2.m');
    policy = fullfile(root, 'experiments/b1_policies/exact4900_bw_low_rx7_2x_b1_thresholds_APPROVED_v1.json');
    assert(strcmp(hash(decoder), '69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d'));
    assert(strcmp(hash(metrics), '3c8d1188539d5299d4ef12f012b9f23879f5b18a8eb3f612ed19fef40beb001d'));
    assert(strcmp(hash(policy), 'ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf'));
    receipt.manifest_sha256 = hash(fullfile(result_dir, 'manifest.json'));
    packets = dir(fullfile(result_dir, 'raw/Packet_*.bin'));
    if isempty(packets)
        receipt.status = 'NOT_RUN_INPUT_INCOMPLETE';
        receipt.ber = []; receipt.crc = 'unavailable_no_complete_grid';
    else
        assert(all([packets.bytes] == 97440), 'Reject non-complete grid; no padding or truncation');
        receipt.packet_sha256 = cell(numel(packets), 1);
        for k = 1:numel(packets)
            receipt.packet_sha256{k} = hash(fullfile(packets(k).folder, packets(k).name));
        end
        decoded = analyze_runner_split7_2x(result_dir, 'OutputDir', fullfile(output_dir, 'decoder'));
        measured = analyze_rx7_2x_b1_metrics_v2(result_dir, ...
            'CanonicalSummaryPath', fullfile(output_dir, 'decoder/summary.json'), ...
            'OutputDir', fullfile(output_dir, 'metrics'), 'ThresholdPolicy', policy);
        receipt.decode_totals = decoded.totals;
        receipt.status = measured.threshold_evaluation.status;
        receipt.live_acceptance = measured.b1_acceptance_pass;
        for k = 1:numel(packets)
            assert(strcmp(receipt.packet_sha256{k}, hash(fullfile(packets(k).folder, packets(k).name))));
        end
    end
    assert(strcmp(receipt.manifest_sha256, hash(fullfile(result_dir, 'manifest.json'))));
    receipt.inputs_unchanged = true;
    write_receipt(fullfile(output_dir, 'receipt.json'), receipt);
catch exception
    receipt.status = 'ERROR_PRESERVED_NO_LIVE_RETRY';
    receipt.error = getReport(exception, 'extended', 'hyperlinks', 'off');
    write_receipt(fullfile(output_dir, 'failure.json'), receipt);
    rethrow(exception);
end
end

function value = hash(path)
[status, output] = system(['sha256sum -- ''', path, '''']);
assert(status == 0); value = output(1:64);
end

function write_receipt(path, value)
assert(~isfile(path)); fid = fopen(path, 'w'); assert(fid >= 0);
cleanup = onCleanup(@() fclose(fid));
fprintf(fid, '%s\n', jsonencode(value, 'PrettyPrint', true));
end
