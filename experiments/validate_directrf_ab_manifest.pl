#!/usr/bin/env perl

use strict;
use warnings;

use Cwd qw(abs_path);
use Digest::SHA qw(sha256_hex);
use File::Basename qw(dirname);
use File::Path qw(make_path);
use File::Spec;
use FindBin;
use Getopt::Long qw(GetOptions);
use JSON::PP;
use Scalar::Util qw(looks_like_number);

my %opt;
GetOptions(
    'manifest=s'        => \$opt{manifest},
    'cell=s'            => \$opt{cell},
    'replicate-id=s'    => \$opt{replicate_id},
    'sequence-position=i'=> \$opt{sequence_position},
    'boot-session-id=s' => \$opt{boot_session_id},
    'attenuator-id=s'    => \$opt{attenuator_id},
    'interface=s'        => \$opt{interface},
    'runner-exit-code=i'=> \$opt{runner_exit_code},
    'runner-path=s'     => \$opt{runner_path},
    'host-snapshot=s'   => \$opt{host_snapshot},
    'output=s'          => \$opt{output},
) or die "Invalid arguments\n";

for my $required (qw(manifest cell replicate_id sequence_position boot_session_id
                     attenuator_id interface runner_exit_code runner_path)) {
    die "Missing --$required\n" if !defined $opt{$required} || $opt{$required} eq '';
}

$opt{cell} = uc $opt{cell};
die "--cell must be A, B, or C\n" if $opt{cell} !~ /\A[ABC]\z/;

sub expected_schedule_position {
    my ($cell, $replicate_id) = @_;
    my %schedule = (
        'replicate_1:A' => 1,  'replicate_1:B' => 2,
        'replicate_1:C' => 3,  'replicate_2:B' => 4,
        'replicate_2:C' => 5,  'replicate_2:A' => 6,
        'replicate_3:C' => 7,  'replicate_3:A' => 8,
        'replicate_3:B' => 9,  'replicate_4:A' => 10,
        'replicate_4:B' => 11, 'replicate_4:C' => 12,
    );
    return $schedule{"$replicate_id:$cell"};
}

my $expected_schedule_position =
    expected_schedule_position($opt{cell}, $opt{replicate_id});
die "--cell/--replicate-id is outside the pre-declared A/B/C design\n"
    if !defined $expected_schedule_position;
die "Cell $opt{cell} $opt{replicate_id} requires --sequence-position " .
    "$expected_schedule_position\n"
    if $opt{sequence_position} != $expected_schedule_position;

my $repo_root = abs_path(File::Spec->catdir($FindBin::Bin, '..'));
my $manifest_path = abs_path($opt{manifest});
die "Manifest does not exist: $opt{manifest}\n" if !defined $manifest_path;

sub read_json {
    my ($path) = @_;
    open my $fh, '<', $path or die "Cannot open $path: $!\n";
    local $/;
    return JSON::PP->new->decode(<$fh>);
}

sub file_sha256 {
    my ($path) = @_;
    open my $fh, '<', $path or die "Cannot hash $path: $!\n";
    binmode $fh;
    return Digest::SHA->new(256)->addfile($fh)->hexdigest;
}

sub resolve_repo_path {
    my ($path) = @_;
    return $path if File::Spec->file_name_is_absolute($path);
    return File::Spec->catfile($repo_root, $path);
}

my $manifest = read_json($manifest_path);
my @errors;

sub field {
    my ($root, @keys) = @_;
    my $value = $root;
    for my $key (@keys) {
        return undef if ref($value) ne 'HASH' || !exists $value->{$key};
        $value = $value->{$key};
    }
    return $value;
}

sub assert_text {
    my ($actual, $expected, $label) = @_;
    push @errors, "$label expected '$expected', got '" .
        (defined $actual ? $actual : '<missing>') . "'"
        if !defined $actual || "$actual" ne "$expected";
}

