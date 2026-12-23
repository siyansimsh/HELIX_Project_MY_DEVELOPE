"""Two-TB fixture JPEGs for Q_COMM2 (loopback only). Each mixed30_final fixture is resized to 224x126 (the
--jpeg-tbs 2 capture size, helix_isac.communication.camera.jpeg_capture_profile) and saved at the highest
quality whose size lies in (2544, 5088] bytes, i.e. exactly 2 QPSK TBs. Sources are read, not changed.
Output: runs/Q_COMM2_fixtures/NNN.jpg and FIXTURES.json."""
import hashlib
import io
import json
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / 'demo_prep_002/mixed30_final/fixtures'
OUT = HERE.parent / 'runs/Q_COMM2_fixtures'
PER_TB = 2544
OUT.mkdir(parents=True, exist_ok=False)
rows = []
for f in sorted(SRC.glob('*.jpg')):
    img = Image.open(f).convert('RGB').resize((224, 126), Image.BICUBIC)
    for q in range(95, 4, -1):
        b = io.BytesIO(); img.save(b, 'JPEG', quality=q); data = b.getvalue()
        if PER_TB < len(data) <= 2 * PER_TB:
            break
    else:
        raise SystemExit(f'no quality gives a two-TB JPEG for {f.name}')
    (OUT / f.name).write_bytes(data)
    rows.append(dict(name=f.name, source_sha256=hashlib.sha256(f.read_bytes()).hexdigest(), quality=q,
                     bytes=len(data), tbs=-(-len(data) // PER_TB), sha256=hashlib.sha256(data).hexdigest()))
(OUT / 'FIXTURES.json').write_text(json.dumps(dict(bytes_per_tb=PER_TB, size=[224, 126], fixtures=rows), indent=2))
print(len(rows), min(r['bytes'] for r in rows), max(r['bytes'] for r in rows), {r['tbs'] for r in rows})
