function summary = compare_p02_boundary_packet2(result_dir, varargin)
%COMPARE_P02_BOUNDARY_PACKET2 Host-only Packet 2 vs Packet 1/3 audit.
%
% SUMMARY = COMPARE_P02_BOUNDARY_PACKET2(RESULT_DIR) validates the immutable
% five-packet P02 boundary capture and its canonical channel products, then
% compares Packet 2 against Packet 1 and Packet 3 at raw-grid, CFR, CPE,
% equalization, demapping, rate-recovery, and LDPC layers. Outputs always use
% a new timestamped directory. No RFSoC access or source overwrite occurs.

summary = compare_split7_2x_transient_packets( ...
    result_dir, '', '', ...
    'Mode', 'p02_boundary', ...
    'RunRole', 'p02_boundary_diag', ...
    varargin{:});
end
