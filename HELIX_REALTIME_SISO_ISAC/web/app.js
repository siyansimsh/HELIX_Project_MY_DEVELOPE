'use strict';
const $ = id => document.getElementById(id);
let viewerToken = '', cameraToken = '', paired = false, stream = null, frameId = 0;
let lastFrame = '', busyCapture = false, currentImageUrl = null;
let shownRdWindow = null;
let rdRequest = null;
const clientId = crypto.randomUUID(), sourceId = crypto.randomUUID();
const encoder = document.createElement('canvas');
async function api(path, role = 'viewer', options = {}) {
  const response = await fetch(path, {...options, headers: {...options.headers,
    Authorization: 'Bearer ' + (role === 'camera' ? cameraToken : viewerToken)}});
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || 'HTTP ' + response.status);
  }
  return response;
}
function chart(id, x, y, color, limits) {
  if (!y || y.length < 2) return;
  const canvas = $(id), dpr = devicePixelRatio || 1;
  const width = canvas.clientWidth, height = canvas.clientHeight;
  canvas.width = width*dpr; canvas.height = height*dpr;
  const context = canvas.getContext('2d'); context.scale(dpr,dpr);
  const low = limits ? limits[0] : Math.min(...y)-2, high = limits ? limits[1] : Math.max(...y)+2;
  const left = 45, right = width-10, top = 10, bottom = height-22;
  context.font = '10px monospace'; context.fillStyle = '#99afbf'; context.strokeStyle = '#2a3947';
  for(let i=0;i<4;i++) {
    const yy = top+(bottom-top)*i/3;
    context.beginPath();context.moveTo(left,yy);context.lineTo(right,yy);context.stroke();
    context.fillText((high-(high-low)*i/3).toFixed(1),0,yy+3);
  }
  context.fillText(x[0].toFixed(1),left,height-4);
  context.fillText(x[x.length-1].toFixed(1),right-40,height-4);
  context.strokeStyle = color;context.lineWidth = 1.2;context.beginPath();
  y.forEach((value,i) => {
    const xx=left+(right-left)*(x[i]-x[0])/(x[x.length-1]-x[0]);
    const yy=bottom-(bottom-top)*(value-low)/Math.max(high-low,1e-9);
    if(i===0)context.moveTo(xx,yy);else context.lineTo(xx,yy);
  });context.stroke();
}
function clearRangeDoppler(message) {
  if (rdRequest) rdRequest.controller.abort();
  rdRequest = null;
  $('rdReason').textContent = message;
  $('rdRate').textContent = 'N/A';
  $('rdPanel').hidden = true;
  $('rdEmpty').hidden = false;
  shownRdWindow = null;
  delete $('rdHeatmap').dataset.windowId;
}
async function showRangeDoppler(sensing) {
  if (sensing.status !== 'QUALIFIED' && sensing.status !== 'SYNTHETIC') {
    clearRangeDoppler(sensing.reasons.join(' / '));
    return;
  }
  if (shownRdWindow === sensing.window_id) return;
  if (rdRequest && rdRequest.windowId === sensing.window_id) return;
  if (rdRequest) rdRequest.controller.abort();
  const request = {windowId: sensing.window_id, controller: new AbortController()};
  rdRequest = request;
  let window;
  try {
    window = await (await api('/api/sensing/rd?' + sensing.window_id, 'viewer',
      {signal: request.controller.signal})).json();
  } catch {
    if (rdRequest === request) clearRangeDoppler('相干視窗已更新，等待下一次讀取');
    return;
  }
  if (rdRequest !== request) return;
  rdRequest = null;
  const canvas = $('rdHeatmap'), rows = window.power_db_relative.slice(0, 128);
  canvas.width = window.doppler_hz.length;
  canvas.height = rows.length;
  const context = canvas.getContext('2d');
  const image = context.createImageData(canvas.width, canvas.height);
  const peak = Math.max(...rows.flat());
  rows.forEach((bins, range) => bins.forEach((db, doppler) => {
    const fraction = Math.max(0, Math.min(1, (db - peak + 45) / 45));
    const pixel = 4 * ((canvas.height - 1 - range) * canvas.width + doppler);
    image.data.set([10 + 245 * fraction * fraction, 20 + 210 * fraction,
                    40 + 90 * (1 - fraction), 255], pixel);
  }));
  context.putImageData(image, 0, 0);
  canvas.dataset.windowId = String(window.window_id);
  const low = window.doppler_hz[0], high = window.doppler_hz.at(-1);
  $('rdAxes').textContent = 'Doppler ' + low.toFixed(1) + ' 至 ' + high.toFixed(1) +
    ' Hz（左右） · 0 至 ' + window.range_m_uncalibrated[rows.length - 1].toFixed(1) +
    ' m（由下往上，未校準） · 色階相對於峰值 −45 至 0 dB';
  $('rdReason').textContent = (window.status === 'SYNTHETIC' ? '合成相干序列' : '具資格的保存 RF 序列') +
    ' · ' + window.window_samples + ' 筆 · ' + (window.observation_aperture_s * 1000).toFixed(1) +
    ' ms · Doppler bin ' + window.doppler_bin_hz.toFixed(2) + ' Hz';
  $('rdPanel').hidden = false;
  $('rdEmpty').hidden = true;
  $('rdRate').textContent = sensing.host_update_hz ? sensing.host_update_hz.toFixed(2) + ' Hz' : 'N/A';
  shownRdWindow = window.window_id;
}
function waterfall(rows) {
  if(!rows || !rows.length)return;
  const target=$('waterfall'), canvas=document.createElement('canvas');
  canvas.width=rows[0].length;canvas.height=rows.length;
  const context=canvas.getContext('2d'),data=context.createImageData(canvas.width,canvas.height);
  const all=rows.flat(),high=Math.max(...all),low=high-40;
  rows.forEach((row,j)=>row.forEach((value,i)=>{
    const v=Math.max(0,Math.min(1,(value-low)/40)),n=4*(j*canvas.width+i);
    data.data[n]=Math.round(10+245*v*v);data.data[n+1]=Math.round(20+210*v);
    data.data[n+2]=Math.round(40+120*(1-v));data.data[n+3]=255;
  }));context.putImageData(data,0,0);
  target.width=target.clientWidth;target.height=target.clientHeight;
  target.getContext('2d').drawImage(canvas,0,0,target.width,target.height);
}
async function showReceived(frame) {
  if(!frame)return;
  const frameKey=[frame.acquisition_id,frame.raw_sha256,frame.frame_id].join(':');
  if(frameKey===lastFrame)return;
  const response=await api('/api/rx.jpg?'+frame.jpeg_sha256), blob=await response.blob();
  const url=URL.createObjectURL(blob), image=$('rxImage');
  image.onload=async()=>{
    if(currentImageUrl)URL.revokeObjectURL(currentImageUrl);
    currentImageUrl=url;lastFrame=frameKey;$('rxEmpty').hidden=true;
    try{await api('/api/display','viewer',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({frame_id:frame.frame_id,jpeg_sha256:frame.jpeg_sha256,
        raw_sha256:frame.raw_sha256,acquisition_id:frame.acquisition_id,
        frame_binding_sha256:frame.frame_binding_sha256,client_id:clientId,browser_performance_ms:performance.now()})});}
    catch(error){$('connection').textContent=error.message;}
  };
  image.onerror=()=>{URL.revokeObjectURL(url);$('connection').textContent='RX JPEG 瀏覽器載入失敗';};
  image.src=url;
}
async function poll() {
  try {
    if(paired) {
      const state=await (await api('/api/status')).json();
      $('connection').textContent=state.runtime?state.runtime.phase:state.status;
      const p3=state.mode==='P3_CONTINUOUS_SESSION';
      const conducted=p3 && state.acquisition_mode==='PHYSICAL_CONDUCTED';
      $('mode').textContent=p3 ? (conducted?'P3 · Conducted':'P3 · Offline shim') : state.mode+' · 本次 RF 0';
      const synthetic=state.mode==='SYNTHETIC_UDP_LOOPBACK';
      const r0Replay=state.mode==='R0_ADC_MODEL_REPLAY';
      $('videoTitle').textContent=p3 ? (conducted?'HELIX RF-Received Video · P3 conducted':'HELIX Decoded Video · P3 offline shim') : r0Replay?'HELIX Decoded Video · R0 ADC Model Replay':
        synthetic?'HELIX Decoded Video · Synthetic UDP':'HELIX RF-Received Video · Saved Replay';
      $('sourceBanner').textContent=p3 ? (conducted?'P3 conducted session。畫面取自本次 RX grid 的 CRC 解碼。':'P3 離線模擬。畫面取自模擬接收 grid 的 CRC 解碼。') : r0Replay?
        'R0 ADC MODEL REPLAY：封存 ADC 經 R0、FFT 與 MAC 模型重放，顯示同批 CRC 通過的影像與 DMRS CFR。慢時間相位相干尚未驗證。':
        synthetic?
        'SYNTHETIC UDP LOOPBACK：真實 Host UDP sockets，合成 peer/grid；影像來自 raw 的新鮮 CRC 解碼。這不是 RF 接收或實測 RD。':
        'SAVED RF REPLAY：重播已保存 RF 接收資料；本次沒有新 RF。Camera 影格尚未接上 RF TX，實測 RD 仍需 RF 時間與相位資格。';
      $('videoState').textContent=state.video_status==='SYNTHETIC_UDP_LOOPBACK'?'SYNTHETIC':
        state.video_status==='R0_ADC_MODEL_REPLAY'?'REPLAY':state.video_status;
      $('sourceIdentity').textContent='Session '+state.session_id+' · '+(state.visualization?state.visualization.acquisition_id:'等待 RX')+
        ' · raw SHA '+(state.visualization?state.visualization.raw_sha256:'N/A');
      void showRangeDoppler(state.sensing);
      $('frameIdentity').textContent=state.frame?'Frame '+state.frame.frame_id+' · CRC PASS · JPEG SHA '+state.frame.jpeg_sha256:'沒有 RX frame';
      $('transport').textContent='Packet loss：UNKNOWN · RF sequence：UNKNOWN · Source events '+state.metrics.source_events+
        ' / Unique source captures '+state.metrics.unique_source_captures+' · Queue drops '+JSON.stringify(state.metrics.queue_drops);
      if(state.visualization) {
        const view=state.visualization;
        chart('spectrum',view.frequency_mhz,view.spectrum_db_relative,'#63dfd0');
        chart('cfrMag',view.cfr_subcarrier,view.cfr_magnitude_db,'#63dfd0');
        chart('cfrPhase',view.cfr_subcarrier,view.cfr_phase_rad,'#f4c879',[-Math.PI,Math.PI]);
        waterfall(view.waterfall);$('power').textContent=view.grid_power_db_relative.toFixed(2)+' dB relative';
      }
      await showReceived(state.frame);
    }
  }catch(error){
    $('connection').textContent=error.message;$('videoState').textContent='STALE / DISCONNECTED';
    clearRangeDoppler('與接收端的連線已中斷');
  }
  setTimeout(poll,1000);
}
$('pair').onclick=()=>{
  viewerToken=$('viewerToken').value.trim();cameraToken=$('cameraToken').value.trim();
  $('viewerToken').value='';$('cameraToken').value='';paired=Boolean(viewerToken);
};
async function stopCamera(){if(stream)stream.getTracks().forEach(track=>track.stop());stream=null;
  $('preview').srcObject=null;$('previewEmpty').hidden=false;$('cameraStatus').textContent='相機已停止';}
