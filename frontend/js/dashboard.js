/* Power 4 Scanner — Reactive Dashboard */

const store = {
  bullish: [],
  bearish: [],
  lastScan: null,
  nextScanIn: 0,
  totalScanned: 0,
  errors: [],
  connected: false,
  activeTf: '1h',
};

let progressTimer = null;
let reconnectAttempt = 0;
let eventSource = null;

// ── SSE connection ─────────────────────────────────────────────

function initStream() {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }

  eventSource = new EventSource('/api/stream');

  eventSource.addEventListener('scan_update', (e) => {
    reconnectAttempt = 0;
    const data = JSON.parse(e.data);
    handleScanUpdate(data);
  });

  eventSource.addEventListener('heartbeat', (e) => {
    const data = JSON.parse(e.data);
    store.nextScanIn = data.next_scan_in_sec;
    updateCountdown();
  });

  eventSource.addEventListener('ping', () => {});

  eventSource.onopen = () => {
    store.connected = true;
    setConnectionStatus(true);
  };

  eventSource.onerror = () => {
    store.connected = false;
    setConnectionStatus(false);
    reconnectWithBackoff();
  };
}

function reconnectWithBackoff() {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }
  const delay = Math.min(1000 * Math.pow(2, reconnectAttempt), 30000);
  reconnectAttempt++;
  setTimeout(initStream, delay);
}

// ── State update handlers ──────────────────────────────────────

function handleScanUpdate(data) {
  const prevBullTickers = new Set(store.bullish.map(s => s.ticker));
  const prevBearTickers = new Set(store.bearish.map(s => s.ticker));

  store.bullish = data.bullish || [];
  store.bearish = data.bearish || [];
  store.lastScan = data.scanned_at;
  store.nextScanIn = data.next_scan_in_seconds;
  store.totalScanned = data.total_scanned || 0;
  store.errors = data.errors || [];

  renderCards('bull', store.bullish, true, prevBullTickers);
  renderCards('bear', store.bearish, false, prevBearTickers);
  updateHeader();
  updateFooter();
  startProgressBar();
}

function setConnectionStatus(connected) {
  const badge = document.getElementById('live-badge');
  if (!badge) return;
  badge.textContent = connected ? 'LIVE' : 'OFFLINE';
  badge.className = `badge ${connected ? 'badge-live' : 'badge-offline'}`;
}

function updateHeader() {
  if (!store.lastScan) return;
  const label = document.getElementById('last-scan-label');
  if (label) {
    const d = new Date(store.lastScan);
    const time = d.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    label.textContent = `Último scan: ${time}`;
  }

  const bullCount = document.getElementById('bull-count');
  const bearCount = document.getElementById('bear-count');
  if (bullCount) bullCount.textContent = `${store.bullish.length}/10`;
  if (bearCount) bearCount.textContent = `${store.bearish.length}/10`;
}

function updateFooter() {
  const info = document.getElementById('footer-info');
  if (info) {
    info.textContent = `Universo: ${store.totalScanned} acciones · Método Power 4`;
  }
  const errEl = document.getElementById('scan-errors');
  if (errEl) {
    errEl.textContent = store.errors.length > 0
      ? `Errores: ${store.errors.join(', ')}`
      : '';
  }
}

function updateCountdown() {
  const label = document.getElementById('next-scan-label');
  if (!label) return;
  const s = store.nextScanIn;
  if (s <= 0) {
    label.textContent = 'Escaneando...';
    return;
  }
  const m = Math.floor(s / 60);
  const sec = s % 60;
  label.textContent = `Próximo: ${m > 0 ? m + 'm ' : ''}${sec}s`;
}

function startProgressBar() {
  const bar = document.getElementById('progress-bar');
  if (!bar) return;
  if (progressTimer) clearInterval(progressTimer);

  const total = store.nextScanIn;
  if (!total) return;

  bar.style.transition = 'none';
  bar.style.width = '100%';

  progressTimer = setInterval(() => {
    store.nextScanIn = Math.max(0, store.nextScanIn - 1);
    const pct = (store.nextScanIn / total) * 100;
    bar.style.transition = 'width 1s linear';
    bar.style.width = pct + '%';
    updateCountdown();
    if (store.nextScanIn <= 0) clearInterval(progressTimer);
  }, 1000);
}

// ── Card rendering ─────────────────────────────────────────────

function renderCards(type, signals, isBullish, prevTickers) {
  const container = document.getElementById(`${type}-cards`);
  if (!container) return;

  if (signals.length === 0) {
    container.innerHTML = '<div class="no-signals">Sin señales en este momento</div>';
    return;
  }

  const currentTickers = new Set(signals.map(s => s.ticker));

  // Remove cards that are no longer in top 10
  const existingCards = container.querySelectorAll('.stock-card');
  existingCards.forEach(card => {
    if (!currentTickers.has(card.dataset.ticker)) {
      destroyChart(`chart-${card.dataset.ticker}-${type}`);
      card.remove();
    }
  });

  signals.forEach((signal, rank) => {
    const cardId = `card-${signal.ticker}-${type}`;
    const chartId = `chart-${signal.ticker}-${type}`;
    const isNew = !prevTickers.has(signal.ticker);
    const tf = store.activeTf;

    let card = document.getElementById(cardId);
    if (!card) {
      card = document.createElement('div');
      card.className = 'stock-card';
      card.id = cardId;
      card.dataset.ticker = signal.ticker;
      container.appendChild(card);
      if (isNew && prevTickers.size > 0) {
        card.classList.add('highlight-new');
        setTimeout(() => card.classList.remove('highlight-new'), 1600);
      }
    }

    card.innerHTML = buildCardHTML(signal, chartId, tf, isBullish);

    // Move to correct rank position
    const nodes = Array.from(container.children).filter(el => el.classList.contains('stock-card'));
    if (nodes[rank] !== card) {
      container.insertBefore(card, nodes[rank] || null);
    }

    // Render sparkline for selected TF
    const tfData = signal.timeframes[tf] || Object.values(signal.timeframes)[0];
    if (tfData && tfData.ohlcv && tfData.ohlcv.length > 0) {
      requestAnimationFrame(() => {
        renderSparkline(chartId, tfData.ohlcv, isBullish);
      });
    }
  });
}

