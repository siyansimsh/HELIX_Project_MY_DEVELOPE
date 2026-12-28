"""USB webcam image source for demo_prep_007 (demo.py --webcam DEVICE; scripts/demo-day-joint --tuned --webcam DEVICE).

Replaces the phone page as the camera: no phone page, pairing, QR or Tailscale Serve. Host side only; the RF, decoder,
sensing, CRC/SHA, authorization and stop paths are the existing ones.

Capture  : one GStreamer process (gst-launch-1.0, already installed; no ffmpeg/OpenCV on this host):
             v4l2src device=DEV ! decodebin ! videoconvert ! videorate max-rate=15 ! videoscale ! video/x-raw,width=320,pixel-aspect-ratio=1/1
             ! jpegenc quality=90 ! fdsink fd=1
           The caps after v4l2src limit the camera mode to <= 1280x720 (v4l2src then takes the largest mode and rate in
           that range); videoscale keeps the aspect ratio. A reader thread splits stdout into JPEGs (FFD8 ... FFD9) and
           keeps only the newest one.
           TEST_PATTERN (no webcam on this host): videotestsrc is-live=true pattern=smpte 640x480 at 30 fps with the
           running time drawn in the centre (timeoverlay ! videoconvert to I420) replaces v4l2src; every later element and all Python code
           are the same.
Capture time: time.monotonic_ns() of this Host (CLOCK_MONOTONIC, the clock of published_ns and of the dashboard's
           display_loads onload_host_ns) taken when the last byte of that JPEG has been read from the GStreamer pipe.
           It does not include the camera exposure, USB transfer or GStreamer's decode/scale/encode before that point.
Frame    : the phone page's rule (web/phone/phone.js jpeg()): cover crop, scale = max(W/w, H/h), centred, onto the
           session camera_profile W x H (160 x 90 for one TB); JPEG quality ladder 80, 65, 50, 36, 24, 13, 6, 1 (phone:
           .8 ... .01), the first <= camera_profile max_bytes (2544 B = one QPSK TB) is sent, otherwise none.
Send     : demo_prep_002b/producer.py's local ingress authorization (ingress/SERVICE.json localhost origin, the
           'camera' token of ingress/CREDENTIALS.json, Bearer + Origin), POST /api/camera with X-Camera-Source
           usb-webcam. X-Camera-Performance-Ms carries the capture time in ms of the same Host CLOCK_MONOTONIC (the
           ingress keeps its fixed camera_clock text). Latest only: one POST in flight, each POST takes the newest
           captured frame; no queue in this program (the session's camera gate keeps one replaceable slot). Period as
           the phone page: the next capture is due upload_period_s after this one; 55 ms after each admission.
           A refused POST (429 capacity/deadline reasons, 409, network) is recorded and the frame dropped; the next
           newest frame is tried 0.25 s later. Nothing in this program stops the session.
Loss     : no frame for 2 s, the pipeline exiting, or the device node missing -> state DISCONNECTED (written to
           WEBCAM_STATE.json and WEBCAM.jsonl); no POST while disconnected, so the joint schedule sends its existing
           frame101 SENSE fallback; the pipeline is restarted every second and frames resume when the device is back.
Records  : WEBCAM.jsonl (append: states, every POST with frame ids, capture_ns, SHA-256, size, quality, result),
           WEBCAM_STATE.json (current state, for the dashboard), WEBCAM.json at session end (receipt(): capture to
           display, median / p95).
"""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from PIL import Image

SCHEMA = 'HELIX_USB_WEBCAM_V1'
SOURCE_ID = 'usb-webcam'
TEST_PATTERN = 'test-pattern'
QUALITIES = (80, 65, 50, 36, 24, 13, 6, 1)
STALL_S = 2.0
RESTART_S = 1.0
RETRY_S = .25
ADMIT_GAP_S = .055
REFUSED = ('COMM_QUOTA_EXHAUSTED', 'COMM_CAPACITY_COMMITTED', 'GRID_QUOTA_UNAVAILABLE', 'CAMERA_QUEUE_FULL',
           'SESSION_DEADLINE', 'SESSION_STOPPED')
CAPTURE_POINT = ('Host time.monotonic_ns() (CLOCK_MONOTONIC) when the last byte of the JPEG has been read from the '
                 'GStreamer pipe; excludes camera exposure, USB transfer and GStreamer decode/scale/encode before it')
