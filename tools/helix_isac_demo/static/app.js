"use strict";

const $ = (id) => document.getElementById(id);
let currentMode = null;
let latestFrameId = null;
let latestPilotIndex = null;
let browserVideoFrames = 0;
let browserFrameAt = null;
let browserFrameTimes = [];

function put(id, value) { $(id).textContent = value; }
function seconds(value) { return value == null ? "—" : `${Number(value).toFixed(1)} s`; }
function shortHash(value) { return value ? `${value.slice(0, 12)}…` : "—"; }

function browserFps() {
  const now = performance.now();
  browserFrameTimes = browserFrameTimes.filter((when) => now - when <= 5000);
  if (browserFrameTimes.length < 2) return null;
  return 1000 * (browserFrameTimes.length - 1) /
    (browserFrameTimes[browserFrameTimes.length - 1] - browserFrameTimes[0]);
}

function watchVideoFrames() {
  const video = $("received-video");
  if (!video.requestVideoFrameCallback) {
    video.addEventListener("timeupdate", () => { browserFrameAt = performance.now(); });
    return;
  }
  const onFrame = () => {
    browserVideoFrames += 1;
    browserFrameAt = performance.now();
    browserFrameTimes.push(browserFrameAt);
    video.requestVideoFrameCallback(onFrame);
  };
  video.requestVideoFrameCallback(onFrame);
}

function configureMode(status) {
  if (status.mode === currentMode) return;
  currentMode = status.mode;
  const video = $("received-video");
  const image = $("received-image");
  video.hidden = true;
  image.hidden = true;
  $("waterfall-section").hidden = true;
  $("cfr-section").hidden = true;
  $("media-loading").hidden = false;
  const css = status.mode === "SYNTHETIC_TEST" ? "synthetic" :
              status.mode === "OFFLINE_JPEG_REPLAY" ? "offline" : "";
  $("source-badge").className = `badge ${css}`;
  $("media-chip").className = `chip ${css}`;
  $("sensing-chip").className = `chip ${css}`;
  if (status.mode === "CONDUCTED_REPLAY") {
    put("frame-count-title", "RX 完整影格");
    video.hidden = false;
    video.src = "/media/received.mp4";
    video.addEventListener("loadeddata", () => { $("media-loading").hidden = true; });
    video.play().catch(() => { put("media-loading", "按下播放鍵以觀看接收影片"); });
    watchVideoFrames();
    $("cfr-section").hidden = false;
    put("media-chip", "conducted · 整檔重播");
    put("sensing-chip", "實測 CFR · 單筆");
    put("sensing-title", "實測 DMRS CFR");
  } else if (status.mode === "CFR_ONLY_REPLAY") {
    put("frame-count-title", "RX 完整影格");
    $("cfr-section").hidden = false;
    put("media-loading", "此模式只展示封存 grid 的 DMRS CFR；影像 payload 未載入");
    put("media-chip", "影像未載入");
    put("sensing-chip", "實測 CFR · CRC 獨立");
    put("sensing-title", "實測 DMRS CFR");
  } else if (status.mode === "OFFLINE_JPEG_REPLAY") {
    put("frame-count-title", "Host 解碼完整影格");
    image.hidden = false;
    image.src = "/media/received.jpg";
    image.addEventListener("load", () => { $("media-loading").hidden = true; });
    $("cfr-section").hidden = false;
    put("media-chip", "Host 解碼 · 合成 PHY");
    put("sensing-chip", "同 grid CFR · 合成");
    put("sensing-title", "離線 DMRS CFR");
  } else {
    put("frame-count-title", "Host 合成完整影格");
    image.hidden = false;
    image.addEventListener("load", () => { $("media-loading").hidden = true; });
    $("waterfall-section").hidden = false;
    put("media-chip", "Host JPEG 分片測試");
    put("sensing-chip", "已知 10 Hz 合成訊號");
    put("sensing-title", "合成 Doppler 測試");
  }
}

