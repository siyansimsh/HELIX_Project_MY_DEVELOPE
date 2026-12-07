'use strict';

async function waitForCameraReady(result) {
  if (result.state !== 'PREVIEW_ONLY') return;
  $('cameraStatus').textContent = '預覽成功，等待本場 RF 授權';
  while (stream && $('upload').checked) {
    const response = await api('/api/camera-ready', 'camera');
    if ((await response.json()).ready) return;
    await new Promise(resolve => setTimeout(resolve, 250));
  }
}
