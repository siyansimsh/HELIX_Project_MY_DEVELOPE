"""Run from the HELIX_REALTIME_SISO_ISAC directory after P3PDU routing."""
import hashlib
import json
import re
from pathlib import Path

out = Path('results/p3pdu_build_001')
base = Path('results/p3p_build_001')
p3 = Path('../research/HELIX_P3_INTEGRATED_BUILD_20261110_001')


def descriptor(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return dict(path=str(path), sha256=digest.hexdigest())


def utilization(filename):
    txt = (out / filename).read_text()
    labels = ['CLB LUTs', 'CLB Registers', 'Block RAM Tile', 'URAM', 'DSPs']
    return {label: float(re.search(r'^\| ' + label + r'\s*\|\s*([\d.]+)', txt, re.M)[1]) for label in labels}


resources = {}
for key, name in [('board', 'util.rpt'), ('UPS', 'ups_util.rpt')]:
    before = utilization('base_' + name)
    after = utilization(name)
    resources[key] = dict(p3p=before, p3pdu=after, delta={k: after[k] - v for k, v in before.items()})

reuse = (out / 'reuse.rpt').read_text().split('2. Reuse Summary\n----')[-1]
rows = [line.split('|')[1:-1] for line in reuse.splitlines() if re.match(r'^\| (Cells|Nets) +\|', line)]
inputs = [p3 / 'src/TxUpsampleIFS_top.vhd', Path('src/rtl/p3pdu/TxUpsampleIFS_top.vhd'),
          p3 / 'build/linked_p3_final.dcp', base / 'p3p_routed.dcp',
          Path('src/rtl/p3plus/link.tcl'), Path('src/rtl/p3pdu/build.tcl')]
ips = [out / (name + '.dcp') for name in ('design_1_SSB_TOP_v3_0_0', 'design_1_tx_buffer_top_0_0', 'design_1_TxUpsampleIFS_5G_IP_0_0')]
for leaf in ips[:2]:
    assert leaf.resolve() == (base / leaf.name).resolve()
t = (out / 'route_timing.rpt').read_text()
fields = re.search(r'WNS\(ns\).*?\n\s*-+[^\n]*\n([^\n]+)', t, re.S)[1].split()
keys = ['wns_ns', 'tns_ns', 'setup_failing', 'setup_total', 'whs_ns', 'ths_ns', 'hold_failing', 'hold_total',
        'wpws_ns', 'tpws_ns', 'pw_failing', 'pw_total']
timing = dict(zip(keys, [float(v) if '.' in v else int(v) for v in fields], strict=True))
route = (out / 'route_status.rpt').read_text()
counts = {k: int(re.search(r'# of ' + k + r'\.+\s*:\s*(\d+)\s*:', route)[1])
          for k in ('routable nets', 'fully routed nets', 'nets with routing errors')}
assert timing['wns_ns'] >= 0 and timing['whs_ns'] >= 0
assert counts['routable nets'] == counts['fully routed nets'] and counts['nets with routing errors'] == 0
files = ('p3pdu_routed.dcp', 'p3pdu.bit', 'route_status.rpt', 'route_timing.rpt', 'reuse.rpt', 'ups_util.rpt',
         'util.rpt', 'base_util.rpt', 'base_ups_util.rpt', 'UPS_LOW_BW.diff')
receipt = dict(status='PASS', scope='ROUTED_AND_BITSTREAM_GENERATED', input_files=[descriptor(i) for i in inputs],
               integrated_subdcps=[descriptor(i) for i in ips], baseline_reused_subdcps=[i.name for i in ips[:2]],
               timing=timing, routing=counts, resource_usage=resources,
               current_incremental_reuse_percent={r[0].strip(): float(r[3]) for r in rows[:2]},
               files=[descriptor(out / n) for n in files])
with (out / 'ROUTED.json').open('x') as stream:
    json.dump(receipt, stream, indent=2)
    stream.write('\n')
print(receipt['resource_usage']['board']['delta'], receipt['current_incremental_reuse_percent'])
