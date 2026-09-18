"""Optional real Qt rendering checks; core parser suite does not require Qt."""
from __future__ import annotations

import importlib.util
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from helix_monitor.model import Snapshot, SnapshotRing
from helix_monitor.sources import Producer, SyntheticSource, synthetic_snapshot

HAS_QT = bool(importlib.util.find_spec("pyqtgraph"))


@unittest.skipUnless(HAS_QT, "GUI optional dependencies absent; core tests still run")
class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pyqtgraph as pg
        cls.app = pg.mkQApp("HELIX offscreen tests")

    def setUp(self):
        from helix_monitor.gui import MonitorWindow
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / "output", prefix="gui_test_")
        self.ring = SnapshotRing(4)
        self.producer = Producer(SyntheticSource(), self.ring, lambda _: None, 0.01, 1)
        self.window = MonitorWindow(self.ring, self.producer, 20, Path(self.temp.name), False, False)
        self.window.timer.stop()

    def tearDown(self):
        self.window.close()
        self.temp.cleanup()

    def test_panels_history_symbol_phase_waterfall_and_no_data(self):
        for index in range(3):
            self.ring.publish(synthetic_snapshot(index, 1))
        self.window.update_view()
        self.assertIn("SYNTHETIC DATA", self.window.banner.text())
        np.testing.assert_array_equal(self.window.grid_image.image, np.abs(synthetic_snapshot(2, 1).grid).T)
        self.window.average.setChecked(False)
        self.window.symbol.setValue(5)
        self.window.history_offset.setValue(1)
        self.window.unwrap.setChecked(True)
        self.window.waterfall_type.setCurrentIndex(1)
        self.window.update_view()
        expected = synthetic_snapshot(1, 1)
        np.testing.assert_array_equal(self.window.magnitude_curve.getData()[1], np.abs(expected.grid[:, 5]))
        np.testing.assert_allclose(self.window.phase_curve.getData()[1], np.unwrap(np.angle(expected.cfr)))
        self.assertEqual(self.window.waterfall_image.image.shape, (2, 12))
        self.ring.publish(Snapshot(expected.source, 3, "OFFLINE REPLAY", "timeout_no_data",
                                   telemetry={"received_bytes": 0, "expected_bytes": 672,
                                              "datagram_count": 0, "no_rx_data": True}))
        self.window.history_offset.setValue(0)
        self.window.update_view()
        self.assertIn("NO RX DATA", self.window.banner.text())
        self.assertIsNone(self.window.grid_image.image)
        self.assertEqual(len(self.window.scatter.getData()[0] or []), 0)
        self.assertFalse(self.window.failed)

    def test_artifact_error_is_not_receive_timeout(self):
        self.ring.publish(Snapshot("fixture", 0, "OFFLINE REPLAY", "invalid_manifest",
                                   errors=("malformed JSON",)))
        self.window.update_view()
        self.assertIn("ARTIFACT ERROR", self.window.banner.text())
        self.assertNotIn("NO RX DATA", self.window.banner.text())
