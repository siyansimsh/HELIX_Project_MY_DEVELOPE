% Main_Auto_Processor.m

%% 1. Setup Environment
addpath(genpath('decoding_functions'));
addpath(genpath('TX_data'));

rx_base_path = 'RX_data/';
splits = {'SPLIT6', 'SPLIT7_3', 'SPLIT7_2', 'SPLIT7_2x', 'SPLIT8'};

fprintf('--- HELIX Auto Processor Started ---\n');

%% 2. Auto Detect and Route
for i = 1:length(splits)
    current_split_dir = fullfile(rx_base_path, splits{i});

    if isfolder(current_split_dir)
        files = dir(fullfile(current_split_dir, '*.bin'));
        if ~isempty(files)
            fprintf('Detected %s data, running original decoding script...\n', splits{i});

            % Save current path
            original_path = pwd;

            try
                % Change into decoding functions directory
                cd('decoding_functions');

                switch splits{i}
                    case 'SPLIT6'
                        run('split6_decoding.m');
                    case 'SPLIT7_3'
                        run('split7_3_decoding.m');
                    case 'SPLIT7_2'
                        run('split7_2_decoding.m');
                    case 'SPLIT7_2x'
                        run('split7_2x_decoding.m');
                    case 'SPLIT8'
                        run('split8_decoding.m');
                end

                % Revert path on success
                cd(original_path);

            catch ME
                % Revert path on error
                cd(original_path);
                fprintf('Error executing (%s): %s\n', splits{i}, ME.message);
            end
        end
    end
end
