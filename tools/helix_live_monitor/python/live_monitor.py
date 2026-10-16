#!/usr/bin/env python3
"""HELIX Phase 1.5: observe existing files, replay history, or render synthetic data."""
from __future__ import annotations

import argparse
import json
import logging
import math
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path

# Reusing repository modules must never create __pycache__ outside this tool.
sys.dont_write_bytecode = True
TOOL_ROOT = Path(__file__).resolve().parents[1]


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--replay", "--offline", type=Path, metavar="RUN_OR_CAMPAIGN_DIR",
                      help="Replay a saved result or every direct run_N in a campaign")
    mode.add_argument("--watch", "--source", "--watch-dir", type=Path,
                      metavar="RUN_OR_RESULT_DIR",
                      help="Read-only folder watch; target may appear after monitor startup")
    mode.add_argument("--follow-latest", type=Path, metavar="CANONICAL_RESULT_ROOT",
                      help="Follow the highest numeric direct run_N directory")
    mode.add_argument("--watch-contexts", type=Path, metavar="RX8_CONTEXT_LIST_JSON",
                      help="Read-only RX8 watch of the last explicitly listed RUN_BINDING.json")
    mode.add_argument("--synthetic", action="store_true", help="Clearly labeled parser-independent QPSK/CFR demo")
    parser.add_argument("--fps", type=float, default=20, help="GUI rate and default replay rate (default: 20)")
    parser.add_argument("--interval-ms", type=float, help="Producer replay/watch interval; independent of GUI FPS")
    parser.add_argument("--fast", action="store_true", help="Replay/synthetic without pacing; GUI may skip display frames")
    parser.add_argument("--history", type=int, default=64, help="Bounded slot history, 1..256 (default: 64)")
    parser.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="INFO")
    parser.add_argument("--contract", type=Path, help="Explicit monitor-only JSON profile before manifest exists")
    parser.add_argument("--split", choices=["auto", "RX7.2x", "RX8"], default="auto",
                        help="RX8 uses sealed run context; use explicit RX8 before watch target exists")
    parser.add_argument("--headless", action="store_true", help="Parse and log without Qt")
    parser.add_argument("--frames", type=int, default=0, help="Stop after N published snapshots (0: unlimited / end of replay)")
    parser.add_argument("--duration-seconds", type=float, help="Stop observer after this duration; no experiment control")
    parser.add_argument("--exit-on-complete", action="store_true", help="Close GUI when finite producer completes")
    parser.add_argument("--screenshot", action="store_true", help="Save screenshot.png at automatic GUI completion")
    args = parser.parse_args()
    if not math.isfinite(args.fps) or not 0 < args.fps <= 60:
        parser.error("--fps must be >0 and <=60 (10–30 recommended)")
    if not 1 <= args.history <= 256 or args.frames < 0:
        parser.error("--history must be 1..256; --frames must be nonnegative")
    for name in ("interval_ms", "duration_seconds"):
        value = getattr(args, name)
        if value is not None and (not math.isfinite(value) or value <= 0):
            parser.error(f"--{name.replace('_', '-')} must be finite and positive")
    if (args.watch or args.follow_latest or args.watch_contexts) and args.fast:
        parser.error("--fast is only for replay/synthetic; watch must be paced")
    if args.screenshot and (args.headless or not args.exit_on_complete):
        parser.error("--screenshot requires GUI and --exit-on-complete")
    if args.screenshot and not args.replay and not args.frames and not args.duration_seconds:
        parser.error("--screenshot needs finite --frames or --duration-seconds for synthetic/watch")
    if args.headless and args.synthetic and not args.frames and not args.duration_seconds:
        args.frames = 120
    return args


