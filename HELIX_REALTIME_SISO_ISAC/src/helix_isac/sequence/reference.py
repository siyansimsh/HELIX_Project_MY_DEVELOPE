"""Expose existing RF-domain event predicates without modifying P3 logic."""
import difflib
from pathlib import Path
from ..storage import REPO,sha256,atomic_bytes,atomic_json,descriptor

SOURCE=REPO/'research/HELIX_P3_INTEGRATED_BUILD_20261110_001/src/p3_event_bridge.sv'
SOURCE_SHA='02e81511f92f2fa2381aecfc5b4c08c6bfb382c635eaf0db3d97eacf2cd723d0'


def generate(root):
    if sha256(SOURCE)!=SOURCE_SHA:raise ValueError('reference P3 source changed; review event predicates')
    original=SOURCE.read_text();candidate=original
    replacements=[('module p3_event_bridge (','module isac_p3_event_tap ('),
        (' output wire [31:0] status_axi',' output wire [31:0] status_rf_tap,\n output wire start_event, complete_event,\n output wire [31:0] status_axi'),
        (' always @(posedge rf_clk) begin\n  if (!rf_resetn)',
         ' assign status_rf_tap=status_rf;\n assign start_event=rf_resetn && out_valid && !streaming;\n assign complete_event=rf_resetn && expect_idle && !out_valid && cp_finished && !sticky_fault;\n always @(posedge rf_clk) begin\n  if (!rf_resetn)')]
    for old,new in replacements:
        if candidate.count(old)!=1:raise ValueError('reference event tap shape changed')
        candidate=candidate.replace(old,new)
    root=Path(root);root.mkdir(parents=True,exist_ok=False);output=root/'isac_p3_event_tap.sv'
    atomic_bytes(output,candidate.encode())
    atomic_bytes(root/'EVENT_TAP.patch',''.join(difflib.unified_diff(original.splitlines(True),candidate.splitlines(True),fromfile=str(SOURCE),tofile=str(output))).encode())
    atomic_json(root/'SOURCE_BINDING.json',dict(source=descriptor(SOURCE),candidate=descriptor(output),scope='only module/ports/combinational event taps changed; original sequential logic retained',hardware_accessed=False,rf_operations=0))
    return output
