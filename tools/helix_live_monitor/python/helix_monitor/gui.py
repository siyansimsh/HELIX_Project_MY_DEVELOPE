"""Qt presentation only: no source-file reads and no receive operations."""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtGui, QtWidgets

from .model import EVIDENCE_BOUNDARY, SnapshotRing
from .render_data import cfr_view, constellation, grid_magnitude, waterfall
from .sources import Producer
from . import theme
from .rx8_view import RX8View, telemetry_html as rx8_telemetry_html


from .telemetry_view import display, telemetry_html


class MonitorWindow(QtWidgets.QMainWindow):
    def __init__(self, ring: SnapshotRing, producer: Producer, fps: float,
                 output: Path, exit_on_complete: bool, screenshot: bool):
        super().__init__()
        self.ring, self.producer, self.output = ring, producer, output
        self.exit_on_complete, self.screenshot = exit_on_complete, screenshot
        self.last_revision = -1
        self.failed = False
        self.setWindowTitle("HELIX Live RX Monitor — Host boundary")
        self.resize(1560, 980)
        theme.apply_light_theme()
        self.setStyleSheet(theme.WINDOW_STYLE)
        body = QtWidgets.QWidget()
        self.setCentralWidget(body)
        layout = QtWidgets.QVBoxLayout(body)
        self.banner = QtWidgets.QLabel("WAITING — waiting for file producer")
        self.banner.setStyleSheet(theme.banner_style("WAITING"))
        layout.addWidget(self.banner)
        self.source_label = QtWidgets.QLabel()
        self.source_label.setWordWrap(True)
        layout.addWidget(self.source_label)
        controls = QtWidgets.QHBoxLayout()
        self.history_offset = QtWidgets.QSpinBox()
        self.history_offset.setRange(0, ring.capacity - 1)
        self.history_offset.setPrefix("History offset (0=latest): ")
        self.symbol = QtWidgets.QSpinBox()
        self.symbol.setRange(0, 13)
        self.symbol.setPrefix("OFDM symbol: ")
        self.average = QtWidgets.QCheckBox("Grid magnitude: mean across symbols")
        self.average.setChecked(True)
        self.unwrap = QtWidgets.QCheckBox("Unwrap CFR phase")
        self.waterfall_type = QtWidgets.QComboBox()
        self.waterfall_type.addItems(["Frequency waterfall", "CFR waterfall"])
        for control in [self.history_offset, self.symbol, self.average, self.unwrap, self.waterfall_type]:
            controls.addWidget(control)
        layout.addLayout(controls)
        for control in (self.history_offset, self.symbol):
            control.valueChanged.connect(self.invalidate)
        for control in (self.average, self.unwrap):
            control.toggled.connect(self.invalidate)
        self.waterfall_type.currentIndexChanged.connect(self.invalidate)
        split = QtWidgets.QSplitter()
        layout.addWidget(split, 1)
        graphics = self.graphics = pg.GraphicsLayoutWidget()
        graphics.ci.layout.setSpacing(12)
        self.view_stack = QtWidgets.QStackedWidget()
        self.view_stack.addWidget(graphics)
        self.rx8_view = RX8View()
        self.view_stack.addWidget(self.rx8_view)
        split.addWidget(self.view_stack)
        self.plots = {}
        self.grid_image, self.grid_bar = self.image_panel(graphics, "Frequency grid |X[k,l]|", 0, 0, "OFDM symbol index")
        self.magnitude_plot = graphics.addPlot(row=0, col=1, title="Grid magnitude |X[k]|")
        self.magnitude_plot.setLabel("bottom", "Subcarrier index")
        self.magnitude_plot.setLabel("left", "Normalized grid magnitude")
        self.magnitude_curve = self.magnitude_plot.plot(pen=pg.mkPen(theme.BLUE, width=1.2))
        self.scatter_plot = graphics.addPlot(row=1, col=0, title="Constellation — N/A")
        self.scatter_plot.setLabel("bottom", "I")
        self.scatter_plot.setLabel("left", "Q")
        self.scatter_plot.setAspectLocked(True)
        self.scatter = self.scatter_plot.plot(pen=None, symbol="o", symbolSize=3,
                                             symbolPen=None, symbolBrush=theme.TEAL)
        self.cfr_magnitude_plot = graphics.addPlot(row=1, col=1, title="CFR magnitude — N/A")
        self.cfr_magnitude_plot.setLabel("bottom", "Subcarrier index")
        self.cfr_magnitude_curve = self.cfr_magnitude_plot.plot(pen=pg.mkPen(theme.AMBER, width=1.2))
        self.phase_plot = graphics.addPlot(row=2, col=0, title="CFR phase — N/A")
        self.phase_plot.setLabel("bottom", "Subcarrier index")
        self.phase_plot.setLabel("left", "Phase", units="rad")
        self.phase_curve = self.phase_plot.plot(pen=pg.mkPen(theme.PURPLE, width=1.2))
        self.waterfall_image, self.waterfall_bar = self.image_panel(
            graphics, "Waterfall — N/A", 2, 1, "History row / packet index")
        for plot in self.plots.values():
            theme.style_plot(plot)
        for plot in (self.magnitude_plot, self.scatter_plot, self.cfr_magnitude_plot, self.phase_plot):
            theme.style_plot(plot, grid=True)
        self.telemetry = QtWidgets.QTextBrowser()
        self.telemetry.setOpenLinks(False)
        self.telemetry.setOpenExternalLinks(False)
        self.telemetry.setWordWrapMode(QtGui.QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.telemetry.document().setDocumentMargin(10)
        self.telemetry.setReadOnly(True)
        self.telemetry.setMinimumWidth(350)
        self.telemetry.setHtml(telemetry_html({"lifecycle_state": "WAITING"}, ()))
        split.addWidget(self.telemetry)
        split.setSizes([1140, 420])
        boundary = QtWidgets.QLabel(EVIDENCE_BOUNDARY)
        boundary.setWordWrap(True)
        boundary.setStyleSheet(f"color: {theme.MUTED}; padding: 6px")
        layout.addWidget(boundary)
        self.timer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.update_view)
        self.timer.start(max(1, round(1000 / fps)))
        self.statusBar().showMessage("Display timer only; existing HELIX capture runs independently")

    def image_panel(self, graphics: pg.GraphicsLayoutWidget, title: str,
                    row: int, column: int, ylabel: str):
        plot = graphics.addPlot(row=row, col=column, title=title)
        plot.setLabel("bottom", "Subcarrier index")
        plot.setLabel("left", ylabel)
        item = pg.ImageItem(axisOrder="row-major")
        plot.addItem(item)
        color_map = pg.colormap.get("viridis")
        bar = pg.ColorBarItem(values=(0, 1), colorMap=color_map, interactive=False, label="Magnitude")
        bar.setImageItem(item, insert_in=plot)
        theme.style_axis(bar.axis)
        theme.style_axis(bar.getAxis("left"))
        self.plots[item] = plot
        return item, bar

    def invalidate(self, *_: object) -> None:
        self.last_revision = -1

    def set_image(self, image: pg.ImageItem, bar: pg.ColorBarItem,
                  values: np.ndarray | None) -> None:
        if values is None:
            image.clear()
            return
        finite_values = values[np.isfinite(values)]
        high = float(np.max(finite_values)) if finite_values.size else 1.0
        levels = (0.0, max(high, 1e-9))
        image.setImage(np.ascontiguousarray(values, dtype=np.float32), autoLevels=False, levels=levels)
        image.setRect(QtCore.QRectF(-0.5, -0.5, values.shape[1], values.shape[0]))
        bar.setLevels(levels)

    def update_view(self) -> None:
        try:
            revision, history, evictions = self.ring.read()
            if history and revision != self.last_revision:
                self.last_revision = revision
                offset = min(self.history_offset.value(), len(history) - 1)
                selected = len(history) - 1 - offset
                snapshot = history[selected]
                lifecycle_state = snapshot.telemetry.get("lifecycle_state")
                if lifecycle_state is None:
                    lifecycle_state = ("COMPLETE" if snapshot.grid is not None else "NO DATA"
                                       if snapshot.state.startswith("timeout") else "PARTIAL"
                                       if snapshot.errors else "WAITING")
                processing_stage = snapshot.telemetry.get("processing_stage")
                if processing_stage is None:
                    processing_stage = ("RAW GRID" if snapshot.grid is not None else
                                        "ARTIFACT ERROR" if snapshot.errors else "TRANSPORT")
                lifecycle_label = "NO DATA / NO RX DATA" if lifecycle_state == "NO DATA" else lifecycle_state
                self.banner.setText(
                    ("HISTORY / STALE  |  " if offset else "") + f"{snapshot.mode}  |  {lifecycle_label}  |  {processing_stage}  |  "
                    f"{snapshot.state}  |  Packet {display(snapshot.index)}")
                self.banner.setStyleSheet(theme.banner_style(lifecycle_state))
                is_rx8 = snapshot.telemetry.get("rx_split") == "SPLIT8"
                self.view_stack.setCurrentIndex(1 if is_rx8 else 0)
                for control in (self.symbol, self.average, self.unwrap, self.waterfall_type):
                    control.setVisible(not is_rx8)
                if is_rx8:
                    self.source_label.setText(f"Run: {snapshot.telemetry.get('run_id', 'N/A')} | Saved RX8 replay | Independent captured window")
                    self.rx8_view.render(snapshot)
                    scroll = self.telemetry.verticalScrollBar().value()
                    self.telemetry.setHtml(rx8_telemetry_html(snapshot))
                    self.telemetry.verticalScrollBar().setValue(scroll)
                else:
                    self.source_label.setText(f"Source: {snapshot.source}\nCFR: {snapshot.cfr_kind}")
                    self.set_image(self.grid_image, self.grid_bar, np.abs(snapshot.grid).T if snapshot.grid is not None else None)
                    self.plots[self.grid_image].setTitle("RX7.2x frequency grid magnitude" if snapshot.grid is not None else "Frequency grid — N/A")
                    mag = grid_magnitude(snapshot, None if self.average.isChecked() else self.symbol.value())
                    self.magnitude_curve.setData([] if mag is None else mag)
                    self.magnitude_plot.setTitle("Grid magnitude — mean |X| across symbols" if self.average.isChecked() else f"Grid magnitude — symbol {self.symbol.value()}")
                    points = constellation(snapshot)
                    self.scatter.setData(points.real, points.imag)
                    self.scatter_plot.setTitle(snapshot.constellation_stage if points.size else "Constellation — N/A")
                    channel = cfr_view(snapshot, self.symbol.value())
                    self.cfr_magnitude_curve.setData([] if channel is None else np.abs(channel))
                    self.cfr_magnitude_plot.setTitle(f"CFR magnitude — symbol {self.symbol.value()}" if channel is not None else "CFR magnitude — N/A")
                    self.cfr_magnitude_plot.setLabel("left", "Producer counts" if snapshot.cfr_kind.startswith("Exported") else "Normalized |H|")
                    phase = np.angle(channel) if channel is not None else np.array([])
                    if self.unwrap.isChecked():
                        phase = np.unwrap(phase)
                    self.phase_curve.setData(phase)
                    self.phase_plot.setTitle("CFR phase — " + ("unwrap" if self.unwrap.isChecked() else "raw angle") if channel is not None else "CFR phase — N/A")
                    rows, indices = waterfall(history[:selected + 1], self.waterfall_type.currentIndex() == 1)
                    self.set_image(self.waterfall_image, self.waterfall_bar, rows)
                    self.plots[self.waterfall_image].setTitle(self.waterfall_type.currentText() + (" — mean magnitude" if rows is not None else " — N/A"))
                    step = max(1, len(indices) // 8)
                    self.plots[self.waterfall_image].getAxis("left").setTicks([[(i, display(indices[i])) for i in range(0, len(indices), step)]])
                    all_values = {"latest_packet_index": history[-1].index,
                                  "displayed_packet_index": snapshot.index,
                                  "monitor_observed_utc": snapshot.observed_utc, **snapshot.telemetry}
                    values = all_values
                    prior_stamps = [s.telemetry.get("last_data_monotonic_ns") for s in history[:selected + 1]]
                    prior_stamps = [stamp for stamp in prior_stamps if stamp is not None]
                    values["last_data_stamp_in_retained_history_ns"] = prior_stamps[-1] if prior_stamps else None
                    scroll = self.telemetry.verticalScrollBar().value()
                    self.telemetry.setHtml(telemetry_html(values, snapshot.errors))
                    self.telemetry.verticalScrollBar().setValue(scroll)
                self.statusBar().showMessage(f"History {len(history)}/{self.ring.capacity}; evicted display snapshots {evictions}; observed revisions {revision}")
            if self.producer.error:
                raise RuntimeError(self.producer.error)
            if self.producer.finished.is_set() and (self.exit_on_complete or self.producer.stop_event.is_set()):
                self.timer.stop()
                QtCore.QTimer.singleShot(100, self.finish_display)
        except Exception:
            self.failed = True
            self.timer.stop()
            logging.exception("GUI rendering failed")
            self.banner.setStyleSheet(theme.banner_style("ERROR"))
            self.banner.setText("MONITOR ERROR — see monitor.log; existing capture is independent")
            if self.exit_on_complete:
                QtCore.QTimer.singleShot(0, self.close)

    def finish_display(self) -> None:
        if self.screenshot:
            if not self.grab().save(str(self.output / "screenshot.png")):
                self.failed = True
                logging.error("Could not save screenshot")
        self.close()

    def closeEvent(self, event) -> None:
        self.timer.stop()
        self.producer.stop_event.set()
        super().closeEvent(event)


def run_gui(ring: SnapshotRing, producer: Producer, fps: float, output: Path,
            exit_on_complete: bool, screenshot: bool) -> int:
    app = pg.mkQApp("HELIX Live RX Monitor")
    window = MonitorWindow(ring, producer, fps, output, exit_on_complete, screenshot)
    window.show()
    producer.start()
    app.exec()
    return int(window.failed)
