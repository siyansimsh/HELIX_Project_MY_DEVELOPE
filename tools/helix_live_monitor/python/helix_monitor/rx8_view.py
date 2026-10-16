"""RX8 presentation only. All numeric analysis comes from the file worker."""
from __future__ import annotations

from html import escape
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtWidgets

from . import theme


def value(item):
    return "N/A" if item is None else escape(str(item))


def telemetry_html(snapshot):
    t = snapshot.telemetry
    metrics, markers = t.get("metrics") or {}, t.get("markers") or {}
    groups = [
        ("Capture", [("Run ID", t.get("run_id")), ("Mode", snapshot.mode),
                     ("State", t.get("lifecycle_state")), ("Result", snapshot.state),
                     ("Bytes / datagrams", f"{value(t.get('received_bytes'))} / {value(t.get('datagram_count'))}"),
                     ("Complex samples", metrics.get("complex_samples")), ("Raw SHA-256", t.get("raw_sha256"))]),
        ("Signal — digital Q15", [("Sample rate (Hz)", t.get("sample_rate_hz")),
                     ("Rate provenance", t.get("sample_rate_basis")),
                     ("RMS (FS)", metrics.get("rms_full_scale")),
                     ("Mean power (FS²)", metrics.get("mean_power_full_scale")),
                     ("Mean power (digital dBFS)", metrics.get("mean_power_dbfs")),
                     ("Peak magnitude (FS)", metrics.get("peak_magnitude_full_scale")),
                     ("Zero complex ratio", metrics.get("zero_complex_sample_ratio")),
                     ("Saturated int16 words", metrics.get("saturation_int16_count")),
                     ("Near full-scale int16 words", metrics.get("near_full_scale_int16_count")),
                     ("Marker I0 paired-beat indices", markers.get("paired_beat_indices_I0")),
                     ("Marker I1 paired-beat indices", markers.get("paired_beat_indices_I1")),
                     ("Marker policy", t.get("marker_numeric_policy"))]),
        ("Spectrum", [("Input samples / FFT length", f"{value(t.get('fft_samples'))} / {value(t.get('fft_length'))}"),
                     ("Window", t.get("fft_window")), ("Units", t.get("spectrum_units")),
                     ("Normalization", t.get("spectrum_normalization"))]),
        ("Source & timing", [("Capture finished (recorded local)", t.get("capture_finished_local")),
                     ("Capture time basis", t.get("capture_time_basis")),
                     ("First RX PCAP arrival (Unix ns)", t.get("capture_first_RX_pcap_unix_ns")),
                     ("Last RX PCAP arrival (Unix ns)", t.get("capture_last_RX_pcap_unix_ns")),
                     ("GUI source read (UTC)", snapshot.observed_utc),
                     ("Source evidence", t.get("evidence_kind")),
                     ("New RF transactions", 0)])]
    sections = [f"<h3>{title}</h3>" + "".join(f"<p>• {name}: {value(item)}</p>" for name, item in rows)
                for title, rows in groups]
    sections.append("<h3>Reading notes</h3><p>Numeric I retains marker bit0. Pre-FFT scatter is not an equalized constellation. "
                    "Each window is isolated; no continuous ADC timeline. Capture PASS does not establish waveform correctness. "
                    "No TB decoder / CRC / BER in RX8 view.</p>")
    if snapshot.errors:
        sections.append("<h3>Evidence errors</h3>" + "".join(f"<p>{escape(e)}</p>" for e in snapshot.errors))
    return "".join(sections)


