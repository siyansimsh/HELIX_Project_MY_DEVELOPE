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