DISPLAY_POINT = ('display_loads/<frame>.json onload_host_ns: the dashboard <img> onload, posted by the browser to '
                 '/api/jpeg-loaded and stamped with the same Host CLOCK_MONOTONIC on arrival (only when a dashboard '
                 'is open in live mode); publication: published_ns of STAGES.jsonl (event visible to the dashboard)')
SOURCE_TEXT = '影像來源：USB webcam（接在 Host）'
TAIL = ('decodebin', '!', 'videoconvert', '!', 'videorate', 'max-rate=15', '!', 'videoscale', '!',
        'video/x-raw,width=320,pixel-aspect-ratio=1/1', '!', 'jpegenc', 'quality=90', '!', 'fdsink', 'fd=1')


def gst_binary():
    return shutil.which('gst-launch-1.0')


def pipeline(device):
    """gst-launch-1.0 argv for DEVICE (a V4L2 node) or TEST_PATTERN."""
    if device == TEST_PATTERN:
        head = ('videotestsrc', 'is-live=true', 'pattern=smpte', '!', 'video/x-raw,width=640,height=480,framerate=30/1',
                '!', 'timeoverlay', 'halignment=center', 'valignment=center', 'font-desc=Sans 72', '!',
                'videoconvert', '!', 'video/x-raw,format=I420', '!')
    else:
        head = ('v4l2src', 'device=' + device, '!',
                'video/x-raw,width=[160,1280],height=[90,720];image/jpeg,width=[160,1280],height=[90,720]', '!')
    return [gst_binary() or 'gst-launch-1.0', '-q', *head, *TAIL]


def check_device(device, presence=None):
    """None when usable now, else the reason (for the start check and the state records). presence (shim only, with
    TEST_PATTERN): a path standing in for the device node, so a test can unplug and replug the test pattern."""
    if device == TEST_PATTERN:
        return None if presence is None or os.path.exists(presence) else 'DEVICE_MISSING'
    if not os.path.exists(device):
        return 'DEVICE_MISSING'
    if not os.access(device, os.R_OK | os.W_OK):
        return 'DEVICE_NO_PERMISSION'
    return None


def access_problem(device, user=None):
    """None when this user can open the V4L2 node DEVICE now; else (code, text): the reason and the fix in Chinese,
    for people to read (webcam_probe.py, run_webcam.py). Runs no sudo and changes nothing."""
    import glob
    import grp
    import pwd
    import stat
    user = user or pwd.getpwuid(os.getuid()).pw_name
    nodes = sorted(glob.glob('/dev/video*'))
    if not device.startswith('/dev/'):
        return 'NOT_A_DEVICE_PATH', f'{device} 不是裝置路徑；請給 /dev/videoN（目前有：{" ".join(nodes) or "無"}）'
    if not os.path.exists(device):
        ids = sorted(glob.glob('/dev/v4l/by-id/*'))
        return 'DEVICE_MISSING', '\n'.join([
            f'找不到 {device}：webcam 沒插上、還沒被系統認到，或裝置編號不同。',
            f'目前的 /dev/video*：{" ".join(nodes) or "無"}' + (f'；by-id：{" ".join(ids)}' if ids else ''),
            '請插上 webcam 後等幾秒再試；lsusb 看得到相機但沒有 /dev/video* 時，查 sudo dmesg | tail -20 的 uvcvideo 訊息。'])
    st = os.stat(device)
    if not stat.S_ISCHR(st.st_mode):
        return 'NOT_A_DEVICE', f'{device} 不是字元裝置（V4L2 節點應為 crw-rw----）'
    if os.access(device, os.R_OK | os.W_OK):
        return None
    group = grp.getgrgid(st.st_gid).gr_name
    member = st.st_gid in os.getgroups()
    in_db = user in grp.getgrgid(st.st_gid).gr_mem
    why = [f'{user} 沒有 {device} 的讀寫權限（擁有者 {pwd.getpwuid(st.st_uid).pw_name}、群組 {group}、權限 {stat.filemode(st.st_mode)}）。',
           f'原因：{user} 目前的程序不在 {group} 群組'
           + ('（群組設定裡已有，但這個登入是加入前開的，要重新登入才生效）' if in_db and not member else '')
           + '；桌面登入（seat0）通常會自動給 ACL，但只在那個登入處於前景時有效，SSH／遠端桌面的程序不一定拿得到。',
           '修正（擇一，需要你自己用 sudo）：',
           f'  暫時（拔插或重開機後失效）：sudo setfacl -m u:{user}:rw {device}',
           f'  永久：sudo usermod -aG {group} {user}，然後登出再登入（或開新的終端機登入；已開的 shell 可先用 newgrp {group}）',
           f'確認：getfacl {device}；id {user}']
    return 'DEVICE_NO_PERMISSION', '\n'.join(why)


