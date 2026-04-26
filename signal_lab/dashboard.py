HTML = r"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Signal Lab</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #101416;
      --panel: #171d20;
      --panel-2: #1d2528;
      --line: #2c383d;
      --text: #edf2f3;
      --muted: #9fb0b6;
      --good: #53d18a;
      --warn: #f5b84b;
      --bad: #ff6b6b;
      --cyan: #52c7e8;
      --violet: #ac8dff;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font: 14px/1.45 ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    main {
      width: min(1180px, calc(100vw - 32px));
      margin: 0 auto;
      padding: 22px 0 28px;
    }
    header {
      display: flex;
      align-items: end;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 16px;
    }
    h1 {
      margin: 0;
      font-size: 26px;
      font-weight: 750;
      letter-spacing: 0;
    }
    .sub {
      color: var(--muted);
      margin-top: 4px;
    }
    .status {
      display: flex;
      gap: 8px;
      align-items: center;
      color: var(--muted);
      white-space: nowrap;
    }
    .dot {
      width: 9px;
      height: 9px;
      border-radius: 99px;
      background: var(--warn);
      box-shadow: 0 0 16px currentColor;
    }
    .dot.live { background: var(--good); color: var(--good); }
    .dot.error { background: var(--bad); color: var(--bad); }
    .grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 10px;
      margin-bottom: 10px;
    }
    .tile, .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
    }
    .tile {
      min-height: 92px;
      padding: 14px;
    }
    .label {
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: .08em;
    }
    .value {
      margin-top: 7px;
      font-size: 28px;
      font-weight: 780;
      font-variant-numeric: tabular-nums;
      letter-spacing: 0;
    }
    .unit {
      color: var(--muted);
      font-size: 13px;
      margin-left: 3px;
      font-weight: 600;
    }
    .wide {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 300px;
      gap: 10px;
    }
    .charts {
      display: grid;
      grid-template-columns: minmax(0, 1fr);
      gap: 10px;
    }
    .panel {
      padding: 14px;
      min-width: 0;
    }
    .panel h2 {
      font-size: 15px;
      margin: 0 0 10px;
      font-weight: 700;
    }
    canvas {
      width: 100%;
      height: 360px;
      display: block;
      background: #0c1012;
      border: 1px solid #202a2f;
      border-radius: 6px;
    }
    #thermalChart, #audioChart { height: 240px; }
    .controls {
      display: grid;
      gap: 10px;
    }
    button {
      border: 1px solid var(--line);
      background: var(--panel-2);
      color: var(--text);
      min-height: 42px;
      border-radius: 6px;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
    }
    button:hover { border-color: #486067; }
    button.active.present { background: rgba(83, 209, 138, .15); border-color: rgba(83, 209, 138, .75); }
    button.active.away { background: rgba(245, 184, 75, .16); border-color: rgba(245, 184, 75, .75); }
    button.active.tone { background: rgba(82, 199, 232, .15); border-color: rgba(82, 199, 232, .8); }
    button.active.power { background: rgba(172, 141, 255, .15); border-color: rgba(172, 141, 255, .8); }
    .tone-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
    }
    .field {
      display: grid;
      gap: 5px;
      color: var(--muted);
      font-size: 12px;
    }
    input {
      width: 100%;
      min-height: 36px;
      border-radius: 6px;
      border: 1px solid var(--line);
      background: #0c1012;
      color: var(--text);
      padding: 0 9px;
      font: inherit;
      font-variant-numeric: tabular-nums;
    }
    .readout {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 8px;
      padding: 10px 0;
      border-bottom: 1px solid var(--line);
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }
    .readout strong { color: var(--text); font-weight: 650; }
    .log {
      height: 180px;
      overflow: auto;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 8px;
      color: var(--muted);
      background: #0c1012;
      font: 12px/1.45 ui-monospace, SFMono-Regular, Menlo, monospace;
    }
    @media (max-width: 900px) {
      header { display: block; }
      .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .wide { grid-template-columns: 1fr; }
      canvas { height: 300px; }
    }
  </style>
