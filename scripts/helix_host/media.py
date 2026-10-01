"""Optional installed-Chrome media tools via pipes; no server or codec implementation."""
from __future__ import annotations
import base64
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import tempfile
import time
from .common import ContractError, require


def chrome_binary():
    return shutil.which('google-chrome') or ('/opt/google/chrome/chrome' if Path('/opt/google/chrome/chrome').is_file() else None)


def evaluate(expression, timeout=90):
    binary=chrome_binary();require(binary,'MEDIA_DEPENDENCY','Chrome unavailable')
    with tempfile.TemporaryDirectory(prefix='helix-media-') as directory:
        read_in,write_in=os.pipe();read_out,write_out=os.pipe()
        # Chromium's pipe protocol uses child fd 3 and 4, not a listening port.
        def child():
            os.dup2(read_in,3);os.dup2(write_out,4)
        with open(Path(directory)/'chrome.log','w') as log:
            p=subprocess.Popen([binary,'--headless=new','--no-sandbox','--disable-gpu',
                '--disable-background-networking','--disable-component-update','--no-first-run',
                '--remote-debugging-pipe','--user-data-dir='+directory+'/profile'],
                pass_fds=tuple(set((read_in,write_out,3,4))),preexec_fn=child,stdout=log,stderr=log)
            os.close(read_in);os.close(write_out)
            pending=b'';counter=0
            def call(method,params=None,session=None):
                nonlocal pending,counter
                counter+=1;message=dict(id=counter,method=method,params=params or {})
                if session:message['sessionId']=session
                payload=json.dumps(message).encode()+b'\0';offset=0
                while offset<len(payload):offset+=os.write(write_in,payload[offset:])
                deadline=time.monotonic()+timeout
                while True:
                    while b'\0' in pending:
                        line,pending=pending.split(b'\0',1)
                        if not line:continue
                        result=json.loads(line)
                        if result.get('id')==counter:
                            require('error' not in result,'MEDIA_BROWSER',result)
                            return result['result']
                    require(time.monotonic()<deadline,'MEDIA_TIMEOUT',method)
                    if select.select([read_out],[],[],min(1,max(0,deadline-time.monotonic())))[0]:
                        block=os.read(read_out,65536);require(block,'MEDIA_BROWSER','pipe closed');pending+=block
            try:
                version=call('Browser.getVersion')['product']
                target=call('Target.createTarget',{'url':'about:blank'})['targetId']
                session=call('Target.attachToTarget',{'targetId':target,'flatten':True})['sessionId']
                result=call('Runtime.evaluate',{'expression':expression,'awaitPromise':True,'returnByValue':True},session)
                require('exceptionDetails' not in result,'MEDIA_DECODE_FAILED',result.get('exceptionDetails'))
                value=result['result'].get('value');require(isinstance(value,dict),'MEDIA_BROWSER_RESULT',result)
                value['backend']=version+' headless automated video decoder'
                call('Browser.close')
                p.wait(timeout=10)
                return value
            finally:
                if p.poll() is None:
                    p.terminate()
                    try:p.wait(timeout=10)
                    except subprocess.TimeoutExpired:p.kill();p.wait()
                os.close(write_in);os.close(read_out)


def validate_video(path):
    data=base64.b64encode(Path(path).read_bytes()).decode()
    # Embedded bytes only; no file server, external URL, microphone or camera.
    return evaluate('''(async()=>{
      const v=document.createElement('video');v.muted=true;v.playsInline=true;
      document.body.append(v);
      v.src="data:video/mp4;base64,'''+data+'''";
      await new Promise((resolve,reject)=>{v.onloadedmetadata=resolve;v.onerror=()=>reject(new Error('Invalid/unsupported MP4: '+v.error?.message));});
      const ended=new Promise((resolve,reject)=>{v.onended=resolve;v.onerror=()=>reject(new Error('Media decode failed'));});
      await v.play();await ended;
      const q=v.getVideoPlaybackQuality();
      if(q.totalVideoFrames<=0 || v.error)throw new Error('No decoded video frames');
      return {status:'PASS',duration_seconds:v.duration,width:v.videoWidth,height:v.videoHeight,
        frames_decoded:v.webkitDecodedFrameCount ?? q.totalVideoFrames,
        reported_video_frames:q.totalVideoFrames,dropped_video_frames:q.droppedVideoFrames,
        reached_end:true,audio_decode:'NOT_TESTED',manual_playback:'NOT_RUN',
        scope:'automated muted video decode to end, not human playback or ffprobe'};
    })()''')


def generate_test_mp4(path):
    """Generate a small owned canvas test video using the installed MediaRecorder."""
    path=Path(path);require(not path.exists(),'REFUSE_OVERWRITE',path)
    result=evaluate('''(async()=>{
      const type='video/mp4;codecs=avc1.42001E';
      if(!MediaRecorder.isTypeSupported(type))throw new Error('MP4 encoder unavailable');
      const c=document.createElement('canvas');c.width=160;c.height=96;
      const ctx=c.getContext('2d');const stream=c.captureStream(10);
      const recorder=new MediaRecorder(stream,{mimeType:type,videoBitsPerSecond:120000});
      const chunks=[];recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};
      const stopped=new Promise(resolve=>recorder.onstop=resolve);recorder.start();
      for(let k=0;k<12;k++){
        ctx.fillStyle=`rgb(${k*17},30,${220-k*13})`;ctx.fillRect(0,0,160,96);
        ctx.fillStyle='white';ctx.fillRect(k*10,20,25,25);ctx.font='15px sans-serif';ctx.fillText('HELIX '+k,10,80);
        await new Promise(resolve=>setTimeout(resolve,100));
      }
      recorder.stop();await stopped;stream.getTracks().forEach(t=>t.stop());
      const bytes=new Uint8Array(await new Blob(chunks,{type:type}).arrayBuffer());
      let s='';for(const b of bytes)s+=String.fromCharCode(b);
      return {data:btoa(s),mime:type,source:'self-authored HELIX canvas, video only, no audio',planned_frames:12};
    })()''')
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(base64.b64decode(result.pop('data')))
    return result
