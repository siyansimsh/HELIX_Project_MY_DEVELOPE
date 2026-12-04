async function updateBudget() {
  const line = document.getElementById('rf-usage');
  try {
    const response = await fetch('/api/usage', {cache: 'no-store'});
    if (!response.ok) throw Error(response.status);
    const u = await response.json();
    const alert = document.getElementById('session-fault');
    const message = u.fault ? '整場已停止 · ' + u.fault + '　下方僅顯示已驗證的產品' : '';
    if (alert.textContent !== message) alert.textContent = message;
    alert.hidden = !u.fault;
    if (u.available) {
      const count = key => u.used[key] + '/' + u.limits[key];
      line.textContent = '授權用量　感測 burst ' + count('sensing_bursts')
        + '　通訊 TB ' + count('communication_tbs') + '　RF grids ' + count('total_grids')
        + '　秒數 ' + u.seconds + '/' + u.limits.seconds + (u.terminal && !u.fault ? '　' + u.reason : '');
    } else {
      line.textContent = u.limits ? '等待本場授權用量' : '本場授權用量 N/A';
    }
  } catch {
    line.textContent = '用量暫時無法讀取';
  }
  setTimeout(updateBudget, 400);
}
updateBudget();
