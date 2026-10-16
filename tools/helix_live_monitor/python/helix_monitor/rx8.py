"""Read-only A02 RX8 adapter. No sockets, acquisition, or classifier writes.

The qualified function bodies are loaded from SHA-pinned source, following
the existing canonical reader pattern. Numeric marker bits remain untouched.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import math
import re
from pathlib import Path

import numpy as np

from .canonical import REPO_ROOT, TOOL_ROOT, sha256
from .model import Snapshot
from .parser import read_json, signature
from .phase2_interface import TimeDomainWindow


def checked_path(spec):
    path = REPO_ROOT / spec["path"]
    if sha256(path) != spec["sha256"]:
        raise ValueError(f"RX8 source/contract identity mismatch: {path}")
    return path


def definitions(path, names, namespace):
    selected, found = [], set()
    for node in ast.parse(path.read_bytes(), filename=str(path)).body:
        keys = ({node.name} if isinstance(node, ast.FunctionDef) else
                {t.id for t in node.targets if isinstance(t, ast.Name)} if isinstance(node, ast.Assign) else set())
        if keys & names:
            selected.append(node)
            found |= keys
    if found != names:
        raise ValueError(f"Missing qualified RX8 definitions: {path}")
    exec(compile(ast.Module(body=selected, type_ignores=[]), str(path), "exec"), namespace)


class RX8Readers:
    def __init__(self):
        self.provenance = read_json(TOOL_ROOT / "config/rx8_sources.json")
        paths = {key: checked_path(self.provenance[key]) for key in
                 ("analyzer", "frame_contract", "context", "pcap_parser")}
        ns = {"np": np, "Path": Path, "math": math, "hashlib": hashlib}
        definitions(paths["analyzer"], {"EXPECTED_BYTES", "INT16_FULL_SCALE", "sha256", "relative",
                    "packet_index", "unpack_iq", "dbfs", "packet_metrics"}, ns)
        definitions(paths["frame_contract"], {"MSS", "EXPECTED_COMPLEX_SAMPLES", "EXPECTED_WIRE_LENGTHS",
                    "validate_wire_lengths", "load_frame"}, ns)
        self.metrics, self.frame = ns["packet_metrics"], ns["load_frame"]
        self.lengths = ns["EXPECTED_WIRE_LENGTHS"]
        spec = importlib.util.spec_from_file_location("monitor_rx8_saved_context", paths["context"])
        self.context = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.context)

    def rate(self, binding, plan):
        spec = self.provenance["sample_rate_contracts"].get(binding["plan_sha256"])
        if spec is None:
            return None, "N/A: no verified sample-rate contract for this plan"
        checked_path(spec["parent_plan"])
        if (plan["profile"]["bw"] != spec["bandwidth_mode"] or
                plan["parent_plan_sha256"] != spec["parent_plan"]["sha256"]):
            raise ValueError("sample-rate contract/profile mismatch")
        return spec["sample_rate_hz"], spec["basis"]


class RX8Parser:
    """Implements the existing FileSource parser seam for one explicit run context."""
    context_based = True

    def __init__(self, root, readers, mode="OFFLINE REPLAY"):
        self.root = Path(root).resolve()
        self.capture_root = self.root / "engine"
        self.readers, self.mode = readers, mode

    def paths(self, index=None):
        paths = [self.root / name for name in (
            "RUN_BINDING.json", "RUN_RESULT.json", "RX8_VISIBILITY.json", "VISIBILITY_STATUS.json",
            "SESSION_AUTHORIZATION.json", "RUN_CLAIM.json", "USAGE_RECEIPT.json",
            "engine/manifest.json", "engine/engine_manifest.json", "engine/budget.jsonl",
            "observability/PCAP_OBSERVER.json", "observability/runner_exit_code.txt",
            "observability/observer_exit_codes.txt", "observability/tcpdump.stderr",
            "observability/pcap_parser_exit_code.txt", "observability/udp_endpoint_parser_exit_code.txt")]
        try:
            b = read_json(self.root / "RUN_BINDING.json")
            paths += [Path(b[key]) for key in ("raw_path", "transport_path", "pcap_path", "plan_path", "identity_receipt_path")]
            paths += [Path(item["path"]) for item in b.get("source_receipts", [])]
            paths += [self.root / item["copied_to"] for item in b.get("source_receipts", []) if item.get("copied_to")]
            rate = self.readers.provenance["sample_rate_contracts"].get(b["plan_sha256"])
            if rate:
                paths.append(REPO_ROOT / rate["parent_plan"]["path"])
        except (OSError, ValueError, KeyError, TypeError):
            pass  # parse() reports the malformed binding; watcher still sees changes.
        return paths

    def parse(self, index=None):
        paths = self.paths(index)
        before = [signature(p) for p in paths]
        telem = {"rx_split": "SPLIT8", "run_id": self.root.name, "new_RF_transactions": 0,
                 "processing_stage": "RX8 SAVED CAPTURE", "expected_bytes": 123776,
                 "expected_datagrams": 16, "marker_numeric_policy": "Numeric I retains marker bit0; no masking",
                 "sample_rate_hz": None, "capture_finished_local": None,
                 "capture_time_basis": "Saved manifest local time; not a hardware timestamp",
                 "metrics": None, "markers": None, "raw_sha256": None,
                 "discontinuity": True, "waveform_correctness_validated": False}
        def snap(state, lifecycle, errors=(), window=None, spectrum=None):
            return Snapshot(str(self.root), 0, self.mode, state,
                            telemetry={**telem, "lifecycle_state": lifecycle}, errors=tuple(errors),
                            constellation_stage="Raw pre-FFT I/Q (not equalized)",
                            rx8=window, rx8_spectrum=spectrum)
        try:
            if not (self.root / "RUN_BINDING.json").exists():
                return snap("waiting_for_run_context", "WAITING")
            b = read_json(self.root / "RUN_BINDING.json")
            require = self.readers.context.require
            require(b["run_id"] == self.root.name and Path(b["output_root"]).resolve() == self.root,
                    "run ID/output root mismatch", "HARNESS_IDENTITY_ERROR")
            require(b["case_id"] == "A02_RX8" and b["raw_split_label"] in ("RX8", "SPLIT8"),
                    "Only A02 RX8 captures are supported", "HARNESS_SPLIT_CONTRACT_ERROR")
            telem.update(run_id=b["run_id"], source_attempt_id=b.get("evidence_run_id"),
                         evidence_kind=b.get("fixture_kind") or "SAVED_LIVE_CAPTURE_REPLAY",
                         raw_path=b["raw_path"])
            raw = Path(b["raw_path"])
            if not (self.root / "RUN_RESULT.json").exists():
                telem["received_bytes"] = raw.stat().st_size if raw.is_file() else 0
                return snap("waiting_for_completed_attempt_receipts", "PARTIAL" if telem["received_bytes"] else "WAITING")
            result = read_json(self.root / "RUN_RESULT.json")
            require(result["run_id"] == b["run_id"] and result["output_root"] == str(self.root) and
                    result["session_id"] == b["session_id"] and result["source_attempt_id"] == b["evidence_run_id"] and
                    result["offline"] is b["offline"], "final result/context mismatch", "HARNESS_IDENTITY_ERROR")
            if result["classification"].startswith("HARNESS_"):
                return snap(result["classification"], "ERROR", [result.get("reason") or "harness evidence error"])
            # Read-only existing validation: full binding, manifest, identity and sealed PCAP.
            b, plan, _ = self.readers.context.validate_context(self.root)
            m = read_json(self.capture_root / "manifest.json")
            require(bool(m.get("finished_local")), "missing capture completion timestamp", "HARNESS_EVIDENCE_ERROR")
            telem["capture_finished_local"] = m["finished_local"]
            rate, rate_basis = self.readers.rate(b, plan)
            telem.update(sample_rate_hz=rate, sample_rate_basis=rate_basis)
            for name, value in (("observer_exit_codes.txt", "timestamp=0 tee=0"),
                                ("pcap_parser_exit_code.txt", "0"), ("udp_endpoint_parser_exit_code.txt", "0")):
                require((self.root / "observability" / name).read_text().strip() == value,
                        "incomplete observer processing: " + name, "HARNESS_EVIDENCE_ERROR")
            rc = int((self.root / "observability/runner_exit_code.txt").read_text())
            require(rc == result["control"]["runner_exit_code"], "runner exit receipt mismatch", "HARNESS_EVIDENCE_ERROR")
            rows = self.readers.context.pcap_rows(b["pcap_path"])
            data = [r for r in rows if r["src"] == "192.168.5.128" and r["dst"] == "192.168.5.1"
                    and r["sport"] == r["dport"] == 10001]
            lengths = [len(r["payload"]) for r in data]
            tr = result["transport"]
            require(tr["lengths"] == lengths and tr["bytes"] == sum(lengths) and tr["datagrams"] == len(data),
                    "full PCAP/result transport mismatch", "HARNESS_EVIDENCE_ERROR")
            telem.update(received_bytes=tr["bytes"], datagram_count=tr["datagrams"],
                         transport_status=result.get("reason") or result["classification"],
                         capture_first_RX_pcap_unix_ns=data[0]["ns"] if data else None,
                         capture_last_RX_pcap_unix_ns=data[-1]["ns"] if data else None,
                         classification=result["classification"])
            transport = None
            if result["classification"] in ("RX8_CAPTURE_CONTRACT_PASS", "TRANSPORT_FAIL"):
                transport = read_json(Path(b["transport_path"]))
                require(transport["packet_role"] == "measured" and transport["profile"]["rx_split"] == "SPLIT8",
                        "not an RX8 measured capture", "HARNESS_SPLIT_CONTRACT_ERROR")
            if result["classification"] != "RX8_CAPTURE_CONTRACT_PASS":
                state = result.get("reason") or result["classification"]
                if state == "timeout_no_data":
                    require(transport["receive"]["status"] == state and
                            transport["receive"]["received_bytes"] == tr["bytes"] == 0,
                            "no-data result/receiver mismatch", "HARNESS_EVIDENCE_ERROR")
                lifecycle = "NO DATA" if state == "timeout_no_data" and tr["bytes"] == 0 else "PARTIAL" if result["classification"] == "TRANSPORT_FAIL" else "ERROR"
                return snap(state, lifecycle, () if lifecycle == "NO DATA" else [result["classification"] + ": " + state])
            require(read_json(self.root / "VISIBILITY_STATUS.json") == {"invoked": True, "status": "ANALYZED"},
                    "visibility completion receipt missing or invalid", "HARNESS_EVIDENCE_ERROR")
            receive = transport["receive"]
            require(receive["status"] == "complete" and receive["received_bytes"] == 123776 and
                    receive["observed_datagram_count"] == 16 and not receive["desynchronized"] and
                    [d["wire_bytes"] for d in transport["datagrams"]] == self.readers.lengths and
                    all(not d["truncated"] for d in transport["datagrams"]),
                    "receiver receipt conflicts with complete result", "HARNESS_EVIDENCE_ERROR")
            dropped = re.search(r"(\d+) packets dropped by kernel", (self.root / "observability/tcpdump.stderr").read_text())
            require(dropped is not None and int(dropped.group(1)) == tr["pcap_kernel_drops"],
                    "PCAP stop/drop receipt mismatch", "HARNESS_EVIDENCE_ERROR")
            require(rc == 0 and all(tr.get(k) is True for k in
                    ("complete", "pcap_equals_raw", "full_attempt_shape_ok", "pcap_checksums")) and
                    tr["pcap_kernel_drops"] == tr["unexpected_rx_endpoint_datagrams"] == 0,
                    "PASS result conflicts with full-attempt evidence", "HARNESS_EVIDENCE_ERROR")
            require(all(r["ip_checksum_ok"] and r["udp_checksum_present"] and r["udp_checksum_ok"] for r in data),
                    "RX data checksums invalid", "HARNESS_EVIDENCE_ERROR")
            require(sha256(raw) == tr["raw_sha256"] and b"".join(r["payload"] for r in data) == raw.read_bytes(),
                    "raw/PCAP identity mismatch", "HARNESS_IDENTITY_ERROR")
            self.readers.frame(raw, lengths)
            metrics, iq = self.readers.metrics(raw, self.capture_root)
            visibility = read_json(self.root / "RX8_VISIBILITY.json")
            require(all(visibility[k] == b[k] for k in ("run_id", "raw_path", "pcap_path", "identity_receipt_path")),
                    "visibility/context mismatch", "HARNESS_IDENTITY_ERROR")
            require(metrics == visibility["metrics"] == result["visibility"],
                    "qualified metrics/visibility mismatch", "HARNESS_EVIDENCE_ERROR")
            lanes = np.fromfile(raw, dtype="<i2").reshape(-1, 4)
            markers = visibility["markers"]
            require(markers == result["markers"] and all(
                    markers["paired_beat_indices_" + lane] == np.flatnonzero(lanes[:, col] & 1).tolist()
                    for lane, col in (("I0", 0), ("I1", 1))), "marker receipt mismatch", "HARNESS_EVIDENCE_ERROR")
            n = metrics["fft_length"]
            amplitude = np.abs(np.fft.fftshift(np.fft.fft(iq[:n] * np.hanning(n))))
            spectrum = (20 * np.log10(np.maximum(amplitude / amplitude.max(), 1e-6))
                        if amplitude.max() > 0 else None)
            telem.update(metrics=metrics, markers=markers, raw_sha256=metrics["raw_sha256"],
                         fft_samples=n, fft_length=n, fft_window="Hann (numpy.hanning)",
                         spectrum_units="dB relative to largest FFT bin; NOT dBFS/dBm/PSD",
                         spectrum_normalization="20*log10(max(abs(FFT)/peak, 1e-6)); floor -120 dB",
                         complex_samples=iq.size, paired_SSR2_beats_equivalent=iq.size // 2)
            if before != [signature(p) for p in paths]:
                telem.update(metrics=None, markers=None, raw_sha256=None)
                return snap("files_changing", "WAITING")
            iq.flags.writeable = False
            if spectrum is not None:
                spectrum.flags.writeable = False
            window = TimeDomainWindow(iq, rate, None, str(raw), None, True, 1)
            return snap("RX8_CAPTURE_CONTRACT_PASS", "COMPLETE", window=window, spectrum=spectrum)
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RuntimeError) as exc:
            telem.update(metrics=None, markers=None, raw_sha256=None)
            return snap(getattr(exc, "classification", "HARNESS_EVIDENCE_ERROR"), "ERROR", [str(exc)])


class RX8ContextSource:
    """Explicit ordered run-context list; same FileSource stability/worker path.

    The last listed context is the current attempt. No mtime or filename guess.
    JSON: {"run_contexts": ["/absolute/run/RUN_BINDING.json", ...]}.
    """
    def __init__(self, path, readers, history):
        self.path, self.readers, self.history = Path(path).resolve(), readers, history
        self.current = None
        self.current_path = None
        self.last_error = None
        self.done = False

    def poll(self):
        from .sources import FileSource
        try:
            entries = read_json(self.path)["run_contexts"]
            if not entries:
                raise ValueError("No current RX8 run context selected")
            path = Path(entries[-1])
            if not path.is_absolute() or path.name != "RUN_BINDING.json":
                raise ValueError("RX8 context list requires explicit absolute RUN_BINDING.json paths")
            if path != self.current_path:
                self.current_path = path
                self.current = FileSource(RX8Parser(path.parent, self.readers, "REPLAY WATCH (saved files)"), True, self.history)
                self.last_error = None
                # Clear previous current plots immediately while files stabilize.
                return [Snapshot(str(path.parent), None, "REPLAY WATCH", "waiting_for_context_stability",
                                 telemetry={"rx_split": "SPLIT8", "run_id": path.parent.name, "lifecycle_state": "WAITING"})]
            self.last_error = None
            return self.current.poll()
        except (OSError, ValueError, TypeError, KeyError) as exc:
            message = str(exc)
            if self.last_error == message:
                return []
            self.last_error = message
            self.current_path = None
            return [Snapshot(str(self.path), None, "REPLAY WATCH", "HARNESS_EVIDENCE_ERROR",
                             telemetry={"rx_split": "SPLIT8", "lifecycle_state": "ERROR"}, errors=(message,))]
