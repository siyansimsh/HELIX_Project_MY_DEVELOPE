'use strict';
// CDP pipe to an isolated headless Chrome profile; the page talks only to localhost.
const {spawn}=require('child_process'),fs=require('fs'),path=require('path'),os=require('os');
const [origin,out]=process.argv.slice(2), profile=fs.mkdtempSync(path.join(os.tmpdir(),'claude-helix-dashboard-'));
const browser=spawn('/usr/bin/google-chrome',['--headless','--disable-gpu','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-default-apps','--no-default-browser-check','--window-size=1360,960','--remote-debugging-pipe','--user-data-dir='+profile,'about:blank'],{stdio:['ignore','ignore','inherit','pipe','pipe']});
let serial=0,buf='',sid; const pending=new Map();
browser.stdio[4].on('data',chunk=>{buf+=chunk;let i;while((i=buf.indexOf('\0'))>=0){const msg=JSON.parse(buf.slice(0,i));buf=buf.slice(i+1);const pair=pending.get(msg.id);if(pair){pending.delete(msg.id);msg.error?pair[1](Error(msg.error.message)):pair[0](msg.result);}}});
browser.on('exit',()=>{for(const [,pair] of pending)pair[1](Error('Chrome exited'));pending.clear();});
function call(method,params={},session=sid){const id=++serial;return new Promise((resolve,reject)=>{pending.set(id,[resolve,reject]);browser.stdio[3].write(JSON.stringify({id,method,params,sessionId:session})+'\0');});}
async function evaluate(expression){const r=await call('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
const delay=ms=>new Promise(ok=>setTimeout(ok,ms));
async function until(expr){for(let i=0;i<120;i++){if(await evaluate(expr))return;await delay(100);}throw Error('page wait: '+expr);}
async function codecTrial(){
 const img=document.getElementById('frame');await img.decode();
 const canvas=new OffscreenCanvas(160,90),ctx=canvas.getContext('2d');
 const config={codec:'avc1.42001e',width:160,height:90,bitrate:180000,framerate:10,latencyMode:'realtime',hardwareAcceleration:'prefer-software',avc:{format:'annexb'}};
 const supported=window.VideoEncoder && (await VideoEncoder.isConfigSupported(config)).supported;
 const results=[]; const encoded=[];
 const encoder=supported?new VideoEncoder({output:c=>encoded.push({bytes:c.byteLength,type:c.type}),error:e=>{throw e;}}):null;
 if(encoder)encoder.configure(config);
 for(let i=0;i<24;i++){
   ctx.fillStyle='#161a20';ctx.fillRect(0,0,160,90);
   ctx.drawImage(img,i%8,0,152,90);
   const j=performance.now(),blob=await canvas.convertToBlob({type:'image/jpeg',quality:.5}),jms=performance.now()-j;
   let avc=null;if(encoder){const f=new VideoFrame(canvas,{timestamp:i*100000});const t=performance.now();
     encoder.encode(f,{keyFrame:i%12===0});f.close();await encoder.flush();
     avc=Object.assign({ms:performance.now()-t},encoded[i]);}
   results.push({frame:i,jpeg_bytes:blob.size,jpeg_ms:jms,h264:avc});
 }
 if(encoder)encoder.close();
 return {scope:'HOST SYNTHETIC MOTION, translated saved RX JPEG',size:[160,90],jpeg_quality:.5,config,h264_supported:!!supported,results};
}
(async()=>{
 const target=await call('Target.createTarget',{url:'about:blank'});
 sid=(await call('Target.attachToTarget',{targetId:target.targetId,flatten:true})).sessionId;
 await call('Runtime.enable');await call('Page.enable');await call('Page.navigate',{url:origin});
 await until("typeof current!=='undefined' && current && current.event===4 && document.getElementById('frame').naturalWidth>0");
 const last=await evaluate("({hz:current.rd.doppler_hz, cols:current.rd.db[0].length, real:current.rf.snr_db, sha:current.frame.sha256, scope:current.scope})");
 if(last.hz!==0||last.cols!==73)throw Error(JSON.stringify(last));
 await evaluate("el('map').value='original';el('map').onchange()");
 await until("current.rd.choice==='original' && current.rd.doppler_hz>248");
 const rawHz=await evaluate('current.rd.doppler_hz');
 await evaluate("el('win').value='0';el('win').onchange()");
 await until("current.rf.ordinal===0");
 await evaluate("el('play').value='replay';el('play').onchange()");
 await until("current.event===1");await until("current.event===2");
 await evaluate("el('play').value='pause';el('play').onchange()");
 const paused=await evaluate('current.event');await delay(1200);if(await evaluate('current.event')!==paused)throw Error('pause failed');
 await evaluate("el('play').value='live';el('win').value='';el('map').value='corrected';el('play').onchange()");
 await until("current.event===4 && current.rd.choice==='corrected' && current.rf.ordinal===1");
 const screenshot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true});
 fs.writeFileSync(path.join(out,'DASHBOARD.png'),Buffer.from(screenshot.data,'base64'));
 const bench=await evaluate('('+codecTrial.toString()+')()');
 fs.writeFileSync(path.join(out,'CODEC.json'),JSON.stringify(bench,null,2)+'\n');
 const result={status:'PASS',display:last,raw_hz:rawHz,selected_w0:true,timeline_advanced:true,paused:true,chrome:(await call('Browser.getVersion')).product};
 fs.writeFileSync(path.join(out,'BROWSER.json'),JSON.stringify(result,null,2)+'\n');
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(async()=>{try{await call('Browser.close',{},undefined);}catch(e){}});
