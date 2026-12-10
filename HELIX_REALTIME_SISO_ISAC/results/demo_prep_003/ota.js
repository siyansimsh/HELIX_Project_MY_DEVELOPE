'use strict';
// OTA panels: per-burst Range–Doppler (raw / MTI / MTI+amp_mean) and the direct-tap Doppler waterfall.
// Data: /api/ota (ota_live.py, the processing of scripts/ota-fan-rd2). app.js keeps the other panels.
(() => {
  const $ = id => document.getElementById(id);
  const pin = new URLSearchParams(location.search).get('event');   // ?event=N pins every panel (screenshots)
  if (pin) {
    const plain = window.fetch.bind(window);
    window.fetch = (url, opts) => {
      if (typeof url === 'string' && url.startsWith('/api/state')) {
        const u = new URL(url, location.origin); u.searchParams.set('event', pin); url = u.pathname + u.search;
      }
      return plain(url, opts);
    };
  }
  const stops = [[13,23,38],[36,66,112],[29,134,142],[135,207,130],[253,222,110]];
  function colour(v, lo, hi) {
    const u = Math.max(0, Math.min(3.9999, 4*(v-lo)/(hi-lo))), s = Math.floor(u), a = u-s;
    return 'rgb(' + stops[s].map((x,k) => Math.round(x*(1-a)+stops[s+1][k]*a)).join(',') + ')';
  }
  function surface(id) {
    const canvas = $(id), w = canvas.clientWidth, h = canvas.clientHeight, scale = window.devicePixelRatio || 1;
    canvas.width = Math.round(w*scale); canvas.height = Math.round(h*scale);
    const c = canvas.getContext('2d'); c.scale(scale, scale); c.font = '12px monospace';
    return {c, w, h, l: 52, r: w-46, t: 10, b: h-30};
  }
  function bar(c, r, t, b, lo, hi) {
    for (let i = 0; i < 40; i++) {c.fillStyle = colour(hi-(hi-lo)*i/40, lo, hi); c.fillRect(r+10, t+(b-t)*i/40, 10, Math.ceil((b-t)/40));}
    c.fillStyle = '#bfcbcd'; c.fillText('+'+hi, r+22, t+9); c.fillText('+'+lo, r+22, b); c.fillText('dB', r+22, (t+b)/2);
  }
  function rd(v) {
    const {c, w, h, l, r, t, b} = surface('otard'); const m = v.rd;
    if (!m) {c.fillStyle = '#bfcbcd'; c.fillText('尚無完整 aperture 的 SENSE burst', l, (t+b)/2); return;}
    const [lo, hi] = v.color_db, rows = m.db.length, cols = m.db[0].length;
    for (let i = 0; i < rows; i++) for (let j = 0; j < cols; j++) {
      c.fillStyle = colour(m.db[i][j], lo, hi);
      c.fillRect(l+j*(r-l)/cols, t+(rows-1-i)*(b-t)/rows, Math.ceil((r-l)/cols)+.5, Math.ceil((b-t)/rows)+.5);
    }
    const x0 = l+(0-m.range_offsets[0]+.5)*(r-l)/cols;
    c.strokeStyle = 'rgba(255,255,255,.35)'; c.setLineDash([3,4]); c.beginPath(); c.moveTo(x0, t); c.lineTo(x0, b); c.stroke(); c.setLineDash([]);
    c.fillStyle = '#bfcbcd';
    c.fillText('+'+Math.round(m.hz[rows-1]), 4, t+9); c.fillText('0', 30, t+(b-t)/2+4); c.fillText(String(Math.round(m.hz[0])), 4, b); c.fillText('Hz', 4, b+20);
    c.fillText(m.range_offsets[0]+' bin', l, h-8); c.fillText('tap '+m.tap, x0-18, h-8); c.fillText('+'+m.range_offsets[1], r-30, h-8);
    bar(c, r, t, b, lo, hi);
  }
  function waterfall(v) {
    const {c, w, h, l, r, t, b} = surface('wf'); const wf = v.waterfall, n = wf.limit, hz = wf.hz;
    const [lo, hi] = v.color_db, dy = (b-t)/n, dx = (r-l)/hz.length;
    c.fillStyle = '#0e171c'; c.fillRect(l, t, r-l, b-t);
    wf.rows.forEach((row, i) => {
      const y = t+i*dy;
      if (row.gap) {c.fillStyle = row.gap === 'EMPTY_BURST' ? '#5a2a2a' : '#2b3439'; c.fillRect(l, y, r-l, Math.ceil(dy)); return;}
      row.db.forEach((d, j) => {c.fillStyle = colour(d, lo, hi); c.fillRect(l+j*dx, y, Math.ceil(dx)+.5, Math.ceil(dy)+.5);});
    });
    c.fillStyle = '#bfcbcd';
    c.textAlign = 'center';
    [hz[0], 0, hz[hz.length-1]].forEach(f => c.fillText((f > 0 ? '+' : '')+Math.round(f), l+(hz.indexOf(f)+.5)*dx, h-8));
    c.textAlign = 'left'; c.fillText('Hz', r+22, h-8);
    c.fillText('最新', 4, t+9); c.fillText('−'+n, 4, b); c.fillText('burst', 4, (t+b)/2);
    bar(c, r, t, b, lo, hi);
  }
  let busy = false, last = null;
  function info(v) {
    const m = v.rd, mode = {mti_amp: 'MTI＋amp_mean', mti: 'MTI', raw: '原始'}[v.mode];
    const ls = v.latest_sense;
    $('otardinfo').textContent = m ? [
      'burst '+m.burst, mode, v.windows+' 窗 · '+v.doppler_bin_hz.toFixed(1)+' Hz/bin',
      'tap '+m.tap+'（'+m.tap_m.toFixed(1)+' m）', '底噪 '+m.floor_dbc.toFixed(1)+' dBc',
      '色階 底噪 +'+v.color_db[0]+' 至 +'+v.color_db[1]+' dB',
      '處理 '+(m.timing.channel_ms+m.timing.profile_ms+m.timing.rd_ms).toFixed(0)+' ms',
      ls && ls.reason ? '最新 burst '+ls.burst+'：'+ls.reason : ''].filter(Boolean).join('　') :
      (ls ? '最新 burst '+ls.burst+'：'+(ls.reason || '') : '等待感測 burst');
    const gaps = v.waterfall.rows.filter(r => r.gap), empty = gaps.filter(r => r.gap === 'EMPTY_BURST').length;
    $('wfinfo').textContent = v.waterfall.rows.length+' / '+v.waterfall.limit+' 個 SENSE burst · '+mode+
      ' · 每列取該 burst 自己的直達 tap · 空白列 '+gaps.length+(empty ? '（空 burst '+empty+'，紅）' : '');
  }
  async function update() {
    if (busy) return; busy = true;
    try {
      const q = new URLSearchParams({mode: $('rdmode').value, zoom: $('rdzoom').checked ? '1' : '0'});
      const play = $('play') && $('play').value;
      if (pin) q.set('event', pin);
      else if (play && play !== 'live' && typeof current !== 'undefined' && current && current.event) q.set('event', String(current.event));
      const res = await fetch('/api/ota?'+q, {cache: 'no-store'});
      if (!res.ok) throw new Error('HTTP '+res.status);
      last = await res.json(); rd(last); waterfall(last); info(last);
    } catch (e) {$('otardinfo').textContent = 'OTA 產品讀取失敗 · '+e.message;}
    finally {busy = false;}
  }
  const preset = new URLSearchParams(location.search);              // ?mode=raw|mti|mti_amp&zoom=0|1
  if (['raw','mti','mti_amp'].includes(preset.get('mode'))) $('rdmode').value = preset.get('mode');
  if (preset.get('zoom') === '0') $('rdzoom').checked = false;
  $('rdmode').onchange = $('rdzoom').onchange = update;
  $('diag').addEventListener('toggle', () => window.dispatchEvent(new Event('resize')));
  window.addEventListener('resize', () => {if (last) {rd(last); waterfall(last);}});
  update(); setInterval(update, 900);
})();