sub assert_number {
    my ($actual, $expected, $label) = @_;
    if (!defined $actual || ref($actual) || !looks_like_number($actual)) {
        push @errors, "$label expected numeric $expected, got " .
            (defined $actual && !ref($actual) ? $actual : '<missing/non-number>');
        return;
    }
    push @errors, "$label expected $expected, got $actual"
        if abs($actual - $expected) > 1e-9;
}

sub assert_bool {
    my ($actual, $expected, $label) = @_;
    if (!defined $actual || !JSON::PP::is_bool($actual)) {
        push @errors, "$label expected " . ($expected ? 'true' : 'false') .
            ', got <missing/non-boolean>';
        return;
    }
    my $normalized = $actual ? 1 : 0;
    push @errors, "$label expected " . ($expected ? 'true' : 'false') .
        ', got ' . ($normalized ? 'true' : 'false')
        if $normalized != $expected;
}

my $expected_attenuation = $opt{cell} eq 'C' ? 30 : 20;
my $expected_passes = $opt{cell} eq 'A' ? 1 : 2;

assert_number(field($manifest, 'schema_version'), 4, 'schema_version');
assert_text(field($manifest, 'mode'), 'loopback', 'mode');
assert_bool(field($manifest, 'dry_run'), 0, 'dry_run');
assert_bool(field($manifest, 'preflight_only'), 0, 'preflight_only');

assert_text(field($manifest, 'control', 'protocol'),
            'directrf-2p4-attenuation-programming-v1', 'control.protocol');
assert_text(field($manifest, 'control', 'ab_cell'), $opt{cell}, 'control.ab_cell');
assert_bool(field($manifest, 'control', 'fresh_boot_confirmed'), 1,
            'control.fresh_boot_confirmed');
assert_text(field($manifest, 'control', 'boot_session_id'),
            $opt{boot_session_id}, 'control.boot_session_id');
assert_text(field($manifest, 'control', 'replicate_id'),
            $opt{replicate_id}, 'control.replicate_id');
assert_number(field($manifest, 'control', 'sequence_position'),
              $opt{sequence_position}, 'control.sequence_position');
assert_bool(field($manifest, 'control', 'realtime_requested'), 0,
            'control.realtime_requested');
assert_text(field($manifest, 'control', 'attenuator_id'),
            $opt{attenuator_id}, 'control.attenuator_id');
assert_text(field($manifest, 'control', 'boot_image_sha256'),
            '0da7ec420dbfca589da2d805291a90c3e810484370ade65ecd96015a1112793c',
            'control.boot_image_sha256');

assert_text(field($manifest, 'rf', 'profile'), '2p4-mfb', 'rf.profile');
assert_number(field($manifest, 'rf', 'center_frequency_mhz'), 2400,
              'rf.center_frequency_mhz');
assert_text(field($manifest, 'rf', 'xm655_path'), 'MFB', 'rf.xm655_path');
assert_bool(field($manifest, 'rf', 'rf_path_confirmed'), 1,
            'rf.rf_path_confirmed');
assert_text(field($manifest, 'rf', 'environment'), 'conducted', 'rf.environment');
assert_number(field($manifest, 'rf', 'attenuation_db'), $expected_attenuation,
              'rf.attenuation_db');
assert_number(field($manifest, 'rf', 'program_passes'), $expected_passes,
              'rf.program_passes');
assert_number(field($manifest, 'rf', 'settle_ms_after_each_stage'), 100,
              'rf.settle_ms_after_each_stage');
assert_number(field($manifest, 'rf', 'total_programmed_stage_wait_ms'),
              $expected_passes * 200, 'rf.total_programmed_stage_wait_ms');
assert_text(field($manifest, 'rf', 'ab_cell'),
            field($manifest, 'control', 'ab_cell'), 'rf.ab_cell');
assert_text(field($manifest, 'rf', 'run_note'),
            field($manifest, 'control', 'run_note'), 'rf.run_note');