def jpeg_end(buffer, start):
    """Index after the EOI of the JPEG whose SOI is at start, or None while incomplete. Walks the marker segments
    (lengths) and the entropy-coded data after each SOS, where FF is followed by 00 or RST0..7 only, so a byte pair
    FF D9 inside a table cannot end the image early."""
    i, n = start + 2, len(buffer)
    while True:
        while i < n and buffer[i] == 0xFF and i + 1 < n and buffer[i + 1] == 0xFF:
            i += 1                                     # fill bytes
        if i + 1 >= n:
            return None
        if buffer[i] != 0xFF:
            raise ValueError('JPEG marker expected')
        marker = buffer[i + 1]
        if marker == 0xD9:
            return i + 2
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        if i + 3 >= n:
            return None
        i += 2 + ((buffer[i + 2] << 8) | buffer[i + 3])
        if marker != 0xDA:
            continue
        while True:                                    # entropy-coded segment
            j = buffer.find(b'\xff', i)
            if j < 0 or j + 1 >= n:
                return None
            if buffer[j + 1] == 0x00 or 0xD0 <= buffer[j + 1] <= 0xD7:
                i = j + 2
                continue
            i = j
            break


def split_jpegs(buffer):
    """Complete JPEGs (SOI FFD8FF ... EOI FFD9) at the start of buffer and the unread rest."""
    frames = []
    while True:
        start = buffer.find(b'\xff\xd8\xff')
        if start < 0:
            return frames, buffer[-2:]
        try:
            end = jpeg_end(buffer, start)
        except ValueError:                             # not a JPEG start: skip that SOI
            buffer = buffer[start + 2:]
            continue
        if end is None:
            return frames, buffer[start:]
        frames.append(buffer[start:end])
        buffer = buffer[end:]


def cover(image, width, height):
    """phone.js jpeg(): scale = max(W/w, H/h), drawn centred on a W x H canvas (cover crop)."""
    image = image.convert('RGB')
    scale = max(width / image.width, height / image.height)
    w, h = image.width * scale, image.height * scale
    left, top = (w - width) / 2 / scale, (h - height) / 2 / scale
    box = (left, top, left + width / scale, top + height / scale)
    return image.resize((width, height), Image.Resampling.BILINEAR, box=box)


def encode(jpeg, profile):
    """(bytes, quality) of the first ladder step within profile max_bytes; ValueError when none fits."""
    with Image.open(io.BytesIO(jpeg)) as raw:
        raw.load()
        size = (raw.width, raw.height)
        frame = cover(raw, profile['width'], profile['height'])
    for q in QUALITIES:
        out = io.BytesIO()
        frame.save(out, 'JPEG', quality=q)
        data = out.getvalue()
        if len(data) <= profile['max_bytes']:
            return data, q, size
    raise ValueError(f"JPEG over {profile['max_bytes']} B at every quality")


class Ledger:
    """WEBCAM.jsonl (append, flushed) and WEBCAM_STATE.json (atomic replace)."""
    def __init__(self, root):
        self.root = Path(root)
        self.lock = threading.Lock()
        self.stream = (self.root / 'WEBCAM.jsonl').open('x', buffering=1)
        self.state = None

    def write(self, **row):
        row.setdefault('monotonic_ns', time.monotonic_ns())
        with self.lock:
            if self.stream.closed:
                return
            self.stream.write(json.dumps(row, allow_nan=False) + '\n')

    def set_state(self, state, reason=None, **extra):
        with self.lock:
            if self.state == (state, reason):
                return
            self.state = (state, reason)
        t = time.monotonic_ns()
        self.write(kind='STATE', state=state, reason=reason, monotonic_ns=t, **extra)
        path = self.root / 'WEBCAM_STATE.json'
        tmp = path.with_name('.WEBCAM_STATE.json.tmp')
        tmp.write_text(json.dumps(dict(schema=SCHEMA, state=state, reason=reason, since_ns=t, **extra)))
        os.replace(tmp, path)

    def close(self):
        with self.lock:
            self.stream.close()


