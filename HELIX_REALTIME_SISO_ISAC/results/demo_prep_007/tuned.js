'use strict';
// demo_prep_007 dashboard (display only). Follows the same event as the other panels (?event=N pin, or the
// replay/pause selection of app.js).
//  * status line (#tuned-status): which burst the image comes from (/api/joint image_source) and which burst the RD
//    panel actually draws (/api/ota rd.burst, the same call ota.js makes: when an event's own burst has an incomplete
//    aperture the panel keeps the last complete one, so the recorded rd_source is not used for this line); CRC
//    passed/total (final, with re-decode), re-decode recoveries and the current consecutive failures (/api/tuned);
//  * diagnostics: the w1-only / with re-decode detail strip (#tuned-strip);
//  * motion strength panel (#tuned-curve) and, in the diagnostics, the static-removed RD (#tuned-map) (/api/sensing).
// Canvas pixels follow the displayed size (devicePixelRatio), so text is never stretched; fonts are >= 14 px.
const TUNED = (() => {
  const $ = id => document.getElementById(id);
  const pin = new URLSearchParams(location.search).get('event');
  function selected() {
    const q = new URLSearchParams();
    const play = $('play') && $('play').value;
    if (pin) q.set('event', pin);
    else if (play && play !== 'live' && typeof current !== 'undefined' && current && current.event) q.set('event', String(current.event));
    return q;
  }
  // Size the canvas backing store to its CSS box; returns null while it is not displayed (closed diagnostics).
  function fit(cv) {
    const w = cv.clientWidth, h = cv.clientHeight, s = window.devicePixelRatio || 1;
    if (!w || !h) return null;
    if (cv.width !== Math.round(w*s) || cv.height !== Math.round(h*s)) { cv.width = Math.round(w*s); cv.height = Math.round(h*s); }
    const c = cv.getContext('2d'); c.setTransform(s, 0, 0, s, 0, 0); c.font = '14px sans-serif'; c.textBaseline = 'alphabetic';
    return {c, W: w, H: h};
  }
  return {$, selected, fit};
})();

(() => {
  const {$, selected} = TUNED;
  let busy = false, shown = {event: null, rd: null, latest: null};
  // Burst drawn by the RD panel for this event (fixed once the event exists): fetched again only when the event changes.
  async function rdShown(event) {
    if (shown.event === event) return shown;
    const q = selected(); q.set('event', String(event));
    q.set('mode', $('rdmode') ? $('rdmode').value : 'mti_amp'); q.set('zoom', $('rdzoom') && !$('rdzoom').checked ? '0' : '1');
    const r = await fetch('/api/ota?'+q, {cache: 'no-store'});
    if (!r.ok) throw new Error('RD HTTP '+r.status);
    const o = await r.json();
    shown = {event, rd: o.rd ? o.rd.burst : null, latest: o.latest_sense || null};
    return shown;
  }
  async function update() {
    if (busy || !$('tuned-status')) return; busy = true;
    try {
      const q = selected();
      const [rt, rj] = await Promise.all([fetch('/api/tuned?'+q, {cache: 'no-store'}), fetch('/api/joint?'+q, {cache: 'no-store'})]);
      if (!rt.ok || !rj.ok) throw new Error('HTTP '+rt.status+'/'+rj.status);
      const v = await rt.json(), j = await rj.json();
      if (v.status === 'WAITING' || j.status === 'WAITING') return;
      const joint = j.schedule === 'joint', img = j.image_source, s = await rdShown(j.event);
      const src = $('ts-source');
      if (img && s.rd !== null && img.burst === s.rd) {
        src.textContent = '影像與 RD 來自同一個 burst（'+img.burst+'）'; src.className = '';
      } else {
        src.textContent = '影像 burst '+(img ? img.burst : '—')+' · RD burst '+(s.rd !== null ? s.rd : '—')+
          (s.latest && s.latest.reason ? '（最新 burst '+s.latest.burst+'：'+s.latest.reason+'）' : '');
        src.className = joint ? 'split' : '';
      }
      const c = v.counts, f = c.with_redecode, limit = v.crc_limit || 5;
      $('ts-crc').textContent = 'CRC 通過 '+f.passed+' / '+f.decoded;
      $('ts-recovered').textContent = joint ? '重解救回 '+c.recovered : '重解：TDM 不適用';
      $('ts-streak').textContent = '連續失敗 '+f.consecutive+' / '+limit;
      $('ts-streak').className = f.consecutive ? 'warn' : '';
      // Diagnostics detail (unchanged content): w1 only vs with re-decode, and this event's window.
      const w = c.w1_only;
      $('tuned-crc').textContent = 'CRC 只用 w1：'+w.passed+'/'+w.decoded+' 通過 · 含重解：'+f.passed+'/'+f.decoded+
        ' 通過（重解救回 '+c.recovered+'）· 連續失敗（含重解）'+f.consecutive+'/'+limit;
      $('tuned-crc').className = f.consecutive ? 'warn' : '';
      let t = '事件 '+v.event+' '+v.name;
      if (v.role === 'JOINT' && v.crc !== null && v.crc !== undefined) {
        t += ' · 採用第 '+v.decode_window+' 窗 · '+(v.crc ? 'CRC 通過' : 'CRC 失敗');
        if (v.redecode) t += ' · w1 失敗，重解 '+(v.redecode.attempts.length-1)+' 次（'+
          v.redecode.attempts.slice(1).map(a => '窗 '+a.position+(a.crc ? ' 通過' : ' 失敗')).join('、')+'），多花 '+
          Math.round(v.redecode.extra_ms)+' ms';
      } else if (v.comm_state) t += ' · '+v.comm_state;
      $('tuned-window').textContent = t;
    } catch (e) {$('ts-source').textContent = '狀態讀取失敗 · '+e.message;}
    finally {busy = false;}
  }
  update(); setInterval(update, 900);
})();

