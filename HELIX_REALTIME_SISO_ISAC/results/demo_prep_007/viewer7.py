"""demo_prep_005/viewer.py (loaded unchanged) plus the tuned strip of demo_prep_007.

Display and records only (no control):
  * /api/tuned?event=N: CRC of the JOINT bursts up to event N, with w1 only and with re-decode kept apart, and for
    event N the window that gave its verdict (decode_window), the re-decode candidates and attempts;
  * /api/sensing?event=N: the motion-strength series (q_b in dB, sensing7.py = segment_rd.py definition) of the
    SENSE / JOINT events up to N with their flags (EXTRA_NOISE, INCOMPLETE, EMPTY, fallback), and the static-removed
    RD crop of the latest such event up to N, with the fixed colour scale. Values only: nothing is labelled as a
    detection, and the axes are bin indices (no absolute range or velocity);
  * /tuned.js draws the strip and the two sensing panels under the Joint V1 strip; it follows the same event as
    the other panels.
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

HERE = Path(__file__).resolve().parent
TUNED_STRIP = ('<section id="tuned-strip" aria-live="polite"><strong id="tuned-crc">CRC 等待 burst</strong>'
               '<span id="tuned-window"></span></section>'
               '<section id="tuned-sense"><figure><figcaption id="tuned-map-title">去除靜止背景的 RD</figcaption>'
               '<canvas id="tuned-map" width="520" height="300"></canvas></figure>'
               '<figure><figcaption id="tuned-curve-title">移動強度 q_b</figcaption>'
               '<canvas id="tuned-curve" width="620" height="300"></canvas></figure>'
               '<p id="tuned-note"></p></section>')
TUNED_CSS = ('<style>#tuned-strip{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center;margin:0 0 10px;'
             'padding:8px 12px;border:1px solid #33464d;border-radius:6px;font-size:.9rem}'
             '#tuned-strip .warn{color:#e8b56a}#tuned-sense{display:flex;flex-wrap:wrap;gap:10px 18px;margin:0 0 10px;'
             'padding:8px 12px;border:1px solid #33464d;border-radius:6px}#tuned-sense figure{margin:0}'
             '#tuned-sense figcaption{font-size:.85rem;margin-bottom:4px}#tuned-note{flex-basis:100%;margin:0;font-size:.8rem;opacity:.8}'
             '</style>')


def page_edit(page):
    anchor = '</section>'
    start = page.find('<section id="joint-strip"')
    if start < 0:
        raise ValueError('joint strip anchor')
    end = page.index(anchor, start) + len(anchor)
    page = page[:end] + TUNED_STRIP + page[end:]
    return page.replace('</head>', TUNED_CSS + '<script defer src="/tuned.js"></script></head>')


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
        joint = [r for r in rows if r[0] == 'JOINT' and r[1] is not None]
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
    joint_handler = server.RequestHandlerClass

    class Handler(joint_handler):
        def send_body(self, data, kind):
            if kind.startswith('text/html') and urlsplit(self.path).path == '/':
                # 005's page edit first (as its own send_body does), then the tuned strip below the joint strip.
                cfg = load(root / 'TDM_CONFIG.json') if (root / 'TDM_CONFIG.json').is_file() else {}
                data = page_edit(v5.page_edit(data.decode(), cfg)).encode()
                return super(joint_handler, self).send_body(data, kind)
            return super().send_body(data, kind)

        def do_GET(self):
            path = urlsplit(self.path).path
            try:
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
