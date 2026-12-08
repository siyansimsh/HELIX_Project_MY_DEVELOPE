'use strict';
const el = id => document.getElementById(id);
const fmt = (x,n=1) => x == null ? '—' : Number(x).toFixed(n);
let current = null, next = 1, busy = false, revision = 0;
function drawing(id) {
  const canvas=el(id), w=canvas.clientWidth, h=canvas.clientHeight, scale=window.devicePixelRatio || 1;
  canvas.width=Math.round(w*scale); canvas.height=Math.round(h*scale);
  const c=canvas.getContext('2d'); c.scale(scale,scale); c.font='12px monospace';
  return {c,w,h,l:43,r:w-12,t:10,b:h-26};
}
function line(id, xs, ys, color, limits) {
  const {c,w,h,l,r,t,b}=drawing(id); if (!xs.length) return;
  const low=limits ? limits[0] : Math.floor(Math.min(...ys))-1;
  const high=limits ? limits[1] : Math.ceil(Math.max(...ys))+1;
  for(let i=0;i<=2;i++){const y=t+(b-t)*i/2;c.strokeStyle='#33444b';c.beginPath();c.moveTo(l,y);c.lineTo(r,y);c.stroke();c.fillStyle='#acbfc5';c.fillText(fmt(high-(high-low)*i/2,0),3,y+5);}
  c.strokeStyle=color;c.beginPath();for(let i=0;i<xs.length;i++){
    const x=l+(r-l)*xs[i]/1739,y=b-(ys[i]-low)*(b-t)/(high-low);
    if(i===0)c.moveTo(x,y);else c.lineTo(x,y);
  }c.stroke();c.fillText('0',l,h-6);c.fillText('1739',w-45,h-6);
}
function scatter(points){
  const {c,l,r,t,b}=drawing('iq');const side=Math.min(r-l,b-t),cx=(l+r)/2,cy=(t+b)/2;
  c.strokeStyle='#405259';c.beginPath();c.moveTo(cx-side/2,cy);c.lineTo(cx+side/2,cy);c.moveTo(cx,cy-side/2);c.lineTo(cx,cy+side/2);c.stroke();
  c.fillStyle='#a6bbc0';c.fillText('−2',cx-side/2,b+16);c.fillText('+2',cx+side/2-15,b+16);
  c.fillStyle='#72deca';for(const [i,q] of points)if(Math.abs(i)<=2&&Math.abs(q)<=2)c.fillRect(cx+i*side/4,cy-q*side/4,2,2);
}
function heat(m){
  const {c,l,r,t,b,h}=drawing('rd'); if(!m||!m.db)return;
  const stops=[[13,23,38],[36,66,112],[29,134,142],[135,207,130],[253,222,110]],n=m.db.length;
  for(let i=0;i<n;i++)for(let j=0;j<73;j++){
    const u=Math.max(0,Math.min(3.9999,4*(m.db[i][j]+50)/50)),s=Math.floor(u),a=u-s;
    const rgb=stops[s].map((v,k)=>Math.round(v*(1-a)+stops[s+1][k]*a));
    c.fillStyle='rgb('+rgb.join(',')+')';c.fillRect(l+j*(r-l)/73,t+(n-1-i)*(b-t)/n,Math.ceil((r-l)/73),Math.ceil((b-t)/n));
  }
  c.fillStyle='#bfcbcd';c.fillText(fmt(m.hz[n-1],0),1,t+8);c.fillText('0',14,t+(b-t)/2);c.fillText(fmt(m.hz[0],0),1,b);c.fillText('Hz',4,b+17);
  c.fillText('−36',l,h-6);c.fillText('0',(l+r)/2,h-6);c.fillText('+36 bin',r-50,h-6);
}
function show(s) {
  current=s; el('scope').textContent=s.scope||'等待資料';el('phase').textContent=s.name ? s.name+' · '+s.status : s.status;
  if(!s.event)return;
  el('source').textContent='事件 '+s.event+' / '+s.total+' · '+fmt(s.elapsed_s,2)+' s';
  const rf=s.rf;
  const labels=[['開機品質',s.gate],['映像',s.image],['DONE32',rf && rf.done32],['配對開窗／指定',rf?rf.count+' / '+rf.aperture:null],['Lost',rf && rf.lost],
    ['Pilot SNR',rf?(rf.zero_residual?'零殘差':fmt(rf.snr_db)+' dB'):null],['EVM',rf?fmt(rf.evm_pct)+'%':null],['Burst',rf?fmt(rf.burst_ms,0)+' ms':null]];
  el('metrics').replaceChildren(...labels.map(([l,v])=>{const d=document.createElement('div'),a=document.createElement('small'),b=document.createElement('strong');a.textContent=l;b.textContent=v==null?'—':v;d.append(a,b);return d;}));
  el('frame').hidden=!s.frame;el('empty').hidden=!!s.frame;
  if(s.frame && window.showLiveJpeg && s.frame.id!=null){window.showLiveJpeg(s);}
  else if(s.frame){if(el('frame').dataset.sha!==s.frame.sha256){el('frame').src=s.frame.url;el('frame').dataset.sha=s.frame.sha256;}}
  else{el('frame').removeAttribute('src');delete el('frame').dataset.sha;}
  el('frameinfo').textContent=[s.delivery,s.frame?'RX JPEG '+s.frame.sha256.slice(0,12):''].filter(Boolean).join(' · ');
  const old=el('win').value;el('win').replaceChildren(new Option('自動 w1',''));
  if(rf)for(let i=0;i<rf.count;i++)el('win').add(new Option(i?'w'+i:'w0 · 開窗首筆',String(i)));
  if([...el('win').options].some(o=>o.value===old))el('win').value=old;
  scatter(rf ? rf.iq : []);line('mag',rf ? rf.k : [],rf ? rf.cfr_db : [],'#7fd8bd');line('arg',rf ? rf.k : [],rf ? rf.cfr_deg : [],'#dbbd86',[-180,180]);
  heat(s.rd);const m=s.rd;
  el('rdinfo').textContent=m ? [m.source_burst,m.choice==='corrected'?'校正圖':'原始圖',s.polarity_enabled?'校正啟用':'校正關閉',
    m.db?'峰值 bin '+m.range_bin+' · '+fmt(m.doppler_hz)+' Hz · ±'+fmt(36*m.range_step_m)+' m · −50 到 0 dB':m.quality,
    m.mask?'使用 '+m.mask.filter(x=>x!==0).length+'/'+m.n+' 槽':m.received+'/'+m.n+' 窗'].join('　'):'等待感測 burst';
}
async function update(force=false){
  if(busy || (el('play').value==='pause'&&!force))return;
  busy=true;const version=revision;
  try {
    const q=new URLSearchParams({map:el('map').value});
    if(el('play').value==='replay')q.set('event',String(next));
    if(el('play').value==='pause'&&current && current.event)q.set('event',String(current.event));
    if(el('win').value!=='')q.set('w',el('win').value);
    let res=await fetch('/api/state?'+q,{cache:'no-store'});
    if(res.status===400&&q.has('w')){el('win').value='';q.delete('w');res=await fetch('/api/state?'+q,{cache:'no-store'});}
    if(!res.ok)throw new Error('HTTP '+res.status);
    const s=await res.json();if(version!==revision)return;show(s);
    if(el('play').value==='replay' && s.total)next=s.event%s.total+1;
  }catch(e){el('phase').textContent='讀取產品失敗 · '+e.message;}finally{busy=false;}
}
el('play').onchange=()=>{revision++;next=1;update(true);};el('win').onchange=el('map').onchange=()=>{revision++;update(true);};
window.addEventListener('resize',()=>{if(current)show(current);});update();setInterval(update,900);