push @errors, 'control.run_note is missing'
    if !defined field($manifest, 'control', 'run_note') ||
       field($manifest, 'control', 'run_note') eq '';

assert_bool(field($manifest, 'rf', 'raw_register_readback', 'enabled'), 1,
            'rf.raw_register_readback.enabled');
assert_bool(field($manifest, 'rf', 'raw_register_readback', 'performed'), 1,
            'rf.raw_register_readback.performed');
assert_bool(field($manifest, 'rf', 'raw_register_readback', 'passed'), 1,
            'rf.raw_register_readback.passed');

assert_text(field($manifest, 'phy', 'rx_split'), 'SPLIT6', 'phy.rx_split');
assert_text(field($manifest, 'phy', 'tx_split'), 'SPLIT7_3', 'phy.tx_split');
assert_text(field($manifest, 'phy', 'modulation'), 'QPSK', 'phy.modulation');
assert_number(field($manifest, 'phy', 'mod_order'), 2, 'phy.mod_order');
assert_number(field($manifest, 'phy', 'n_re'), 73, 'phy.n_re');
assert_number(field($manifest, 'phy', 'rate_x1024'), 490, 'phy.rate_x1024');
assert_text(field($manifest, 'phy', 'bandwidth_mode'), 'BW_MODE_HIGH',
            'phy.bandwidth_mode');
assert_number(field($manifest, 'phy', 'tx_ifs'), 0, 'phy.tx_ifs');

assert_number(field($manifest, 'streaming', 'udp_rx_mss'), 8192,
              'streaming.udp_rx_mss');
assert_number(field($manifest, 'streaming', 'udp_rx_ifg'), 819,
              'streaming.udp_rx_ifg');
assert_number(field($manifest, 'streaming', 'radio_tx_mss'), 34359738367,
              'streaming.radio_tx_mss');
assert_number(field($manifest, 'streaming', 'radio_tx_ifg'), 0,
              'streaming.radio_tx_ifg');
assert_number(field($manifest, 'streaming', 'inter_packet_us'), 100,
              'streaming.inter_packet_us');

for my $flag (qw(channel_estimation energy cfo)) {
    assert_bool(field($manifest, 'metadata_flags', $flag), 0,
                "metadata_flags.$flag");
}

my $capture = field($manifest, 'capture');
assert_number(field($manifest, 'capture', 'requested_packets'), 5,
              'capture.requested_packets');
assert_bool(field($manifest, 'capture', 'require_all_packets'), 1,
            'capture.require_all_packets');
assert_number(field($manifest, 'capture', 'warmup_packets'), 0,
              'capture.warmup_packets');
assert_bool(field($manifest, 'capture', 'rearm_rx_per_packet'), 0,
            'capture.rearm_rx_per_packet');
assert_number(field($manifest, 'capture', 'rx_rearm_us'), 100,
              'capture.rx_rearm_us');
assert_number(field($manifest, 'capture', 'transmitted_waveforms'), 5,
              'capture.transmitted_waveforms');

my $received = field($manifest, 'capture', 'received_packets');
my $failures = field($manifest, 'capture', 'receive_failures');
push @errors, 'capture.received_packets is outside 0..5'
    if !defined $received || $received < 0 || $received > 5;
assert_number($failures, defined($received) ? 5 - $received : -1,
              'capture.receive_failures');

my $status = field($manifest, 'capture', 'status');
my $classification = 'invalid';
if ($opt{runner_exit_code} == 0) {
    assert_text($status, 'complete', 'capture.status for runner exit 0');
    assert_number($received, 5, 'capture.received_packets for complete run');
    $classification = 'valid_complete';
} elsif ($opt{runner_exit_code} == 2) {
    push @errors, "capture.status for runner exit 2 must be partial or no_packets"
        if !defined $status || ($status ne 'partial' && $status ne 'no_packets');
    push @errors, 'runner exit 2 cannot have all five packets'
        if defined $received && $received >= 5;
    $classification = 'valid_incomplete_rf_outcome';
} else {
    push @errors, "runner exit code $opt{runner_exit_code} is not a valid RF outcome";
}

