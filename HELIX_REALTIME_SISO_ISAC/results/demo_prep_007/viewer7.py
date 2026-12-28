"""demo_prep_005/viewer.py (loaded unchanged) plus the tuned strip of demo_prep_007.

Display and records only (no control):
  * /api/tuned?event=N: CRC of the JOINT bursts up to event N, with w1 only and with re-decode kept apart, and for
    event N the window that gave its verdict (decode_window), the re-decode candidates and attempts;
  * /api/sensing?event=N: the motion-strength series (q_b in dB, sensing7.py = segment_rd.py definition) of the
    SENSE / JOINT events up to N with their flags (EXTRA_NOISE, INCOMPLETE, EMPTY, fallback), and the static-removed
    RD crop of the latest such event up to N, with the fixed colour scale. Values only: nothing is labelled as a
    detection, and the axes are bin indices (no absolute range or velocity);
  * /tuned.js draws the status line, the motion-strength panel and, inside the diagnostics, the tuned / joint detail
    strips and the static-removed RD; it follows the same event as the other panels. Layout: see page_edit.
USB webcam sessions (TDM_CONFIG camera_source USB_WEBCAM, demo.py --webcam; webcam.py): webcam_page adds the source line
「影像來源：USB webcam（接在 Host）」 and capture -> display median / p95 to the status line, an outage notice on the image,
and /webcam.js, which polls /api/webcam (webcam.LatencyView); the hidden pairing image loses its alt text, so the page
has no phone wording. Other sessions get exactly the page above.
serve(root, port, motion_dir=None): motion_dir replaces root/motion (offline replay of sessions recorded before
demo_prep_007, whose products are computed afterwards into another directory; the session itself is only read).
"""
import json
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

import numpy as np

import viewer as v5          # demo_prep_005/viewer.py
from controller import load
import sensing7
import webcam

HERE = Path(__file__).resolve().parent
# ---- Layout (12/25 revision; display only). First screen at 1920x1080 without scrolling: one status line, then the
# received image (left) and the existing Range-Doppler panel (right, MTI + amp_mean, +-8 bins, +-300 Hz, ota.js).
# Second row: motion strength q_b (left) and the Doppler waterfall (right); third row: equalized constellation.
# The static-removed RD, the q_b definition, the joint / tuned detail strips, the RD polarity and sense-policy lines
# move into the existing "診斷" <details> (closed by default). Element ids are unchanged, so app.js, ota.js,
# lease.js and joint.js (005/003 files, not modified) still find them.
TUNED_STATUS = ('<section id="tuned-status" aria-live="polite"><strong id="ts-source">等待 burst</strong>'
                '<span id="ts-crc"></span><span id="ts-recovered"></span><span id="ts-streak"></span></section>')
CURVE_PANEL = ('<article id="tuned-curve-panel"><h2>移動強度（dB）</h2><canvas id="tuned-curve" '
               'aria-label="移動強度 q_b 隨時間（dB）"></canvas><p id="tuned-curve-info">等待感測 burst</p></article>')
DEFINITION = ('移動強度 q_b（與 results/joint_v1_board_entry_20261223_001/scripts/segment_rd.py 相同定義，sensing7.py 逐位元驗證）：每個 burst 先算各窗的通道 '
              'h[w,k] = Σ y·conj(x) / Σ|x|²，沿 64 窗做 FFT 得 f，再沿子載波做 IFFT 得距離剖面功率 P；直達 tap = argmax P[0]；'
              'q_b = (P[+1]+P[+2]+P[−1]+P[−2]) / P[0]，都取直達 tap，即 Doppler ±1、±2 格功率和除以靜態（0 Doppler）功率，以 dB 顯示。'
              '曲線軸固定 −62～−22 dB。只顯示數值，不判定有無人，不標絕對距離或速度。')
TUNED_DIAG = ('<section id="tuned-diag"><h2>本版細節（tuned）</h2>'
              '<section id="tuned-strip" aria-live="polite"><strong id="tuned-crc">CRC 等待 burst</strong>'
              '<span id="tuned-window"></span></section>'
              '{joint_strip}{polarity}{policy}'
              '<figure id="tuned-map-figure"><figcaption id="tuned-map-title">去除靜止背景的 RD</figcaption>'
              '<canvas id="tuned-map" aria-label="去除靜止背景的 Range–Doppler（固定色階）"></canvas></figure>'
              '<p id="tuned-definition">' + DEFINITION + '</p><p id="tuned-note"></p></section>')