function buildCardHTML(signal, chartId, tf, isBullish) {
  const q = signal.quality_score;
  const qClass = q.total >= 70 ? 'q-high' : q.total >= 45 ? 'q-mid' : 'q-low';
  const barClass = q.total >= 70 ? 'high' : q.total >= 45 ? 'mid' : 'low';

  const tfData = signal.timeframes[tf] || Object.values(signal.timeframes)[0];
  const price = formatPrice(signal.current_price);

  const dir20 = tfData ? tfData.sma20.direction : 'flat';
  const dir40 = tfData ? tfData.sma40.direction : 'flat';
  const tt = tfData ? tfData.train_tracks : null;

  const stage20Arrow = dirArrow(dir20);
  const stage40Arrow = dirArrow(dir40);
  const trainBadge = tt && tt.active
    ? `<span class="ind-pill train">🚂 VÍAS (${(tt.separation_pct * 100).toFixed(1)}%)</span>`
    : '';

  const stagePill = tfData
    ? `<span class="ind-pill stage">E${tfData.stage || '?'} ${(tfData.stage_confidence * 100).toFixed(0)}%</span>`
    : '';

  // MTF pills
  const tfs = ['15m', '1h', '4h'];
  const mtfPills = tfs.map(t => {
    const d = signal.timeframes[t];
    const targetStage = isBullish ? 2 : 4;
    const match = d && d.stage === targetStage;
    return `<span class="mtf-pill ${match ? 'match' : 'nomatch'}">${t} ${d ? 'E' + d.stage : '—'}</span>`;
  }).join('');

  return `
    <div class="card-top">
      <div>
        <span class="card-ticker">${signal.ticker}</span>
        <span class="card-name">${signal.company_name}</span>
      </div>
      <div style="display:flex;align-items:center;gap:8px">
        <span class="card-price">$${price}</span>
        <span class="quality-badge ${qClass}">Q ${q.total}</span>
      </div>
    </div>
    <div class="quality-bar-wrap">
      <div class="quality-bar ${barClass}" style="width:${q.total}%"></div>
    </div>
    <div class="card-indicators">
      <span class="ind-pill ${dir20}">SMA20 ${stage20Arrow}</span>
      <span class="ind-pill ${dir40}">SMA40 ${stage40Arrow}</span>
      ${trainBadge}
      ${stagePill}
    </div>
    <div class="card-chart" id="${chartId}"></div>
    <div class="card-mtf">${mtfPills}</div>
  `;
}

function dirArrow(dir) {
  if (dir === 'rising')  return '↑';
  if (dir === 'falling') return '↓';
  return '→';
}

function formatPrice(p) {
  if (!p) return '—';
  return p >= 1000 ? p.toFixed(0) : p >= 100 ? p.toFixed(1) : p.toFixed(2);
}

// ── Tab switching ──────────────────────────────────────────────

function switchTimeframe(tf) {
  store.activeTf = tf;

  // Update server (non-blocking)
  fetch(`/api/timeframe/${tf}`, { method: 'POST' }).catch(() => {});

  // Re-render all existing cards with new TF data
  store.bullish.forEach(signal => {
    const chartId = `chart-${signal.ticker}-bull`;
    const tfData = signal.timeframes[tf] || Object.values(signal.timeframes)[0];
    if (tfData && tfData.ohlcv && tfData.ohlcv.length > 0) {
      renderSparkline(chartId, tfData.ohlcv, true);
    }
  });
  store.bearish.forEach(signal => {
    const chartId = `chart-${signal.ticker}-bear`;
    const tfData = signal.timeframes[tf] || Object.values(signal.timeframes)[0];
    if (tfData && tfData.ohlcv && tfData.ohlcv.length > 0) {
      renderSparkline(chartId, tfData.ohlcv, false);
    }
  });

  // Update indicator pills
  renderCards('bull', store.bullish, true, new Set(store.bullish.map(s => s.ticker)));
  renderCards('bear', store.bearish, false, new Set(store.bearish.map(s => s.ticker)));
}

// ── Event listeners ────────────────────────────────────────────

document.querySelectorAll('.tf-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.tf-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    switchTimeframe(btn.dataset.tf);
  });
});

document.getElementById('refresh-btn').addEventListener('click', () => {
  const btn = document.getElementById('refresh-btn');
  btn.classList.add('spinning');
  fetch('/api/scan?force_refresh=true')
    .then(r => r.json())
    .then(data => {
      handleScanUpdate(data);
      btn.classList.remove('spinning');
    })
    .catch(() => btn.classList.remove('spinning'));
});

window.addEventListener('resize', () => {
  chartInstances.forEach((_, id) => resizeChart(id));
});

// ── Boot ───────────────────────────────────────────────────────

// Try to get cached result immediately while SSE connects
fetch('/api/scan')
  .then(r => r.json())
  .then(data => {
    if (data && (data.bullish || data.bearish)) {
      handleScanUpdate(data);
    }
  })
  .catch(() => {});

initStream();
