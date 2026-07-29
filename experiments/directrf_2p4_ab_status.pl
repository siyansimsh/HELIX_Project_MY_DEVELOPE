#!/usr/bin/env perl

use strict;
use warnings;

use Cwd qw(abs_path);
use File::Spec;
use FindBin;
use Getopt::Long qw(GetOptions);
use JSON::PP;
use Scalar::Util qw(looks_like_number);

my $protocol = 'directrf-2p4-attenuation-programming-v1';
my $repo_root = abs_path(File::Spec->catdir($FindBin::Bin, '..'));
my %opt;
GetOptions(
    'results-root=s'          => \$opt{results_root},
    'assert-cell=s'           => \$opt{assert_cell},
    'assert-replicate=s'      => \$opt{assert_replicate},
    'assert-position=i'       => \$opt{assert_position},
    'assert-boot-session-id=s'=> \$opt{assert_boot_session_id},
) or die "Invalid arguments\n";
die "Unexpected positional arguments\n" if @ARGV;

my @assertion_keys = qw(assert_cell assert_replicate assert_position
                        assert_boot_session_id);
my $assertion_count = scalar grep { defined $opt{$_} } @assertion_keys;
die "All --assert-* options must be supplied together\n"
    if $assertion_count != 0 && $assertion_count != @assertion_keys;
