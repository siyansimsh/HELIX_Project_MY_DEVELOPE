"""Native audio/video validation in an isolated system-Python GStreamer worker.

The worker decodes into appsinks only. It never opens a display, speaker, network
listener, RF runner or MATLAB process. Human playback and AV sync stay untested.
"""
from __future__ import annotations

import argparse
import array
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
import traceback


def _timing(start, end):
    return dict(clock='monotonic_ns', start_ns=start, end_ns=end,
                elapsed_ns=end - start, elapsed_seconds=(end - start) / 1e9)


def _decode(path, timeout_seconds):
    import gi
    gi.require_version('Gst', '1.0')
    gi.require_version('GstPbutils', '1.0')
    from gi.repository import Gst, GstPbutils

    Gst.init(None)
    timings = {}
    start = time.monotonic_ns()
    info = GstPbutils.Discoverer.new(10 * Gst.SECOND).discover_uri(path.as_uri())
    if info.get_result() != GstPbutils.DiscovererResult.OK:
        raise RuntimeError(f'media discovery failed: {info.get_result()}')
    metadata = dict(duration_seconds=info.get_duration() / Gst.SECOND,
        video=[dict(caps=s.get_caps().to_string(), width=s.get_width(),
                    height=s.get_height(), metadata_fps_n=s.get_framerate_num(),
                    metadata_fps_d=s.get_framerate_denom()) for s in info.get_video_streams()],
        audio=[dict(caps=s.get_caps().to_string(), sample_rate=s.get_sample_rate(),
                    channels=s.get_channels()) for s in info.get_audio_streams()])
    timings['discovery'] = _timing(start, time.monotonic_ns())
    if len(metadata['video']) != 1 or len(metadata['audio']) != 1:
        raise RuntimeError('native AV contract requires exactly one video and one audio track')
    if not math.isfinite(metadata['duration_seconds']) or metadata['duration_seconds'] <= 0:
        raise RuntimeError('invalid media duration')

    pipeline = Gst.parse_launch(
        'uridecodebin name=decoder decoder. ! queue ! videoconvert ! '
        'video/x-raw,format=RGB ! appsink name=video emit-signals=true sync=false '
        'decoder. ! queue ! audioconvert ! '
        'audio/x-raw,format=F32LE,channels=1 ! appsink name=audio emit-signals=true sync=false')
    pipeline.get_by_name('decoder').set_property('uri', path.as_uri())
    tracks = {'video': [], 'audio': []}
    samples = 0
    square_sum = 0.0
    peak = 0.0
    errors = []

    def consume(sink, kind):
        nonlocal samples, square_sum, peak
        try:
            sample = sink.emit('pull-sample')
            if sample is None:
                raise RuntimeError('empty decoded sample')
            buffer = sample.get_buffer()
            ok, mapping = buffer.map(Gst.MapFlags.READ)
            if not ok:
                raise RuntimeError('cannot map decoded buffer')
            try:
                data = bytes(mapping.data)
            finally:
                buffer.unmap(mapping)
            if not data:
                raise RuntimeError('empty decoded buffer')
            tracks[kind].append(dict(
                observed_monotonic_ns=time.monotonic_ns(),
                pts_ns=None if buffer.pts == Gst.CLOCK_TIME_NONE else buffer.pts,
                duration_ns=None if buffer.duration == Gst.CLOCK_TIME_NONE else buffer.duration,
                bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                caps=sample.get_caps().to_string()))
            if kind == 'audio':
                values = array.array('f', data)
                if sys.byteorder != 'little':
                    values.byteswap()
                if any(not math.isfinite(v) for v in values):
                    raise RuntimeError('nonfinite decoded audio samples')
                samples += len(values)
                square_sum += sum(v * v for v in values)
                peak = max(peak, max(map(abs, values), default=0.0))
            return Gst.FlowReturn.OK
        except Exception as exc:
            errors.append(str(exc))
            return Gst.FlowReturn.ERROR

    for kind in tracks:
        pipeline.get_by_name(kind).connect('new-sample', consume, kind)
    start = time.monotonic_ns()
    try:
        if pipeline.set_state(Gst.State.PLAYING) == Gst.StateChangeReturn.FAILURE:
            raise RuntimeError('native decode failed to start')
        message = pipeline.get_bus().timed_pop_filtered(
            timeout_seconds * Gst.SECOND, Gst.MessageType.ERROR | Gst.MessageType.EOS)
        if message is None:
            raise RuntimeError('native AV decode timeout')
        if message.type == Gst.MessageType.ERROR:
            error, debug = message.parse_error()
            raise RuntimeError(f'{error}; {debug}')
        eos = {kind: bool(pipeline.get_by_name(kind).get_property('eos')) for kind in tracks}
    finally:
        pipeline.set_state(Gst.State.NULL)
        timings['decode_to_eos_and_cleanup'] = _timing(start, time.monotonic_ns())
    if errors or not tracks['video'] or not samples or not all(eos.values()):
        raise RuntimeError(f'incomplete native audio/video decode: {errors}')
    return dict(status='PASS', backend=Gst.version_string(), metadata=metadata,
        decode=dict(status='NATIVE_AUDIO_VIDEO_DECODE_TO_EOS_PASS', reached_eos=True,
                    track_eos=eos, video_frames=len(tracks['video']),
                    distinct_video_frames=len({x['sha256'] for x in tracks['video']}),
                    audio_sample_count=samples, audio_rms=math.sqrt(square_sum / samples),
                    audio_peak=peak, decoded_buffers=tracks,
                    audio_measurement='decoded F32LE mono conversion; codec padding is included',
                    timing_note='buffer observation times measure Host processing, not playback cadence'),
        timings=timings, audio_decode='PASS', video_decode='PASS',
        manual_playback='NOT_RUN', speaker_output='NOT_RUN', av_sync='NOT_QUALIFIED')


