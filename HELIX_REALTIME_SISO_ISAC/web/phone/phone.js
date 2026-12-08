'use strict';
(() => {
  function takeFragment() {
    const code=new URLSearchParams(location.hash.slice(1)).get('pair');
    if (location.hash) history.replaceState(null, '', location.pathname);
    return code;
  }
  const fragment=takeFragment();
  const el = id => document.getElementById(id);
  const pause = ms => new Promise(ok => setTimeout(ok, ms));
  const canvas = document.createElement('canvas');
  const context = canvas.getContext('2d');
  let credential = JSON.parse(sessionStorage.getItem('helix-phone') || 'null');
  let stream, running = false, generation = 0, attempts = 0, admitted = 0, consumed = 0;
  const capacityMessages = {
    'camera ingress limited to 20 fps':'稍後重新取景',
    COMM_QUOTA_EXHAUSTED:'COMM 額度已用完，等待續期',
    COMM_CAPACITY_COMMITTED:'剩餘 COMM 額度已保留給佇列中的影像',
    CAMERA_QUEUE_FULL:'相機佇列已滿，等待空位',
    GRID_QUOTA_UNAVAILABLE:'剩餘 grids 不足，等待續期',
    SESSION_DEADLINE:'授權時間不足以送出新影像',
    SESSION_STOPPED:'本場已停止'
  };

  function paired(value) {
    credential = value;
    if (value) sessionStorage.setItem('helix-phone', JSON.stringify(value));
    else sessionStorage.removeItem('helix-phone');
    el('pairForm').hidden = !!value;
    el('start').disabled = !value || running;
  }
  function counts() {
    el('rate').textContent = attempts ? admitted+' / '+attempts+'（'+(100*admitted/attempts).toFixed(1)+'%）' : '0 / 0';
    el('taken').textContent = String(consumed);
  }
  async function api(path, options = {}) {
    const headers = {...options.headers};
    if (credential) headers.Authorization = 'Bearer '+credential.token;
    const response = await fetch(path, {...options, headers, cache:'no-store',credentials:'omit',redirect:'error'});
    const data = await response.json();
    if (!response.ok) {
      if (path !== '/api/pair' && [401,410].includes(response.status)) paired(null);
      throw Error(data.error || 'HTTP '+response.status);
    }
    return data;
  }
  async function jpeg(profile) {
    const video = el('preview');
    if (canvas.width !== profile.width || canvas.height !== profile.height) {
      canvas.width=profile.width; canvas.height=profile.height;
    }
    const scale = Math.max(canvas.width/video.videoWidth, canvas.height/video.videoHeight);
    const w=video.videoWidth*scale, h=video.videoHeight*scale;
    context.drawImage(video,(canvas.width-w)/2,(canvas.height-h)/2,w,h);
    for (const q of [.8,.65,.5,.36,.24,.13,.06,.01]) {
      const blob = await new Promise(ok => canvas.toBlob(ok,'image/jpeg',q));
      if (blob && blob.size<=profile.max_bytes) return blob;
    }
    throw Error('這張 JPEG 超過 '+profile.max_bytes+' B，未送出');
  }
  function stop() {
    generation++; running=false;
    if (stream) stream.getTracks().forEach(t=>t.stop());
    stream=null; el('preview').srcObject=null;
    el('stop').disabled=true; el('start').disabled=!credential; el('state').textContent='已停止送圖';
  }
  async function pair(method, code) {
    try {
      const value = await api('/api/pair', {method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({method, code})});
      paired(value); el('code').value=''; el('state').textContent='已配對';
    } catch(error){el('error').textContent=error.message;}
  }
  el('pairForm').onsubmit=e=>{e.preventDefault();pair('pin', el('code').value);};
  el('stop').onclick=stop;
  el('start').onclick=async ()=>{
    if (running) return;
    const myTurn=++generation;
    running=true; el('start').disabled=true; el('stop').disabled=false;
    let nextCapture=0;
    try {
      if (!window.isSecureContext || !navigator.mediaDevices) throw Error('需要 HTTPS 和相機權限');
      const media=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:'environment'},width:{ideal:320},height:{ideal:180}}});
      if (generation!==myTurn) {media.getTracks().forEach(t=>t.stop());return;}
      stream=media; el('preview').srcObject=stream; await el('preview').play();
      while (generation===myTurn) {
        const s=await api('/api/camera-ready');
        if (generation!==myTurn) break;
        if (!s.ready) {el('state').textContent='等待本場 READY';await pause(250);continue;}
        consumed=s.taken_count; counts();
        if (!s.can_upload) {el('state').textContent=capacityMessages[s.reason] || s.reason;await pause(250);continue;}
        const period=s.upload_period_s*1000;
        await pause(Math.max(0, nextCapture-performance.now()));
        if (generation!==myTurn) break;
        nextCapture=performance.now()+period;
        const id=(s.last ? s.last.id : 0)+1;
        const frame=await jpeg(s.camera_profile);
        const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await frame.arrayBuffer())),x=>x.toString(16).padStart(2,'0')).join('');
        if (generation!==myTurn) break;
        attempts++; counts();
        let receipt;
        try {receipt=await api('/api/camera',{method:'POST',body:frame,headers:{'Content-Type':'image/jpeg',
          'X-Camera-Source':credential.source,'X-Frame-Id':String(id),'X-Camera-Unix-Ns':String(BigInt(Date.now())*1000000n),
          'X-Camera-Performance-Ms':String(performance.now())}});}
        catch (error) {
          if (!credential || !capacityMessages[error.message]) throw error;
          el('state').textContent=capacityMessages[error.message];await pause(250);continue;
        }
        if (receipt.camera_frame_id!==id || receipt.source_id!==credential.source || receipt.jpeg_sha256!==digest)
          throw Error('送圖收據的 frame 或 SHA 不符');
        admitted++; counts();
        el('state').textContent='已送出第 '+id+' 張 · '+frame.size+' B';
        await pause(55); // Host ingress has a 50 ms post-admission rate limit.
      }
    } catch(error){el('error').textContent=capacityMessages[error.message] || error.message;}
    finally{if (generation===myTurn) stop();}
  };
  window.addEventListener('pagehide',stop);
  paired(credential);
  function scan(code) {if (code) {paired(null);pair('qr',code);}}
  window.addEventListener('hashchange',()=>scan(takeFragment()));
  scan(fragment);
})();
