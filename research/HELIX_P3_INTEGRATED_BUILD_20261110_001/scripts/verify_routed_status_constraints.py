#!/usr/bin/env python3
"""Check the reported effective constraints; never change routed constraints."""
from pathlib import Path
import hashlib
import json
import re

task = Path(__file__).resolve().parents[1]
bus = task / 'build/route_bus_skew.rpt'
timing = task / 'build/route_p3_status_cdc_timing.rpt'
summary = bus.read_text().split('1. Bus Skew Report Summary\n--------------------------\n', 1)[1].split('2. Bus Skew Report Per Constraint\n', 1)[0]
rows = re.findall(r'^\s+(?:Slow|Fast)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*$', summary, re.M)
assert rows and all(float(row[2]) >= 0 for row in rows)
p3 = re.search(r'^\d+\s+\d+\s+\[get_cells[^\n]*p3_events/status_cdc/src_hsdata_ff_reg.*?^\s+(?:Slow|Fast)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*$', summary, re.M | re.S)
assert p3, 'P3 status bus-skew constraint is not reported'
assert float(p3[1]) == 30 and float(p3[3]) >= 0
text = timing.read_text()
requirements = re.findall(r'Requirement:\s+([\d.]+)ns', text)
slacks = re.findall(r'Slack \(MET\)\s*:\s*([\d.]+)ns', text)
assert len(requirements) == len(slacks) and len(requirements) >= 25
assert set(requirements) == {'30.000'}
result = {
    'status': 'P3_POST_ROUTE_CDC_CONSTRAINT_PASS',
    'bus_skew_constraints_reported': len(rows),
    'bus_skew_failing_constraints': 0,
    'minimum_bus_skew_slack_ns': min(float(row[2]) for row in rows),
    'p3_status_bus_skew': dict(zip(['requirement_ns', 'actual_ns', 'slack_ns'], map(float, p3.groups()))),
    'p3_status_reported_paths': len(requirements),
    'p3_status_effective_max_delay_ns': 30,
    'p3_status_min_slack_ns': min(map(float, slacks)),
    'reports': [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in [bus, timing]],
}
(task / 'receipts/POST_ROUTE_CDC_CONSTRAINT.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
