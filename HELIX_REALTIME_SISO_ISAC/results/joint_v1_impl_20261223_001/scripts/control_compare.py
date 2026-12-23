"""Compare demo_prep_005/native_control (native_a2's recorded build steps replayed today) with ota_demo_001/native_a2.
Sections are compared after objcopy removes .comment (compiler version string) in scratch copies; .note.gnu.build-id
is listed separately. Output: CONTROL_COMPARE.json next to this script's parent."""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path
OUT = Path(__file__).resolve().parents[1]
R = OUT.parent
BASE = R / 'ota_demo_001/native_a2/p3_continuous_session'
CTRL = R / 'demo_prep_005/native_control/p3_continuous_session'
JOINT = R / 'demo_prep_005/native_joint/p3_continuous_session'
SCRATCH = Path(sys.argv[1])


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sections(binary, tag):
    stripped = SCRATCH / (tag + '.nocomment')
    subprocess.run(['objcopy', '--remove-section', '.comment', str(binary), str(stripped)], check=True)
    names = [l.split(']')[1].split()[0] for l in subprocess.run(['readelf', '-SW', str(stripped)], capture_output=True,
             text=True, check=True).stdout.splitlines() if l.strip().startswith('[') and l.split(']')[1].split()]
    out = {}
    for n in names:
        if n in ('NULL',) or n.startswith('['):
            continue
        dump = SCRATCH / f'{tag}{n.replace("/", "_")}.bin'
        r = subprocess.run(['objcopy', '-O', 'binary', '--only-section', n, str(stripped), str(dump)], capture_output=True)
        if r.returncode == 0 and dump.exists():
            out[n] = sha(dump)
    comment = subprocess.run(['readelf', '-p', '.comment', str(binary)], capture_output=True, text=True).stdout
    return out, [l.split(']', 1)[1].strip() for l in comment.splitlines() if ']' in l]


b, bc = sections(BASE, 'base')
c, cc = sections(CTRL, 'control')
diff = sorted(k for k in set(b) | set(c) if b.get(k) != c.get(k))
res = dict(base=dict(path=str(BASE), sha256=sha(BASE), comment=bc), control=dict(path=str(CTRL), sha256=sha(CTRL), comment=cc),
           joint=dict(path=str(JOINT), sha256=sha(JOINT)), sections_compared=len(set(b) | set(c)),
           differing_sections=diff, text_sha256=dict(base=b.get('.text'), control=c.get('.text')),
           verdict='SAME_CODE_EXCEPT_BUILD_ID' if diff == ['.note.gnu.build-id'] else 'DIFFERENT')
(OUT / 'CONTROL_COMPARE.json').write_text(json.dumps(res, indent=2))
print(res['verdict'], diff, bc, cc)
