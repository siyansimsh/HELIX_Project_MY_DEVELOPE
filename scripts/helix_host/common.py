"""Shared identities, exclusive archives and hardware-free MATLAB invocation."""
from __future__ import annotations
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import uuid

REPO = Path(__file__).resolve().parents[2]
MATLAB = '/usr/local/MATLAB/R2025b/bin/matlab'
SCOPE = 'OFFLINE_ONLY_NOT_RF_VALIDATED'

class ContractError(ValueError):
    def __init__(self, code, detail):
        self.code = code
        super().__init__(f'{code}: {detail}')

def require(condition, code, detail):
    if not condition:
        raise ContractError(code, detail)

def load(path):
    return json.loads(Path(path).read_text(), parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))

def put(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False); f.write('\n')

def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''): h.update(b)
    return h.hexdigest()

def descriptor(path, root=None):
    path = Path(path).resolve()
    return dict(path=str(path.relative_to(root.resolve())) if root else str(path),
                size_bytes=path.stat().st_size, sha256=sha(path))

def checked(root, desc, size=None):
    root = Path(root).resolve(); rel = Path(desc['path'])
    require(not rel.is_absolute() and '..' not in rel.parts, 'ARTIFACT_PATH', rel)
    p = root / rel
    require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root), 'ARTIFACT_PATH', p)
    require(p.stat().st_size == desc['size_bytes'] and (size is None or p.stat().st_size == size), 'ARTIFACT_SIZE', p)
    require(sha(p) == desc['sha256'], 'ARTIFACT_HASH', p)
    return p

def new_root(path=None, kind='run'):
    if path is None:
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
        path = REPO / 'results/manual_host' / f'{stamp}_{kind}_{uuid.uuid4().hex[:8]}'
    path = Path(path).resolve()
    require(not path.exists(), 'REFUSE_OVERWRITE', path)
    path.mkdir(parents=True)
    return path

def matlab(job, root, phase):
    root = Path(root).resolve(); logs = root / 'logs'; logs.mkdir(exist_ok=True)
    job_path = logs / f'{phase}_job.json'
    put(job_path, dict(contract='HELIX_HOST_JOB_V1', **job))
    escape = lambda p: str(p).replace("'", "''")
    expression = f"addpath('{escape(REPO/'matlab')}'); helix_host_backend('{escape(job_path)}');"
    argv = [MATLAB, '-batch', expression]
    env = os.environ.copy(); env['MATLAB_PREFDIR'] = str(root / 'matlab_preferences')
    Path(env['MATLAB_PREFDIR']).mkdir(exist_ok=True)
    put(logs/f'{phase}_command.json', dict(argv=argv, hardware_accessed=False))
    with (logs/f'{phase}.stdout').open('x') as out, (logs/f'{phase}.stderr').open('x') as err:
        process = subprocess.Popen(argv, stdout=out, stderr=err, env=env, cwd=root)
        try:
            code = process.wait()
        except BaseException:
            process.terminate(); process.wait(); raise
    put(logs/f'{phase}_exit.json', dict(pid=process.pid, exit_code=code))
    if code:
        stderr=(logs/f'{phase}.stderr').read_text()
        if 'Golden TX grid quantization mismatch' in stderr:
            raise ContractError('WAVEFORM_CONTRACT_CONFLICT', f'catalog TX text differs from MAT grid under the canonical quantizer; profile rejected; see {logs}')
        raise ContractError('MATLAB_FAILED', f'{phase}; see {logs}')

def seal(path):
    path = Path(path)
    (path.with_name(path.name+'.sha256')).write_text(sha(path)+'\n')

def sealed(path):
    path = Path(path)
    require(sha(path) == path.with_name(path.name+'.sha256').read_text().strip(), 'MANIFEST_HASH', path)
    return load(path)
