from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from helix_monitor.qt_runtime import QtRuntimeError, validate_qt_platform


@unittest.skipUnless(sys.platform.startswith("linux"), "Linux Qt platform checks")
class QtRuntimeTests(unittest.TestCase):
    def test_xcb_missing_cursor_library_fails_before_qt(self):
        environment = {"DISPLAY": ":1", "QT_QPA_PLATFORM": "xcb"}
        with patch.dict(os.environ, environment, clear=True), \
                patch("helix_monitor.qt_runtime.ctypes.CDLL", side_effect=OSError("missing")):
            with self.assertRaisesRegex(QtRuntimeError, "libxcb-cursor0"):
                validate_qt_platform()

    def test_offscreen_does_not_require_xcb_cursor(self):
        with patch.dict(os.environ, {"QT_QPA_PLATFORM": "offscreen"}, clear=True), \
                patch("helix_monitor.qt_runtime.ctypes.CDLL") as load:
            validate_qt_platform()
        load.assert_not_called()

    def test_missing_display_has_actionable_headless_message(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(QtRuntimeError, "--headless"):
                validate_qt_platform()
