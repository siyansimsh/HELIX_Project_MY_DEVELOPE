"""Review only the pinned new OOC assembly; derive bounded timing constraints."""
import csv
import difflib
from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET
from ..storage import PROJECT, load, checked, descriptor, atomic_bytes, atomic_json
from ..checkpoint import source_identity
from ..runner import admit, requested_stop
from .synthesis import execute, tcl_prologue, TOOLROOT
from .legacy_duplex import replace_once


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def logical_edif(text):
    """Only remove EDIF creation time; all cells, nets and properties remain."""
    normalized, count = re.subn(r'\(timeStamp\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\)', '(timeStamp OMITTED)', text)
    assert count == 1, 'one EDIF creation timestamp required'
    return normalized


def derive_policy(root, archive):
    directory = archive / 'src/helix_isac/transport/constraints'
    old = directory / 'legacy_sm_cdc_ooc.tcl'
    text = old.read_text()
    text = replace_once(text, 'ne "stream_manager_cdc_candidate"', 'ne "legacy_lifetime_cdc_assembly"')
    text = replace_once(text, 'if {$c ni {udp_aclk_model rf_aclk_model}}', 'if {$c ni {udp_model rf_model rx_model}}')
    text = replace_once(text, 'only the two declared model clocks are allowed', 'only the three declared model clocks are allowed')
    text = replace_once(text, 'set base ${fifo}/inst/', 'set base core/sm/${fifo}/inst/')
    text = replace_once(text, 'sm_single RX_INIT rx_init_launch_reg {rx_init_pipe_reg[0]} {{rx_init_pipe_reg[0]} {rx_init_pipe_reg[1]}}',
                        'sm_single RX_INIT core/sm/rx_init_launch_reg {core/sm/rx_init_pipe_reg[0]} {{core/sm/rx_init_pipe_reg[0]} {core/sm/rx_init_pipe_reg[1]}}')
    reset = directory / 'legacy_lifetime_reset_policy.tcl'
    text = replace_once(text, 'close $sm_log;close $sm_bus_paths;',
                        f'source {{{reset}}}\nclose $sm_log;close $sm_bus_paths;')
    text = text.replace('udp_aclk_model', 'udp_model').replace('rf_aclk_model', 'rf_model')
    text = replace_once(text, 'sm_inventory [file join $root CELL_INVENTORY_REVIEWED.tsv]',
                        'lf_inventory [file join $root CELL_INVENTORY_REVIEWED.tsv]')
    anchor = 'write_checkpoint [file join $root candidate_reviewed.dcp]'
    text = replace_once(text, anchor, '''set remaining [lf_paths [file join $root FAILING_PATHS_AFTER.tsv] 1]
if {[llength $remaining]} {error "timing failures remain after bounded policy"}
write_edif [file join $root NETLIST_AFTER.edf]
report_utilization -file [file join $root REVIEW_UTILIZATION.rpt]
set f [open [file join $root BLACKBOXES.txt] w];puts $f [llength [get_cells -hier -filter {IS_BLACKBOX == 1}]];close $f
''' + anchor)
    target = root / 'DERIVED_SCOPED_POLICY.tcl'
    atomic_bytes(target, text.encode())
    diff = root / 'SCOPED_POLICY.diff'
    atomic_bytes(diff, ''.join(difflib.unified_diff(old.read_text().splitlines(True), text.splitlines(True),
                                                 fromfile='archived_verified_sm_policy', tofile='derived_whole_assembly_policy')).encode())
    return [descriptor(old), descriptor(reset), descriptor(target), descriptor(diff)]