class Capture:
    """The GStreamer process and the newest JPEG with its capture time. Restarts the process after loss."""
    def __init__(self, device, ledger, popen=subprocess.Popen, clock=time.monotonic_ns, presence=None):
        self.device, self.ledger, self.popen, self.clock = device, ledger, popen, clock
        self.presence = presence
        self.cond = threading.Condition()
        self.latest = None            # (capture_ns, sequence, jpeg)
        self.sequence = 0
        self.proc = None
        self.closed = False
        self.starts = 0
        self.disconnects = 0
        self.connected = False
        self.thread = threading.Thread(target=self.run, name='webcam-capture', daemon=True)

    def start(self):
        self.thread.start()
        return self

    def frame(self, newer_than=0, max_age_ns=int(STALL_S * 1e9)):
        """Newest frame captured after sequence newer_than and within max_age_ns, else None."""
        with self.cond:
            item = self.latest
        if item is None or item[1] <= newer_than or self.clock() - item[0] > max_age_ns:
            return None
        return item

    def lost(self, reason, **extra):
        with self.cond:
            was, self.connected = self.connected, False
            self.latest = None
        if was:
            self.disconnects += 1
        self.ledger.set_state('DISCONNECTED', reason, device=self.device, disconnects=self.disconnects, **extra)

    def run(self):
        while not self.closed:
            why = check_device(self.device, self.presence)
            if why:
                self.lost(why)
                self.wait(RESTART_S)
                continue
            try:
                self.proc = self.popen(pipeline(self.device), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE)
            except OSError as exc:
                self.lost('PIPELINE_START_FAILED', error=str(exc))
                self.wait(RESTART_S)
                continue
            self.starts += 1
            self.ledger.write(kind='PIPELINE', start=self.starts, pid=self.proc.pid, argv=pipeline(self.device))
            reason = self.read(self.proc)
            self.stop_process()
            if self.closed:
                break
            self.lost(reason, start=self.starts)
            self.wait(RESTART_S)

    def read(self, proc):
        """Read JPEGs until EOF or a stall; returns the reason the stream ended."""
        fd = proc.stdout.fileno()
        os.set_blocking(fd, False)
        buffer, last = b'', self.clock() + int(3 * 1e9)    # 5 s for the first frame after a (re)start
        import selectors
        with selectors.DefaultSelector() as sel:
            sel.register(fd, selectors.EVENT_READ)
            while not self.closed:
                if sel.select(.1):
                    try:
                        chunk = os.read(fd, 1 << 16)
                    except BlockingIOError:
                        continue
                    if not chunk:
                        return 'PIPELINE_EXITED'
                    frames, buffer = split_jpegs(buffer + chunk)
                    if frames:
                        t = self.clock()
                        last = t
                        with self.cond:
                            self.sequence += 1
                            self.latest = (t, self.sequence, frames[-1])
                            first, self.connected = not self.connected, True
                            self.cond.notify_all()
                        if first:
                            self.ledger.set_state('CONNECTED', None, device=self.device, start=self.starts)
                    if len(buffer) > 8 << 20:
                        return 'PIPELINE_OUTPUT_INVALID'
                elif proc.poll() is not None:
                    return 'PIPELINE_EXITED'
                if self.clock() - last > STALL_S * 1e9:
                    return 'NO_FRAME_2S'
                if check_device(self.device, self.presence) == 'DEVICE_MISSING':
                    return 'DEVICE_MISSING'
        return 'CLOSED'

    def stop_process(self):
        proc, self.proc = self.proc, None
        if proc is None:
            return
        err = b''
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        try:
            err = proc.stderr.read() or b''
        except (OSError, ValueError):
            pass
        for stream in (proc.stdout, proc.stderr):
            try:
                stream.close()
            except (OSError, AttributeError):
                pass
        self.ledger.write(kind='PIPELINE_END', pid=proc.pid, rc=proc.returncode,
                          stderr=err[-400:].decode(errors='replace'))

    def wait(self, seconds):
        end = time.monotonic() + seconds
        while not self.closed and time.monotonic() < end:
            time.sleep(.05)

    def close(self):
        self.closed = True
        proc = self.proc
        if proc is not None and proc.poll() is None:
            proc.terminate()
        if self.thread.is_alive():
            self.thread.join(5)
        self.stop_process()