TUNED_CSS = ('<style>'
             'header,main{max-width:1880px}header{padding:6px 20px}header h1{font-size:1.6rem}main{padding:0 20px 20px}'
             'nav{margin:6px 0;gap:14px}#lease,#rf-usage{margin:2px 0}'
             '#tuned-status{display:flex;flex-wrap:wrap;gap:4px 22px;align-items:baseline;margin:4px 0 0;padding:6px 12px;'
             'border:1px solid #33464d;border-radius:6px;font-size:1.15rem}#tuned-status strong{color:#7fd8bd}'
             '#tuned-status strong.split{color:#e8b56a}#tuned-status .warn{color:#e8b56a}'
             '.board.ota4.tuned{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin-top:8px}'
             '.board.tuned article{padding:10px 14px}.board.tuned article h2{margin-bottom:6px}'
             '.board.tuned .ota-ctl{margin:0 0 6px}'
             # First row: the RD panel has its control row (~65 px) above the canvas, so the two heights differ by that much and
             # both columns end together, leaving room for the lease / RF-usage lines of a live session (1080 - 1010 px).
             '.board.tuned .photo{height:clamp(300px,calc(100vh - 390px),820px)}'
             '.board.tuned #otard{height:clamp(240px,calc(100vh - 455px),760px)}'
             '.board.tuned #tuned-curve,.board.tuned #wf{height:340px}.board.tuned #iq{height:320px}'
             '#tuned-diag{margin:10px 0;padding:8px 12px;border:1px solid #33464d;border-radius:6px}'
             '#tuned-diag h2{font-size:1rem;margin:0 0 6px}#tuned-diag p{font-size:.9rem}'
             '#tuned-strip,#joint-strip{display:flex;flex-wrap:wrap;gap:6px 18px;margin:6px 0;font-size:.9rem}'
             '#tuned-strip .warn{color:#e8b56a}#tuned-map-figure{margin:8px 0}'
             '#tuned-map-figure figcaption{font-size:.9rem;margin-bottom:4px}'
             '#tuned-map{width:min(100%,900px);height:460px}'
             '</style>')


def _once(page, old, new, what):
    if page.count(old) != 1:
        raise ValueError(what + ' anchor')
    return page.replace(old, new)


def _cut(page, start, end, what):
    """Remove the one element that starts with `start` and ends at the first `end` after it; return (page, element)."""
    i = page.find(start)
    if i < 0 or page.count(start) != 1:
        raise ValueError(what + ' anchor')
    j = page.index(end, i) + len(end)
    return page[:i] + page[j:], page[i:j]


def page_edit(page):
    page, joint_strip = _cut(page, '<section id="joint-strip"', '</section>', 'joint strip')
    page, polarity = _cut(page, '<p id="polarity-status">', '</p>', 'polarity status')
    page, policy = _cut(page, '<p id="sense-policy">', '</p>', 'sense policy')
    page = _once(page, '<div class="board ota4">', TUNED_STATUS + '<div class="board ota4 tuned">', 'OTA board')
    page = _once(page, '<p id="otardinfo">等待感測 burst</p></article>',
                 '<p id="otardinfo">等待感測 burst</p></article>' + CURVE_PANEL, 'RD panel')
    i = page.find('<details id="diag"><summary>')
    if i < 0:
        raise ValueError('diagnostics anchor')
    j = page.index('</summary>', i) + len('</summary>')
    page = (page[:i] + '<details id="diag"><summary>診斷：去除靜止背景的 RD、移動強度定義、burst 與 CRC 細節、CFR、V1 RD 熱圖、'
            '指標（預設收起）</summary>' + TUNED_DIAG.format(joint_strip=joint_strip, polarity=polarity, policy=policy)
            + page[j:])
    return page.replace('</head>', TUNED_CSS + '<script defer src="/tuned.js"></script></head>')


WEBCAM_STATUS = ('<span id="ts-camera">' + webcam.SOURCE_TEXT + '</span>'
                 '<span id="ts-webcam-latency">擷取到顯示：等待影像</span>')
