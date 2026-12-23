'use strict';
// Joint V1 status strip: which burst the shown image and the shown RD come from (/api/joint).
// Follows the same event as the other panels (?event=N pin, or the replay/pause selection of app.js).
(() => {
  const $ = id => document.getElementById(id);
  const pin = new URLSearchParams(location.search).get('event');
  const sha8 = s => s ? String(s).slice(0, 8) : '—';
  const src = (label, s) => s ? label+' burst '+s.burst+'（'+s.role+'，事件 '+s.event+'，波形 '+sha8(s.waveform_sha256)+'）' : label+' 尚無';
  let busy = false;
  async function update() {
    if (busy || !$('joint-strip')) return; busy = true;
    try {
      const q = new URLSearchParams();
      const play = $('play') && $('play').value;
      if (pin) q.set('event', pin);
      else if (play && play !== 'live' && typeof current !== 'undefined' && current && current.event) q.set('event', String(current.event));
      const res = await fetch('/api/joint?'+q, {cache: 'no-store'});
      if (!res.ok) throw new Error('HTTP '+res.status);
      const v = await res.json();
      if (v.status === 'WAITING') return;
      const same = $('joint-same');
      same.textContent = v.same_burst ? '影像與 RD 來自同一個 burst（'+v.image_source.burst+'）' : '影像與 RD 來自不同 burst';
      same.className = v.same_burst ? 'same' : 'split';
      $('joint-image').textContent = src('影像', v.image_source);
      $('joint-rd').textContent = src('RD', v.rd_source);
      $('joint-state').textContent = '事件 '+v.event+' '+v.name+' · rd_state '+(v.rd_state || '—')+' · comm_state '+(v.comm_state || '—')+
        (v.fallback ? ' · 備援 SENSE（'+v.fallback.reason+'，不計入 joint）' : '');
      const c = v.counts;
      $('joint-counts').textContent = '排程 '+v.schedule+' · JOINT '+c.joint+'（CRC 通過 '+c.joint_crc_pass+'，RD 完整 '+c.joint_rd_complete+'）'+
        ' · 備援 SENSE '+c.fallback_sense+(c.fallback_share == null ? '' : '（'+(100*c.fallback_share).toFixed(0)+'%）')+
        (c.sense ? ' · SENSE '+c.sense : '')+(c.comm ? ' · COMM '+c.comm : '');
    } catch (e) {$('joint-same').textContent = 'joint 狀態讀取失敗 · '+e.message;}
    finally {busy = false;}
  }
  update(); setInterval(update, 900);
})();