// Motion strength q_b (dB, segment_rd.py definition) and the static-removed RD on a FIXED colour scale.
// Values only: no detection wording, axes in bin indices / session seconds.
(() => {
  const {$, selected, fit} = TUNED;
  const WINDOW_S = 180, FG = '#d7e2e5', BG = '#0e171c';
  let busy = false, last = null;
  const STOPS = [[0, [13, 8, 135]], [0.25, [84, 2, 163]], [0.5, [33, 145, 140]], [0.75, [94, 201, 98]], [1, [253, 231, 37]]];
  function ramp(u) {
    u = Math.max(0, Math.min(1, u));
    for (let i = 1; i < STOPS.length; i++) if (u <= STOPS[i][0]) {
      const [a, ca] = STOPS[i-1], [b, cb] = STOPS[i], s = (u-a)/(b-a);
      return ca.map((v, j) => Math.round(v+(cb[j]-v)*s));
    }
    return STOPS[STOPS.length-1][1];
  }
  function drawMap(v) {
    const f = fit($('tuned-map')); if (!f) return;
    const {c, W, H} = f;
    c.fillStyle = BG; c.fillRect(0, 0, W, H);
    const l = 70, r = W-100, t = 12, b = H-50, [lo, hi] = v.color_db, m = v.current;
    c.fillStyle = FG;
    if (!m) { c.fillText('尚無完整 aperture 的 burst', l, (t+b)/2); return; }
    const rows = m.db.length, cols = m.db[0].length, cw = (r-l)/cols, ch = (b-t)/rows;
    for (let d = 0; d < rows; d++) for (let k = 0; k < cols; k++) {
      const [R, G, B] = ramp((m.db[d][k]-lo)/(hi-lo));
      c.fillStyle = 'rgb('+R+','+G+','+B+')';
      c.fillRect(l+k*cw, b-(d+1)*ch, Math.ceil(cw), Math.ceil(ch));   // fftshifted Doppler: row 0 at the bottom
    }
    c.strokeStyle = '#9fb3b9'; c.strokeRect(l, t, r-l, b-t);
    const half = (cols-1)/2, mid = rows/2;
    c.fillStyle = FG; c.textAlign = 'center';
    c.fillText('−'+half, l, b+18); c.fillText('0', l+half*cw+cw/2, b+18); c.fillText('+'+half, r, b+18);
    c.fillText('距離格（相對直達 tap）', (l+r)/2, b+40);
    c.textAlign = 'right';
    c.fillText('+'+(mid-1), l-6, t+12); c.fillText('0', l-6, b-mid*ch-ch/2+5); c.fillText('−'+mid, l-6, b);
    c.save(); c.translate(18, (t+b)/2); c.rotate(-Math.PI/2); c.textAlign = 'center'; c.fillText('Doppler 格', 0, 0); c.restore();
    for (let i = 0; i <= 40; i++) {
      const [R, G, B] = ramp(1-i/40); c.fillStyle = 'rgb('+R+','+G+','+B+')';
      c.fillRect(r+14, t+i*(b-t)/41, 16, (b-t)/41+1);
    }
    c.fillStyle = FG; c.textAlign = 'left'; c.fillText(hi+' dB', r+36, t+12); c.fillText(lo+' dB', r+36, b);
    $('tuned-map-title').textContent = '去除靜止背景的 RD（每個 burst 扣除 64 窗慢時間平均）· 事件 '+m.event+' burst '+m.burst+
      ' · 色階固定 '+lo+'～'+hi+' dB，相對該 burst 直達路徑靜態功率'+(m.flags.length ? ' · '+m.flags.join('、') : '');
  }
  function drawCurve(v) {
    const f = fit($('tuned-curve')); if (!f) return;
    const {c, W, H} = f;
    c.fillStyle = BG; c.fillRect(0, 0, W, H);
    const l = 62, r = W-16, t = 12, b = H-50, [lo, hi] = v.curve_db;
    const s = v.series, lastT = s.length ? s[s.length-1].t_s : 0, x0 = Math.max(0, lastT-WINDOW_S), x1 = Math.max(WINDOW_S, lastT);
    const X = ts => l+(ts-x0)/(x1-x0)*(r-l), Y = q => b-(Math.max(lo, Math.min(hi, q))-lo)/(hi-lo)*(b-t);
    c.strokeStyle = '#33464d'; c.fillStyle = FG; c.textAlign = 'right';
    for (let q = lo+2; q <= hi; q += 10) { c.beginPath(); c.moveTo(l, Y(q)); c.lineTo(r, Y(q)); c.stroke(); c.fillText(String(q), l-8, Y(q)+5); }
    c.strokeStyle = '#9fb3b9'; c.strokeRect(l, t, r-l, b-t);
    c.textAlign = 'left'; c.fillText(Math.round(x0)+' s', l, b+20);
    c.textAlign = 'right'; c.fillText(Math.round(x1)+' s', r, b+20);
    c.textAlign = 'center'; c.fillText('場次時間（s）', (l+r)/2, b+42);
    c.save(); c.translate(16, (t+b)/2); c.rotate(-Math.PI/2); c.fillText('dB', 0, 0); c.restore();
    const shown = s.filter(p => p.t_s >= x0);
    c.strokeStyle = '#7fd8bd'; c.lineWidth = 2; c.beginPath(); let on = false;
    for (const p of shown) {
      if (p.q_db === null || p.flags.length) { on = false; continue; }
      if (on) c.lineTo(X(p.t_s), Y(p.q_db)); else { c.moveTo(X(p.t_s), Y(p.q_db)); on = true; }
    }
    c.stroke(); c.lineWidth = 1.5;
    for (const p of shown) {
      if (p.q_db === null) { c.fillStyle = '#7d8b90'; c.fillRect(X(p.t_s)-1, b-10, 2, 10); continue; }
      c.beginPath(); c.arc(X(p.t_s), Y(p.q_db), 3.5, 0, 2*Math.PI);
      if (p.flags.includes('EXTRA_NOISE')) { c.strokeStyle = '#e8b56a'; c.stroke(); }
      else { c.fillStyle = p.fallback ? '#a7c7d9' : '#7fd8bd'; c.fill(); }
    }
    c.lineWidth = 1;
    if (shown.length) {
      const p = shown[shown.length-1];
      c.strokeStyle = '#ffffff'; c.beginPath(); c.moveTo(X(p.t_s), t); c.lineTo(X(p.t_s), b); c.stroke();
    }
    const cur = s.length ? s[s.length-1] : null;
    const flagged = s.filter(p => p.flags.includes('EXTRA_NOISE')).length, inc = s.filter(p => p.q_db === null).length;
    $('tuned-curve-info').textContent = (cur ? '事件 '+cur.event+' · '+(cur.q_db === null ? cur.flags.join('、') :
      cur.q_db.toFixed(1)+' dB'+(cur.flags.length ? '（'+cur.flags.join('、')+'）' : ''))+' · ' : '')+
      '實心：正常 burst · 空心橘：額外雜訊 '+flagged+' · 灰線：不完整 '+inc;
  }
  async function update() {
    if (busy || !$('tuned-curve')) return; busy = true;
    try {
      const res = await fetch('/api/sensing?'+selected(), {cache: 'no-store'});
      if (!res.ok) throw new Error('HTTP '+res.status);
      const v = await res.json();
      if (v.status === 'WAITING') return;
      last = v; drawCurve(v); drawMap(v);
      const flagged = v.series.filter(p => p.flags.includes('EXTRA_NOISE')).length, inc = v.series.filter(p => p.q_db === null).length;
      $('tuned-note').textContent = '只顯示數值，不判定有無人。移動強度圖：實心點為正常 burst（連線）；空心橘點為額外雜訊 burst（有窗超過前 30 個正常 burst 雜訊中位數的 '+
        v.noise_factor+' 倍，不連線）；底部灰線為不完整或空 burst（無 q_b）。目前額外雜訊 '+flagged+'、不完整 '+inc+' 個 burst。';
    } catch (e) {$('tuned-curve-info').textContent = '感測面板讀取失敗 · '+e.message;}
    finally {busy = false;}
  }
  // Redraw at once when the diagnostics open or the window is resized (sizes follow the CSS box).
  window.addEventListener('resize', () => { if (last) { drawCurve(last); drawMap(last); } });
  document.addEventListener('toggle', ev => { if (ev.target && ev.target.id === 'diag' && last) drawMap(last); }, true);
  update(); setInterval(update, 900);
})();
