"""Read-only: median / p95 of every stage per session and role."""
import json, sys
from pathlib import Path
import numpy as np
for a in sys.argv[1:]:
    p = Path(a) / 'STAGES.jsonl'
    if not p.is_file(): continue
    rows = [json.loads(l) for l in p.open() if l.strip()]
    print('==', Path(a).name[-45:])
    for role in ('SENSE', 'COMM', 'JOINT'):
        q = [r for r in rows if r.get('role') == role]
        if not q: continue
        keys = [k for k in q[0] if k.endswith('_ms')]
        out = []
        for k in keys:
            v = [r[k] for r in q if isinstance(r.get(k), (int, float))]
            if v: out.append(f"{k[:-3]} {np.median(v):.0f}/{np.percentile(v, 95):.0f}")
        print(f"  {role} n={len(q)}:", '  '.join(out))
