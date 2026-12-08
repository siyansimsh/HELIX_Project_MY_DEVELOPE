// Render the operator's QR in Chrome, scan its pixels, then exercise the phone page.
const fs=require('fs'),http=require('http'),path=require('path'),os=require('os');
const {spawnSync}=require('child_process'),WS=require('ws');
const [profile,dashboard,root,limit,scenario]=process.argv.slice(2);
const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));
async function until(check,ms=30000){
  const end=Date.now()+ms;
  while(Date.now()<end){const value=await check();if(value)return value;await sleep(90);}
  throw Error('timeout: '+check.toString().slice(0,95));
}
function request(port,url,method='GET'){
  return new Promise((resolve,reject)=>{
    const req=http.request({host:'127.0.0.1',port,path:url,method},r=>{
      let body='';r.on('data',c=>body+=c);r.on('end',()=>resolve(JSON.parse(body)));
    });req.on('error',reject);req.end();
  });
}
async function tab(url){
  const ws=new WS(url);
  await new Promise((ok,no)=>{ws.once('open',ok);ws.once('error',no);});
  let id=0;
  function call(method,params={}){
    return new Promise((ok,no)=>{
      const tag=++id;
      const handler=m=>{
        const r=JSON.parse(m);if(r.id!==tag)return;ws.off('message',handler);
        if(r.error||r.result.exceptionDetails)no(Error(method+' failed'));else ok(r.result);
      };
      ws.on('message',handler);ws.send(JSON.stringify({id:tag,method,params}));
    });
  }
  return {call,eval:async expression=>(await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true})).result.value,
    close:()=>ws.close()};
}
async function main(){
  const port=await until(()=>{try{return +fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split('\n')[0];}catch{}});
  const view=await tab((await request(port,'/json/list')).find(x=>x.type==='page').webSocketDebuggerUrl);
  const mobile=await tab((await request(port,'/json/new?about:blank','PUT')).webSocketDebuggerUrl);
  const temp=fs.mkdtempSync(path.join(os.tmpdir(),'helix-qr-scan-'));
  try{
    await mobile.call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:2,mobile:true});
    await view.call('Page.navigate',{url:dashboard});
    await until(()=>view.eval("document.querySelector('#pair-qr')?.naturalWidth>0"));
    const clip=await view.eval("(()=>{const r=document.querySelector('#pair-qr').getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height,scale:1};})()");
    const shot=await view.call('Page.captureScreenshot',{format:'png',clip,captureBeyondViewport:true});
    const file=path.join(temp,'qr.png');fs.writeFileSync(file,Buffer.from(shot.data,'base64'),{mode:0o600});
    const scan=spawnSync('matlab',['-batch',"v=readBarcode(imread(getenv('DEMO_QR_SCAN'))); fprintf('SCAN=%s\\n',v);"],
      {env:{...process.env,DEMO_QR_SCAN:file},encoding:'utf8',timeout:90000});
    fs.unlinkSync(file);
    const decoded=(scan.stdout||'').match(/SCAN=(https:\/\/localhost:8443\/#pair=[A-Za-z0-9_-]+)\s/);
    if(scan.status!==0 || !decoded)throw Error('QR pixel scan failed');
    await mobile.call('Page.navigate',{url:'https://localhost:8443/'});
    await until(()=>mobile.eval("!!document.getElementById('pairForm')"));
    const pinText=await view.eval("document.getElementById('pair-pin').textContent");
    const pin=pinText.match(/\d{6}$/)[0],bad=pin==='000000'?'000001':'000000';
    const codes=await mobile.eval(`(async()=>{let out=[];for(let i=0;i<6;i++){const r=await fetch('/api/pair',{method:'POST',
       headers:{'Content-Type':'application/json'},body:JSON.stringify({method:'pin',code:i===5?'${pin}':'${bad}'})});out.push(r.status);}return out})()`);
    if(String(codes)!=='401,401,401,401,429,429')throw Error('PIN lockout');
    // A fresh navigation loads the fragment bootstrap (mobile QR scanner behavior).
    await mobile.call('Page.navigate',{url:'about:blank'});
    await mobile.call('Page.navigate',{url:decoded[1]});
    await until(()=>mobile.eval("document.getElementById('start')?.disabled===false && !location.hash && !location.search"));
    if(scenario==='old-camera'){
      // Keep the dashboard, MATLAB, retention and QR exchange identical. Only
      // replace the camera controls with the previously committed phone sender.
      const old=spawnSync('git',['show','f6383b8c56d6414b28b84f9966a7fbc4d94dde9a:HELIX_REALTIME_SISO_ISAC/web/phone/phone.js'],
        {cwd:__dirname,encoding:'utf8'});
      if(old.status!==0)throw Error('historical sender missing');
      await mobile.eval(old.stdout);
    }
    await mobile.eval("document.getElementById('start').click()");
    const events=()=>fs.readdirSync(path.join(root,'events')).filter(f=>f.endsWith('.json')).map(f=>JSON.parse(fs.readFileSync(path.join(root,'events',f)))).filter(e=>e.delivery==='FRAME_COMPLETE');
    await until(()=>{try{return events().length>=Number(limit);}catch{return false;}},200000);
    await mobile.eval("document.getElementById('stop').click()");
    await until(()=>{try{return fs.readdirSync(path.join(root,'display_loads')).length>0;}catch{return false;}});
    if(JSON.parse(fs.readFileSync(path.join(root,'TDM_CONFIG.json'))).sense_every===2){
      const after=Math.max(...events().map(e=>e.number));
      await until(()=>{
        const roles=fs.readdirSync(path.join(root,'events')).sort().map(f=>JSON.parse(fs.readFileSync(path.join(root,'events',f))))
          .filter(e=>e.number>after && ['COMM','SENSE'].includes(e.role)).map(e=>e.role);
        return roles.slice(-2).join(',')==='SENSE,SENSE';
      });
    }
    const policy=await view.eval("fetch('/api/lease').then(r=>r.json())");
    if(typeof policy.rd_age_s!=='number' || policy.rd_age_s<0 ||
       policy.sense_every!==JSON.parse(fs.readFileSync(path.join(root,'TDM_CONFIG.json'))).sense_every)
      throw Error('dashboard RD age or N missing');
    await view.eval("document.getElementById('stop').click()");
    console.log('PASS Chrome rendered QR, independent pixel decode, PIN lock, fragment exchange, camera, JPEG onload and STOP');
  }finally{view.close();mobile.close();const file=path.join(temp,'qr.png');if(fs.existsSync(file))fs.unlinkSync(file);fs.rmdirSync(temp);}
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
