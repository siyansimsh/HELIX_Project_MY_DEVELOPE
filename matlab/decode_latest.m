function decode_latest(target_split)
%DECODE_LATEST Run the MATLAB decoder for the latest HELIX RX packet folder.
%
% Usage from repo root:
%   matlab -batch "cd('/path/to/repo/matlab'); decode_latest"
%   matlab -batch "cd('/path/to/repo/matlab'); decode_latest('SPLIT7_2x')"

if nargin < 1
    target_split = '';
end

matlab_root = fileparts(mfilename('fullpath'));
decode_dir = fullfile(matlab_root, 'decoding_functions');
rx_root = fullfile(matlab_root, 'RX_data');

addpath(genpath(decode_dir));
addpath(genpath(fullfile(matlab_root, 'TX_data')));

splits = {'SPLIT6', 'SPLIT7_3', 'SPLIT7_2', 'SPLIT7_2x', 'SPLIT8'};

if isempty(target_split)
    [target_split, packet_count] = find_latest_split(rx_root, splits);
else
    packet_count = count_packets(fullfile(rx_root, target_split));
end

if isempty(target_split) || packet_count == 0
    error('No Packet_*.bin files found under %s', rx_root);
end

fprintf('HELIX decode_latest: selected %s (%d packets)\n', target_split, packet_count);

original_path = pwd;
cleanup = onCleanup(@() cd(original_path));
cd(decode_dir);

switch target_split
    case 'SPLIT6'
        run('split6_decoding.m');
    case 'SPLIT7_2x'
        run('split7_2x_decoding.m');
    case 'SPLIT7_3'
        run('split7_3_decoding.m');
    case 'SPLIT7_2'
        run('split_7_2_decoding.m');
    case 'SPLIT8'
        run('split8_decoding.m');
    otherwise
        error('Unsupported split: %s', target_split);
end
end

function [latest_split, packet_count] = find_latest_split(rx_root, splits)
latest_split = '';
packet_count = 0;
latest_time = -inf;

for idx = 1:numel(splits)
    split = splits{idx};
    split_dir = fullfile(rx_root, split);
    packets = dir(fullfile(split_dir, 'Packet_*.bin'));
    if isempty(packets)
        continue;
    end

    newest = max([packets.datenum]);
    if newest > latest_time
        latest_time = newest;
        latest_split = split;
        packet_count = numel(packets);
    end
end
end

function packet_count = count_packets(split_dir)
packets = dir(fullfile(split_dir, 'Packet_*.bin'));
packet_count = numel(packets);
end
