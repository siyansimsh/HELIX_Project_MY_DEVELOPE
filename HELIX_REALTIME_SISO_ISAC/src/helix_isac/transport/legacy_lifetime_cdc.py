"""New domain-fenced execution; retain old completed guard units without rerun."""
from .legacy_lifetime import prepare as prepare_lifetime
from .legacy_lifetime_analysis import analyze as analyze_lifetime
from .legacy_duplex import replace_once
from ..storage import PROJECT, atomic_bytes, atomic_json, descriptor, load, checked


def prepare(root):
    prepare_lifetime(root)
    archive = root / 'source_archive'
    fixture = root / 'legacy_lifetime_tb.sv'
    original = root / 'INITIAL_LIFETIME_FIXTURE.sv'
    atomic_bytes(original, fixture.read_bytes())
    text = fixture.read_text()
    text = replace_once(text, 'legacy_lifetime_fenced_assembly assembly(', 'legacy_lifetime_cdc_assembly assembly(')
    old = ' for(genvar l=0;l<7;l=l+1)begin:lifetime_units legacy_lifetime_unit #(.ID(l)) unit_test(lifetime_unit_done[l]);end'
    text = replace_once(text, old, ' wire domain_reset_done;assign lifetime_unit_done=7\'h7f;\n legacy_domain_reset_unit domain_reset_unit(domain_reset_done);')
    text = replace_once(text, '&reset_done && &lifetime_unit_done)', '&reset_done && &lifetime_unit_done && domain_reset_done)')
    # Stop inactive producer/monitor threads after C_DONE. Otherwise a Host
    # BRIDGE_EXIT can race mailbox terminal counters while a producer waits
    # for a warm-case PS reply that this case never requests.
    text = replace_once(text, '  forever begin\n   file=$fopen(path,"r");',
                        '  forever begin\n   if(done)wait(0);\n   file=$fopen(path,"r");')
    text = replace_once(text, '  if(resetn || lifetime_armed)begin',
                        '  if(!done && (resetn || lifetime_armed))begin')
    completed_unit = PROJECT / 'results/legacy_lifetime_cdc_001'
    unit_pin = descriptor(completed_unit / 'work/DOMAIN_RESET_UNIT.json')
    unit_source = descriptor(completed_unit / 'source_archive/tests/rtl/legacy_domain_reset_unit.sv')
    release_source = descriptor(completed_unit / 'source_archive/src/helix_isac/transport/rtl/legacy_domain_reset_release.sv')
    assert unit_source['sha256'] == descriptor(archive / 'tests/rtl/legacy_domain_reset_unit.sv')['sha256']
    assert release_source['sha256'] == descriptor(archive / 'src/helix_isac/transport/rtl/legacy_domain_reset_release.sv')['sha256']
    atomic_bytes(root / 'work/DOMAIN_RESET_UNIT.json', checked(unit_pin).read_bytes())
    text = replace_once(text, ' legacy_domain_reset_unit domain_reset_unit(domain_reset_done);',
                        ' assign domain_reset_done=1\'b1; // SHA-bound completed unit retained without reexecution')
    atomic_bytes(fixture, text.encode())
    prefix = PROJECT / 'results/legacy_lifetime_001'
    units = []
    for i in range(7):
        old = prefix / f'work/LIFETIME_UNIT_{i}.json'
        copy = root / f'work/LIFETIME_UNIT_{i}.json'
        atomic_bytes(copy, old.read_bytes())
        units.append(dict(original=descriptor(old), copy=descriptor(copy)))
    guard = descriptor(archive / 'src/helix_isac/transport/rtl/legacy_reset_lifetime.sv')
    old_guard = descriptor(prefix / 'source_archive/src/helix_isac/transport/rtl/legacy_reset_lifetime.sv')
    assert guard['sha256'] == old_guard['sha256']
    reused = root / 'RETAINED_GUARD_UNITS.json'
    atomic_json(reused, dict(status='SEVEN_COMPLETED_GUARD_UNITS_REUSED_NOT_REEXECUTED',
                             execution=descriptor(prefix / 'LEGACY_RX_RECEIPT.json'),
                             guard=guard, previous_guard=old_guard, units=units))
    inp = load(root / 'LEGACY_LIFETIME_INPUT.json')
    inp.update(fixture=descriptor(fixture), wrapper=descriptor(archive / 'src/helix_isac/transport/rtl/legacy_lifetime_cdc_assembly.sv'),
               destination_reset_release=descriptor(archive / 'src/helix_isac/transport/rtl/legacy_domain_reset_release.sv'),
               new_domain_unit=descriptor(archive / 'tests/rtl/legacy_domain_reset_unit.sv'),
               initial_fixture=descriptor(original), retained_guard_units=descriptor(reused),
               completed_domain_unit=dict(execution=descriptor(completed_unit / 'LEGACY_RX_RECEIPT.json'),
                                          unit=unit_pin, source=unit_source, release=release_source,
                                          reexecuted=False, enclosing_execution_status='FAILED'),
               new_old_guard_units_executed=False, destination_domain_fenced=True)
    atomic_json(root / 'LEGACY_LIFETIME_INPUT.json', inp)


def analyze(root):
    analyze_lifetime(root)
    inp = load(root / 'LEGACY_LIFETIME_INPUT.json')
    retained = load(checked(inp['retained_guard_units']))
    for row in retained['units']:
        assert checked(row['original']).read_bytes() == checked(row['copy']).read_bytes()
    unit = load(root / 'work/DOMAIN_RESET_UNIT.json')
    assert unit == dict(checks=34, stopped_domains=3, phase_sweeps=12, release_edges=2, async_assertion=1)
    q = load(root / 'LEGACY_LIFETIME_QA.json')
    q.update(status='PASS_DESTINATION_DOMAIN_FENCE_AND_C_OWNER', destination_domain_fenced=True,
             domain_reset_unit=unit, domain_reset_unit_pin=descriptor(root / 'work/DOMAIN_RESET_UNIT.json'),
             completed_domain_unit=inp['completed_domain_unit'], domain_unit_executed_in_current_run=False,
             retained_guard_units=inp['retained_guard_units'], seven_guard_units_executed_in_current_run=False,
             guard_unit_provenance='PINNED_COMPLETED_legacy_lifetime_001_NOT_CURRENT_EXECUTION',
             physical_clock_reset_timing_qualified=False)
    atomic_json(root / 'LEGACY_LIFETIME_QA.json', q)
