import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { extname, resolve, sep } from 'node:path';
import { chromium } from 'playwright';

const root = process.cwd();
const types = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.svg': 'image/svg+xml'
};
const server = createServer(async (request, response) => {
  try {
    const url = new URL(request.url || '/', 'http://127.0.0.1');
    const pathname = url.pathname === '/' ? '/index.html' : decodeURIComponent(url.pathname);
    const file = resolve(root, '.' + pathname);
    if (!file.startsWith(root + sep)) {
      response.writeHead(403).end();
      return;
    }
    const body = await readFile(file);
    response.writeHead(200, { 'content-type': types[extname(file)] || 'application/octet-stream' });
    response.end(body);
  } catch {
    response.writeHead(404).end('Not found');
  }
});

const intervalMs = 4 * 60 * 60 * 1000;
const now = Date.now();
const lastOpen = Math.floor(now / intervalMs) * intervalMs - intervalMs;
const makeRows = (count, step, last) => Array.from({ length: count }, (_, index) => {
  const openTime = last - (count - 1 - index) * step;
  const open = 90000 + index * 17;
  const close = open + (index % 2 ? 23 : -11);
  const high = Math.max(open, close) + 37;
  const low = Math.min(open, close) - 29;
  const volume = 100 + index * 3;
  return [
    openTime, String(open), String(high), String(low), String(close), String(volume),
    openTime + step - 1, String(volume * close), String(50 + index),
    String(volume / 2), String(volume * close / 2), '0'
  ];
});
const fourHourRows = makeRows(260, intervalMs, lastOpen);
const olderFourHourRows = makeRows(1000, intervalMs, Number(fourHourRows[0][0]) - intervalMs);
const dayMs = 24 * 60 * 60 * 1000;
const dailyRows = makeRows(260, dayMs, Math.floor(now / dayMs) * dayMs - dayMs);
const signalState = {
  status: 'HOLD',
  entry_price: Number(fourHourRows.at(-1)[4]),
  last_closed_at: Number(fourHourRows.at(-1)[0]),
  signal_history: [
    { side: 'LONG', time: Number(fourHourRows[40][0]), price: Number(fourHourRows[40][4]) },
    { side: 'EXIT', time: Number(fourHourRows[80][0]), price: Number(fourHourRows[80][4]) }
  ]
};
const scannerData = {
  generatedAt: now,
  assets: [],
  marketData: {},
  health: {},
  strategyA: { states: { BTC: signalState } },
  swing: { states: {} },
  scalping: { states: {} }
};