WEBCAM_CSS = ('<style>.board.tuned .photo{position:relative}'
              '#webcam-outage{position:absolute;left:12px;right:12px;top:12px;margin:0;padding:10px 14px;z-index:2;'
              'background:rgba(90,31,31,.92);color:#ffe3c2;border:1px solid #e8b56a;border-radius:6px;font-size:1.25rem}'
              '#tuned-status #ts-camera{color:#cfe6ee}#tuned-status #ts-webcam-latency.warn{color:#e8b56a}</style>')


def webcam_page(page, cfg):
    """USB webcam additions (display only) on the tuned page."""
    joint = cfg.get('schedule') == 'joint'
    outage = ('<p id="webcam-outage" role="alert" hidden>影像中斷：USB webcam 沒有新畫面'
              + ('，本場改送固定網格 SENSE（既有退回規則），重新接上後自動恢復' if joint else '，重新接上後自動恢復')
              + '<span id="webcam-outage-reason"></span></p>')
    page = _once(page, '<img id="pair-qr" alt="手機配對 QR">', '<img id="pair-qr" alt="">', 'pairing image')
    page = _once(page, '<span id="ts-streak"></span></section>', '<span id="ts-streak"></span>' + WEBCAM_STATUS
                 + '</section>', 'status line')
    page = _once(page, '<div class="photo">', '<div class="photo">' + outage, 'image panel')
    return page.replace('</head>', WEBCAM_CSS + '<script defer src="/webcam.js"></script></head>')


class Counts:
    """CRC counts per event, cached (events never change once written)."""
    def __init__(self, root):
        self.root = root
        self.rows = {}

    def row(self, k):
        if k not in self.rows:
            e = load(self.root / 'events' / f'{k:04d}.json')
            # Events without crc_w1 (no re-decode, e.g. sessions before demo_prep_007): the verdict is w1's.
            w1 = e.get('crc_w1', e.get('crc'))
            self.rows[k] = (e['role'], e.get('crc'), w1, bool((e.get('redecode') or {}).get('recovered')))
        return self.rows[k]

    def upto(self, n):
        rows = [self.row(k) for k in range(1, n + 1)]
        # JOINT CRC (joint schedule) or COMM CRC (tdm schedule, which has no re-decode); display counts only.
        joint = [r for r in rows if r[0] in ('JOINT', 'COMM') and r[1] is not None]
        w1 = [r for r in joint if r[2] is not None]

        def streak(values):
            best = run = 0
            for ok in values:
                run = 0 if ok else run + 1
                best = max(best, run)
            return best, run
        w1_best, w1_now = streak([r[2] for r in w1])
        final_best, final_now = streak([r[1] for r in joint])
        return dict(w1_only=dict(decoded=len(w1), passed=sum(bool(r[2]) for r in w1), max_consecutive=w1_best,
                                 consecutive=w1_now),
                    with_redecode=dict(decoded=len(joint), passed=sum(bool(r[1]) for r in joint),
                                       max_consecutive=final_best, consecutive=final_now),
                    recovered=sum(r[3] for r in joint))


def tuned_state(root, counts, number):
    e = load(root / 'events' / f'{number:04d}.json')
    red = e.get('redecode') or {}
    return dict(event=number, role=e['role'], name=e['name'], crc=e.get('crc'), crc_w1=e.get('crc_w1'),
                decode_window=e.get('decode_window', 1 if e.get('crc') is not None else None), comm_state=e.get('comm_state'),
                redecode=dict(candidates=red.get('selection', {}).get('candidates'),
                              attempts=[dict(tag=a['tag'], position=a['position'], crc=a['crc']) for a in red.get('attempts', [])],
                              recovered=red.get('recovered'), extra_ms=red.get('extra_ms')) if red else None,
                crc_limit=(e.get('crc_policy') or {}).get('limit'), counts=counts.upto(number))


