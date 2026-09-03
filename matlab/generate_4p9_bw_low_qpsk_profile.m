function summary = generate_4p9_bw_low_qpsk_profile(varargin)
%GENERATE_4P9_BW_LOW_QPSK_PROFILE Build the exact-4900 host artifact set.
%
% This is a carrier-specific wrapper around the parameterized BW-low
% generator.  It creates a separate MAT reference whose embedded profile_id
% is exact 4.9 GHz; it never overwrites the historical 4.95 GHz artifacts.

parser = inputParser;
parser.FunctionName = mfilename;
addParameter(parser, 'SourceDirectory', ...
    fullfile(repo_root(), 'matlab', 'TX_data', 'QPSK', ...
             'N_RE_145_RATE_490'), @is_text_scalar);
addParameter(parser, 'OutputDirectory', ...
    fullfile(repo_root(), 'matlab', 'TX_data_BW_LOW_4P9', 'QPSK', ...
             'N_RE_145_RATE_490'), @is_text_scalar);
addParameter(parser, 'Overwrite', false, ...
    @(x) islogical(x) && isscalar(x));
parse(parser, varargin{:});

summary = generate_5p25_bw_low_qpsk_profile( ...
    'SourceDirectory', parser.Results.SourceDirectory, ...
    'OutputDirectory', parser.Results.OutputDirectory, ...
    'ProfileId', '4p9_qpsk_n145_r490_bw_low_tx7_2x_rx6', ...
    'Overwrite', parser.Results.Overwrite);
end

function tf = is_text_scalar(value)
tf = ischar(value) || (isstring(value) && isscalar(value));
end

function path = repo_root()
path = fileparts(fileparts(mfilename('fullpath')));
end