function renderStatus(s) {
  configureMode(s);
  latestPilotIndex = s.current_wire_index == null ? null : s.current_wire_index;
  put("source-badge", s.label);
  put("mode-title", s.label);
  put("batch-id", s.batch_id || "—");
  put("identity-hash", s.source_manifest_sha256 ? `grid manifest SHA: ${shortHash(s.source_manifest_sha256)}` : "Host 合成；無 RF acquisition");
  put("batch-note", s.mode === "CFR_ONLY_REPLAY" ?
      "DMRS 依來源 manifest 與 raw SHA 核對；感測路徑不要求視訊 TB CRC。" : s.same_batch_verified ?
      "影像與 CFR 已依來源 manifest、CRC 與 raw SHA 核對為同一批資料。" :
      "兩支線皆由 Host 生成，用於檢查展示與缺片恢復；不是空中收發。\n");
  put("video-source", s.video_source);
  put("sensing-source", s.sensing_source);
  put("sensing-gaps", String(s.sensing_gap_count == null ? 0 : s.sensing_gap_count));

  if (s.mode === "CONDUCTED_REPLAY") {
    put("frame-count", "—");
    put("frame-count-note", `${s.rx_complete_tb_count}/${s.rx_complete_tb_count} TB；瀏覽器已顯示 ${browserVideoFrames} 影格`);
    const fps = browserFps();
    put("fps", fps == null ? "—" : fps.toFixed(1));
    put("fps-note", "瀏覽器回放顯示率；非 RF 接收率");
    put("frame-age", browserFrameAt == null ? "—" : seconds((performance.now() - browserFrameAt) / 1000));
    put("frame-age-note", "瀏覽器最近顯示；非 camera-to-RX 延遲");
    put("video-notice", `整檔 MP4 已由 R1 接收 bytes 重組並通過 SHA；網頁播放不構成新的人工播放驗收。影片 SHA ${shortHash(s.movie_sha256)}`);
    put("doppler", "N/A");
    put("doppler-note", "缺 RF pilot 時刻與跨 acquisition 相位資格");
    put("gap-note", `${s.pilot_count}/${s.expected_grid_count} 筆 grid 有 DMRS；缺口以 grid 計`);
    put("sensor-age", seconds(s.sensing_replay_update_age_s));
    put("sensor-age-note", "網頁重播步進；非空中量測間隔");
    put("sensing-notice", `導覽依 C${s.first_wire_index}→C${s.last_wire_index} 次序，每 ${s.replay_step_s} 秒顯示一筆保存的 CFR；這只是重播速度。相鄰 Host trigger command 可有間隔，但不能當作 pilot 空中時間或 Doppler 時基。`)
  } else if (s.mode === "CFR_ONLY_REPLAY") {
    put("frame-count", "—");
    put("frame-count-note", "影像 payload 未載入；不推定 CRC 結果");
    put("fps", "—");
    put("fps-note", "無影像播放");
    put("frame-age", "—");
    put("frame-age-note", "無影像更新");
    put("video-notice", "這個模式可顯示 CRC FAIL 或未解碼 TB 對應的 DMRS；左側沒有可驗證的 RX 完整影格。")
    put("doppler", "N/A");
    put("doppler-note", "缺 RF pilot 時刻與跨 acquisition 相位資格");
    put("gap-note", `${s.pilot_count}/${s.expected_grid_count} 筆 grid 有 DMRS；缺口 ${s.sensing_gap_count}`);
    put("sensor-age", seconds(s.sensing_replay_update_age_s));
    put("sensor-age-note", "網頁重播步進；非 RF 時間");
    put("sensing-notice", `CFR 從保存的 RX grid 擷取，不依賴 payload CRC。缺失 grid 索引：${s.missing_grid_indices.length ? s.missing_grid_indices.join(", ") : "無"}。`);
  } else if (s.mode === "OFFLINE_JPEG_REPLAY") {
    put("frame-count", "1");
    put("frame-count-note", `frame_id ${s.frame_id}；Host CB/TB CRC PASS`);
    put("fps", "—");
    put("fps-note", "封存單張 JPEG；無串流 fps");
    put("frame-age", "—");
    put("frame-age-note", "封存資料；非即時更新");
    put("video-notice", `收到 JPEG SHA ${shortHash(s.jpeg_sha256)}；另一合成缺片測例跳過 frame ${s.loss_fixture_skip_frame_id} 後交付下一張。`);
    put("doppler", "N/A");
    put("doppler-note", "單筆合成 grid；無跨筆時基");
    put("gap-note", "1/1 筆 grid；另有 1 張故意缺片的測例");
    put("sensor-age", "—");
    put("sensor-age-note", "封存單筆 CFR");
    put("sensing-notice", "這張 JPEG 和 CFR 出自同一筆合成 RX7.2x grid，經實際 Host 解碼與 DMRS 擷取；未經實板 RF。")
  } else {
    put("frame-count", String(s.rx_complete_frames));
    put("frame-count-note", `最新 frame_id ${s.latest_frame_id}; 缺 ${s.frame_gap_count} 張`);
    put("fps", s.actual_fps == null ? "—" : Number(s.actual_fps).toFixed(1));
    put("fps-note", "Host 重組完成率，最近 5 秒");
    put("frame-age", seconds(s.last_frame_age_s));
    put("frame-age-note", "Host 最新完成影格；monotonic 時鐘");
    put("video-notice", `frame ${s.deliberate_missing_fragment_frame_id} 故意略過一個 P0 TB；完成後續影格。這是 Host 失片注入，非 RF 丟包。`);
    put("doppler", s.measured_fft_peak_hz == null ? "等待 1 秒資料" : `${Number(s.measured_fft_peak_hz).toFixed(1)} Hz`);
    put("doppler-note", `已知 ${s.known_doppler_hz} Hz；100 點複數 FFT`);
    put("gap-note", "合成連續樣本；無 RF 接收缺口");
    put("sensor-age", seconds(s.sensing_update_age_s));
    put("sensor-age-note", "Host 合成訊號更新");
    put("sensing-notice", "頻率軸由 100 samples/s 合成取樣時基計算。瀑布圖只能驗證演算法與座標，不能代表電風扇實測。")
    if (s.latest_frame_id !== latestFrameId && s.latest_frame_id >= 0) {
      latestFrameId = s.latest_frame_id;
      $("received-image").src = `/api/frame.jpg?v=${latestFrameId}`;
    }
  }
  put("connection-state", `本機服務已連線 · ${new Date().toLocaleTimeString("zh-TW")}`);
}

