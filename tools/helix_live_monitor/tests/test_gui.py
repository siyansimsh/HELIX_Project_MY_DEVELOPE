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

    def test_light_theme_covers_controls_plots_and_colorbars(self):
        from pyqtgraph.Qt import QtGui
        from helix_monitor import theme
        palette = self.window.telemetry.palette()
        self.assertEqual(palette.color(QtGui.QPalette.ColorRole.Base).name(), theme.PAPER)
        self.assertEqual(palette.color(QtGui.QPalette.ColorRole.Text).name(), theme.INK)
        for plot in [*self.window.plots.values(), self.window.magnitude_plot,
                     self.window.scatter_plot, self.window.cfr_magnitude_plot, self.window.phase_plot]:
            self.assertEqual(plot.getViewBox().background.brush().color().name(), theme.PAPER)
            self.assertEqual(plot.getAxis("left").textPen().color().name(), theme.INK)
        for bar in (self.window.grid_bar, self.window.waterfall_bar):
            self.assertEqual(bar.axis.textPen().color().name(), theme.INK)

    def test_waterfall_restores_original_order_axis_and_autoscale(self):
        from helix_monitor.render_data import waterfall
        snapshots = [synthetic_snapshot(0, 1),
                     Snapshot("missing", 1, "OFFLINE REPLAY", "partial"),
                     synthetic_snapshot(2, 1)]
        for snap in snapshots:
            self.ring.publish(snap)
        self.window.update_view()
        expected, indices = waterfall(snapshots)
        np.testing.assert_array_equal(self.window.waterfall_image.image, expected)
        plot = self.window.plots[self.window.waterfall_image]
        self.assertFalse(plot.getViewBox().state["yInverted"])
        self.assertTrue(plot.getViewBox().state["autoRange"][1])
        self.assertTrue(plot.getViewBox().state["mouseEnabled"][1])
        self.assertEqual(plot.getAxis("left").labelText, "History row / packet index")
        self.assertEqual(plot.getAxis("left")._tickLevels[0], [(i, str(v)) for i,v in enumerate(indices)])
        self.assertEqual(self.window.waterfall_bar.getAxis("left").labelText, "Magnitude")
        self.assertFalse(hasattr(self.window, "waterfall_caption"))
        self.window.history_offset.setValue(2)
        self.window.update_view()
        np.testing.assert_array_equal(self.window.waterfall_image.image, expected[:1])

    def test_telemetry_groups_bullets_and_explicit_crc_only(self):
        from helix_monitor.telemetry_view import telemetry_html
        values = {"lifecycle_state": "COMPLETE", "cb_crc_pass": [True, False, True],
                  "tb_crc_pass": None, "ber": None, "payload_integrity": None,
                  "received_bytes": 97440, "raw_sha256": "a" * 64,
                  "unfamiliar_field": "<img src='/tmp/must-not-load'> & text"}
        html = telemetry_html(values, ("<error>",))
        self.window.telemetry.setHtml(html)
        text = self.window.telemetry.toPlainText()
        for title in ("Status", "Decode", "Transport", "Reading notes", "Additional recorded fields"):
            self.assertIn(title, text)
        self.assertIn("• CB CRC: 2/3 PASS [PASS, FAIL, PASS]", text)
        self.assertIn("• TB CRC: N/A", text)
        self.assertIn("• BER: N/A", text)
        self.assertIn("• Payload integrity: N/A", text)
        self.assertIn("• Received bytes: 97440", text)
        self.assertNotIn("a" * 64, text)
        self.assertNotIn("<error>", text)
        self.assertNotIn("Artifact identities", text)
        self.assertNotIn("Errors", text)
        self.assertNotIn("<img", html)
        self.assertIn("&lt;img", html)
        self.assertEqual(text.count("• unfamiliar_field:"), 1)
        self.assertTrue(self.window.telemetry.isReadOnly())
        self.assertFalse(self.window.telemetry.openExternalLinks())
        self.assertFalse(self.window.telemetry.openLinks())

    def test_telemetry_all_fields_once_and_no_mutation(self):
        from copy import deepcopy
        from helix_monitor.telemetry_view import GROUPS, HIDDEN_FIELDS, telemetry_html
        keys = [key for _, fields in GROUPS for key, _ in fields]
        self.assertEqual(len(keys), len(set(keys)))
        values = {key: f"sentinel-{index:03d}!" for index,key in enumerate(keys)}
        values['future_field'] = "unmapped-sentinel!"
        for index, key in enumerate(sorted(HIDDEN_FIELDS)):
            values[key] = f"hidden-{index:03d}!"
        original = deepcopy(values)
        self.assertEqual([title for title, _ in GROUPS],
                         ["Status", "Decode", "Transport", "Signal", "RF & PHY", "Source & timing"])
        self.window.telemetry.setHtml(telemetry_html(values, ()))
        text = self.window.telemetry.toPlainText()
        for key, value in values.items():
            self.assertEqual(text.count(value), 0 if key in HIDDEN_FIELDS else 1)
        self.assertEqual(values, original)

    def test_telemetry_wraps_long_values_and_keeps_scroll_on_refresh(self):
        snap = replace(synthetic_snapshot(0, 1), telemetry={"raw_sha256": "a" * 64,
            **{f"field_{n}": "very/long/" * 16 for n in range(60)}})
        self.ring.publish(snap)
        self.window.show()
        self.window.update_view()
        self.app.processEvents()
        bar = self.window.telemetry.verticalScrollBar()
        self.assertGreater(bar.maximum(), 100)
        bar.setValue(100)
        self.window.invalidate()
        self.window.update_view()
        self.assertEqual(bar.value(), 100)
        self.assertEqual(self.window.telemetry.horizontalScrollBar().maximum(), 0)

    def test_waiting_partial_and_no_data_readable_without_stale_plots(self):
        self.assertIn("WAITING", self.window.telemetry.toPlainText())
        for state in ("PARTIAL", "NO DATA"):
            self.window.ring = self.ring = SnapshotRing(4)
            self.window.invalidate()
            self.ring.publish(synthetic_snapshot(0, 1))
            self.window.update_view()
            self.ring.publish(Snapshot("fixture", 1, "OFFLINE REPLAY", state,
                                       telemetry={"lifecycle_state": state, "ber": None}))
            self.window.update_view()
            self.assertIn(state, self.window.banner.text())
            self.assertIn(f"• Capture state: {state}", self.window.telemetry.toPlainText())
            self.assertIn("• BER: N/A", self.window.telemetry.toPlainText())
            self.assertIsNone(self.window.waterfall_image.image)
            self.assertFalse(self.window.failed)
