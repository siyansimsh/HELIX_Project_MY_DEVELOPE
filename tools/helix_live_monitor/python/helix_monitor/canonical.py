"""Reuse reviewed repository parsers without their plotting/CLI side effects.

The function bodies are loaded directly from pinned repository source, not
copied or reimplemented. A whitelist excludes top-level matplotlib imports,
environment mutations and CLI. See docs/REPO_AUDIT.md and canonical_sources.json.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import struct
import zlib
from pathlib import Path
from typing import Any

import numpy as np

TOOL_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = TOOL_ROOT.parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class CanonicalReaders:
    def __init__(self) -> None:
        self.provenance = json.loads((TOOL_ROOT / "config/canonical_sources.json").read_text())
        functions: dict[str, Any] = {}
        for spec in self.provenance:
            path = REPO_ROOT / spec["path"]
            source = path.read_bytes()
            if hashlib.sha256(source).hexdigest() != spec["sha256"]:
                raise ValueError(f"Canonical source changed: {path}; review adapter before updating pin")
            tree = ast.parse(source, filename=str(path))
            selected = []
            found = set()
            for node in tree.body:
                if isinstance(node, ast.FunctionDef):
                    names = {node.name}
                elif isinstance(node, ast.Assign):
                    names = {target.id for target in node.targets if isinstance(target, ast.Name)}
                else:
                    continue
                if names & set(spec["definitions"]):
                    selected.append(node)
                    found |= names
            if found != set(spec["definitions"]):
                raise ValueError(f"Canonical reader definitions missing in {path}")
            namespace = {"np": np, "Path": Path, "Any": Any,
                         "math": math, "struct": struct, "zlib": zlib}
            exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), "exec"), namespace)
            functions.update(namespace)
        self._unpack = functions["load_complex_samples"]
        self._mat = functions["load_mat_v5_numeric"]

    def complex_samples(self, path: Path, expected_bytes: int) -> np.ndarray:
        size = path.stat().st_size
        if size != expected_bytes or size % 8:
            raise ValueError(f"{path.name}: {size} bytes, expected exactly {expected_bytes} (8-byte beats)")
        values = self._unpack(path, "SPLIT7_2x", "int16_quad")
        if values.size * 4 != expected_bytes:
            raise ValueError(f"{path.name}: changed while unpacking")
        return values

    def mat(self, path: Path) -> dict[str, np.ndarray]:
        try:
            return self._mat(path)
        except (zlib.error, struct.error, IndexError, OverflowError) as exc:
            raise ValueError(f"Malformed canonical MAT: {exc}") from exc
