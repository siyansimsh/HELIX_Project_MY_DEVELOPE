const leaseInfo = document.getElementById('lease');
document.getElementById('stop').onclick = async () => {
  const reply = await fetch('/api/stop', {method: 'POST'});
  leaseInfo.textContent = reply.ok ? '已送出停止要求' : '停止要求失敗';
};
async function showLease() {
  try {
    const lease = await (await fetch('/api/lease', {cache: 'no-store'})).json();
    document.getElementById('stop').disabled = Boolean(lease.terminal);
    document.getElementById('sense-policy').textContent='每 '+lease.sense_every+' 張 JPEG 配 1 個 SENSE · RD 年齡 '+
      (lease.rd_age_s==null?'—':lease.rd_age_s.toFixed(1)+' s');
    const renewal = lease.state === 'RENEWAL_DUE' ? '，請在操作者終端輸入 yes 續期' : '';
    leaseInfo.textContent = lease.terminal || `授權剩餘 ${Math.ceil(lease.remaining_seconds)} 秒 · ${lease.state}${renewal}`;
  } catch { leaseInfo.textContent = '等待 Host 狀態'; }
}
showLease();
setInterval(showLease, 1000);

window.showLiveJpeg = s => {
  const old=document.getElementById('frame');
  const identity=s.frame.id+'-'+s.frame.sha256;
  if(old.dataset.identity===identity && old.hasAttribute('src'))return;
  const img=old.cloneNode(false);
  img.dataset.identity=identity; img.dataset.sha=s.frame.sha256;
  const live=document.getElementById('play').value==='live';
  img.onload=()=>{
    if(live && img.isConnected && document.getElementById('play').value==='live'){
      fetch('/api/jpeg-loaded',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({event:s.event,id:s.frame.id,sha256:s.frame.sha256})}).catch(()=>{});
    }
  };
  old.replaceWith(img); img.src=s.frame.url;
};
async function pairing() {
  const panel=document.getElementById('pairing');
  try {
    const response=await fetch('/api/phone-pairing',{cache:'no-store'});
    const p=await response.json();
    panel.hidden=!p;
    const image=document.getElementById('pair-qr');
    if(p){
      const src='data:image/png;base64,'+p.qr;
      if(image.getAttribute('src')!==src)image.src=src;
      document.getElementById('pair-pin').textContent=p.origin+' · '+(p.pin || '備用碼已鎖定');
    }else{
      image.removeAttribute('src');document.getElementById('pair-pin').textContent='';
    }
  }catch{panel.hidden=true;}
}
pairing();setInterval(pairing,1000);
