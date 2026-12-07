const leaseInfo = document.getElementById('lease');
document.getElementById('stop').onclick = async () => {
  const reply = await fetch('/api/stop', {method: 'POST'});
  leaseInfo.textContent = reply.ok ? '已送出停止要求' : '停止要求失敗';
};
async function showLease() {
  try {
    const lease = await (await fetch('/api/lease', {cache: 'no-store'})).json();
    document.getElementById('stop').disabled = Boolean(lease.terminal);
    const renewal = lease.state === 'RENEWAL_DUE' ? '，請在操作者終端輸入 yes 續期' : '';
    leaseInfo.textContent = lease.terminal || `授權剩餘 ${Math.ceil(lease.remaining_seconds)} 秒 · ${lease.state}${renewal}`;
  } catch { leaseInfo.textContent = '等待 Host 狀態'; }
}
showLease();
setInterval(showLease, 1000);