await new Promise(resolveListen => server.listen(0, '127.0.0.1', resolveListen));
const address = server.address();
const baseUrl = 'http://127.0.0.1:' + address.port;
const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  await page.route('**/scanner-data.json*', route => route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify(scannerData)
  }));
  await page.route('https://data-api.binance.vision/api/v3/klines?*', route => {
    const url = new URL(route.request().url());
    const interval = url.searchParams.get('interval');
    const rows = url.searchParams.has('startTime') ? olderFourHourRows : interval === '1d' ? dailyRows : fourHourRows;
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(rows) });
  });
  const tickerRows = ['BTC','TAO','FET','RENDER','VIRTUAL','GRT','ETH','SOL','INJ','NEAR','APT','SEI','ACE','ZEC','APE'].map((coin,index)=>({
    symbol: coin+'USDT', lastPrice: String(90000+index), priceChangePercent: '1.25', quoteVolume: '1000000'
  }));
  for (const host of ['https://api.binance.com','https://api1.binance.com']) {
    await page.route(host+'/api/v3/ticker/24hr?*', route => route.fulfill({
      status: 200, contentType: 'application/json', body: JSON.stringify(tickerRows)
    }));
  }

  if (typeof page.routeWebSocket === 'function') {
    await page.routeWebSocket(/wss:\/\/stream\.binance\.com/, socket => socket.close());
  }
  await page.addInitScript(() => {
    try { localStorage.setItem('csp_chart_interval', '4h'); } catch {}
  });
  await page.goto(baseUrl + '/index.html', { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => {
    const audit = document.querySelector('#tradeCanvasAudit');
    const chart = window.tradeCanvasMirrorChart;
    return audit?.textContent?.includes('Збіг Binance ↔ TradeCanvas') &&
      chart?.getData?.().length === 260 &&
      chart?.getSignalMarkers?.().length === 3;
  }, null, { timeout: 45000 });
  await page.waitForFunction(() => !!document.querySelector('[data-strategy-select].active'), null, { timeout: 15000 });

  const result = await page.evaluate(() => ({
    timeZone: window.tradeCanvasMirrorChart.getTimeZone(),
    bars: window.tradeCanvasMirrorChart.getData(),
    markers: window.tradeCanvasMirrorChart.getSignalMarkers(),
    audit: document.querySelector('#tradeCanvasAudit')?.textContent || '',
    indicatorsActive: document.body.classList.contains('tradecanvas-indicators-active'),
    legacyRsiHidden: getComputedStyle(document.querySelector('#rsiPanel')).display === 'none',
    legacyChartHidden: document.querySelector('[data-chart-engine="lightweight"]').hidden || getComputedStyle(document.querySelector('[data-chart-engine="lightweight"]')).display === 'none',
    tradeCanvasVisible: !document.querySelector('[data-chart-engine="tradecanvas"]').hidden,
    hostHeight: document.querySelector('#tradeCanvasMirror').getBoundingClientRect().height
  }));

  assert.equal(result.timeZone, 'Europe/Prague');
  assert.match(result.audit, /OHLCV без розбіжностей/);
  assert.match(result.audit, /Europe\/Prague/);
  assert.equal(result.bars.length, fourHourRows.length);
  for (let index = 0; index < fourHourRows.length; index++) {
    const row = fourHourRows[index];
    const actual = result.bars[index];
    const expected = {
      time: Number(row[0]),
      open: Number(row[1]),
      high: Number(row[2]),
      low: Number(row[3]),
      close: Number(row[4]),
      volume: Number(row[5])
    };
    for (const key of Object.keys(expected)) {
      assert.equal(Number(actual[key]), expected[key], 'Binance bar ' + index + ' ' + key);
    }
  }
  assert.equal(result.markers.length, 3);
  assert.deepEqual(result.markers.map(marker => marker.direction), ['long', 'short', 'neutral']);
  assert.ok(result.indicatorsActive);
  assert.ok(result.legacyRsiHidden);
  assert.ok(result.legacyChartHidden);
  assert.ok(result.tradeCanvasVisible);
  assert.ok(result.hostHeight > 200);

  const indicatorConsoleErrors = [];
  page.on('console', message => { if (message.type() === 'error') indicatorConsoleErrors.push(message.text()); });
  try {
    for (const type of ['rsi', 'macd', 'kdj', 'obv', 'stochrsi', 'cci']) {
      const button = page.locator('[data-chart-panel="' + type + '"]');
      const present = await page.evaluate(name => !!window.tradeCanvasIndicatorIds?.[name], type);
      if (!present) {
        if (await button.getAttribute('aria-pressed') === 'true') await button.click();
        await button.click();
      }
      await page.waitForFunction(name => !!window.tradeCanvasIndicatorIds?.[name], type, { timeout: 5000 });
    }
  } catch (error) {
    const diagnostics = await page.evaluate(() => ({
      ids: window.tradeCanvasIndicatorIds || {},
      buttons: Object.fromEntries(['rsi','macd','kdj','obv','stochrsi','cci'].map(type => [type, document.querySelector('[data-chart-panel="' + type + '"]')?.getAttribute('aria-pressed')])),
      audit: document.querySelector('#tradeCanvasAudit')?.textContent || ''
    }));
    console.error('TradeCanvas indicator diagnostics', JSON.stringify(diagnostics), indicatorConsoleErrors.join(' | '));
    throw error;
  }
  await page.evaluate(() => {
    const bars = window.tradeCanvasMirrorChart.getData();
    window.tradeCanvasMirrorChart.setVisibleRange(bars[0].time, bars[30].time);
  });
  await page.waitForFunction(() => window.tradeCanvasMirrorChart?.getData?.().length === 1260, null, { timeout: 15000 });
  const history = await page.evaluate(() => ({
    firstTime: window.tradeCanvasMirrorChart.getData()[0].time,
    count: window.tradeCanvasMirrorChart.getData().length,
    markers: window.tradeCanvasMirrorChart.getSignalMarkers().length
  }));
  assert.equal(history.count, 1260);
  assert.equal(history.firstTime, olderFourHourRows[0][0]);
  assert.equal(history.markers, 3);

  await page.locator('#chartSettingsToggle').click();
  await page.waitForFunction(() => {
    const modals = Array.from(document.querySelectorAll('.tcw-modal-backdrop'));
    const panel = document.querySelector('#chartSettingsPanel');
    const modalVisible = modals.some(modal => getComputedStyle(modal).display !== 'none' && getComputedStyle(modal).visibility !== 'hidden');
    const panelVisible = !!panel && !panel.hidden && getComputedStyle(panel).display !== 'none';
    return modalVisible || panelVisible;
  }, null, { timeout: 5000 });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(300);
  const mobile = await page.evaluate(() => {
    const host = document.querySelector('#tradeCanvasMirror');
    return { viewport: innerWidth, width: host.getBoundingClientRect().width, scrollWidth: host.scrollWidth, height: host.getBoundingClientRect().height };
  });
  assert.ok(mobile.width > 0 && mobile.width <= mobile.viewport, JSON.stringify(mobile));
  assert.ok(mobile.scrollWidth <= mobile.width + 2, JSON.stringify(mobile));
  assert.ok(mobile.height >= 200, JSON.stringify(mobile));
  assert.deepEqual(pageErrors, []);
  console.log('TradeCanvas full-page Chromium smoke passed: Binance-format OHLCV parity, Europe/Prague, LONG/EXIT/HOLD markers, six indicators, settings control.');
} finally {
  await browser.close();
  await new Promise(resolveClose => server.close(resolveClose));
}