</head>
<body>
  <main>
    <header>
      <div>
        <h1>Signal Lab</h1>
        <div class="sub">컴퓨터가 읽을 수 있는 주변 신호를 실시간으로 기록합니다.</div>
      </div>
      <div class="status"><span id="dot" class="dot"></span><span id="state">warming up</span></div>
    </header>

    <section class="grid">
      <div class="tile"><div class="label">Signal</div><div class="value"><span id="signal">-</span><span class="unit">dBm</span></div></div>
      <div class="tile"><div class="label">Noise</div><div class="value"><span id="noise">-</span><span class="unit">dBm</span></div></div>
      <div class="tile"><div class="label">SNR</div><div class="value"><span id="snr">-</span><span class="unit">dB</span></div></div>
      <div class="tile"><div class="label">Ping</div><div class="value"><span id="ping">-</span><span class="unit">ms</span></div></div>
      <div class="tile"><div class="label">MCS</div><div class="value"><span id="mcs">-</span><span class="unit">idx</span></div></div>
    </section>

    <section class="grid">
      <div class="tile"><div class="label">Power In</div><div class="value"><span id="power">-</span><span class="unit">W</span></div></div>
      <div class="tile"><div class="label">System Load</div><div class="value"><span id="sysload">-</span><span class="unit">W</span></div></div>
      <div class="tile"><div class="label">Voltage</div><div class="value"><span id="voltage">-</span><span class="unit">V</span></div></div>
      <div class="tile"><div class="label">Current</div><div class="value"><span id="current">-</span><span class="unit">A</span></div></div>
      <div class="tile"><div class="label">Thermal</div><div class="value"><span id="thermal">-</span><span class="unit"></span></div></div>
    </section>

    <section class="grid">
      <div class="tile"><div class="label">Mic Level</div><div class="value"><span id="micLevel">-</span><span class="unit">dB</span></div></div>
      <div class="tile"><div class="label">Low</div><div class="value"><span id="lowBand">-</span><span class="unit">dB</span></div></div>
      <div class="tile"><div class="label">Mid</div><div class="value"><span id="midBand">-</span><span class="unit">dB</span></div></div>
      <div class="tile"><div class="label">High</div><div class="value"><span id="highBand">-</span><span class="unit">dB</span></div></div>
      <div class="tile"><div class="label">Centroid</div><div class="value"><span id="centroid">-</span><span class="unit">Hz</span></div></div>
    </section>

    <section class="wide">
      <div class="charts">
        <div class="panel">
          <h2>Radio Trace</h2>
          <canvas id="chart" width="1200" height="520"></canvas>
        </div>
        <div class="panel">
          <h2>Thermal Trace</h2>
          <canvas id="thermalChart" width="1200" height="360"></canvas>
        </div>
        <div class="panel">
          <h2>Audio Trace</h2>
          <canvas id="audioChart" width="1200" height="360"></canvas>
        </div>
      </div>
      <aside class="panel">
        <h2>Labels</h2>
        <div class="controls">
          <button id="present" class="present">앉아있음 기록</button>
          <button id="away" class="away">자리비움 기록</button>
          <button id="mic">시스템 마이크 측정 중</button>
          <div class="tone-grid">
            <label class="field">freq Hz<input id="toneFreq" type="number" value="18000" min="100" max="20000" step="100"></label>
            <label class="field">volume<input id="toneVolume" type="number" value="0.04" min="0" max="0.2" step="0.01"></label>
            <label class="field">seconds<input id="toneSeconds" type="number" value="0" min="0" max="30" step="0.5"></label>
            <label class="field">sweep Hz<input id="toneSweep" type="number" value="0" min="0" max="20000" step="100"></label>
          </div>
          <button id="tone">계속 발사</button>
          <button id="toneStop">정지</button>
          <button id="clear">화면 기록 초기화</button>
        </div>
        <div class="readout"><span>current label</span><strong id="label">none</strong></div>
        <div class="readout"><span>samples</span><strong id="samples">0</strong></div>
        <div class="readout"><span>saved</span><strong id="saved">0</strong></div>
        <div class="readout"><span>tx rate</span><strong id="rate">- Mbps</strong></div>
        <h2 style="margin-top:16px">Events</h2>
        <div id="log" class="log"></div>
        <h2 style="margin-top:16px">Power Labels</h2>
        <div class="controls">
          <button data-power="idle">idle</button>
          <button data-power="web">web</button>
          <button data-power="video">video</button>
          <button data-power="build">build</button>
          <button data-power="ai">ai</button>
          <button data-power="other">other</button>
        </div>
        <div class="readout"><span>power label</span><strong id="powerLabel">none</strong></div>
        <div class="readout"><span>front app</span><strong id="frontApp">-</strong></div>
        <div class="readout"><span>power saved</span><strong id="powerSaved">0</strong></div>
        <div class="readout"><span>power guess</span><strong id="powerGuess">-</strong></div>
        <h2 style="margin-top:16px">Power Stats</h2>
        <div id="powerStats" class="log"></div>
      </aside>
    </section>
  </main>
  <script>
    const config = window.WIFI_SHADOW_CONFIG || { intervalMs: 1000 };
    const maxPoints = 120;
    const points = [];
    const thermalPoints = [];
    const audioPoints = [];
    let currentLabel = null;
    let toneActive = false;
    let currentPowerLabel = null;
    let saved = 0;
    let powerSaved = 0;
    const el = id => document.getElementById(id);
    const chart = el('chart');
    const ctx = chart.getContext('2d');
    const thermalChart = el('thermalChart');
    const tctx = thermalChart.getContext('2d');
    const audioChart = el('audioChart');
    const actx = audioChart.getContext('2d');

    function value(v, digits = 0) {
      return v === null || v === undefined || Number.isNaN(v) ? '-' : Number(v).toFixed(digits);
    }

    function log(line) {
      const stamp = new Date().toLocaleTimeString();
      el('log').textContent = `[${stamp}] ${line}\n` + el('log').textContent;
    }

    async function setLabel(label) {
      currentLabel = currentLabel === label ? null : label;
      await fetch('/api/label-state', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({label: currentLabel})
      });
      renderLabel();
      log(currentLabel ? `label=${currentLabel}` : 'label cleared');
    }

    function renderLabel() {
      el('label').textContent = currentLabel || 'none';
      el('present').classList.toggle('active', currentLabel === 'present');
      el('away').classList.toggle('active', currentLabel === 'away');
    }

    function renderTone() {
      el('tone').classList.toggle('active', toneActive);
      el('tone').classList.toggle('tone', toneActive);
      el('tone').textContent = toneActive ? '발사 중' : '계속 발사';
    }

    async function setPowerLabel(label) {
      currentPowerLabel = currentPowerLabel === label ? null : label;
      await fetch('/api/power-label-state', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({label: currentPowerLabel})
      });
      renderPowerLabel();
      log(currentPowerLabel ? `power=${currentPowerLabel}` : 'power label cleared');
    }

    function renderPowerLabel() {
      el('powerLabel').textContent = currentPowerLabel || 'none';
      document.querySelectorAll('[data-power]').forEach(button => {
        const active = button.dataset.power === currentPowerLabel;
        button.classList.toggle('active', active);
        button.classList.toggle('power', active);
      });
    }

    el('present').onclick = () => setLabel('present');
    el('away').onclick = () => setLabel('away');
    el('mic').onclick = () => log('system mic is sampled on the Mac');
    el('tone').onclick = () => startTone();
    el('toneStop').onclick = () => stopTone();
    document.querySelectorAll('[data-power]').forEach(button => {
      button.onclick = () => setPowerLabel(button.dataset.power);
    });
    el('clear').onclick = async () => {
      points.length = 0;
      thermalPoints.length = 0;
      audioPoints.length = 0;
      await fetch('/api/history', {method: 'DELETE'});
      draw();
      drawThermal();
      drawAudio();
      log('screen history cleared');
    };

    async function tick() {
      try {
        await loadState(false);
        el('dot').className = 'dot live';
        el('state').textContent = 'live';
      } catch (err) {
        el('dot').className = 'dot error';
        el('state').textContent = 'error';
        log(err.message);
      } finally {
        setTimeout(tick, config.intervalMs);
      }
    }

    function addPoint(sample) {
      points.push(sample);
      while (points.length > maxPoints) points.shift();
    }

    function addThermalPoint(sample) {
      thermalPoints.push(sample);
      while (thermalPoints.length > maxPoints) thermalPoints.shift();
    }

    function addAudioPoint(sample) {
      audioPoints.push(sample);
      while (audioPoints.length > maxPoints) audioPoints.shift();
    }

    function applyHistory(history) {
      points.length = 0;
      history.forEach(addPoint);
      if (points.length) updateTiles(points[points.length - 1]);
      draw();
    }

    function applyThermalHistory(history) {
      thermalPoints.length = 0;
      history.forEach(addThermalPoint);
      if (thermalPoints.length) updateThermalTiles(thermalPoints[thermalPoints.length - 1]);
      drawThermal();
    }

    function applyAudioHistory(history) {
      audioPoints.length = 0;
      history.forEach(addAudioPoint);
      if (audioPoints.length) updateAudioTiles(audioPoints[audioPoints.length - 1]);
      drawAudio();
    }

    async function loadState(announce = true) {
      try {
        const res = await fetch('/api/state');
        const state = await res.json();
        if (!res.ok) throw new Error(state.error || 'state failed');
        currentLabel = state.current_label || null;
        toneActive = !!state.tone_active;
        currentPowerLabel = state.current_power_label || null;
        saved = state.saved_count || 0;
        powerSaved = state.power_saved_count || 0;
        el('saved').textContent = saved;
        el('powerSaved').textContent = powerSaved;
        el('frontApp').textContent = state.current_app || '-';
        renderLabel();
        renderTone();
        renderPowerLabel();
        applyHistory(state.history || []);
        applyThermalHistory(state.thermal_history || []);
        applyAudioHistory(state.audio_history || []);
        updatePowerStats(state.power_stats || {}, state.power_prediction || {}, state.app_power_stats || {});
        if (announce) log(`loaded ${points.length} samples`);
      } catch (err) {
        log(err.message);
      }
    }

    function updateTiles(sample) {
      const snr = sample.signal_dbm !== null && sample.noise_dbm !== null ? sample.signal_dbm - sample.noise_dbm : null;
      el('signal').textContent = value(sample.signal_dbm);
      el('noise').textContent = value(sample.noise_dbm);
      el('snr').textContent = value(snr);
      el('ping').textContent = value(sample.ping_ms, 1);
      el('mcs').textContent = value(sample.mcs_index);
      el('rate').textContent = `${value(sample.tx_rate_mbps)} Mbps`;
      el('samples').textContent = points.length;
    }

    function updateThermalTiles(sample) {
      el('power').textContent = value(sample.system_power_w, 1);
      el('sysload').textContent = value(sample.system_load_w, 1);
      el('voltage').textContent = value(sample.system_voltage_v, 1);
      el('current').textContent = value(sample.system_current_a, 2);
      el('thermal').textContent = sample.thermal_warning || 'OK';
    }

    function updatePowerStats(stats, prediction, appStats) {
      el('powerGuess').textContent = prediction.label ? `${prediction.label} ${(prediction.confidence || 0).toFixed(2)}` : '-';
      const labelLines = Object.entries(stats).filter(([label]) => !label.startsWith('app:')).map(([label, s]) => {
        return `${label.padEnd(6)} n=${String(s.count).padStart(3)} mean=${Number(s.power_mean).toFixed(1)}W sd=${Number(s.power_stdev).toFixed(1)} min=${Number(s.power_min).toFixed(1)} max=${Number(s.power_max).toFixed(1)}`;
      });
      const appLines = Object.entries(appStats)
        .sort((a, b) => Number(b[1].count) - Number(a[1].count))
        .slice(0, 8)
        .map(([app, s]) => `${app.padEnd(18).slice(0, 18)} n=${String(s.count).padStart(3)} mean=${Number(s.power_mean).toFixed(1)}W sd=${Number(s.power_stdev).toFixed(1)}`);
      el('powerStats').textContent = [
        labelLines.join('\n') || 'no manual labels',
        appLines.length ? '\napps\n' + appLines.join('\n') : '\napps\nno app samples'
      ].join('\n');
    }

    function updateAudioTiles(sample) {
      el('micLevel').textContent = value(sample.level_db, 1);
      el('lowBand').textContent = value(sample.low_db, 1);
      el('midBand').textContent = value(sample.mid_db, 1);
      el('highBand').textContent = value(sample.high_db, 1);
      el('centroid').textContent = value(sample.centroid_hz);
    }

    async function startTone() {
      const payload = {
        frequency: Number(el('toneFreq').value || 18000),
        volume: Number(el('toneVolume').value || 0.04),
        seconds: Number(el('toneSeconds').value || 5),
        sweep_hz: Number(el('toneSweep').value || 0)
      };
      const res = await fetch('/api/tone/start', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) {
        log(`tone error: ${data.error || 'failed'}`);
        return;
      }
      toneActive = true;
      renderTone();
      log(data.loop ? `tone ${data.frequency}Hz loop volume=${data.volume}` : `tone ${data.frequency}Hz ${data.seconds}s volume=${data.volume}`);
    }

    async function stopTone() {
      const res = await fetch('/api/tone/stop', {method: 'POST'});
      const data = await res.json();
      toneActive = false;
      renderTone();
      log(data.stopped ? 'tone stopped' : 'tone already stopped');
    }

    function scale(value, min, max, h, pad) {
      if (value === null || value === undefined || Number.isNaN(value)) return null;
      return pad + (max - value) / (max - min) * (h - pad * 2);
    }

    function drawLine(key, color, min, max) {
      const w = chart.width;
      const h = chart.height;
      const pad = 38;
      ctx.beginPath();
      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      let started = false;
      points.forEach((p, i) => {
        const x = pad + i / Math.max(1, maxPoints - 1) * (w - pad * 2);
        const y = scale(p[key], min, max, h, pad);
        if (y === null) return;
        if (!started) {
          ctx.moveTo(x, y);
          started = true;
        } else {
          ctx.lineTo(x, y);
        }
      });
      ctx.stroke();
    }

    function draw() {
      const w = chart.width;
      const h = chart.height;
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = '#0c1012';
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = '#202a2f';
      ctx.lineWidth = 1;
      for (let i = 0; i <= 5; i++) {
        const y = 38 + i * ((h - 76) / 5);
        ctx.beginPath();
        ctx.moveTo(38, y);
        ctx.lineTo(w - 38, y);
        ctx.stroke();
      }
      drawLine('signal_dbm', '#53d18a', -85, -20);
      drawLine('noise_dbm', '#52c7e8', -100, -60);
      drawLine('ping_ms', '#f5b84b', 0, 120);
      ctx.fillStyle = '#9fb0b6';
      ctx.font = '24px ui-monospace, Menlo, monospace';
      ctx.fillText('signal', 44, 34);
      ctx.fillStyle = '#53d18a';
      ctx.fillRect(134, 20, 22, 4);
      ctx.fillStyle = '#9fb0b6';
      ctx.fillText('noise', 176, 34);
      ctx.fillStyle = '#52c7e8';
      ctx.fillRect(248, 20, 22, 4);
      ctx.fillStyle = '#9fb0b6';
      ctx.fillText('ping', 290, 34);
      ctx.fillStyle = '#f5b84b';
      ctx.fillRect(350, 20, 22, 4);
    }

    function drawThermalLine(key, color, min, max) {
      const w = thermalChart.width;
      const h = thermalChart.height;
      const pad = 38;
      tctx.beginPath();
      tctx.strokeStyle = color;
      tctx.lineWidth = 3;
      let started = false;
      thermalPoints.forEach((p, i) => {
        const x = pad + i / Math.max(1, maxPoints - 1) * (w - pad * 2);
        const y = scale(p[key], min, max, h, pad);
        if (y === null) return;
        if (!started) {
          tctx.moveTo(x, y);
          started = true;
        } else {
          tctx.lineTo(x, y);
        }
      });
      tctx.stroke();
    }

    function drawThermal() {
      const w = thermalChart.width;
      const h = thermalChart.height;
      tctx.clearRect(0, 0, w, h);
      tctx.fillStyle = '#0c1012';
      tctx.fillRect(0, 0, w, h);
      tctx.strokeStyle = '#202a2f';
      tctx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = 38 + i * ((h - 76) / 4);
        tctx.beginPath();
        tctx.moveTo(38, y);
        tctx.lineTo(w - 38, y);
        tctx.stroke();
      }
      drawThermalLine('system_power_w', '#ff6b6b', 0, 80);
      drawThermalLine('system_load_w', '#ac8dff', 0, 80);
      tctx.fillStyle = '#9fb0b6';
      tctx.font = '24px ui-monospace, Menlo, monospace';
      tctx.fillText('power', 44, 34);
      tctx.fillStyle = '#ff6b6b';
      tctx.fillRect(126, 20, 22, 4);
      tctx.fillStyle = '#9fb0b6';
      tctx.fillText('load', 168, 34);
      tctx.fillStyle = '#ac8dff';
      tctx.fillRect(228, 20, 22, 4);
    }

    function drawAudioLine(key, color, min, max) {
      const w = audioChart.width;
      const h = audioChart.height;
      const pad = 38;
      actx.beginPath();
      actx.strokeStyle = color;
      actx.lineWidth = 3;
      let started = false;
      audioPoints.forEach((p, i) => {
        const x = pad + i / Math.max(1, maxPoints - 1) * (w - pad * 2);
        const y = scale(p[key], min, max, h, pad);
        if (y === null) return;
        if (!started) {
          actx.moveTo(x, y);
          started = true;
        } else {
          actx.lineTo(x, y);
        }
      });
      actx.stroke();
    }

    function drawAudio() {
      const w = audioChart.width;
      const h = audioChart.height;
      actx.clearRect(0, 0, w, h);
      actx.fillStyle = '#0c1012';
      actx.fillRect(0, 0, w, h);
      actx.strokeStyle = '#202a2f';
      actx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = 38 + i * ((h - 76) / 4);
        actx.beginPath();
        actx.moveTo(38, y);
        actx.lineTo(w - 38, y);
        actx.stroke();
      }
      drawAudioLine('level_db', '#53d18a', -80, 0);
      drawAudioLine('low_db', '#52c7e8', -80, 0);
      drawAudioLine('high_db', '#f5b84b', -80, 0);
      actx.fillStyle = '#9fb0b6';
      actx.font = '24px ui-monospace, Menlo, monospace';
      actx.fillText('level', 44, 34);
      actx.fillStyle = '#53d18a';
      actx.fillRect(126, 20, 22, 4);
      actx.fillStyle = '#9fb0b6';
      actx.fillText('low', 168, 34);
      actx.fillStyle = '#52c7e8';
      actx.fillRect(218, 20, 22, 4);
      actx.fillStyle = '#9fb0b6';
      actx.fillText('high', 260, 34);
      actx.fillStyle = '#f5b84b';
      actx.fillRect(332, 20, 22, 4);
    }

    loadState().then(tick);
  </script>
</body>
</html>"""