def analyze(root):
    before = rows(root / 'FAILING_PATHS_BEFORE.tsv')
    assert len(before) == 44 and all(float(r['slack_ns']) < 0 for r in before)
    assert not rows(root / 'FAILING_PATHS_AFTER.tsv')
    assert (root / 'CELL_INVENTORY_BEFORE.tsv').read_bytes() == (root / 'CELL_INVENTORY_AFTER.tsv').read_bytes() == (root / 'CELL_INVENTORY_REVIEWED.tsv').read_bytes()
    original = (root / 'NETLIST_BEFORE.edf').read_text()
    final = (root / 'NETLIST_AFTER.edf').read_text()
    assert logical_edif(original) == logical_edif(final)
    atomic_bytes(root / 'EDIF_TIMESTAMP_ONLY.diff', ''.join(difflib.unified_diff(original.splitlines(True), final.splitlines(True),
                                                                            fromfile='before', tofile='after')).encode())
    grey = rows(root / 'BOUNDED_GRAY_PATHS.tsv')
    stages = rows(root / 'RECEIVING_STAGE_PATHS.tsv')
    groups = rows(root / 'SCOPED_CONSTRAINTS.tsv')
    reset = rows(root / 'RESET_EXCEPTIONS.tsv')
    udp = rows(root / 'UDP_RESET_PATHS_LEFT_TIMED.tsv')
    assert len(grey) == 36 and len(stages) == 105 and len(groups) == 16 and len(reset) == 4 and len(udp) == 2
    assert all(float(r['slack_ns']) >= 0 and float(r['requirement_ns']) > 0 for r in grey + stages + udp)
    primitives = rows(root / 'LIFETIME_RESET_PRIMITIVES.tsv')
    assert len(primitives) == 13
    launch = next(r for r in primitives if r['cell'] == 'reset_launch_reg_inv')
    assert (launch['type'], launch['init'], launch['clock']) == ('FDCE', "1'b0", 'udp_model')
    for row in primitives:
        expected_init = "1'b1" if row['cell'].startswith('core/sm/vt_single_sync_rx_rst/') else "1'b0"
        assert row['init'] == expected_init
    assert (root / 'BLACKBOXES.txt').read_text().strip() == '0'
    cdc = (root / 'CDC_REVIEWED.rpt').read_text()
    summary = [dict(rule=m[1], severity=m[2], count=int(m[3])) for m in re.finditer(r'^(CDC-\d+)\s+(Info|Warning|Critical)\s+(\d+)\s', cdc, re.M)]
    assert summary and not any(r['severity'] == 'Critical' and r['count'] for r in summary)
    lines = (root / 'TIMING_REVIEWED.rpt').read_text().splitlines()
    i = next(i for i, line in enumerate(lines) if 'WNS(ns)' in line and 'TNS Failing Endpoints' in line)
    fields = lines[i + 2].split()
    assert float(fields[0]) >= 0 and int(fields[2]) == 0
    atomic_json(root / 'LEGACY_LIFETIME_TIMING_QA.json', dict(
        schema='HELIX_LEGACY_LIFETIME_TIMING_QA_V1', status='PASS_SCOPED_MODEL_TIMING_PHYSICAL_UNQUALIFIED',
        input=descriptor(root / 'INPUT_BINDING.json'), methods=descriptor(root / 'METHOD_BINDING.json'),
        failing_paths_before=before, failing_paths_after=0, groups=groups, bounded_gray_paths=36,
        receiving_stage_paths=105, async_reset_exception_pins=4, udp_reset_paths_left_timed=2,
        registered_launch=launch, reset_primitives=primitives, cdc_summary=summary, wns_ns=float(fields[0]),
        sm_reset_receiver_init=1, sm_init1_cold_clock_stop_qualification=False,
        logical_netlist_unchanged=True, cell_properties_unchanged=True, edif_difference='CREATION_TIMESTAMP_ONLY',
        reviewed_dcp=descriptor(root / 'candidate_reviewed.dcp'),
        outputs=[descriptor(p) for p in sorted(root.iterdir()) if p.suffix in ['.rpt', '.tsv', '.xdc', '.edf', '.diff']],
        resynthesized=False, constraints_added=True, cdc_waivers_added=False, blanket_clock_groups_added=False,
        actual_firmware_or_dma_integrated=False, physical_clock_reset_io_or_pnr_qualified=False,
        continuous_throughput_or_25ms_qualified=False, rf_stop_qualified=False, p3_dcp_opened=False,
        hardware_accessed=False, rf_operations=0))


