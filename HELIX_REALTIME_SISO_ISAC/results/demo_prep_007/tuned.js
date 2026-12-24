'use strict';
// demo_prep_007 tuned strip: JOINT CRC with w1 only and with re-decode kept apart (/api/tuned).
// Follows the same event as the other panels (?event=N pin, or the replay/pause selection of app.js).
(() => {
  const $ = id => document.getElementById(id);
  const pin = new URLSearchParams(location.search).get('event');
  let busy = false;
  function selected() {
    const q = new URLSearchParams();
    const play = $('play') && $('play').value;
    if (pin) q.set('event', pin);
    else if (play && play !== 'live' && typeof current !== 'undefined' && current && current.event) q.set('event', String(current.event));
    return q;
  }
  async function update() {
    if (busy || !$('tuned-strip')) return; busy = true;
    try {
      const res = await fetch('/api/tuned?'+selected(), {cache: 'no-store'});
      if (!res.ok) throw new Error('HTTP '+res.status);
      const v = await res.json();
      if (v.status === 'WAITING') return;
      const c = v.counts, w = c.w1_only, f = c.with_redecode;
      $('tuned-crc').textContent = 'JOINT CRC 只用 w1：'+w.passed+'/'+w.decoded+' 通過 · 含重解：'+f.passed+'/'+f.decoded+
        ' 通過（重解救回 '+c.recovered+'）· 連續失敗（含重解）'+f.consecutive+'/'+(v.crc_limit || 5);
      $('tuned-crc').className = f.consecutive ? 'warn' : '';
      let t = '事件 '+v.event+' '+v.name;
      if (v.role === 'JOINT' && v.crc !== null && v.crc !== undefined) {
        t += ' · 採用第 '+v.decode_window+' 窗 · '+(v.crc ? 'CRC 通過' : 'CRC 失敗');
        if (v.redecode) t += ' · w1 失敗，重解 '+(v.redecode.attempts.length-1)+' 次（'+
          v.redecode.attempts.slice(1).map(a => '窗 '+a.position+(a.crc ? ' 通過' : ' 失敗')).join('、')+'），多花 '+
          Math.round(v.redecode.extra_ms)+' ms';
      } else if (v.comm_state) t += ' · '+v.comm_state;
      $('tuned-window').textContent = t;
    } catch (e) {$('tuned-crc').textContent = 'tuned 狀態讀取失敗 · '+e.message;}
    finally {busy = false;}
  }
  update(); setInterval(update, 900);
})();

