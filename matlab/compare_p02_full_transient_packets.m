function summary = compare_p02_full_transient_packets( ...
    result_dir, varargin)
%COMPARE_P02_FULL_TRANSIENT_PACKETS Host-only P02 initial transient audit.
%
% SUMMARY = COMPARE_P02_FULL_TRANSIENT_PACKETS(RESULT_DIR) verifies and
% compares packet 0, packet 1, and the packet 2-19 population from one
% immutable P02 16QAM/490 SPLIT7.2x full run. Pass 'RunRole', LABEL to give
% a control run an auditable packet identity. Outputs are written only to a
% new timestamped host-analysis directory. No RFSoC connection is made and
% no source capture, canonical summary, or channel product is overwritten.

summary = compare_split7_2x_transient_packets( ...
    result_dir, '', '', 'Mode', 'p02_full', varargin{:});
end
