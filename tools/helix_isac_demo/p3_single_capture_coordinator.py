"""Hold the canonical P3 board lease across one ISAC acquisition.

The existing P3 ``resource_lease.capture_lease`` owns the lock and passes its
file descriptor to subprocess launchers.  This module only supplies the small
single-frame coordinator entry used by the isolated operator package.
"""
from __future__ import annotations

from contextlib import contextmanager
import subprocess
import sys

from resource_lease import capture_lease, parent_lock


@contextmanager
def board_lease(parent):
    """Acquire before the receive claim and release after source publication."""
    with capture_lease(parent, sys.modules[__name__]) as lock:
        yield lock


def execute(parent, proposal, authority, *, lease):
    """Enter the sealed P3 parent only while its canonical lease is held."""
    if lease is None or lease.closed or getattr(parent, "_capture_owner_lock", None) is not lease:
        raise RuntimeError("ISAC_BOARD_LEASE_REQUIRED")
    with parent_lock(parent.LOCK, lease):
        return parent.execute(proposal, authority)
