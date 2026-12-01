"""Independent communication, RF-grid visualization and sensing workers."""
from __future__ import annotations
from collections import deque
from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
import queue
import threading
import time
import numpy as np
from ..capture.replay import SavedObservation
from ..capture.contracts import DASHBOARD_MODES, SAVED_RF
from ..communication.camera import CameraIngress
from ..communication.frames import binding_digest
from ..sensing.sliding_range_doppler import SlidingRangeDoppler
from ..storage import atomic_json
from ..transport.queues import LatestQueue


@dataclass
class Event:
    observation: SavedObservation
    received_ns: int


class Pipeline:
    def __init__(self, root: Path, session_id: str, *, stale_s=3.0, mode=SAVED_RF, sensing_review=None):
        if mode not in DASHBOARD_MODES:
            raise ValueError('pipeline requires an explicit supported Host source kind')
        self.mode = mode
        self.acquisition_mode = None
        self.root, self.session_id, self.stale_ns = root, session_id, int(stale_s * 1e9)
        self.lock = threading.RLock()
        self.stop_event = threading.Event()
        self.queues = {name: LatestQueue(2) for name in ('communication', 'visualization', 'sensing')}
        self.threads = []
        self.camera = CameraIngress(root / 'camera')
        self.started_ns = time.monotonic_ns()
        self.events = deque(maxlen=256)
        self.errors = []
        self.frame = self.rf_view = None
        self.sensing = dict(status='UNQUALIFIED', doppler_hz=None,
                            reasons=['RF slow-time sampling and phase epoch unavailable'])
        self.sensing_review = sensing_review
        self.rd = SlidingRangeDoppler() if sensing_review else None
        self.rd_map = None
        self.rd_updates = 0
        self.rd_updated_ns = None
        self.frame_bytes = None
        self.input_count = self.display_count = 0
        self.unique_inputs = set()
        self.waterfall = deque(maxlen=48)
        self.displayed_clients = set()
        self.display_events = []  # Same explicit 1024-receipt budget as displayed_clients.
        self.last_input_ns = None
        self.runtime_status = None

    def start(self):
        for name in self.queues:
            thread = threading.Thread(target=self._worker, args=(name,), name='isac-' + name, daemon=True)
            self.threads.append(thread)
            thread.start()

    def record(self, name, **fields):
        with self.lock:
            self.events.append(dict(event=name, host_monotonic_ns=time.monotonic_ns(), **fields))

    def ingest(self, observation: SavedObservation):
        if self.stop_event.is_set():
            raise RuntimeError('pipeline stopped')
        if observation.source_kind != self.mode:
            raise ValueError('pipeline source kind mismatch')
        now = time.monotonic_ns()
        with self.lock:
            self.input_count += 1
            self.last_input_ns = now
            upstream = observation.provenance.get('canonical_capture_id',observation.provenance.get('source_capture_id',
                observation.provenance.get('historical_acquisition_id', observation.acquisition_id)))
            self.unique_inputs.add((upstream, observation.raw_sha256))
        event = Event(observation, now)
        for destination in self.queues.values():
            destination.put(event)

    def _worker(self, name):
        while not self.stop_event.is_set():
            try:
                event = self.queues[name].get()
            except queue.Empty:
                continue
            try:
                getattr(self, '_' + name)(event)
            except Exception as exc:
                with self.lock:
                    self.errors.append(dict(worker=name, error=f'{type(exc).__name__}: {exc}'))
                self.stop_event.set()
                self.record('FAULT_STOP', worker=name)

    def _communication(self, event):
        obs = event.observation
        if not obs.crc_pass:
            self.record('CRC_GAP', acquisition_id=obs.acquisition_id, raw_sha256=obs.raw_sha256)
            return
        if obs.jpeg is None:
            self.record(obs.frame_state, acquisition_id=obs.acquisition_id, raw_sha256=obs.raw_sha256)
            return
        if hashlib.sha256(obs.jpeg).hexdigest() != obs.frame_sha256:
            raise ValueError('received JPEG changed after validation')
        with self.lock:
            if self.frame and self.frame['raw_sha256'] == obs.raw_sha256 and self.frame['frame_id'] == obs.frame_id:
                return  # replay loop never fabricates a new received video frame
            self.frame_bytes = obs.jpeg
            sources = list(obs.frame_sources) or [dict(acquisition_id=obs.acquisition_id,
                raw_sha256=obs.raw_sha256, decoded_tb_sha256=obs.tb_sha256)]
            binding = binding_digest(sources)
            self.frame = dict(frame_id=obs.frame_id, jpeg_sha256=obs.frame_sha256,
                              acquisition_id=obs.acquisition_id, raw_sha256=obs.raw_sha256,
                              decoded_tb_sha256=obs.tb_sha256, crc_pass=True, source_kind=obs.source_kind,
                              available_host_ns=time.monotonic_ns(), frame_sources=sources,
                              frame_binding_sha256=binding,
                              camera_capture_unix_ns=str(obs.capture_time_ns) if obs.capture_time_ns else None)
        self.record('RX_FRAME_AVAILABLE', frame_id=obs.frame_id, raw_sha256=obs.raw_sha256)

    def _visualization(self, event):
        obs = event.observation
        # Mean squared resource-grid magnitude, never ADC dBFS or calibrated dBm.
        power = np.mean(np.abs(obs.grid)**2, axis=1)
        bins = power.reshape(290, 6).mean(axis=1)
        spectrum = 10 * np.log10(np.maximum(bins, 1e-24))
        with self.lock:
            self.waterfall.append(spectrum.round(3).tolist())
            self.rf_view = dict(source_kind=obs.source_kind, acquisition_id=obs.acquisition_id,
                raw_sha256=obs.raw_sha256, domain='RX7.2x frequency resource grid, not ADC IQ',
                grid_shape=[1740, 14], packing='LE int16 I0 I1 Q0 Q1 / 1024, column-major',
                frequency_axis='active subcarrier relative to grid center; absolute DC mapping unqualified',
                frequency_mhz=((np.arange(290)*6 + 2.5 - 869.5) * 0.03).round(4).tolist(),
                spectrum_db_relative=spectrum.round(3).tolist(), waterfall=list(self.waterfall),
                cfr_subcarrier=obs.subcarriers.tolist(), cfr_magnitude_db=(20*np.log10(
                    np.maximum(np.abs(obs.cfr), 1e-12))).round(3).tolist(),
                cfr_phase_rad=np.angle(obs.cfr).round(5).tolist(),
                grid_power_db_relative=float(10*np.log10(max(float(power.mean()), 1e-24))),
                crc_pass=obs.crc_pass, host_render_ready_ns=time.monotonic_ns(),
                rf_grid_sequence=None, packet_loss=None, packet_loss_status='not encoded in raw; consult pinned capture transport receipt')

    def _sensing(self, event):
        obs = event.observation
        if self.rd is not None:
            sample = self.sensing_review.sample(obs)
            if sample is None:
                self.rd.reset()
                outcome = dict(status='UNQUALIFIED', doppler_hz=None, reasons=['no reviewed RF time for this acquisition'])
            else:
                outcome = self.rd.push(sample, self.sensing_review.qualification)
                if outcome is None:
                    if self.rd.retained_samples == self.rd.window_samples:
                        return
                    outcome = dict(status='COLLECTING', doppler_hz=None, reasons=[
                        f'{self.rd.retained_samples}/{self.rd.window_samples} reviewed RF observations'])
            with self.lock:
                self.rd_map = None
                if outcome['status'] in ('QUALIFIED', 'SYNTHETIC'):
                    self.rd_updates += 1
                    previous_update = self.rd_updated_ns
                    self.rd_updated_ns = time.monotonic_ns()
                    interval = (self.rd_updated_ns - previous_update) if previous_update is not None else 0
                    self.rd_map = dict(outcome, window_id=self.rd_updates,
                                       review_sha256=self.sensing_review.identity['sha256'])
                    keys = ('window_id', 'status', 'source_kind', 'review_sha256', 'window_samples',
                            'hop_samples', 'window_first_sequence', 'window_last_sequence',
                            'observation_aperture_s', 'doppler_bin_hz', 'range_bin_m')
                    self.sensing = {key: self.rd_map[key] for key in keys}
                    self.sensing.update(reasons=[], host_update_count=self.rd_updates,
                                        host_update_hz=1e9/interval if interval > 0 else None)
                else:
                    self.rd_updated_ns = None
                    self.sensing = dict(outcome, source_kind=obs.source_kind, acquisition_id=obs.acquisition_id,
                                        raw_sha256=obs.raw_sha256)
            return
        with self.lock:
            self.sensing = dict(status='UNQUALIFIED', source_kind=obs.source_kind,
                                acquisition_id=obs.acquisition_id, raw_sha256=obs.raw_sha256,
                                pilot_count=len(obs.cfr), pilot_symbol_zero_based=2,
                                doppler_hz=None, range_doppler=None,
                                reasons=['one OFDM pilot symbol per grid', 'RF sample ticks and grid sequence unavailable',
                                         'sync/CFO/CPE/NCO phase epoch unqualified'])

    def _current_rd(self, now):
        # Call under the pipeline lock so status and payload refer to one window.
        if self.rd_map is not None and now - self.rd_updated_ns <= self.stale_ns:
            return self.rd_map
        return None

    def range_doppler(self, window_id):
        with self.lock:
            result = self._current_rd(time.monotonic_ns())
            return result if result is not None and str(result['window_id']) == window_id else None

    def browser_display(self, value: dict):
        with self.lock:
            if not self.frame or any(value.get(k) != self.frame[k] for k in
                                     ('frame_id', 'jpeg_sha256', 'raw_sha256', 'acquisition_id')):
                raise ValueError('browser event does not identify current received frame')
            if value.get('frame_binding_sha256') != self.frame['frame_binding_sha256']:
                raise ValueError('browser event does not bind all received frame fragments')
            client = value.get('client_id')
            if not isinstance(client, str) or not 8 <= len(client) <= 64:
                raise ValueError('invalid browser client identity')
            browser_time=value.get('browser_performance_ms')
            if browser_time is not None and (type(browser_time) not in (int,float) or
                    not math.isfinite(browser_time) or browser_time<0):
                raise ValueError('invalid browser monotonic timestamp')
            key = (client, self.frame['raw_sha256'], self.frame['frame_id'])
            if key in self.displayed_clients:
                return
            if len(self.displayed_clients) >= 1024:
                raise OverflowError('browser receipt budget exhausted')
            self.displayed_clients.add(key)
            self.display_count += 1
            event=dict(event='BROWSER_IMG_ONLOAD_REPORTED',host_monotonic_ns=time.monotonic_ns(),frame_id=value['frame_id'],
                    acquisition_id=value['acquisition_id'],
                    raw_sha256=value['raw_sha256'], client_id=client,
                    jpeg_sha256=value['jpeg_sha256'], frame_binding_sha256=value['frame_binding_sha256'],
                    source_kind=self.mode,
                    browser_performance_ms=value.get('browser_performance_ms'),
                    clock='receipt time is Host monotonic; browser clock remains separate')
            self.events.append(event);self.display_events.append(event)
            return dict(event)

    def snapshot(self):
        now = time.monotonic_ns()
        # Camera spool I/O holds its own lock. Never wait for it while holding
        # the receiver/fanout lock used by acquisition and display workers.
        camera_state = self.camera.status()
        with self.lock:
            state = 'WAITING' if self.frame is None else (
                'STALE' if now - self.frame['available_host_ns'] > self.stale_ns else self.mode)
            seconds = max((now - self.started_ns) / 1e9, 1e-9)
            sensing = self.sensing
            if self.rd_map is not None and self._current_rd(now) is None:
                sensing = dict(status='STALE', reasons=['reviewed RF signal window is stale'], doppler_hz=None)
            return dict(schema='HELIX_REALTIME_STATUS_V1', session_id=self.session_id,
                status='FAULT' if self.errors else ('STOPPING' if self.stop_event.is_set() else 'RUNNING'),
                mode=self.mode, acquisition_mode=self.acquisition_mode, hardware_accessed=False, rf_operations=0,
                video_status=state, frame=self.frame, visualization=self.rf_view, sensing=sensing,
                camera=camera_state, errors=list(self.errors), events=list(self.events),
                runtime=dict(self.runtime_status) if self.runtime_status else None,
                display_events=list(self.display_events),
                metrics=dict(replay_events=self.input_count if self.mode == SAVED_RF else 0,
                             unique_saved_acquisitions=len(self.unique_inputs) if self.mode == SAVED_RF else 0,
                             source_events=self.input_count, unique_source_captures=len(self.unique_inputs),
                             source_events_per_host_s=self.input_count / seconds,
                             replay_events_per_host_s=self.input_count / seconds if self.mode == SAVED_RF else 0,
                             browser_onload_reports=self.display_count,
                             queue_drops={k: v.dropped for k, v in self.queues.items()},
                             live_fps=None, live_goodput_bps=None, live_rx_grid_rate=None,
                             rf_to_browser_latency_ms=None, rd_update_rate_hz=0),
                timing='Host monotonic only; replay cadence is not RF slow-time; camera/browser clocks unsynchronized')

    def persist(self, terminal=None):
        state = self.snapshot()
        if terminal:
            state['terminal'] = terminal
            state['status'] = terminal if not self.errors else 'FAULT_STOPPED'
        atomic_json(self.root / 'RECEIPT.json', state)

    def stop(self):
        self.stop_event.set()
        for thread in self.threads:
            thread.join(timeout=5)
        terminal = 'INTERRUPTED_OR_UNKNOWN' if any(t.is_alive() for t in self.threads) else 'STOPPED'
        self.persist(terminal)
        return terminal