function chartAxes(ctx, width, height, yMin, yMax, title, yFormatter) {
  const left = 58, right = 18, top = 25, bottom = 31;
  ctx.fillStyle = "#0a1420"; ctx.fillRect(0, 0, width, height);
  ctx.font = "12px system-ui"; ctx.fillStyle = "#9fb1c2"; ctx.fillText(title, left, 16);
  for (let i = 0; i <= 4; i++) {
    const y = top + i * (height - top - bottom) / 4;
    ctx.strokeStyle = "#263a4c"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(left, y); ctx.lineTo(width-right, y); ctx.stroke();
    ctx.fillStyle = "#9fb1c2";
    ctx.fillText(yFormatter(yMax - i*(yMax-yMin)/4), 7, y+4);
  }
  return {left, right, top, bottom, plotWidth:width-left-right, plotHeight:height-top-bottom};
}

function drawLine(canvas, values, xValues, yMin, yMax, title, stroke, yFormatter) {
  const ctx = canvas.getContext("2d"), width = canvas.width, height = canvas.height;
  const a = chartAxes(ctx,width,height,yMin,yMax,title,yFormatter);
  const xMin = 0, xMax = 1739;
  ctx.strokeStyle = stroke; ctx.lineWidth = 1.7; ctx.beginPath();
  values.forEach((value,i) => {
    const x = a.left + (xValues[i]-xMin)/(xMax-xMin)*a.plotWidth;
    const y = a.top + (yMax-value)/(yMax-yMin)*a.plotHeight;
    i ? ctx.lineTo(x,y) : ctx.moveTo(x,y);
  });
  ctx.stroke();
  ctx.fillStyle = "#9fb1c2"; ctx.font = "12px system-ui";
  for (const tick of [0,435,870,1305,1739]) {
    const x = a.left + tick/xMax*a.plotWidth;
    ctx.fillText(String(tick), x-(tick ? 13 : 0), height-9);
  }
}