my $assert_next = $assertion_count == @assertion_keys;
$opt{assert_cell} = uc($opt{assert_cell} // '');

my $results_root = defined $opt{results_root}
    ? abs_path($opt{results_root})
    : File::Spec->catdir($repo_root, 'results');
die "Results directory does not exist\n"
    if !defined $results_root || !-d $results_root;

my @schedule = (
    {cell => 'A', replicate => 'replicate_1', position => 1,  attenuation => 20, passes => 1},
    {cell => 'B', replicate => 'replicate_1', position => 2,  attenuation => 20, passes => 2},
    {cell => 'C', replicate => 'replicate_1', position => 3,  attenuation => 30, passes => 2},
    {cell => 'B', replicate => 'replicate_2', position => 4,  attenuation => 20, passes => 2},
    {cell => 'C', replicate => 'replicate_2', position => 5,  attenuation => 30, passes => 2},
    {cell => 'A', replicate => 'replicate_2', position => 6,  attenuation => 20, passes => 1},
    {cell => 'C', replicate => 'replicate_3', position => 7,  attenuation => 30, passes => 2},
    {cell => 'A', replicate => 'replicate_3', position => 8,  attenuation => 20, passes => 1},
    {cell => 'B', replicate => 'replicate_3', position => 9,  attenuation => 20, passes => 2},
    {cell => 'A', replicate => 'replicate_4', position => 10, attenuation => 20, passes => 1},
    {cell => 'B', replicate => 'replicate_4', position => 11, attenuation => 20, passes => 2},
    {cell => 'C', replicate => 'replicate_4', position => 12, attenuation => 30, passes => 2},
);

sub read_json {
    my ($path) = @_;
    open my $fh, '<', $path or die "Cannot open $path: $!\n";
    local $/;
    return JSON::PP->new->decode(<$fh>);
}

sub field {
    my ($root, @keys) = @_;
    my $value = $root;
    for my $key (@keys) {
        return undef if ref($value) ne 'HASH' || !exists $value->{$key};
        $value = $value->{$key};
    }
    return $value;
}

sub numeric {
    my ($value) = @_;
    return undef if !defined $value || ref($value) || !looks_like_number($value);
    return 0 + $value;
}

sub boolean {
    my ($value) = @_;
    return undef if !defined $value || !JSON::PP::is_bool($value);
    return $value ? 1 : 0;
}

sub expected_for_position {
    my ($position) = @_;
    return undef if !defined $position || $position < 1 || $position > @schedule;
    return $schedule[$position - 1];
}

opendir my $dir, $results_root or die "Cannot open $results_root: $!\n";
my @entries = sort grep { $_ ne '.' && $_ ne '..' } readdir $dir;
closedir $dir;

my %runs;
my @errors;
for my $entry (@entries) {
    next if $entry !~ /directrf_2p4_ab_/;
    my $result_dir = File::Spec->catdir($results_root, $entry);
    next if !-d $result_dir;
    my $manifest_path = File::Spec->catfile($result_dir, 'manifest.json');
    next if !-f $manifest_path;

    my $manifest = eval { read_json($manifest_path) };
    if (!$manifest) {
        push @errors, "Cannot decode $manifest_path: $@";
        next;
    }
    next if (field($manifest, 'control', 'protocol') // '') ne $protocol;

    my $position = numeric(field($manifest, 'control', 'sequence_position'));
    my $cell = field($manifest, 'control', 'ab_cell') // '';
    my $replicate = field($manifest, 'control', 'replicate_id') // '';
    my $expected = expected_for_position($position);
    if (!$expected || $cell ne $expected->{cell} ||
            $replicate ne $expected->{replicate}) {
        push @errors, "$entry has an invalid cell/replicate/position mapping";
        next;
    }
    if (exists $runs{$position}) {
        push @errors, "Duplicate global position $position: " .
            "$runs{$position}{entry} and $entry";
        next;
    }

    my $validation_path = File::Spec->catfile(
        $result_dir, 'metadata', 'ab_validation.json');
    my ($validation_valid, $classification) = (undef, 'missing');
    if (-f $validation_path) {
        my $validation = eval { read_json($validation_path) };
        if ($validation) {
            $validation_valid = boolean(field($validation, 'valid'));
            $classification = field($validation, 'classification') // 'missing';
        } else {
            push @errors, "Cannot decode $validation_path: $@";
        }
    }

    my $analysis_path = File::Spec->catfile(
        $result_dir, 'analysis', 'split6', 'summary.json');
    my ($strict, $crc_pass, $decoded, $wrong_bits, $decoded_bits, $ber);
    if (-f $analysis_path) {
        my $analysis = eval { read_json($analysis_path) };
        if ($analysis) {
            $strict = boolean(field($analysis, 'totals', 'strict_run_pass'));
            $crc_pass = numeric(field($analysis, 'totals', 'crc_pass_packets'));
            $decoded = numeric(field($analysis, 'totals', 'packets_decoded'));
            $wrong_bits = numeric(field($analysis, 'totals', 'total_wrong_bits'));
            $decoded_bits = numeric(field($analysis, 'totals', 'total_decoded_bits'));
            $ber = numeric(field($analysis, 'totals', 'ber'));
        } else {
            push @errors, "Cannot decode $analysis_path: $@";
        }
    }

    $runs{$position} = {
        entry => $entry,
        result_dir => $result_dir,
        manifest => $manifest,
        received => numeric(field($manifest, 'capture', 'received_packets')),
        requested => numeric(field($manifest, 'capture', 'requested_packets')),
        validation_valid => $validation_valid,
        classification => $classification,
        boot_session_id => field($manifest, 'control', 'boot_session_id') // '',
        analysis_exists => -f $analysis_path ? 1 : 0,
        strict => $strict,
        crc_pass => $crc_pass,
        decoded => $decoded,
        wrong_bits => $wrong_bits,
        decoded_bits => $decoded_bits,
        ber => $ber,
    };
}

for my $position (sort {$a <=> $b} keys %runs) {
    push @errors, "Position $position has missing/invalid ab_validation.json"
        if !defined $runs{$position}{validation_valid} ||
           !$runs{$position}{validation_valid};
}

my $repeat_branch_triggered = 0;
my $analysis_pending = 0;
for my $position (1 .. 3) {
    next if !exists $runs{$position};
    my $run = $runs{$position};
    if (defined $run->{requested} && defined $run->{received} &&
            $run->{received} < $run->{requested}) {
        $repeat_branch_triggered = 1;
    } elsif (!defined $run->{strict}) {
        $analysis_pending = 1;
    } elsif (!$run->{strict}) {
        $repeat_branch_triggered = 1;
    }
}

my $required_end = $repeat_branch_triggered ? 12 : 3;
my $next_position;
for my $position (1 .. $required_end) {
    if (!exists $runs{$position}) {
        $next_position = $position;
        last;
    }
}

if ($assert_next) {
    if (@errors) {
        print STDERR "Series integrity errors:\n";
        print STDERR "  - $_\n" for @errors;
        exit 1;
    }
    die "No new hardware trial is currently allowed by the series state\n"
        if !defined $next_position;
    for my $position (sort {$a <=> $b} keys %runs) {
        next if $position >= $next_position;
        die "Position $position is missing analysis/split6/summary.json; " .
            "complete CRC/BER analysis before the next hardware trial\n"
            if !$runs{$position}{analysis_exists} ||
               !defined $runs{$position}{strict};
    }
    my $expected = expected_for_position($next_position);
    die "Next trial is position $next_position $expected->{cell}/$expected->{replicate}, " .
        "not $opt{assert_position} $opt{assert_cell}/$opt{assert_replicate}\n"
        if $opt{assert_position} != $next_position ||
           $opt{assert_cell} ne $expected->{cell} ||
           $opt{assert_replicate} ne $expected->{replicate};
    die "--assert-boot-session-id must be non-empty\n"
        if $opt{assert_boot_session_id} eq '';
    for my $run (values %runs) {
        die "Boot-session ID was already used: $opt{assert_boot_session_id}\n"
            if $run->{boot_session_id} eq $opt{assert_boot_session_id};
    }
    print "NEXT assertion PASS: position $next_position, ",
        "$expected->{cell}/$expected->{replicate}; boot-session ID is unique.\n";
    exit 0;
}

print "Direct-RF 2.4 GHz controlled-series status\n";
print "Protocol: $protocol\n";
print "Repeat branch: ",
    ($repeat_branch_triggered ? 'TRIGGERED (all 12 trials required)' :
     $analysis_pending ? 'UNDECIDED (an initial analysis is pending)' :
     'not triggered'), "\n\n";
printf "%-3s %-4s %-11s %-5s %-6s %-9s %-13s %-10s\n",
    qw(Pos Cell Replicate Atten Passes Capture CRC/BER Strict);
for my $expected (@schedule) {
    my $position = $expected->{position};
    my $run = $runs{$position};
    if (!$run) {
        printf "%-3d %-4s %-11s %-5s %-6d %-9s %-13s %-10s\n",
            $position, $expected->{cell}, $expected->{replicate},
            "$expected->{attenuation}dB", $expected->{passes},
            '-', '-', '-';
        next;
    }
    my $capture = defined($run->{received}) && defined($run->{requested})
        ? "$run->{received}/$run->{requested}" : '?';
    my $crc_ber = defined($run->{decoded})
        ? sprintf('%d/%d, %s/%s', $run->{crc_pass} // 0,
                  $run->{decoded}, $run->{wrong_bits} // '?',
                  $run->{decoded_bits} // '?')
        : 'pending';
    my $strict = !defined($run->{strict}) ? 'pending' :
        $run->{strict} ? 'PASS' : 'FAIL';
    printf "%-3d %-4s %-11s %-5s %-6d %-9s %-13s %-10s\n",
        $position, $expected->{cell}, $expected->{replicate},
        "$expected->{attenuation}dB", $expected->{passes},
        $capture, $crc_ber, $strict;
}

if (defined $next_position) {
    my $next = expected_for_position($next_position);
    print "\nNext required trial: position $next_position, cell $next->{cell}, ",
        "$next->{replicate}, $next->{attenuation} dB, ",
        "$next->{passes} RFDC pass(es).\n";
    print "Plan command: experiments/run_directrf_2p4_ab.sh --cell ",
        "$next->{cell} --replicate ",
        ($next->{replicate} =~ s/^replicate_//r),
        " --sequence-position $next_position\n";
} elsif ($analysis_pending) {
    print "\nNo new hardware trial should run until pending initial CRC/BER analysis completes.\n";
} else {
    print "\nAll currently required trial positions are present.\n";
}

if (@errors) {
    print STDERR "\nSeries integrity errors:\n";
    print STDERR "  - $_\n" for @errors;
    exit 1;
}
exit 0;
