// Drive an isolated desktop Chrome profile. Credentials stay in the page or local memory.
const fs=require('fs'), http=require('http'), WS=require('ws');
const [profile,origin,root,out,scenario]=process.argv.slice(2);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn, ms=30000) {
  const end=Date.now()+ms;
  while(Date.now()<end) {const v=await fn(); if(v)return v;await sleep(60);}
  throw Error('browser rehearsal timeout');
}
async function run(){
  const tab=await until(async()=>{
    try{
      const port=fs.readFileSync(profile+'/DevToolsActivePort','utf8').split('\n')[0];
      const body=await new Promise((ok,fail)=>http.get('http://127.0.0.1:'+port+'/json/list',r=>{
        let b='';r.on('data',s=>b+=s);r.on('end',()=>ok(b));}).on('error',fail));
      return JSON.parse(body).find(x=>x.type==='page');
    }catch{return null;}
  });
  const ws=new WS(tab.webSocketDebuggerUrl);
  await new Promise((ok,fail)=>{ws.once('open',ok);ws.once('error',fail);});
  let seq=0;
  function cdp(method,params) {
    const id=++seq; return new Promise((ok,fail)=>{
      const receive=m=>{const r=JSON.parse(m);if(r.id!==id)return;ws.off('message',receive);
        if(r.error||r.result.exceptionDetails)return fail(Error('CDP '+method+' failed'));
        ok(r.result);};ws.on('message',receive);ws.send(JSON.stringify({id,method,params}));
    });
  }
  const evaluate=async expression=>(await cdp('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true})).result.value;
  try{
    await cdp('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:2,mobile:true});
    await until(()=>fs.existsSync(root+'/PHONE_SERVICE.json'));
    await cdp('Page.navigate',{url:origin});
    await until(()=>evaluate("!!document.getElementById('code')"));
    const dashboard=JSON.parse(fs.readFileSync(root+'/DASHBOARD.json','utf8')).origin;
    const code=await new Promise((resolve,reject)=>http.get(dashboard+'/api/phone-pairing',r=>{
      let body='';r.on('data',c=>body+=c);r.on('end',()=>resolve(JSON.parse(body).pin));
    }).on('error',reject));
    const fixture=fs.readFileSync(out+'/READY_TEST.jpg').toString('base64');
    const metrics={secure:await evaluate('isSecureContext'), viewport:await evaluate('innerWidth')};
    if(!metrics.secure)throw Error('getUserMedia needs a secure context');
    await evaluate("document.getElementById('code').value="+JSON.stringify(code)+";document.getElementById('pairForm').requestSubmit();true");
    await until(()=>evaluate("!document.getElementById('start').disabled"));
    metrics.preflight=await evaluate(`(async()=>{
      const c=JSON.parse(sessionStorage.getItem('helix-phone'));
      const auth={Authorization:'Bearer '+c.token};
      const headers={...auth,'Content-Type':'image/jpeg','X-Camera-Source':c.source,'X-Frame-Id':'1',
         'X-Camera-Unix-Ns':String(BigInt(Date.now())*1000000n),'X-Camera-Performance-Ms':String(performance.now())};
      const fixture=Uint8Array.from(atob('${fixture}'),c=>c.charCodeAt(0));
      const ready=await (await fetch('/api/camera-ready',{headers:auth})).json();
      const pre=await fetch('/api/camera',{method:'POST',headers,body:fixture});
      const pair=await fetch('/api/pair',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:${JSON.stringify(code)}})});
      const bad=await fetch('/api/camera-ready');
      const stop=await fetch('/api/stop',{method:'POST',headers:auth});
      return {ready:ready.ready,frame:pre.status,code_reuse:pair.status,unpaired:bad.status,stop:stop.status};
    })()`);
    if(JSON.stringify(metrics.preflight)!==JSON.stringify({ready:false,frame:409,code_reuse:401,unpaired:401,stop:404}))throw Error('pre-READY or access checks: '+JSON.stringify(metrics.preflight));
    if(scenario==='late') await until(()=>{
      const log=root+'/ROLE_SCHEDULER.jsonl';
      return fs.existsSync(log) && fs.readFileSync(log,'utf8').trimEnd().split('\n').some(line=>{
        try {const event=JSON.parse(line);return event.phase==='SENSE' && event.reason==='SENSE_QUOTA_EXHAUSTED';}
        catch {return false;}
      });
    },160000);
    await evaluate("document.getElementById('start').click();true");
    await until(()=>evaluate("parseInt(document.getElementById('rate').textContent)>=4"),140000);
    await evaluate("document.getElementById('stop').click();true");
    metrics.ui=await evaluate("({rate:document.getElementById('rate').textContent,taken:document.getElementById('taken').textContent,error:document.getElementById('error').textContent})");
    // The last ACK may arrive after the page stops capturing. Verify its source and checksum as a separate observation.
    await until(()=>evaluate(`(async()=>{const c=JSON.parse(sessionStorage.getItem('helix-phone'));const s=await(await fetch('/api/camera-ready',{headers:{Authorization:'Bearer '+c.token}})).json();return !!s.taken && s.last.id===s.taken.id && s.last.sha256===s.taken.sha256;})()`));
    fs.writeFileSync(out+'/PAGE_DONE.json',JSON.stringify(metrics,null,2),{flag:'wx'});
    // The harness requests STOP only after the four decoded JPEG publications.
    await until(()=>fs.existsSync(root+'/STOP_REQUEST.json'));
    metrics.after_stop=await evaluate(`(async()=>{const c=JSON.parse(sessionStorage.getItem('helix-phone'));return (await fetch('/api/camera-ready',{headers:{Authorization:'Bearer '+c.token}})).status})()`);
    if(![410,503].includes(metrics.after_stop))throw Error('old token still accepted');
    fs.writeFileSync(out+'/BROWSER.json',JSON.stringify(metrics,null,2),{flag:'wx'});
  }finally{ws.close();}
}
run().catch(e=>{console.error(e.message);process.exitCode=1;});
