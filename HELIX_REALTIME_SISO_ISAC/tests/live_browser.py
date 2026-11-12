"""Real-time Chrome pairing and synthetic preview QA; never RF or replay feeding."""
import json
import time
from pathlib import Path
from helix_isac.backend.chrome_probe import ChromeProbe,BrowserStopped
from helix_isac.storage import atomic_bytes,atomic_json,descriptor


def start_viewer(service,root,epoch,*,start_camera=True,textured_camera=False):
    browser=ChromeProbe(root,admission_started_ns=epoch)
    try:
        browser.start();browser.open(service.origin+'/')
        creds=json.dumps({k:service.credentials[k] for k in ['viewer','camera']})
        browser.evaluate("""(()=>{
          const credentials=CREDS;
          document.getElementById('viewerToken').value=credentials.viewer;
          document.getElementById('cameraToken').value=credentials.camera;
          document.getElementById('pair').click();
          const canvas=document.createElement('canvas');canvas.width=160;canvas.height=90;
          const ctx=canvas.getContext('2d');const preview=document.getElementById('preview');
          preview.srcObject=canvas.captureStream(2);preview.play();
          document.getElementById('previewEmpty').hidden=true;
          document.getElementById('cameraStatus').textContent='SYNTHETIC real-time canvas; not a physical camera';
          let index=1;
          async function update(){
            ctx.fillStyle=index%2?'#218a7b':'#5a7bc9';ctx.fillRect(0,0,160,90);
            if(TEXTURED_CAMERA){
              const pixels=ctx.createImageData(160,90);let seed=index;
              for(let i=0;i<pixels.data.length;i+=4){
                for(let c=0;c<3;c++){seed=(Math.imul(seed,1664525)+1013904223)>>>0;pixels.data[i+c]=seed>>>24;}
                pixels.data[i+3]=255;
              }ctx.putImageData(pixels,0,0);
            }
            ctx.fillStyle='white';ctx.font='16px sans-serif';ctx.fillText('PREVIEW '+index,8,45);
            const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.5));
            await fetch('/api/camera',{method:'POST',body:blob,headers:{'Authorization':'Bearer '+credentials.camera,
              'Content-Type':'image/jpeg','X-Camera-Source':'LIVE_HOST_PREVIEW','X-Frame-Id':String(index++),
              'X-Camera-Unix-Ns':String(BigInt(Date.now())*1000000n),'X-Camera-Performance-Ms':String(performance.now())}});
            setTimeout(update,500);
          }globalThis.__isacStartPreview=update;if(START_CAMERA)update();return true;
        })()""".replace('CREDS',creds).replace('START_CAMERA','true' if start_camera else 'false')
            .replace('TEXTURED_CAMERA','true' if textured_camera else 'false'))
        if not service.paired.wait(5):
            browser.close();raise TimeoutError('real Dashboard authenticated polling did not begin')
        return browser

    except BaseException:
        browser.close()
        raise


def finish_viewer(service,browser,root,manifest,stop_check=None):
    # Acquisition has already completed. Waiting here cannot change its cadence.
    deadline=time.monotonic()+8
    while True:
        if stop_check:stop_check()
        if service.pipeline.stop_event.is_set():raise BrowserStopped('Dashboard stopped')
        snapshot=service.pipeline.snapshot()
        frame=snapshot['frame']
        events=snapshot.get('display_events',[e for e in snapshot['events'] if e['event']=='BROWSER_IMG_ONLOAD_REPORTED'])
        latest_seen=frame is not None and any(e['frame_binding_sha256']==frame['frame_binding_sha256'] for e in events)
        if latest_seen and snapshot['video_status']=='STALE':break
        if time.monotonic()>=deadline:raise TimeoutError('latest decoded frame was not displayed and stale after acquisition')
        time.sleep(.03)
    if not snapshot['camera']['accepted']:raise RuntimeError('real-time synthetic preview did not reach camera ingress')
    if not browser.evaluate('document.documentElement.scrollWidth <= innerWidth'):raise RuntimeError('Dashboard overflows viewport')
    if stop_check:stop_check()
    html=browser.evaluate('document.documentElement.outerHTML')
    if 'SYNTHETIC UDP LOOPBACK' not in html:raise RuntimeError('live Host source kind mislabeled')
    atomic_bytes(root/'browser.html',html.encode())
    browser.screenshot(root/'browser.png')
    atomic_json(root/'BROWSER_RECEIPT.json',dict(status='PASS',schema='HELIX_LIVE_HOST_BROWSER_V1',
        scope='actual Chrome real-time onload during new finite synthetic acquisition; no RF/physical camera or throughput qualification',
        source_kind=snapshot['mode'],manifest=descriptor(manifest),displayed_frames=events,
        browser_onload_reports=snapshot['metrics']['browser_onload_reports'],
        screenshot=descriptor(root/'browser.png'),camera_ingress_accepted=snapshot['camera']['accepted'],
        rx_jpeg_sha256=frame['jpeg_sha256'],video_state=snapshot['video_status'],
        virtual_time=False,controlled_frame_feeder=False,browser_controls_credits=False,
        queue_drops=snapshot['metrics']['queue_drops'],hardware_accessed=False,rf_operations=0))
    return snapshot
