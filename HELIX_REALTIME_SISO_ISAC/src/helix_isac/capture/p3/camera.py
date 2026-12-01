"""Connect browser JPEG ingress to one bounded P3 session and rolling MATLAB decoder."""
from contextlib import ExitStack
import os
from pathlib import Path
import subprocess
import time

from .emulator import P3BoardEmulator
from .jobs import CameraLedger, live_grid
from .session import write_config
from ..contracts import P3_SESSION
from ...backend.live_dashboard import DashboardService
from ...communication.decoder_session import DecoderBackpressure
from ...communication.encoder_session import RuntimeEncoderSession
from ...communication.rolling_decoder import RollingDecoderSession
from ...storage import atomic_json, checked, descriptor, load


def camera_session(root, build, profile, *, run_id, frames, grids, seconds, idle, port, authorization=None):
    if not (1 <= frames <= grids <= 12 and 5 <= idle <= 60 and idle <= seconds <= 900):
        raise ValueError('camera bounds require 1..12 frames/TBs and 5..60 idle seconds')
    build_receipt = load(build/'BUILD_RECEIPT.json')
    if build_receipt['status'] != 'PASS':
        raise ValueError('P3 session build is not ready')
    binary = checked(build_receipt['binary'])
    mode = 'PHYSICAL_CONDUCTED' if authorization else 'OFFLINE_SHIM'
    root.mkdir(parents=True, exist_ok=False)
    child = None
    cfg = None
    result = dict(status='FAILED', run_id=run_id, acquisition_mode=mode)
    try:
        with ExitStack() as stack:
            encoder = RuntimeEncoderSession(profile, root/'encoder', max_frames=frames, max_tbs=grids)
            stack.callback(encoder.close)
            encoder.start()
            cfg = write_config(root/'session', mode=mode, run_id=run_id, max_seconds=seconds, max_grids=grids,
                               runtime_timeout_ms=120000, credits=dict(window=2, timeout_ms=30000),
                               authorization=authorization, encoder_config=root/'encoder/WORKER_CONFIG.json')
            ledger = CameraLedger(cfg)
            decoder = RollingDecoderSession(None, root/'decoder', p3_config=cfg)
            stack.callback(decoder.close)
            decoder.start()
            dashboard = DashboardService(root/'dashboard', mode=P3_SESSION, port=port, session_id=run_id)
            stack.callback(dashboard.close)
            dashboard.pipeline.acquisition_mode = mode
            dashboard.pipeline.camera.connect_p3(mode)
            dashboard.start()
            env = dict(os.environ)
            if authorization is None:
                board = stack.enter_context(P3BoardEmulator(cfg.parent))
                env.update(LD_PRELOAD=str(checked(build_receipt['shim'])), HELIX_P3_OFFLINE_SHIM_MAP=board.shim_map)
            stdout = stack.enter_context((root/'native.stdout').open('w'))
            stderr = stack.enter_context((root/'native.stderr').open('w'))
            child = subprocess.Popen([binary, '--physical' if authorization else '--offline-shim', cfg],
                                     env=env, stdout=stdout, stderr=stderr)
            def stop_native():
                if child.poll() is None:
                    atomic_json(cfg.parent/'STOP_REQUEST.json', dict(reason='camera owner ended'))
                    # Native STOP performs RX disable and closes the owned sockets.
                    child.wait(timeout=130)
            stack.callback(stop_native)
            atomic_json(root/'READY.json', dict(mode=mode, dashboard=dashboard.origin, config=descriptor(cfg)))
            print(f'{mode} camera and dashboard {dashboard.origin} (credentials under {root}/dashboard)', flush=True)
            last_frame = time.monotonic()
            deadline = last_frame + seconds
            while True:
                if dashboard.pipeline.stop_event.is_set() or (root/'STOP_REQUEST.json').exists():
                    raise InterruptedError('operator STOP')
                encoded = encoder.collect(wait=False) if encoder.pending else None
                if encoded:
                    ledger.publish_frame(encoded)
                if encoder.pending is None and not ledger.ended:
                    if (encoder.submitted >= frames or ledger.count >= grids or time.monotonic() >= deadline
                            or time.monotonic() - last_frame >= idle):
                        encoder.seal()
                        ledger.seal()
                        dashboard.pipeline.camera.seal_host_input()
                    else:
                        frame = dashboard.pipeline.camera.take_pending()
                        if frame:
                            encoder.publish(frame)
                            last_frame = time.monotonic()
                if ledger.ended and not encoder.complete:
                    encoder.collect_finish()
                i = decoder.submitted
                if (i < ledger.count and decoder.in_flight < 2 and
                        (cfg.parent/'p3_run'/f'Grid_{i}.json').is_file()):
                    source, _ = live_grid(cfg, i)
                    try:
                        decoder.publish(source)
                    except DecoderBackpressure:
                        pass
                obs = decoder.collect(wait=False)
                if obs is not None:
                    i = decoder.validated_count - 1
                    dashboard.submit(obs)
                    atomic_json(cfg.parent/f'CREDIT_{i}.json', dict(schema='HELIX_NATIVE_CREDIT_V1', ordinal=i,
                                config_sha256=descriptor(cfg)['sha256'], raw_sha256=obs.raw_sha256,
                                decision='CONSUMED', decode_job_id=obs.acquisition_id))
                rc = child.poll()
                if rc is not None:
                    if rc:
                        raise RuntimeError(f'P3 session exited {rc}, see native.stderr')
                    receipt = load(cfg.parent/'p3_run/P3_SESSION_RECEIPT.json')
                    if not ledger.ended and int(receipt['completed_grids']) < grids:
                        raise RuntimeError('P3 session ended before camera ledger was sealed')
                    if ledger.ended and int(receipt['completed_grids']) != ledger.count:
                        raise RuntimeError('P3 terminal grid count differs from camera ledger')
                    if ledger.ended and encoder.complete and decoder.validated_count == ledger.count:
                        decoder.finish()
                        snap = dashboard.pipeline.snapshot()
                        status = 'COMPLETE_WITH_CRC_GAPS' if decoder.crc_gap_count else 'COMPLETE'
                        if not ledger.count:
                            status = 'COMPLETE_NO_INPUTS'
                        result.update(status=status, camera_frames=encoder.submitted, grids=ledger.count,
                                      crc_pass=decoder.crc_pass_count, crc_gaps=decoder.crc_gap_count,
                                      decoded_frames=decoder.delivery.assembler.stats()['frames_complete'],
                                      native=descriptor(cfg.parent/'p3_run/P3_SESSION_RECEIPT.json'),
                                      dashboard_video_state=snap.get('video_status'))
                        break
                if time.monotonic() > deadline + 120:
                    raise TimeoutError('P3 camera decoder drain')
                time.sleep(.01)
    except BaseException as exc:
        result.update(status='STOPPED' if isinstance(exc, (InterruptedError, KeyboardInterrupt)) else 'FAILED',
                      error=f'{type(exc).__name__}: {exc}')
        raise
    finally:
        atomic_json(root/'CAMERA_RECEIPT.json', result)
    return result
