"""Check that a USB webcam can be read and save one frame as the session would send it (no RF, no board, no session).

Usage (repo HELIX_REALTIME_SISO_ISAC/):
  /home/lab609/.venv/bin/python3 -B results/demo_prep_007/webcam_probe.py /dev/video0 [--seconds 4] [--out DIR]
DEVICE may also be test-pattern (GStreamer videotestsrc, for checking this program without a camera).

Steps: the access check of webcam.access_problem() (missing node / no permission: prints the reason and the sudo fix
for you to run; nothing is changed here) -> the same GStreamer pipeline as demo.py --webcam (webcam.pipeline) for
--seconds -> the newest frame -> webcam.encode() with the one-TB camera profile (160x90 cover crop, quality ladder,
<= max_bytes) -> DIR/SOURCE.jpg (pipeline output, 320 px wide), DIR/FRAME_160x90.jpg (what would be sent), PROBE.json.
DIR defaults to results/webcam_probe_<YYYYmmdd_HHMMSS>/ (new; never overwritten).
Exit: 0 frame saved, 2 access problem, 3 capture or encode failed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import selectors
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'src'))
sys.path.insert(0, str(HERE.parents[2]))   # repo root: tools.helix_isac_demo (imported by camera.py)
import webcam  # noqa: E402
from helix_isac.communication.camera import jpeg_capture_profile  # noqa: E402


def capture(device, seconds):
    """(frames seen, newest JPEG or None, seconds to the first frame, stderr tail)."""
    proc = subprocess.Popen(webcam.pipeline(device), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    sel = selectors.DefaultSelector()
    sel.register(proc.stdout, selectors.EVENT_READ)
    os.set_blocking(proc.stdout.fileno(), False)
    began, buf, newest, count, first = time.monotonic(), b'', None, 0, None
    try:
        while time.monotonic() - began < seconds and proc.poll() is None:
            if not sel.select(.2):
                continue
            chunk = proc.stdout.read(1 << 16)
            if not chunk:
                break
            frames, buf = webcam.split_jpegs(buf + chunk)
            if frames:
                first = first or time.monotonic() - began
                count += len(frames)
                newest = frames[-1]
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        err = proc.stderr.read().decode(errors='replace')
    return count, newest, first, err.strip().splitlines()[-8:]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('device')
    ap.add_argument('--seconds', type=float, default=4.0)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args(argv)
    out = a.out or HERE.parent / time.strftime('webcam_probe_%Y%m%d_%H%M%S')
    if not webcam.gst_binary():
        print('找不到 gst-launch-1.0（GStreamer），無法讀 webcam。', file=sys.stderr)
        return 3
    if a.device != webcam.TEST_PATTERN:
        problem = webcam.access_problem(a.device)
        if problem:
            print(f'[{problem[0]}]\n{problem[1]}', file=sys.stderr)
            return 2
    print(f'讀取 {a.device} {a.seconds:g} 秒（與 demo.py --webcam 同一條 GStreamer 管線）…', flush=True)
    count, newest, first, err = capture(a.device, a.seconds)
    rec = dict(schema='HELIX_USB_WEBCAM_PROBE_V1', device=a.device, user=os.environ.get('USER'),
               pipeline=webcam.pipeline(a.device), seconds=a.seconds, frames=count,
               first_frame_s=None if first is None else round(first, 3),
               fps=None if first is None or count < 2 else round((count - 1) / max(a.seconds - first, 1e-3), 2),
               gst_stderr_tail=err)
    if newest is None:
        print(f'{a.seconds:g} 秒內沒有讀到任何畫面。GStreamer 訊息：', file=sys.stderr)
        for line in err or ['（無）']:
            print('  ' + line, file=sys.stderr)
        print('常見原因：相機被別的程式占用（瀏覽器、會議軟體、cheese）；選到 metadata 節點（UVC 相機常有兩個節點，'
              '影像通常是編號較小的 /dev/videoN，換另一個試）；USB 頻寬或線材問題。', file=sys.stderr)
        return 3
    profile = jpeg_capture_profile(1)
    try:
        data, quality, size = webcam.encode(newest, profile)
    except (ValueError, OSError) as exc:
        print(f'畫面無法壓到 {profile["max_bytes"]} B 以內：{exc}', file=sys.stderr)
        return 3
    out.mkdir(parents=True, exist_ok=False)
    (out / 'SOURCE.jpg').open('xb').write(newest)
    (out / 'FRAME_160x90.jpg').open('xb').write(data)
    rec.update(source=dict(size=list(size), bytes=len(newest)),
               frame=dict(width=profile['width'], height=profile['height'], bytes=len(data), quality=quality,
                          max_bytes=profile['max_bytes'], sha256=hashlib.sha256(data).hexdigest()))
    (out / 'PROBE.json').open('x').write(json.dumps(rec, indent=2, ensure_ascii=False) + '\n')
    print(f'OK：{count} 張（約 {rec["fps"]} fps，第一張 {rec["first_frame_s"]} s），來源 {size[0]}×{size[1]}，'
          f'送出版 {profile["width"]}×{profile["height"]} {len(data)} B（quality {quality}，上限 {profile["max_bytes"]} B）')
    print(f'看畫面：{out / "FRAME_160x90.jpg"}（原始：{out / "SOURCE.jpg"}）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
