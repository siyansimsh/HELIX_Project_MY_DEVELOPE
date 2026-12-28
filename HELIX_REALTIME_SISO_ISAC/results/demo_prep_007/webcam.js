'use strict';
// demo_prep_007 USB webcam sessions only (served when TDM_CONFIG camera_source is USB_WEBCAM; display only).
// Status line: the fixed source text and capture -> display median / p95 (/api/webcam: capture = Host CLOCK_MONOTONIC
// when the JPEG left GStreamer; display = this page's <img> onload reported to /api/jpeg-loaded, same clock).
// Image panel: an outage notice while the webcam has no frames (state DISCONNECTED); the last image stays below it.
(() => {
  const $ = id => document.getElementById(id);
  const s = x => (x === null || x === undefined) ? '—' : x.toFixed(2)+' s';
  let busy = false;
  async function update() {
    if (busy || !$('ts-webcam-latency')) return; busy = true;
    try {
      const r = await fetch('/api/webcam', {cache: 'no-store'});
      if (!r.ok) throw new Error('HTTP '+r.status);
      const w = await r.json(), d = w.capture_to_display_s, p = w.capture_to_publication_s;
      const el = $('ts-webcam-latency');
      if (d.n) el.textContent = '擷取到顯示 中位數 '+s(d.median)+' · p95 '+s(d.p95)+'（'+d.n+' 張）';
      else if (p.n) el.textContent = '擷取到發布 中位數 '+s(p.median)+' · p95 '+s(p.p95)+'（'+p.n+' 張，尚無顯示回報）';
      else el.textContent = '擷取到顯示：等待影像';
      const st = w.state ? w.state.state : null, down = st === 'DISCONNECTED';
      el.className = down ? 'warn' : '';
      $('webcam-outage').hidden = !down;
      $('webcam-outage-reason').textContent = down && w.state.reason ? '（'+w.state.reason+'）' : '';
    } catch (e) {$('ts-webcam-latency').textContent = 'webcam 狀態讀取失敗 · '+e.message;}
    finally {busy = false;}
  }
  update(); setInterval(update, 900);
})();