class Sender:
    """Posts the newest captured frame to the session's local /api/camera, every upload_period_s, latest only."""
    def __init__(self, root, capture, ledger, upload_period, profile):
        self.root, self.capture, self.ledger = Path(root), capture, ledger
        self.period, self.profile = upload_period, profile
        self.closed = False
        self.frame_id = 0
        self.counts = dict(posted=0, accepted=0, refused=0, failed=0, encode_failed=0)
        self.thread = threading.Thread(target=self.run, name='webcam-sender', daemon=True)

    def start(self):
        self.thread.start()
        return self

    def ended(self):
        return self.closed or any((self.root / p).exists() for p in ('STOP_REQUEST.json', 'TDM_RECEIPT.json', 'END.json'))

    def read(self, name):
        return json.loads((self.root / name).read_bytes())

    def active(self, ready):
        if self.ended():
            return False
        try:
            deadline = self.read('LEASE.json')['deadline_ns'] if ready.get('renewable') else ready['deadline_ns']
        except (OSError, ValueError, KeyError):
            deadline = ready['deadline_ns']
        return time.monotonic_ns() < deadline

    def sleep(self, seconds):
        end = time.monotonic() + seconds
        while not self.closed and time.monotonic() < end:
            time.sleep(max(0, min(.02, end - time.monotonic())))

    def run(self):
        try:
            self.loop()
        except Exception as exc:          # never stops the session; recorded
            self.ledger.write(kind='SENDER_ERROR', error=f'{type(exc).__name__}: {exc}')

    def loop(self):
        while not (self.root / 'ingress/SERVICE.json').exists():
            if self.ended():
                return
            self.sleep(.05)
        url = self.read('ingress/SERVICE.json')['origin']
        if urlsplit(url).hostname not in ('localhost', '127.0.0.1', '::1'):
            raise ValueError('localhost ingress required')
        token = self.read('ingress/CREDENTIALS.json')['camera']
        while not (self.root / 'CAMERA_READY.json').exists():
            if self.ended():
                return
            self.sleep(.05)
        ready = self.read('CAMERA_READY.json')
        self.ledger.write(kind='READY', run_id=ready.get('run_id'))
        due, seen = time.monotonic(), 0
        while self.active(ready):
            self.sleep(max(0, due - time.monotonic()))
            if not self.active(ready):
                break
            item = self.capture.frame(seen)
            if item is None:
                self.sleep(.02)
                continue
            capture_ns, seen, raw = item
            due = time.monotonic() + self.period
            try:
                data, quality, source_size = encode(raw, self.profile)
            except (ValueError, OSError) as exc:
                self.counts['encode_failed'] += 1
                self.ledger.write(kind='ENCODE_FAILED', capture_ns=capture_ns, error=str(exc))
                continue
            self.frame_id += 1
            sha = hashlib.sha256(data).hexdigest()
            row = dict(kind='POST', camera_frame_id=self.frame_id, capture_ns=capture_ns, sequence=seen,
                       jpeg_sha256=sha, size_bytes=len(data), quality=quality, source_size=list(source_size))
            headers = {'Authorization': 'Bearer ' + token, 'Origin': url, 'Content-Type': 'image/jpeg',
                       'X-Camera-Source': SOURCE_ID, 'X-Frame-Id': str(self.frame_id),
                       'X-Camera-Unix-Ns': str(time.time_ns()), 'X-Camera-Performance-Ms': repr(capture_ns / 1e6)}
            self.counts['posted'] += 1
            post_ns = time.monotonic_ns()
            try:
                with urlopen(Request(url + '/api/camera', data=data, headers=headers), timeout=5) as response:
                    receipt = json.load(response)
            except HTTPError as exc:
                with exc:
                    try:
                        reason = json.load(exc).get('error')
                    except ValueError:
                        reason = None
                self.counts['refused'] += 1
                self.ledger.write(**row, post_ns=post_ns, result='REFUSED', http=exc.code, reason=reason)
                due = time.monotonic() + RETRY_S
                continue
            except (URLError, OSError, ValueError) as exc:
                self.counts['failed'] += 1
                self.ledger.write(**row, post_ns=post_ns, result='POST_FAILED', error=str(exc))
                due = time.monotonic() + RETRY_S
                continue
            done = time.monotonic_ns()
            if receipt.get('jpeg_sha256') != sha or receipt.get('camera_frame_id') != self.frame_id:
                self.counts['failed'] += 1
                self.ledger.write(**row, post_ns=post_ns, result='RECEIPT_MISMATCH', receipt=receipt)
                continue
            self.counts['accepted'] += 1
            self.ledger.write(**row, post_ns=post_ns, accepted_ns=done, result='ACCEPTED',
                              wire_frame_id=receipt.get('frame_id'), state=receipt.get('state'))
            self.sleep(ADMIT_GAP_S)

    def close(self):
        self.closed = True
        if self.thread.is_alive():
            self.thread.join(7)