def run(root, *, entry, started_ns, standby=False):
    root = root.resolve()
    owner = admit(root, entry, started_ns=started_ns)
    if standby:
        owner.standby()
    failure = None
    tool = None
    inputs = []
    try:
        sources = source_identity()
        owner.archive(sources)
        archive = root / 'source_archive'
        synthesis = PROJECT / 'results/legacy_lifetime_cdc_synth_002'
        pin = descriptor(synthesis / 'LEGACY_RX_SYNTH_QA.json')
        prior = load(checked(pin))
        assert prior['schema'] == 'HELIX_LEGACY_LIFETIME_SYNTH_QA_V1'
        original = next(p for p in prior['outputs'] if Path(p['path']).name == 'candidate_synth.dcp')
        dcp = checked(original)
        assert dcp == synthesis / 'legacy_lifetime_cdc_assembly/candidate_synth.dcp'
        with zipfile.ZipFile(dcp) as archive_zip:
            assert ET.fromstring(archive_zip.read('dcp.xml')).find('Top').get('Name') == 'legacy_lifetime_cdc_assembly'
        copy = root / 'INPUT.dcp'
        atomic_bytes(copy, dcp.read_bytes())
        assert descriptor(copy)['sha256'] == original['sha256']
        atomic_json(root / 'INPUT_BINDING.json', dict(receipt=pin, original=original, copy=descriptor(copy),
                                                    original_p3_input=False, input_dcp_modified=False))
        inputs.extend([pin, original, descriptor(copy), descriptor(root / 'INPUT_BINDING.json')])
        expected = next(p for p in prior['outputs'] if Path(p['path']).name == 'LIFETIME_SETUP_PATHS.tsv')
        observed = [line.split() for line in checked(expected).read_text().splitlines()[1:]]
        negative = sorted((r[0], r[1]) for r in observed if float(r[-1]) < 0)
        assert len(negative) == 44
        expected_tcl = root / 'EXPECTED_ENDPOINTS.tcl'
        atomic_bytes(expected_tcl, ('set lf_expected_failures {\n' + ''.join(' {{' + a + '} {' + b + '}}\n' for a, b in negative) + '}\n').encode())
        inputs.extend([expected, descriptor(expected_tcl)])
        old_inventory = archive / 'src/helix_isac/transport/constraints/legacy_sm_inventory.tcl'
        helpers = root / 'SM_HELPERS.tcl'
        atomic_bytes(helpers, old_inventory.read_text().split('helix_phase before_inventory\n')[0].encode())
        inputs.extend([descriptor(old_inventory), descriptor(helpers)])
        inputs.extend(derive_policy(root, archive))
        inventory = archive / 'src/helix_isac/transport/constraints/legacy_lifetime_inventory.tcl'
        inputs.append(descriptor(inventory))
        vendor = []
        for name in ['xpm_cdc_gray.tcl', 'xpm_cdc_single.tcl', 'xpm_cdc_async_rst.tcl']:
            path = TOOLROOT / 'data/ip/xpm/xpm_cdc/tcl' / name
            target = root / 'vendor_policy_archive' / name
            atomic_bytes(target, path.read_bytes())
            vendor.append(dict(original=descriptor(path), copy=descriptor(target)))
        atomic_json(root / 'METHOD_BINDING.json', dict(method=descriptor(Path(__file__)), source_archive=descriptor(root / 'SOURCE_ARCHIVE.json'),
                                                      helpers=descriptor(helpers), policy=descriptor(root / 'DERIVED_SCOPED_POLICY.tcl'),
                                                      derivation=descriptor(root / 'SCOPED_POLICY.diff'), vendor=vendor,
                                                      vendor_scripts_directly_applied=False, scope='new model DCP exact core/sm hierarchy; checked destination reset pins only'))
        inputs.extend([descriptor(root / 'METHOD_BINDING.json'), *[p for r in vendor for p in r.values()]])
        body = tcl_prologue(root, owner.epoch) + f'set root {{{root}}}\nopen_checkpoint {{{copy}}}\nhelix_after_read\n'
        body += f'set sm_verified_top legacy_lifetime_cdc_assembly\nsource {{{helpers}}}\nsource {{{expected_tcl}}}\nsource {{{inventory}}}\n'
        body += f'source {{{root / "DERIVED_SCOPED_POLICY.tcl"}}}\n'
        tool = execute(owner, body, inputs)
        if tool['status'] != 'TOOL_COMPLETED':
            raise RuntimeError(tool['failure'] or tool['status'])
        analyze(root)
        assert source_identity() == sources
    except BaseException as error:
        failure = f'{type(error).__name__}: {error}'
    finally:
        stopped = requested_stop(root, owner.epoch)
        status = 'STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root / 'LEGACY_LIFETIME_TIMING_RECEIPT.json', dict(status=status, failure=failure,
            source_archive=descriptor(root / 'SOURCE_ARCHIVE.json') if (root / 'SOURCE_ARCHIVE.json').exists() else None,
            tool_execution=tool, compile_inputs=inputs,
            qa=descriptor(root / 'LEGACY_LIFETIME_TIMING_QA.json') if (root / 'LEGACY_LIFETIME_TIMING_QA.json').exists() else None,
            owned_processes_after=owner.others(), original_p3_input=False, new_synthesis_runs=0,
            hardware_accessed=False, rf_operations=0, board_commands=0, deployment_operations=0))
        owner.finish(status, failure)
        from ..cli import save_current
        save_current()
    if failure and not stopped:
        raise RuntimeError(failure)
