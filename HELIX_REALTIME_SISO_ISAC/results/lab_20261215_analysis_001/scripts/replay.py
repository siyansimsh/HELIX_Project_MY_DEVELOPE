"""Offline dashboard replay of a saved OTA demo session as an animated WebP (read only on the session).

usage: replay.py RUN_DIR OUT_DIR --start S --end E [--fps F]
S, E: seconds after the session's first publication. The clock runs 1:1 with the recorded
publication times; at each video frame the four panels show the state of the latest event
published at or before that instant, as the dashboard did:
  - received image: the latest COMM FRAME_COMPLETE frame, drawn only if its JPEG is still on disk
    and matches the event's sha256 (otherwise a placeholder says it was not retained);
  - Range-Doppler and Doppler waterfall: ota_live.Live.view(event), the dashboard's own code,
    MTI+amp_mean, zoom on, colour scale and palette of ota.js;
  - equalized constellation: window 0 of the latest drawn SENSE burst, recomputed offline
    (known frame101 grid, per-subcarrier matched channel estimate, QPSK resource elements only).
OUT_DIR is created fresh; it receives replay.webp, poster.png and REPLAY.json.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from PIL import Image  # noqa: E402

SUB = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(SUB/'results/demo_prep_003')]
import ota_live  # noqa: E402

from matplotlib import font_manager  # noqa: E402
for _f in ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'):
    if Path(_f).is_file():
        font_manager.fontManager.addfont(_f)
_cjk = [f.name for f in font_manager.fontManager.ttflist if f.fname.endswith('NotoSansCJK-Regular.ttc')]
plt.rcParams['font.family'] = (_cjk[:1] or []) + ['DejaVu Sans']
STOPS = np.array([[13, 23, 38], [36, 66, 112], [29, 134, 142], [135, 207, 130], [253, 222, 110]])/255
CMAP = LinearSegmentedColormap.from_list('ota', STOPS)
GAP, EMPTY = np.array([43, 52, 57])/255, np.array([90, 42, 42])/255
BG, PANEL, INK, MUTED = '#0b1216', '#121c21', '#dfe7e8', '#9fb0b3'
STATE = {'COMPLETE': '完成', 'DEGRADED': 'DEGRADED', 'NO_INPUT_HOLD': '等待相機'}


def load(p):
    return json.loads(Path(p).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def constellation(live, burst_no):
    folder = live.root/'p3_run'/f'Burst_{burst_no}'
    cfg = load(live.root/'TDM_CONFIG.json')
    x = ota_live.base.grid(ota_live.base.checked(cfg['waveform'], size=ota_live.base.SIZE), 16384)
    quad = np.frombuffer(ota_live.base.Packed(folder).window(0), dtype='<i2').reshape(-1, 4)
    y = (quad[:, :2].ravel()+1j*quad[:, 2:].ravel()).reshape(ota_live.NSC, 14, order='F')/1024
    H = np.sum(x.conj()*y, axis=1)/np.sum(abs(x)**2, axis=1)
    eq = y/H[:, None]
    qpsk = (abs(x) > .5) & (np.round(np.angle(x)/(np.pi/4)) % 2 == 1)
    pts = eq[qpsk]
    err = abs(pts-x[qpsk])**2
    evm = 100*np.sqrt(err.mean())
    rng = np.random.default_rng(burst_no)
    pick = rng.choice(len(pts), size=min(2500, len(pts)), replace=False)
    return pts[pick], evm


def rgb_rd(rd, lo, hi):
    db = np.array(rd['db'])
    return CMAP(np.clip((db-lo)/(hi-lo), 0, 1))[..., :3]


def rgb_waterfall(wf, lo, hi):
    n, m = wf['limit'], len(wf['hz'])
    img = np.tile(np.array([14, 23, 28])/255, (n, m, 1))
    for i, row in enumerate(wf['rows']):
        if row.get('gap'):
            img[i] = EMPTY if row['gap'] == 'EMPTY_BURST' else GAP
        else:
            img[i] = CMAP(np.clip((np.array(row['db'])-lo)/(hi-lo), 0, 1))[:, :3]
    return img


def colour_bar(ax, lo, hi):
    """The dashboard's dB-above-floor scale, drawn to the right of a heat map."""
    cb = ax.inset_axes([1.015, 0, .025, 1])
    cb.imshow(CMAP(np.linspace(1, 0, 64))[:, None, :3], aspect='auto', extent=[0, 1, lo, hi])
    cb.set_xticks([])
    cb.yaxis.tick_right()
    cb.set_yticks([lo, (lo+hi)/2, hi], [f'+{lo:g}', f'+{(lo+hi)/2:g}', f'+{hi:g} dB'])
    cb.tick_params(colors=MUTED, labelsize=8)
    for s in cb.spines.values():
        s.set_color('#2b3439')