def validate(path, root, phase):
    """Signature-compatible replacement for application.media_validate."""
    from .common import descriptor, put, require, sha

    path = Path(path).resolve()
    root = Path(root).resolve()
    require(path.is_file() and path.is_relative_to(root), 'MEDIA_PATH', path)
    require(phase in ('input', 'output'), 'MEDIA_PHASE', phase)
    before = sha(path)
    worker = Path(__file__).resolve()
    argv = ['/usr/bin/python3', '-B', str(worker), '--worker', '--input', str(path),
            '--timeout-seconds', '30']
    put(root / f'{phase}_native_command.json', dict(argv=argv, worker=descriptor(worker)))
    start = time.monotonic_ns()
    result = dict(status='FAIL', input=descriptor(path, root),
                  input_path_basis='media receipt directory',
                  scope='Host-only decode of assembled bytes; not RF or human playback',
                  manual_playback='NOT_RUN', speaker_output='NOT_RUN', av_sync='NOT_QUALIFIED')
    try:
        process = subprocess.run(argv, capture_output=True, text=True, timeout=50)
        (root / f'{phase}_native.stdout.json').write_text(process.stdout)
        (root / f'{phase}_native.stderr.txt').write_text(process.stderr)
        result['returncode'] = process.returncode
        payload = json.loads(process.stdout)
        result['native'] = payload
        require(process.returncode == 0 and payload.get('status') == 'PASS',
                'NATIVE_MEDIA_FAILED', payload.get('error', process.stderr))
        require(sha(path) == before, 'MEDIA_INPUT_CHANGED', path)
        result.update(status='PASS', audio_decode='PASS', video_decode='PASS',
                      full_media_decode=dict(status='PASS', backend=payload['backend']),
                      video_frame_decode=dict(status='PASS', frames_decoded=payload['decode']['video_frames']),
                      metadata=payload['metadata'])
    except BaseException as exc:
        result.update(error=str(exc), error_type=type(exc).__name__, traceback=traceback.format_exc())
        raise
    finally:
        result['timing'] = _timing(start, time.monotonic_ns())
        put(root / f'{phase}_media.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', action='store_true', required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--timeout-seconds', type=int, default=30)
    args = parser.parse_args()
    start = time.monotonic_ns()
    try:
        if not 1 <= args.timeout_seconds <= 30:
            raise ValueError('worker timeout must be 1..30 seconds')
        result = _decode(args.input.resolve(), args.timeout_seconds)
        code = 0
    except BaseException as exc:
        result = dict(status='FAIL', error=str(exc), error_type=type(exc).__name__,
                      traceback=traceback.format_exc())
        code = 1
    result['worker_timing'] = _timing(start, time.monotonic_ns())
    print(json.dumps(result, allow_nan=False))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
