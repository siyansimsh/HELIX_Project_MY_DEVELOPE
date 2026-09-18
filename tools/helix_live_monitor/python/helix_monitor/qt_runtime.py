"""Fail safely before Qt can abort the process while loading a platform plugin."""
from __future__ import annotations

import ctypes
import os
import sys


class QtRuntimeError(RuntimeError):
    """The selected Qt platform cannot start with the current Host libraries."""


def validate_qt_platform() -> None:
    """Check the Linux display and the Qt 6 xcb cursor prerequisite.

    Qt loads platform plugins in native code while QApplication starts. A
    missing dependency calls abort(), so Python exception handling is too late.
    This check intentionally runs before importing the monitor GUI.
    """
    if not sys.platform.startswith("linux"):
        return

    selected = os.environ.get("QT_QPA_PLATFORM", "").split(":", 1)[0].lower()
    if not selected and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise QtRuntimeError(
            "No graphical display is available. Run from a desktop session, "
            "use --headless, or set QT_QPA_PLATFORM=offscreen for finite "
            "non-interactive rendering."
        )

    # The project venv uses Qt >=6.5. Its xcb plugin requires this library.
    # Other explicitly selected platforms (offscreen, wayland, minimal, ...)
    # must not be rejected for an xcb-only prerequisite.
    if selected not in ("", "xcb"):
        return
    try:
        ctypes.CDLL("libxcb-cursor.so.0")
    except OSError as exc:
        raise QtRuntimeError(
            "Qt's xcb platform cannot start because libxcb-cursor.so.0 is "
            "missing. On this Ubuntu Host, install it explicitly with:\n"
            "  sudo apt-get install libxcb-cursor0\n"
            "No package was installed by HELIX Live RX Monitor. Headless "
            "parsing remains available with --headless."
        ) from exc