class RX8View(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.snapshot = None
        layout = QtWidgets.QVBoxLayout(self)
        controls = QtWidgets.QHBoxLayout()
        self.time_units = QtWidgets.QComboBox()
        self.time_units.addItems(["Time: samples", "Time: µs"])
        self.frequency_units = QtWidgets.QComboBox()
        self.frequency_units.addItems(["Frequency: cycles/sample", "Frequency: MHz"])
        controls.addWidget(self.time_units)
        controls.addWidget(self.frequency_units)
        self.note = QtWidgets.QLabel("Numeric I retains marker bit0; independent captured window")
        self.note.setWordWrap(True)
        controls.addWidget(self.note, 1)
        layout.addLayout(controls)
        self.graphics = pg.GraphicsLayoutWidget()
        layout.addWidget(self.graphics, 1)
        self.full = self.graphics.addPlot(row=0, col=0, title="RX8 I/Q — full captured window")
        self.zoom = self.graphics.addPlot(row=0, col=1, title="RX8 I/Q — first 256 samples")
        self.scatter_plot = self.graphics.addPlot(row=1, col=0, title="RX8 raw pre-FFT I–Q")
        self.spectrum_plot = self.graphics.addPlot(row=1, col=1, title="Relative spectrum")
        self.curves = []
        for plot in (self.full, self.zoom):
            plot.addLegend(labelTextColor=theme.INK, brush=pg.mkBrush(255, 255, 255, 220), pen=theme.BORDER)
            plot.setLabel("left", "Amplitude (Q15 full scale)")
            self.curves.append((plot.plot(pen=pg.mkPen(theme.BLUE, width=1), name="I"),
                                plot.plot(pen=pg.mkPen("#c45a32", width=1), name="Q")))
        self.scatter_plot.setAspectLocked(True)
        self.scatter_plot.setLabel("bottom", "I / 32768")
        self.scatter_plot.setLabel("left", "Q / 32768")
        self.scatter = self.scatter_plot.plot(pen=None, symbol="o", symbolSize=2,
                                              symbolPen=None, symbolBrush=pg.mkBrush(3, 105, 161, 65))
        self.spectrum = self.spectrum_plot.plot(pen=pg.mkPen(theme.BLUE, width=1))
        self.spectrum_plot.setLabel("left", "Relative dB (peak FFT bin = 0)")
        for plot in (self.full, self.zoom, self.scatter_plot, self.spectrum_plot):
            theme.style_plot(plot, grid=True)
        for control in (self.time_units, self.frequency_units):
            control.currentIndexChanged.connect(self.refresh)

    def refresh(self, *_):
        if self.snapshot is not None:
            self.render(self.snapshot)

    def render(self, snapshot):
        self.snapshot = snapshot
        window = snapshot.rx8
        rate = snapshot.telemetry.get("sample_rate_hz")
        for combo in (self.time_units, self.frequency_units):
            combo.blockSignals(True)
            combo.model().item(1).setEnabled(rate is not None)
            if rate is None:
                combo.setCurrentIndex(0)
            combo.blockSignals(False)
        self.full.setLabel("bottom", "Time within capture (µs)" if self.time_units.currentIndex() else "Sample index within capture")
        self.zoom.setLabel("bottom", "Time within capture (µs)" if self.time_units.currentIndex() else "Sample index within capture")
        self.spectrum_plot.setLabel("bottom", "Baseband frequency (MHz)" if self.frequency_units.currentIndex() else "Normalized frequency (cycles/sample)")
        if window is None:
            for pair in self.curves:
                for curve in pair:
                    curve.setData([], [])
            self.scatter.setData([], [])
            self.spectrum.setData([], [])
            self.note.setText("No complete current RX8 window — I/Q and metrics N/A")
            self.spectrum_plot.setTitle("Relative spectrum — N/A")
            self.scatter_plot.setTitle("RX8 raw pre-FFT I–Q — N/A")
            return
        iq = window.iq
        x = np.arange(iq.size, dtype=float)
        if self.time_units.currentIndex():
            x *= 1e6 / rate
        for size, pair in zip((iq.size, min(256, iq.size)), self.curves):
            pair[0].setData(x[:size], iq.real[:size])
            pair[1].setData(x[:size], iq.imag[:size])
        step = max(1, int(np.ceil(iq.size / 12000)))
        points = iq[::step]  # display selection only; never used for statistics/FFT
        self.scatter.setData(points.real, points.imag)
        self.scatter_plot.setTitle(f"Raw pre-FFT I–Q | display {points.size}/{iq.size}")
        spectrum = snapshot.rx8_spectrum
        if spectrum is None:
            self.spectrum.setData([], [])
            self.spectrum_plot.setTitle("Relative spectrum — N/A (zero reference amplitude)")
        else:
            f = np.fft.fftshift(np.fft.fftfreq(spectrum.size))
            if self.frequency_units.currentIndex():
                f *= rate / 1e6
            self.spectrum.setData(f, spectrum)
            self.spectrum_plot.setTitle(f"First {spectrum.size} samples | Hann | FFT {spectrum.size}")
        self.note.setText("Numeric I retains marker bit0. Statistics/FFT use full-rate data; scatter selection is display only.")