class Webcam:
    """Capture + Sender for one session root. start() after the session's ingress service starts."""
    def __init__(self, root, device, upload_period, profile, presence=None):
        self.root, self.device = Path(root), device
        self.ledger = Ledger(root)
        self.ledger.set_state('STARTING', None, device=device)
        self.capture = Capture(device, self.ledger, presence=presence)
        self.sender = Sender(root, self.capture, self.ledger, upload_period, profile)

    def start(self):
        self.capture.start()
        self.sender.start()
        return self

    def close(self):
        self.sender.close()
        self.capture.close()
        self.ledger.set_state('CLOSED', None, device=self.device, disconnects=self.capture.disconnects)
        self.ledger.close()


def describe(device, profile, upload_period, presence=None):
    """The TDM_CONFIG.json webcam block."""
    return dict(schema=SCHEMA, device=device, test_pattern=device == TEST_PATTERN, source_id=SOURCE_ID,
                test_presence=str(presence) if presence is not None else None,
                gst_launch=gst_binary(), pipeline=pipeline(device)[1:], capture_point=CAPTURE_POINT,
                frame_rule='phone.js cover crop to camera_profile, quality ladder ' + ','.join(map(str, QUALITIES))
                           + ' <= camera_profile max_bytes', width=profile['width'], height=profile['height'],
                max_bytes=profile['max_bytes'], upload_period_s=upload_period, send='LATEST_ONLY_NO_QUEUE',
                on_loss='DISCONNECTED: no POST; joint FRAME101_SENSE_WHEN_NO_NEW_JPEG; restart every 1 s')


# ---- latency (live dashboard and the session-end receipt use the same computation) ----

def nearest(xs, f):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, max(0, math.ceil(f * len(xs)) - 1))] if xs else None