def main() -> int:
    args = arguments()
    output = TOOL_ROOT / "output" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    output.mkdir(parents=True, exist_ok=False)
    logging.basicConfig(level=args.log_level, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(output / "monitor.log"), logging.StreamHandler()])
    config = {key: str(value.resolve()) if isinstance(value, Path) else value for key, value in vars(args).items()}
    (output / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    source = args.watch or args.watch_contexts or args.follow_latest or args.replay
    selected_mode = ("synthetic" if args.synthetic else "watch_contexts" if args.watch_contexts else "follow_latest" if args.follow_latest
                     else "watch" if args.watch else "replay")
    (output / "source.json").write_text(json.dumps({"source_experiment_path": str(source.resolve()) if source else None,
                                                   "mode": selected_mode}, indent=2) + "\n")
    (output / "telemetry.jsonl").touch()
    print(f"Monitor output: {output}", flush=True)
    producer = None
    try:
        from helix_monitor.canonical import CanonicalReaders
        from helix_monitor.model import GridContract, SnapshotRing
        from helix_monitor.parser import CaptureParser, read_json
        from helix_monitor.sources import (CampaignReplaySource, FileSource, FollowLatestSource,
                                           Producer, SyntheticSource, canonical_run_dirs)
        if args.replay and not source.is_dir():
            raise ValueError(f"Replay directory does not exist: {source}")
        supplied = read_json(args.contract) if args.contract else None
        use_rx8 = args.split == "RX8" or bool(args.watch_contexts)
        if args.split == "auto" and source and source.is_dir():
            if (source / "RUN_BINDING.json").exists():
                use_rx8 = True  # RX8 adapter validates the explicit split/case; fail closed.
            else:
                for manifest in (source / "manifest.json", source / "engine/manifest.json"):
                    try:
                        if manifest.is_file() and read_json(manifest).get("phy", {}).get("rx_split") == "SPLIT8":
                            use_rx8 = True
                    except (OSError, ValueError):
                        pass  # watcher/parser owns partial-file errors; preserve RX7.2x startup behavior
        if use_rx8 and (supplied or args.follow_latest or args.synthetic or args.split == "RX7.2x"):
            raise ValueError("RX8 requires replay/watch run context or --watch-contexts; no grid --contract/synthetic/follow-latest")
        if supplied and not use_rx8:
            GridContract.from_manifest(supplied)
        if use_rx8:
            from helix_monitor.rx8 import RX8Readers, RX8Parser, RX8ContextSource
            readers = RX8Readers()
            (output / "parser_provenance.json").write_text(json.dumps(readers.provenance, indent=2) + "\n")
            producer_source = (RX8ContextSource(source, readers, args.history) if args.watch_contexts else
                               FileSource(RX8Parser(source, readers, "REPLAY WATCH (saved files)" if args.watch else "OFFLINE REPLAY"),
                                          bool(args.watch), args.history))
        elif args.synthetic:
            producer_source = SyntheticSource()
        else:
            readers = CanonicalReaders()
            (output / "parser_provenance.json").write_text(json.dumps(readers.provenance, indent=2) + "\n")
            if args.follow_latest:
                producer_source = FollowLatestSource(source, readers, supplied, args.history)
            elif args.replay and canonical_run_dirs(source):
                producer_source = CampaignReplaySource(source, readers, supplied, args.history)
            else:
                producer_source = FileSource(
                    CaptureParser(source, readers,
                                  "WATCH (read-only files)" if args.watch else "OFFLINE REPLAY",
                                  supplied), bool(args.watch), args.history)
        if supplied:
            (output / "contract.json").write_text(json.dumps(supplied, indent=2) + "\n")
        ring = SnapshotRing(args.history)
        interval = 0 if args.fast else (args.interval_ms / 1000 if args.interval_ms else 1 / args.fps)
        with (output / "telemetry.jsonl").open("a", encoding="utf-8", buffering=1) as stream:
            def record(snapshot):
                stream.write(json.dumps(snapshot.record(), allow_nan=False) + "\n")
                for error in snapshot.errors:
                    logging.warning("Packet %s: %s", snapshot.index, error)
            producer = Producer(producer_source, ring, record, interval, args.frames)
            signal.signal(signal.SIGINT, lambda *_: producer.stop_event.set())
            signal.signal(signal.SIGTERM, lambda *_: producer.stop_event.set())
            if args.duration_seconds:
                from threading import Timer
                deadline = Timer(args.duration_seconds, producer.stop_event.set)
                deadline.daemon = True
                deadline.start()
            if args.headless:
                producer.start()
                while not producer.finished.wait(0.1):
                    pass
                result = int(producer.error is not None)
            else:
                # Import Qt only after configuration/log setup; missing GUI deps
                # leave a useful error log and never affect the existing receiver.
                from helix_monitor.qt_runtime import QtRuntimeError, validate_qt_platform
                try:
                    validate_qt_platform()
                except QtRuntimeError as exc:
                    logging.error("GUI runtime unavailable: %s", exc)
                    return 2
                from helix_monitor.gui import run_gui
                result = run_gui(ring, producer, args.fps, output, args.exit_on_complete, args.screenshot)
                producer.stop_event.set()
                producer.join(timeout=5)
                if producer.is_alive():
                    raise RuntimeError("Monitor parser did not stop within 5 seconds")
            if args.duration_seconds:
                deadline.cancel()
            revision, snapshots, evictions = ring.read()
            summary = {"snapshots_published": producer.emitted, "history_size": len(snapshots),
                       "history_evictions": evictions, "producer_error": producer.error,
                       "timeout_attempts_observed": producer.timeout_count,
                       "malformed_attempts_observed": producer.malformed_count,
                       "final": snapshots[-1].record() if snapshots else None}
            (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
            logging.info("Finished: %d snapshots; %d timeout attempts; %d malformed attempts",
                         producer.emitted, producer.timeout_count, producer.malformed_count)
            return result
    except ImportError as exc:
        logging.error("Missing dependency: %s. Install tools/helix_live_monitor/requirements.txt in a local venv; --headless needs only NumPy. Nothing was installed automatically.", exc)
        return 2
    except Exception:
        logging.exception("Monitor failed")
        return 1
    finally:
        if producer:
            producer.stop_event.set()


if __name__ == "__main__":
    raise SystemExit(main())