def style(ax, title):
    ax.set_facecolor(PANEL)
    ax.set_title(title, color=INK, fontsize=13, loc='left', pad=6)
    ax.tick_params(colors=MUTED, labelsize=9)
    for s in ax.spines.values():
        s.set_color('#2b3439')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('run', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--start', type=float, required=True)
    p.add_argument('--end', type=float, required=True)
    p.add_argument('--fps', type=float, default=5.0)
    a = p.parse_args()
    root = a.run.resolve()
    a.out.mkdir()
    pubs = load(root/'PUBLICATIONS.json')['events']
    t0 = pubs[0]['published_ns']
    times = np.array([(q['published_ns']-t0)/1e9 for q in pubs])
    events = {q['number']: load(root/'events'/f"{q['number']:04d}.json") for q in pubs}
    receipt = load(root/'TDM_RECEIPT.json')
    live = ota_live.Live(root)
    views, consts, frames_used, missing_frames = {}, {}, {}, set()

    fig = plt.figure(figsize=(12.8, 7.2), dpi=100, facecolor=BG)
    grid = fig.add_gridspec(2, 2, left=.05, right=.94, top=.79, bottom=.07, hspace=.32, wspace=.2)
    axes = [fig.add_subplot(grid[i // 2, i % 2]) for i in range(4)]
    out_frames = []
    n_frames = int(round((a.end-a.start)*a.fps))
    poster = None
    for f in range(n_frames+1):
        tau = a.start+f/a.fps
        idx = int(np.searchsorted(times, tau, side='right'))-1
        if idx < 0:
            continue
        number = pubs[idx]['number']
        ev = events[number]
        if number not in views:
            views[number] = live.view(number)
        v = views[number]
        done = [events[q['number']] for q in pubs[:idx+1]]
        jpegs = sum(1 for e in done if e['role'] == 'COMM' and e.get('delivery') == 'FRAME_COMPLETE')
        rds = sum(1 for e in done if e['role'] == 'SENSE' and e['state'] == 'COMPLETE')
        degraded = sum(1 for e in done if e['state'] == 'DEGRADED')
        comm = next((e for e in reversed(done) if e['role'] == 'COMM' and e.get('delivery') == 'FRAME_COMPLETE'), None)
        policy = next((e['crc_policy'] for e in reversed(done) if e['role'] == 'COMM' and e.get('crc_policy')), None)
        crc = f'{policy["failures"]}／{policy["decoded"]}' if policy else 'N/A'
        for ax in axes:
            for child in list(ax.child_axes):
                child.remove()
            ax.clear()
        fig.texts.clear()
        fig.text(.05, .945, '12/15 實板 OTA 重播', color=INK, fontsize=22, weight='bold')
        fig.text(.05, .905, 'P3PDUA_20261215_BOOT04 · 雙 VERT2450 直接接板約 13 cm、水平平放 · '
                 '同一次開機以 demo.py 執行（備援流程）· 由存檔資料離線重繪，時間軸 1:1',
                 color=MUTED, fontsize=10.5)
        fig.text(.05, .862, f'經過 {tau:6.1f} s　事件 #{number}（{ev["role"]} · {STATE.get(ev["state"], ev["state"])}）　'
                 f'JPEG {jpegs}　RD {rds}　DEGRADED {degraded}　CRC 失敗 {crc}',
                 color=INK, fontsize=11.5)
        # 1. received image
        ax = axes[0]
        style(ax, '接收影像')
        ax.set_xticks([]); ax.set_yticks([])
        if comm:
            pin = comm['frame']
            path = Path(pin['path'])
            if path.is_file() and sha(path) == pin['sha256']:
                img = Image.open(path).convert('RGB')
                ax.imshow(np.asarray(img))
                ax.set_aspect('equal')
                frames_used[comm['frame_id']] = str(path)
                ax.text(.01, .02, f'frame {comm["frame_id"]} · CRC 通過', transform=ax.transAxes, color=INK,
                        fontsize=9, bbox=dict(facecolor=BG, alpha=.7, edgecolor='none'))
            else:
                missing_frames.add(comm['frame_id'])
                ax.text(.5, .55, f'frame {comm["frame_id"]} 已接收，CRC 通過', ha='center', color=INK, fontsize=13,
                        transform=ax.transAxes)
                ax.text(.5, .40, 'JPEG 未保留（場次以 --keep 8 只留最後 8 張）', ha='center', color=MUTED,
                        fontsize=10.5, transform=ax.transAxes)
        else:
            ax.text(.5, .5, '尚未收到影像', ha='center', color=MUTED, transform=ax.transAxes)
        lo, hi = v['color_db']
        # 2. Range-Doppler
        ax = axes[1]
        style(ax, 'Range–Doppler · MTI＋amp_mean')
        rd = v['rd']
        if rd:
            r0, r1 = rd['range_offsets']
            ax.imshow(rgb_rd(rd, lo, hi), origin='lower', aspect='auto',
                      extent=[r0-.5, r1+.5, rd['hz'][0], rd['hz'][-1]])
            ax.axvline(0, color='white', alpha=.35, ls=(0, (3, 4)), lw=1)
            ax.set_xlabel(f'距直達 tap 的 range bin（tap {rd["tap"]}）', color=MUTED, fontsize=9)
            ax.set_ylabel('Hz', color=MUTED, fontsize=9)
            colour_bar(ax, lo, hi)
            ax.text(.99, .97, f'burst {rd["burst"]}', transform=ax.transAxes, ha='right', va='top', color=INK, fontsize=9)
        # 3. waterfall
        ax = axes[2]
        style(ax, 'Doppler 瀑布圖 · 直達 tap（最新在上）')
        wf = v['waterfall']
        ax.imshow(rgb_waterfall(wf, lo, hi), aspect='auto', extent=[wf['hz'][0], wf['hz'][-1], wf['limit'], 0])
        ax.set_xlabel('Hz', color=MUTED, fontsize=9)
        ax.set_ylabel('burst（0＝最新）', color=MUTED, fontsize=9)
        colour_bar(ax, lo, hi)
        gaps = sum(1 for r in wf['rows'] if r.get('gap'))
        ax.text(.99, .03, f'{len(wf["rows"])}/{wf["limit"]} 列 · 灰列（窗數不完整）{gaps}', transform=ax.transAxes,
                ha='right', color=INK, fontsize=9, bbox=dict(facecolor=BG, alpha=.7, edgecolor='none'))
        # 4. constellation of the latest drawn SENSE burst
        ax = axes[3]
        style(ax, '等化星座 · 最新 SENSE 窗 0（離線重算）')
        if rd:
            if rd['burst'] not in consts:
                consts[rd['burst']] = constellation(live, rd['burst'])
            pts, evm = consts[rd['burst']]
            ax.scatter(pts.real, pts.imag, s=2, color='#87cf82', alpha=.5, linewidths=0)
            ax.set_xlim(-1.8, 1.8); ax.set_ylim(-1.8, 1.8); ax.set_aspect('equal')
            ax.axhline(0, color='#2b3439', lw=.8); ax.axvline(0, color='#2b3439', lw=.8)
            ax.text(.99, .97, f'burst {rd["burst"]} · EVM {evm:.1f}%', transform=ax.transAxes, ha='right', va='top',
                    color=INK, fontsize=9)
        fig.canvas.draw()
        frame = Image.frombuffer('RGBA', fig.canvas.get_width_height(), fig.canvas.buffer_rgba()).convert('RGB')
        out_frames.append(frame)
        if comm and comm['frame_id'] in frames_used and rd:
            poster = frame
    poster = poster or out_frames[-1]
    poster.save(a.out/'poster.png')
    out_frames[0].save(a.out/'replay.webp', save_all=True, append_images=out_frames[1:],
                       duration=int(round(1000/a.fps)), loop=0, quality=70, method=4)
    manifest = dict(schema='OTA_DASHBOARD_REPLAY_V1', run=str(root), run_id=receipt['run_id'],
                    window_s=[a.start, a.end], fps=a.fps, frames=len(out_frames),
                    duration_s=round(len(out_frames)/a.fps, 1),
                    jpeg_shown=sorted(frames_used), jpeg_not_retained=sorted(missing_frames),
                    rd_events=len(views), constellation_bursts=sorted(consts),
                    method='ota_live.Live.view (MTI+amp_mean, zoom), ota.js palette/colour scale; '
                            'constellation recomputed offline from SENSE window 0',
                    outputs={n: dict(sha256=sha(a.out/n), size_bytes=(a.out/n).stat().st_size)
                             for n in ('replay.webp', 'poster.png')})
    with open(a.out/'REPLAY.json', 'x') as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: manifest[k] for k in ('frames', 'duration_s', 'jpeg_shown', 'rd_events', 'outputs')},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