def summary(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return dict(n=0, median=None, p95=None, max=None)
    return dict(n=len(xs), median=statistics.median(xs), p95=nearest(xs, .95), max=max(xs))


class LatencyView:
    """Incremental capture -> display / publication join by JPEG SHA-256 (WEBCAM.jsonl ACCEPTED rows, STAGES.jsonl,
    events/NNNN.json FRAME_COMPLETE, display_loads/*.json)."""
    def __init__(self, root):
        self.root = Path(root)
        self.offsets = {}
        self.capture = {}            # jpeg sha -> capture_ns
        self.published = {}          # event -> published_ns
        self.images = {}             # event -> (sha, frame file id)
        self.checked = 0
        self.displayed = {}          # frame file id -> onload_host_ns
        self.lock = threading.Lock()

    def lines(self, name):
        path = self.root / name
        if not path.is_file():
            return []
        with path.open('rb') as f:
            f.seek(self.offsets.get(name, 0))
            data = f.read()
        cut = data.rfind(b'\n') + 1
        self.offsets[name] = self.offsets.get(name, 0) + cut
        return [json.loads(l) for l in data[:cut].splitlines() if l.strip()]

    def refresh(self):
        for row in self.lines('WEBCAM.jsonl'):
            if row.get('kind') == 'POST' and row.get('result') == 'ACCEPTED':
                self.capture.setdefault(row['jpeg_sha256'], row['capture_ns'])
        for row in self.lines('STAGES.jsonl'):
            self.published[row['event']] = row['published_ns']
        latest = 0
        if (self.root / 'LATEST.json').is_file():
            latest = json.loads((self.root / 'LATEST.json').read_bytes())['number']
        while self.checked < latest:
            path = self.root / 'events' / f'{self.checked + 1:04d}.json'
            if not path.is_file():
                break
            e = json.loads(path.read_bytes())
            if e.get('delivery') == 'FRAME_COMPLETE':
                self.images[e['number']] = (e['frame']['sha256'], int(Path(e['frame']['path']).stem))
            self.checked += 1
        folder = self.root / 'display_loads'
        if folder.is_dir():
            for p in folder.glob('*.json'):
                fid = int(p.stem)
                if fid not in self.displayed:
                    try:
                        self.displayed[fid] = json.loads(p.read_bytes())['onload_host_ns']
                    except (OSError, ValueError, KeyError):
                        pass

    def rows(self):
        out = []
        for number, (sha, fid) in sorted(self.images.items()):
            cap = self.capture.get(sha)
            pub = self.published.get(number)
            shown = self.displayed.get(fid)
            out.append(dict(event=number, frame=fid, jpeg_sha256=sha, capture_ns=cap,
                            capture_to_publication_s=(pub - cap) / 1e9 if cap is not None and pub else None,
                            capture_to_display_s=(shown - cap) / 1e9 if cap is not None and shown else None))
        return out

    def state(self):
        with self.lock:
            self.refresh()
            rows = self.rows()
        current = None
        if (self.root / 'WEBCAM_STATE.json').is_file():
            try:
                current = json.loads((self.root / 'WEBCAM_STATE.json').read_bytes())
            except ValueError:
                current = None
        return dict(schema=SCHEMA + '_LIVE', source_text=SOURCE_TEXT, state=current,
                    capture_to_display_s=summary([r['capture_to_display_s'] for r in rows]),
                    capture_to_publication_s=summary([r['capture_to_publication_s'] for r in rows]),
                    images=len(rows), matched=sum(r['capture_ns'] is not None for r in rows),
                    capture_point=CAPTURE_POINT, display_point=DISPLAY_POINT)


def receipt(root, cfg):
    """WEBCAM.json at session end (written by demo.py after the session's products are closed)."""
    root = Path(root)
    view = LatencyView(root)
    view.refresh()
    rows = view.rows()
    ledger = [json.loads(l) for l in (root / 'WEBCAM.jsonl').read_bytes().splitlines() if l.strip()]
    posts = [r for r in ledger if r.get('kind') == 'POST']
    accepted = [r for r in posts if r['result'] == 'ACCEPTED']
    states = [r for r in ledger if r.get('kind') == 'STATE']
    caps = [r['capture_ns'] for r in accepted]
    outages, start = [], None
    for r in states:
        if r['state'] == 'DISCONNECTED' and start is None:
            start = r
        elif r['state'] == 'CONNECTED' and start is not None:
            outages.append(dict(from_ns=start['monotonic_ns'], to_ns=r['monotonic_ns'], reason=start['reason'],
                                seconds=(r['monotonic_ns'] - start['monotonic_ns']) / 1e9))
            start = None
    if start is not None:
        outages.append(dict(from_ns=start['monotonic_ns'], to_ns=None, reason=start['reason'], seconds=None))
    out = dict(schema=SCHEMA + '_RECEIPT', camera_source=cfg.get('camera_source'), webcam=cfg.get('webcam'),
               capture_point=CAPTURE_POINT, display_point=DISPLAY_POINT, clock='CLOCK_MONOTONIC (time.monotonic_ns)',
               posts=len(posts), accepted=len(accepted),
               refused={k: sum(str(r.get('reason')) == k for r in posts if r['result'] == 'REFUSED')
                        for k in sorted({str(r.get('reason')) for r in posts if r['result'] == 'REFUSED'})},
               post_failed=sum(r['result'] in ('POST_FAILED', 'RECEIPT_MISMATCH') for r in posts),
               encode_failed=sum(r.get('kind') == 'ENCODE_FAILED' for r in ledger),
               sender_errors=[r['error'] for r in ledger if r.get('kind') == 'SENDER_ERROR'],
               pipeline_starts=sum(r.get('kind') == 'PIPELINE' for r in ledger),
               disconnects=sum(r['state'] == 'DISCONNECTED' for r in states), outages=outages,
               jpeg_bytes=summary([r['size_bytes'] for r in accepted]),
               quality=summary([r['quality'] for r in accepted]),
               capture_interval_s=summary([(b - a) / 1e9 for a, b in zip(caps, caps[1:])]),
               capture_to_admission_s=summary([(r['accepted_ns'] - r['capture_ns']) / 1e9 for r in accepted]),
               displayed_images=len(rows), matched_images=sum(r['capture_ns'] is not None for r in rows),
               capture_to_display_s=summary([r['capture_to_display_s'] for r in rows]),
               capture_to_publication_s=summary([r['capture_to_publication_s'] for r in rows]),
               images=rows)
    return out