$('stopCamera').onclick=stopCamera;
$('startCamera').onclick=async()=>{
  try {
    await stopCamera();
    if(!isSecureContext || !navigator.mediaDevices)throw new Error('相機需要可信任 HTTPS；手機不可使用 Host 的 127.0.0.1');
    const width=Number($('resolution').value);
    stream=await navigator.mediaDevices.getUserMedia({audio:false,video:{facingMode:{ideal:$('facing').value},
      width:{ideal:width},height:{ideal:width*9/16},frameRate:{ideal:Number($('fps').value)}}});
    $('preview').srcObject=stream;await $('preview').play();$('previewEmpty').hidden=true;
    $('cameraStatus').textContent='Camera Preview 啟用；RF RX 面板保持獨立';
  }catch(error){$('cameraStatus').textContent=error.message;}
};
async function capture(){
  const started=performance.now();
  if(stream && $('upload').checked && cameraToken && !busyCapture && $('preview').readyState>=2){
    busyCapture=true;
    try {
      encoder.width=Number($('resolution').value);encoder.height=Math.round(encoder.width*9/16);
      encoder.getContext('2d').drawImage($('preview'),0,0,encoder.width,encoder.height);
      const cameraNs=(BigInt(Date.now())*1000000n).toString(),cameraPerformanceMs=performance.now();
      const blob=await new Promise(resolve=>encoder.toBlob(resolve,'image/jpeg',Number($('quality').value)));
      const response=await api('/api/camera','camera',{method:'POST',body:blob,headers:{'Content-Type':'image/jpeg',
        'X-Camera-Source':sourceId,'X-Frame-Id':String(frameId++),'X-Camera-Unix-Ns':cameraNs,
        'X-Camera-Performance-Ms':String(cameraPerformanceMs)}});
      const result=await response.json();
      $('cameraStatus').textContent='Frame '+result.frame_id+' · '+result.size_bytes+' B · '+
        (result.state==='PREVIEW_ONLY_HOST_TX_INPUT_SEALED'?'PREVIEW UPLOAD / TX INPUT CLOSED':'HOST QUEUED / RF NOT SENT');
    }catch(error){$('cameraStatus').textContent=error.message;$('upload').checked=false;}
    finally{busyCapture=false;}
  }
  setTimeout(capture,Math.max(50,1000/Number($('fps').value)-(performance.now()-started)));
}
window.addEventListener('pagehide',()=>{if(stream)stream.getTracks().forEach(track=>track.stop());});
poll();capture();