// demo_prep_007 sensing panels (/api/sensing): static-removed RD on a FIXED colour scale and the motion-strength
// curve q_b (dB, segment_rd.py definition). Values only: no detection wording, axes in bin indices.
(() => {
  const $ = id => document.getElementById(id);
  const pin = new URLSearchParams(location.search).get('event');
  const WINDOW_S = 180;
  let busy = false;
  // Fixed perceptual ramp (dark blue -> teal -> yellow); index 0..1 of the fixed dB range.
  const STOPS = [[0, [13, 8, 135]], [0.25, [84, 2, 163]], [0.5, [33, 145, 140]], [0.75, [94, 201, 98]], [1, [253, 231, 37]]];
  function ramp(u) {
    u = Math.max(0, Math.min(1, u));
    for (let i = 1; i < STOPS.length; i++) if (u <= STOPS[i][0]) {
      const [a, ca] = STOPS[i-1], [b, cb] = STOPS[i], s = (u-a)/(b-a);
      return ca.map((v, j) => Math.round(v+(cb[j]-v)*s));
    }
    return STOPS[STOPS.length-1][1];
  }
  function selected() {
    const q = new URLSearchParams();
    const play = $('play') && $('play').value;
    if (pin) q.set('event', pin);
    else if (play && play !== 'live' && typeof current !== 'undefined' && current && current.event) q.set('event', String(current.event));
    return q;
  }
  function drawMap(v) {
    const cv = $('tuned-map'), c = cv.getContext('2d'), W = cv.width, H = cv.height;
    c.fillStyle = '#10181b'; c.fillRect(0, 0, W, H);
    const l = 46, r = W-70, t = 8, b = H-34, [lo, hi] = v.color_db;
    c.fillStyle = '#d7e2e5'; c.font = '12px sans-serif';
    const m = v.current;
    if (!m) { c.fillText('尚無完整 aperture 的 burst', l, (t+b)/2); return; }
    const rows = m.db.length, cols = m.db[0].length, cw = (r-l)/cols, ch = (b-t)/rows;
    for (let d = 0; d < rows; d++) for (let k = 0; k < cols; k++) {
      const [R, G, B] = ramp((m.db[d][k]-lo)/(hi-lo));
      c.fillStyle = 'rgb('+R+','+G+','+B+')';
      // fftshifted Doppler: row 0 = most negative bin, drawn at the bottom.
      c.fillRect(l+k*cw, b-(d+1)*ch, Math.ceil(cw), Math.ceil(ch));
    }
    c.strokeStyle = '#9fb3b9'; c.strokeRect(l, t, r-l, b-t);
    const half = (cols-1)/2, mid = rows/2;
    c.fillStyle = '#d7e2e5';
    c.fillText('−'+half, l, b+14); c.fillText('0', l+half*cw+cw/2-3, b+14); c.fillText('+'+half, r-18, b+14);
    c.fillText('距離格（相對直達 tap）', l+(r-l)/2-60, b+29);
    c.fillText('+'+(mid-1), 4, t+10); c.fillText('0', 20, b-mid*ch-ch/2+4); c.fillText('−'+mid, 8, b);
    c.save(); c.translate(12, (t+b)/2+30); c.rotate(-Math.PI/2); c.fillText('Doppler 格', 0, 0); c.restore();
    for (let i = 0; i <= 40; i++) {
      const [R, G, B] = ramp(1-i/40); c.fillStyle = 'rgb('+R+','+G+','+B+')';
      c.fillRect(r+12, t+i*(b-t)/41, 14, (b-t)/41+1);
    }
    c.fillStyle = '#d7e2e5'; c.fillText(hi+' dB', r+30, t+10); c.fillText(lo+' dB', r+30, b);
    $('tuned-map-title').textContent = '去除靜止背景的 RD（每個 burst 扣除 64 窗慢時間平均）· 事件 '+m.event+' burst '+m.burst+
      ' · 色階固定 '+lo+'～'+hi+' dB，相對該 burst 直達路徑靜態功率'+(m.flags.length ? ' · '+m.flags.join('、') : '');
  }
  function drawCurve(v) {
    const cv = $('tuned-curve'), c = cv.getContext('2d'), W = cv.width, H = cv.height;
    c.fillStyle = '#10181b'; c.fillRect(0, 0, W, H);
    const l = 46, r = W-12, t = 10, b = H-34, [lo, hi] = v.curve_db;
    const s = v.series, last = s.length ? s[s.length-1].t_s : 0, x0 = Math.max(0, last-WINDOW_S), x1 = Math.max(WINDOW_S, last);
    const X = ts => l+(ts-x0)/(x1-x0)*(r-l), Y = q => b-(Math.max(lo, Math.min(hi, q))-lo)/(hi-lo)*(b-t);
    c.strokeStyle = '#33464d'; c.fillStyle = '#d7e2e5'; c.font = '12px sans-serif';
    for (let q = lo+2; q <= hi; q += 10) { c.beginPath(); c.moveTo(l, Y(q)); c.lineTo(r, Y(q)); c.stroke(); c.fillText(String(q), 8, Y(q)+4); }
    c.strokeStyle = '#9fb3b9'; c.strokeRect(l, t, r-l, b-t);
    c.fillText(Math.round(x0)+' s', l, b+14); c.fillText(Math.round(x1)+' s', r-40, b+14);
    c.fillText('場次時間（授權起點起算）', l+(r-l)/2-70, b+29);
    c.save(); c.translate(12, (t+b)/2+40); c.rotate(-Math.PI/2); c.fillText('q_b（dB）', 0, 0); c.restore();
    const shown = s.filter(p => p.t_s >= x0);
    c.strokeStyle = '#7fd8bd'; c.lineWidth = 1.5; c.beginPath(); let on = false;
    for (const p of shown) {
      const clean = p.q_db !== null && !p.flags.length;
      if (!clean) { on = false; continue; }
      if (on) c.lineTo(X(p.t_s), Y(p.q_db)); else { c.moveTo(X(p.t_s), Y(p.q_db)); on = true; }
    }
    c.stroke(); c.lineWidth = 1;
    for (const p of shown) {
      if (p.q_db === null) { c.fillStyle = '#7d8b90'; c.fillRect(X(p.t_s)-1, b-8, 2, 8); continue; }
      c.beginPath(); c.arc(X(p.t_s), Y(p.q_db), 3, 0, 2*Math.PI);
      if (p.flags.includes('EXTRA_NOISE')) { c.strokeStyle = '#e8b56a'; c.stroke(); }
      else { c.fillStyle = p.fallback ? '#a7c7d9' : '#7fd8bd'; c.fill(); }
    }
    if (shown.length) {
      const p = shown[shown.length-1];
      c.strokeStyle = '#ffffff'; c.beginPath(); c.moveTo(X(p.t_s), t); c.lineTo(X(p.t_s), b); c.stroke();
    }
    const cur = s.length ? s[s.length-1] : null;
    $('tuned-curve-title').textContent = '移動強度 q_b（dB，與 segment_rd.py 相同定義：直達 tap 上 Doppler ±1、±2 格功率和 ÷ 靜態）'+
      (cur ? ' · 事件 '+cur.event+' '+(cur.q_db === null ? cur.flags.join('、') : cur.q_db.toFixed(1)+' dB'+(cur.flags.length ? '（'+cur.flags.join('、')+'）' : '')) : '');
  }
  async function update() {
    if (busy || !$('tuned-sense')) return; busy = true;
    try {
      const res = await fetch('/api/sensing?'+selected(), {cache: 'no-store'});
      if (!res.ok) throw new Error('HTTP '+res.status);
      const v = await res.json();
      if (v.status === 'WAITING') return;
      drawMap(v); drawCurve(v);
      const flagged = v.series.filter(p => p.flags.includes('EXTRA_NOISE')).length, inc = v.series.filter(p => p.q_db === null).length;
      $('tuned-note').textContent = '只顯示數值，不判定有無人。實心點：正常 burst（連線）；空心橘點：額外雜訊 burst（有窗超過前 30 個正常 burst 雜訊中位數的 '+
        v.noise_factor+' 倍，不連線）；底部灰線：不完整或空 burst（無 q_b）。目前額外雜訊 '+flagged+'、不完整 '+inc+' 個 burst。';
    } catch (e) {$('tuned-note').textContent = '感測面板讀取失敗 · '+e.message;}
    finally {busy = false;}
  }
  update(); setInterval(update, 900);
})();
