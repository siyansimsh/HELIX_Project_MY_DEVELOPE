"""Build the A/B run ID independently of its evidence directory."""
import argparse
import re

parser = argparse.ArgumentParser(description=__doc__)
for field in ('session-id','tag','suffix'):
    parser.add_argument('--'+field, required=True)
args = parser.parse_args()
parts = (args.session_id,args.tag,args.suffix)
if not all(re.fullmatch(r'[A-Za-z0-9_-]+', p) for p in parts):
    parser.error('session-id, tag and suffix must use letters, digits, "_" or "-"')
run_id = '_'.join(parts)
if len(run_id) > 64:
    parser.error('native run ID exceeds 64 ASCII characters')
print(run_id)