function renderCfr(data) {
  if (!data.amplitude_db_relative || !data.amplitude_db_relative.length) return;
  const amp = data.amplitude_db_relative;
  let min = Math.floor(Math.min(...amp)/5)*5, max = Math.ceil(Math.max(...amp)/5)*5;
  if (min === max) { min -= 5; max += 5; }
  drawLine($("cfr-amplitude"),amp,data.subcarrier_zero_based,min,max,
           "20 log10 |H| · 相對值 (dB)","#6fe0eb",(v)=>v.toFixed(0));
  drawLine($("cfr-phase"),data.phase_rad,data.subcarrier_zero_based,-Math.PI,Math.PI,
           "arg(H) · 單筆相位 (rad)","#ffc66f",(v)=>v.toFixed(1));
  put("cfr-index", `${data.acquisition_id} · ${data.pilot_count} pilots`);
  const gap = data.previous_host_command_gap_s;
  put("cfr-note", `raw SHA ${shortHash(data.raw_sha256)} · symbol ${[...new Set(data.symbol_zero_based)].join(",")} · SCS ${data.scs_hz/1000} kHz · ${gap == null ? "無相鄰 Host command 間隔" : `前一筆 Host command 間隔 ${gap.toFixed(3)} s（非 RF pilot 間隔）`}`);
}

function heatColor(db) {
  const p = Math.max(0,Math.min(1,(db+80)/80));
  const hue = 215 - 188*p;
  return `hsl(${hue} 85% ${11+55*p}%)`;
}

function renderWaterfall(data) {
  const canvas = $("waterfall"), ctx = canvas.getContext("2d");
  const width = canvas.width, height = canvas.height;
  const left=57,right=15,top=25,bottom=33;
  const w=width-left-right,h=height-top-bottom;
  ctx.fillStyle="#0a1420";ctx.fillRect(0,0,width,height);
  const cols=data.columns||[];
  const cellW=w/120,cellH=h/41;
  cols.forEach((column,ci)=>{
    const x=left+w-(cols.length-ci)*cellW;
    column.power_db.forEach((db,fi)=>{
      const y=top+(40-fi)*cellH;
      ctx.fillStyle=heatColor(db);ctx.fillRect(x,y,Math.ceil(cellW)+.2,Math.ceil(cellH)+.2);
    });
  });
  ctx.font="12px system-ui";ctx.fillStyle="#adc0cf";
  for(const tick of [-20,-10,0,10,20]){
    const y=top+(20-tick)/40*h;
    ctx.fillText(`${tick} Hz`,5,y+4);
    ctx.strokeStyle="#ffffff25";ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(width-right,y);ctx.stroke();
  }
  ctx.fillText("較早",left,height-10);ctx.fillText("最近",width-right-30,height-10);
  ctx.fillText("合成訊號 · 100 samples/s · 100 點 FFT",left,16);
  put("waterfall-note", `合成時間 ${cols.length ? cols[0].synthetic_time_s.toFixed(1) : "—"} → ${cols.length ? cols[cols.length-1].synthetic_time_s.toFixed(1) : "—"} s；FFT peak ${data.peak_hz == null ? "—" : data.peak_hz.toFixed(1)} Hz；未使用 RF 資料`);
}

async function pollStatus() {
  try {
    const response=await fetch("/api/status",{cache:"no-store"});
    if(!response.ok) throw new Error(`HTTP ${response.status}`);
    renderStatus(await response.json());
  } catch(error) { put("connection-state",`本機服務連線失敗：${error.message}`); }
}

async function pollSensing() {
  if(!currentMode) return;
  try {
    const url=(currentMode==="CONDUCTED_REPLAY" || currentMode==="CFR_ONLY_REPLAY") && latestPilotIndex!=null ?
      `/api/sensing?index=${latestPilotIndex}` : "/api/sensing";
    const response=await fetch(url,{cache:"no-store"});
    if(!response.ok) throw new Error(`HTTP ${response.status}`);
    const data=await response.json();
    if(currentMode==="SYNTHETIC_TEST") renderWaterfall(data); else renderCfr(data);
  } catch(error) { put("sensing-notice",`感測資料讀取失敗：${error.message}`); }
}

pollStatus();
setInterval(pollStatus,400);
setInterval(pollSensing,700);