class Sensing:
    """Motion series per event (cached; motion/NNNN.json never changes once written)."""
    def __init__(self, root, motion_dir=None):
        self.root, self.dir = root, Path(motion_dir) if motion_dir else root / 'motion'
        self.rows = {}

    def row(self, k):
        if k not in self.rows:
            path = self.dir / f'{k:04d}.json'
            if path.is_file():
                m = load(path)
                self.rows[k] = dict(event=k, t_s=m.get('t_s'), q_db=m.get('q_db'), flags=m.get('flags', []),
                                    role=m.get('role'), fallback=m.get('fallback'), burst=m.get('burst'),
                                    map=m['static_removed']['path'] if m.get('static_removed') else None,
                                    noise=m.get('noise'))
            elif load(self.root / 'events' / f'{k:04d}.json')['role'] in ('SENSE', 'JOINT'):
                return None   # written with the event; absent only while the event is being published
            else:
                self.rows[k] = None
        return self.rows[k]

    def state(self, n):
        series = [r for r in (self.row(k) for k in range(1, n + 1)) if r]
        current = next((r for r in reversed(series) if r['map']), None)
        out = dict(event=n, series=[{k: r[k] for k in ('event', 't_s', 'q_db', 'flags', 'role', 'fallback', 'burst')}
                                    for r in series],
                   color_db=list(sensing7.COLOR_DB), curve_db=list(sensing7.CURVE_DB), crop_bins=sensing7.CROP,
                   noise_factor=sensing7.NOISE_FACTOR, current=None)
        if current:
            path = Path(current['map'])
            if self.dir != self.root / 'motion':
                path = self.dir / path.name
            crop = np.load(path, allow_pickle=False)
            out['current'] = dict(event=current['event'], burst=current['burst'], role=current['role'],
                                  q_db=current['q_db'], flags=current['flags'], t_s=current['t_s'],
                                  doppler_bins=int(crop.shape[0]),
                                  db=[[round(float(v), 1) for v in row] for row in crop])
        return out


def serve(root, port, motion_dir=None):
    server = v5.serve(root, port)
    counts = Counts(root)
    sensing = Sensing(root, motion_dir)
    latency = webcam.LatencyView(root)
    joint_handler = server.RequestHandlerClass

    class Handler(joint_handler):
        def send_body(self, data, kind):
            if kind.startswith('text/html') and urlsplit(self.path).path == '/':
                # 005's page edit first (as its own send_body does), then the tuned strip below the joint strip.
                cfg = load(root / 'TDM_CONFIG.json') if (root / 'TDM_CONFIG.json').is_file() else {}
                data = page_edit(v5.page_edit(data.decode(), cfg))
                if cfg.get('camera_source') == 'USB_WEBCAM':
                    data = webcam_page(data, cfg)
                data = data.encode()
                return super(joint_handler, self).send_body(data, kind)
            return super().send_body(data, kind)

        def do_GET(self):
            path = urlsplit(self.path).path
            try:
                if path in ('/webcam.js', '/api/webcam'):
                    cfg = load(root / 'TDM_CONFIG.json') if (root / 'TDM_CONFIG.json').is_file() else {}
                    if cfg.get('camera_source') != 'USB_WEBCAM':
                        return self.send_error(404)
                    if path == '/webcam.js':
                        return self.send_body(HERE.joinpath('webcam.js').read_bytes(), 'text/javascript')
                    return self.send_body(json.dumps(latency.state(), allow_nan=False).encode(), 'application/json')
                if path == '/tuned.js':
                    return self.send_body(HERE.joinpath('tuned.js').read_bytes(), 'text/javascript')
                if path == '/api/sensing':
                    if not (root / 'LATEST.json').exists():
                        return self.send_body(b'{"status":"WAITING"}', 'application/json')
                    q = parse_qs(urlsplit(self.path).query)
                    latest = load(root / 'LATEST.json')['number']
                    n = int(q['event'][0]) if 'event' in q else latest
                    if not 1 <= n <= latest:
                        raise ValueError('event out of range')
                    return self.send_body(json.dumps(sensing.state(n), allow_nan=False).encode(), 'application/json')
                if path == '/api/tuned':
                    if not (root / 'LATEST.json').exists():
                        return self.send_body(b'{"status":"WAITING"}', 'application/json')
                    q = parse_qs(urlsplit(self.path).query)
                    latest = load(root / 'LATEST.json')['number']
                    n = int(q['event'][0]) if 'event' in q else latest
                    if not 1 <= n <= latest:
                        raise ValueError('event out of range')
                    return self.send_body(json.dumps(tuned_state(root, counts, n), allow_nan=False).encode(),
                                          'application/json')
            except (OSError, ValueError, KeyError) as exc:
                return self.send_error(400, str(exc))
            return super().do_GET()
    server.RequestHandlerClass = Handler
    return server
