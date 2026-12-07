// Drive the button in the installed headless Chrome through its private DevTools page.
const fs = require('fs');
const http = require('http');
const WS = require('ws');
const [profile, origin] = process.argv.slice(2);
const sleep = ms => new Promise(resolve => setTimeout(resolve,ms));
async function tabs(port) {
  return new Promise((resolve,reject) => http.get('http://127.0.0.1:'+port+'/json/list', res => {
    let body=''; res.on('data',s => body+=s); res.on('end',() => resolve(JSON.parse(body)));
  }).on('error',reject));
}
async function test() {
  let tab;
  for (let i=0;i<120 && !tab;i++) {
    try {
      const port=fs.readFileSync(profile+'/DevToolsActivePort','utf8').split('\n')[0];
      tab=(await tabs(port)).find(t=>t.type==='page' && t.url.startsWith(origin));
    } catch (_) {}
    if (!tab) await sleep(100);
  }
  if (!tab) throw Error('private browser page unavailable');
  const ws=new WS(tab.webSocketDebuggerUrl);
  await new Promise((ok,fail)=>{ ws.once('open',ok);ws.once('error',fail); });
  let next=0;
  function evaluate(expression) {
    return new Promise((resolve,reject)=>{
      const id=++next;
      const handler=msg=>{
        const row=JSON.parse(msg); if(row.id!==id) return;
        ws.off('message',handler);
        if(row.error || row.result.exceptionDetails) return reject(Error(JSON.stringify(row)));
        resolve(row.result.result.value);
      };
      ws.on('message',handler);
      ws.send(JSON.stringify({id,method:'Runtime.evaluate',params:{expression,awaitPromise:true,returnByValue:true}}));
    });
  }
  let text='';
  for (let i=0;i<60 && !text.includes('RENEWAL_DUE');i++) {
    text=await evaluate("document.getElementById('lease')?.textContent || ''");await sleep(100);
  }
  if(!text.includes('請在操作者終端輸入 yes'))throw Error('renewal reminder missing: '+text);
  await evaluate("document.getElementById('stop').click()");
  ws.close();console.log(JSON.stringify({renderedReminder:text,action:'DOM button click'}));
}
test().catch(e=>{console.error(e);process.exitCode=1;});
