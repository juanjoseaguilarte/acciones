/* TradingView Lightweight Charts sparkline renderer */

const chartInstances = new Map(); // cardId -> { chart, series }

const CHART_OPTIONS = {
  layout: {
    background: { color: '#0d1117' },
    textColor: '#8b949e',
  },
  grid: {
    vertLines: { visible: false },
    horzLines: { color: '#1c2230' },
  },
  crosshair: { mode: 0 },
  rightPriceScale: {
    borderVisible: false,
    scaleMargins: { top: 0.1, bottom: 0.1 },
    visible: false,
  },
  timeScale: {
    borderVisible: false,
    visible: false,
  },
  handleScroll: false,
  handleScale: false,
};

function renderSparkline(containerId, ohlcv, isBullish) {
  const container = document.getElementById(containerId);
  if (!container) return;

  const color = isBullish ? '#3fb950' : '#f85149';
  const areaTop = isBullish ? 'rgba(63,185,80,0.3)' : 'rgba(248,81,73,0.3)';
  const areaBottom = 'rgba(0,0,0,0)';

  if (chartInstances.has(containerId)) {
    const { chart, series } = chartInstances.get(containerId);
    series.setData(ohlcv);
    chart.timeScale().fitContent();
    return;
  }

  const chart = LightweightCharts.createChart(container, {
    ...CHART_OPTIONS,
    width: container.clientWidth,
    height: container.clientHeight,
  });

  const series = chart.addAreaSeries({
    lineColor: color,
    topColor: areaTop,
    bottomColor: areaBottom,
    lineWidth: 1.5,
    crosshairMarkerVisible: false,
    priceLineVisible: false,
    lastValueVisible: false,
  });

  series.setData(ohlcv);
  chart.timeScale().fitContent();
  chartInstances.set(containerId, { chart, series });
}

function destroyChart(containerId) {
  if (chartInstances.has(containerId)) {
    const { chart } = chartInstances.get(containerId);
    chart.remove();
    chartInstances.delete(containerId);
  }
}

function destroyAllCharts() {
  for (const [id] of chartInstances) {
    destroyChart(id);
  }
}

function resizeChart(containerId) {
  const container = document.getElementById(containerId);
  if (!container || !chartInstances.has(containerId)) return;
  const { chart } = chartInstances.get(containerId);
  chart.applyOptions({ width: container.clientWidth });
}
