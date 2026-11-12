"""Atomic local artifacts and explicit source identity."""
from __future__ import annotations
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time

PROJECT = Path(__file__).resolve().parents[2]
REPO = PROJECT.parent
_atomic_observer = ContextVar('helix_atomic_write_observer', default=None)


@contextmanager
def observe_atomic_writes(observer):
    """Attribute durable write phases to the current controller thread/stage."""
    token = _atomic_observer.set(observer)
    try:
        yield
    finally:
        _atomic_observer.reset(token)


def report_payload_batch(event):
    observer = _atomic_observer.get()
    if observer:
        observer(dict(kind='PAYLOAD_BATCH_V1', **event))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(part)
    return digest.hexdigest()


def descriptor(path: Path) -> dict:
    return dict(path=str(path.resolve()), size_bytes=path.stat().st_size, sha256=sha256(path))


def checked(item: dict, root: Path | None = None, size: int | None = None) -> Path:
    candidate = Path(item['path'])
    if not candidate.is_absolute():
        if root is None:
            raise ValueError('relative descriptor requires explicit root')
        candidate = root / candidate
    path = candidate.resolve(strict=True)
    if root is not None and not path.is_relative_to(root.resolve()):
        raise ValueError('descriptor escapes its root')
    if not path.is_file() or path.stat().st_size != item['size_bytes'] or sha256(path) != item['sha256']:
        raise ValueError(f'identity mismatch: {path}')
    if size is not None and path.stat().st_size != size:
        raise ValueError(f'unexpected size: {path}')
    return path


def atomic_bytes(path: Path, data: bytes, mode: int = 0o600) -> None:
    observer = _atomic_observer.get()
    began = time.monotonic_ns() if observer else None
    phases = {}
    complete = False
    def operation(name, action):
        if observer is None:return action()
        start = time.monotonic_ns()
        try:return action()
        finally:phases[name] = time.monotonic_ns() - start
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            operation('file_fsync_ns', lambda: os.fsync(stream.fileno()))
        operation('replace_ns', lambda: os.replace(temporary, path))
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            operation('directory_fsync_ns', lambda: os.fsync(directory))
        finally:
            os.close(directory)
        complete = True
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
        if observer:
            observer(dict(bytes=len(data),wall_ns=time.monotonic_ns()-began,status='PASS' if complete else 'FAILED',**phases))


def json_bytes(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()


def atomic_json(path: Path, value: dict) -> None:
    atomic_bytes(path, json_bytes(value))


def load(path: Path) -> dict:
    return json.loads(path.read_text())