my $packet_files = field($manifest, 'files', 'packets');
$packet_files = [] if ref($packet_files) ne 'ARRAY';
assert_number(scalar @$packet_files, defined($received) ? $received : -1,
              'files.packets count');
for my $packet (@$packet_files) {
    my $path = resolve_repo_path($packet);
    push @errors, "packet file does not exist: $packet" and next if !-f $path;
    push @errors, "packet file is not 1408 bytes: $packet" if -s $path != 1408;
}

my $runner_path = resolve_repo_path($opt{runner_path});
push @errors, "runner executable does not exist: $opt{runner_path}" if !-f $runner_path;
my $runner_sha = -f $runner_path ? file_sha256($runner_path) : '';

my $ssb_path = resolve_repo_path(field($manifest, 'waveforms', 'ssb_waveform') // '');
my $tx_path = resolve_repo_path(field($manifest, 'waveforms', 'tx_waveform') // '');
my $mat_path = File::Spec->catfile(dirname($tx_path), 'slotFR2_CH1.mat');
for my $pair ([$ssb_path, 'SSB waveform'], [$tx_path, 'TX waveform'],
              [$mat_path, 'MATLAB reference']) {
    push @errors, "$pair->[1] does not exist: $pair->[0]" if !-f $pair->[0];
}
my $ssb_sha = -f $ssb_path ? file_sha256($ssb_path) : '';
my $tx_sha = -f $tx_path ? file_sha256($tx_path) : '';
my $mat_sha = -f $mat_path ? file_sha256($mat_path) : '';

assert_text(field($manifest, 'control', 'provenance', 'runner_sha256'),
            $runner_sha, 'control.provenance.runner_sha256');
assert_text(field($manifest, 'control', 'provenance', 'ssb_sha256'),
            $ssb_sha, 'control.provenance.ssb_sha256');
assert_text(field($manifest, 'control', 'provenance', 'tx_sha256'),
            $tx_sha, 'control.provenance.tx_sha256');
assert_text(field($manifest, 'control', 'provenance', 'mat_reference_sha256'),
            $mat_sha, 'control.provenance.mat_reference_sha256');
assert_bool(field($manifest, 'control', 'provenance', 'verified_before_hardware'),
            1, 'control.provenance.verified_before_hardware');
assert_text(field($manifest, 'control', 'provenance', 'actual_runner_sha256'),
            $runner_sha, 'control.provenance.actual_runner_sha256');
assert_text(field($manifest, 'control', 'provenance', 'actual_ssb_sha256'),
            $ssb_sha, 'control.provenance.actual_ssb_sha256');
assert_text(field($manifest, 'control', 'provenance', 'actual_tx_sha256'),
            $tx_sha, 'control.provenance.actual_tx_sha256');
assert_text(field($manifest, 'control', 'provenance', 'actual_mat_reference_sha256'),
            $mat_sha, 'control.provenance.actual_mat_reference_sha256');

my $host_snapshot;
if (defined $opt{host_snapshot} && $opt{host_snapshot} ne '') {
    $host_snapshot = read_json($opt{host_snapshot});
    assert_bool(field($host_snapshot, 'validation_passed'), 1,
                'host_snapshot.validation_passed');
    assert_text(field($host_snapshot, 'validation_scope'),
                'host-only; no RFSoC packet or control request',
                'host_snapshot.validation_scope');
    assert_text(field($host_snapshot, 'interface'), $opt{interface},
                'host_snapshot.interface');
    assert_text(field($host_snapshot, 'board_ip'), '192.168.5.128',
                'host_snapshot.board_ip');
    assert_number(field($host_snapshot, 'mtu'), 9000, 'host_snapshot.mtu');
    assert_number(field($host_snapshot, 'carrier'), 1, 'host_snapshot.carrier');
    assert_number(field($host_snapshot, 'speed_mbps'), 10000,
                  'host_snapshot.speed_mbps');
    assert_text(lc(field($host_snapshot, 'duplex') // ''), 'full',
                'host_snapshot.duplex');

    my $cidr = field($host_snapshot, 'ipv4_cidr');
    my $host_ip = '';
    if (defined $cidr && !ref($cidr) &&
        $cidr =~ /\A192\.168\.5\.([0-9]{1,3})\/24\z/ &&
        $1 >= 1 && $1 <= 254 && $1 != 128) {
        $host_ip = "192.168.5.$1";
    } else {
        push @errors, 'host_snapshot.ipv4_cidr must be 192.168.5.x/24 with x=1..254 and x!=128';
    }

    my $route = field($host_snapshot, 'route_to_board');
    if (!defined $route || ref($route) ||
        $route !~ /(?:\A|\s)192\.168\.5\.128(?:\s|\z)/ ||
        $route !~ /(?:\A|\s)dev\s+\Q$opt{interface}\E(?:\s|\z)/ ||
        $host_ip eq '' ||
        $route !~ /(?:\A|\s)src\s+\Q$host_ip\E(?:\s|\z)/) {
        push @errors, 'host_snapshot.route_to_board does not match the board, interface, and selected source IPv4';
    }

    for my $key (qw(rmem_default rmem_max wmem_default wmem_max)) {
        my $value = field($host_snapshot, 'socket_buffers', $key);
        if (!defined $value || ref($value) || !looks_like_number($value) ||
            $value < 33554432) {
            push @errors, "host_snapshot.socket_buffers.$key must be numeric and at least 33554432";
        }
    }
    my $governors = field($host_snapshot, 'cpu_governors');
    push @errors, 'host_snapshot.cpu_governors is missing or empty'
        if !defined $governors || ref($governors) || $governors eq '';
} else {
    push @errors, 'host network snapshot was not supplied';
}

my $valid = @errors == 0 ? JSON::PP::true : JSON::PP::false;
$classification = 'invalid' if @errors;
my $validation = {
    schema_version => 1,
    validator => 'validate_directrf_ab_manifest.pl',
    valid => $valid,
    classification => $classification,
    runner_exit_code => 0 + $opt{runner_exit_code},
    manifest => $manifest_path,
    cell => $opt{cell},
    replicate_id => $opt{replicate_id},
    sequence_position => 0 + $opt{sequence_position},
    expected_sequence_position => 0 + $expected_schedule_position,
    boot_session_id => $opt{boot_session_id},
    transport_complete => (defined($received) && $received == 5)
        ? JSON::PP::true : JSON::PP::false,
    crc_ber_status => 'pending_matlab_analysis',
    fingerprints => {
        runner_sha256 => $runner_sha,
        ssb_sha256 => $ssb_sha,
        tx_sha256 => $tx_sha,
        mat_sha256 => $mat_sha,
    },
    host_network => $host_snapshot,
    errors => \@errors,
};

my $default_output = File::Spec->catfile(dirname($manifest_path), 'metadata',
                                         'ab_validation.json');
my $output = $opt{output} // $default_output;
make_path(dirname($output));
open my $out, '>', $output or die "Cannot write $output: $!\n";
print {$out} JSON::PP->new->ascii->canonical->pretty->encode($validation);
close $out or die "Cannot close $output: $!\n";

if (@errors) {
    print STDERR "INVALID A/B/C manifest ($classification):\n";
    print STDERR "  - $_\n" for @errors;
    print STDERR "Validation report: $output\n";
    exit 1;
}

print "VALID A/B/C manifest: $classification\n";
print "Validation report: $output\n";
exit 0;
