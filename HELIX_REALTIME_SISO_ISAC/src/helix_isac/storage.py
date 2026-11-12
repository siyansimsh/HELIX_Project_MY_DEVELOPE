"""Atomic local artifacts and explicit source identity."""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import tempfile

PROJECT = Path(__file__).resolve().parents[2]
REPO = PROJECT.parent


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
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def atomic_json(path: Path, value: dict) -> None:
    atomic_bytes(path, (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode())


def load(path: Path) -> dict:
    return json.loads(path.read_text())
