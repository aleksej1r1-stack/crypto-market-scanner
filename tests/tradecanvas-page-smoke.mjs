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
  const open = 45000 + index * 17;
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
const thirtyMinuteMs = 30 * 60 * 1000;
const thirtyMinuteRows = makeRows(260, thirtyMinuteMs, Math.floor(now / thirtyMinuteMs) * thirtyMinuteMs - thirtyMinuteMs);
const oneHourRows = makeRows(260, 60 * 60 * 1000, Math.floor(now / (60 * 60 * 1000)) * (60 * 60 * 1000) - 60 * 60 * 1000);
const signalStateFor = rows => ({
  status: 'HOLD',
  entry_price: Number(rows.at(-1)[4]),
  last_closed_at: Number(rows.at(-1)[0]),
  signal_history: [
    { side: 'LONG', time: Number(rows[40][0]), price: Number(rows[40][4]) + 35000 },
    { side: 'EXIT', time: Number(rows[80][0]), price: Number(rows[80][4]) + 35000 }
  ]
});
const signalState = signalStateFor(fourHourRows);
const scannerData = {
  generatedAt: now,
  assets: [],
  marketData: {},
  health: {},
  strategyA: { states: { BTC: signalState, ETH: signalStateFor(fourHourRows) } },
  swing: { states: { BTC: signalStateFor(dailyRows), ETH: signalStateFor(dailyRows) } },
  scalping: { states: { BTC: signalStateFor(thirtyMinuteRows), ETH: signalStateFor(thirtyMinuteRows) } }
};

await new Promise(resolveListen => server.listen(0, '127.0.0.1', resolveListen));
const address = server.address();
const baseUrl = 'http://127.0.0.1:' + address.port;
const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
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
    const rows = url.searchParams.has('startTime') && interval === '4h' ? olderFourHourRows : interval === '1d' ? dailyRows : interval === '30m' ? thirtyMinuteRows : interval === '1h' ? oneHourRows : fourHourRows;
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(rows) });
  });
  const tickerRows = ['BTC','TAO','FET','RENDER','VIRTUAL','GRT','ETH','SOL','INJ','NEAR','APT','SEI','ACE','ZEC','APE'].map((coin,index)=>({
    symbol: coin+'USDT', lastPrice: String(45000+index), priceChangePercent: '1.25', quoteVolume: '1000000'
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
    const chart = window.tradeCanvasMirrorChart;
    return chart?.getData?.().length === 260 &&
      chart?.getSignalMarkers?.().length === 3;
  }, null, { timeout: 45000 });
  await page.waitForFunction(() => !!document.querySelector('[data-strategy-select].active'), null, { timeout: 15000 });
  const tabLabels = await page.locator('.strong-tab').allTextContents();
  for (const label of ['Strategies','Ринок','Графік','Кити','Новини']) assert.ok(tabLabels.some(item => item.trim().includes(label)), 'Missing site tab: ' + label);
  for (const label of ['Strategies','Ринок','Графік','Кити','Новини']) {
    await page.locator('.strong-tab').filter({ hasText: label }).first().click();
    await page.waitForFunction(expected => document.querySelector('.strong-tab[aria-selected="true"]')?.textContent?.includes(expected), label, { timeout: 5000 });
  }
  await page.locator('.strong-tab').filter({ hasText: 'Ринок' }).first().click();
  for (const coin of ['ETH', 'SOL', 'FET']) {
    await page.evaluate(symbol => {
      const rows = document.querySelector('#rows');
      const row = document.createElement('tr');
      row.dataset.s = symbol;
      row.innerHTML = '<td>' + symbol + '</td>';
      rows.appendChild(row);
      row.click();
    }, coin);
    const settingsState = await page.evaluate(() => {
      const panel = document.querySelector('#chartSettingsPanel');
      const toggle = document.querySelector('#chartSettingsToggle');
      return {
        hidden: panel.hidden,
        height: panel.getBoundingClientRect().height,
        display: getComputedStyle(panel).display,
        expanded: toggle.getAttribute('aria-expanded')
      };
    });
    assert.equal(settingsState.hidden, true, coin + ' collapsed settings must remain hidden: ' + JSON.stringify(settingsState));
    assert.equal(settingsState.height, 0, coin + ' collapsed settings must occupy zero height: ' + JSON.stringify(settingsState));
    assert.equal(settingsState.display, 'none', coin + ' collapsed settings must use display:none: ' + JSON.stringify(settingsState));
    assert.equal(settingsState.expanded, 'false', coin + ' settings toggle must remain collapsed');
  }
  // Restore ETH because this fixture supplies strategy signals only for BTC and ETH.
  await page.evaluate(() => {
    const rows = document.querySelector('#rows');
    const row = document.createElement('tr');
    row.dataset.s = 'ETH';
    row.innerHTML = '<td>ETH</td>';
    rows.appendChild(row);
    row.click();
  });
  await page.locator('.strong-tab').filter({ hasText: 'Графік' }).first().click();
  await page.waitForFunction(() => document.querySelector('.strong-tab[aria-selected="true"]')?.textContent?.includes('Графік'), null, { timeout: 5000 });
  await page.waitForFunction(() => window.tradeCanvasMirrorChart?.getData?.().length === 260, null, { timeout: 10000 });
  await page.waitForTimeout(500);

  const defaultView = await page.evaluate(() => {
    const chart = window.tradeCanvasMirrorChart;
    const bars = chart.getData();
    const range = chart.getVisibleTimeRange();
    const visible = range ? bars.filter(bar => Number(bar.time) >= Number(range.from) && Number(bar.time) <= Number(range.to)) : [];
    const last = bars.at(-1);
    return {
      count: visible.length,
      firstTime: visible[0]?.time ?? null,
      lastVisibleTime: visible.at(-1)?.time ?? null,
      latestTime: last?.time ?? null,
      timeZone: chart.getTimeZone(),
      volumeVisible: chart.isVolumeVisible?.() ?? null,
      axisDate: window.tradeCanvasAxisFormat?.(last.time, 'day') ?? '',
      axisTime: window.tradeCanvasAxisFormat?.(last.time, 'time') ?? '',
      crosshairTime: window.tradeCanvasAxisFormat?.(last.time, 'crosshair') ?? '',
      gridVertical: chart.getStyleValue?.('grid.vertical.color') ?? null,
      gridHorizontal: chart.getStyleValue?.('grid.horizontal.color') ?? null,
      appliedDefault: window.tradeCanvasDefaultViewport ?? null,
      viewportDebug: window.tradeCanvasViewportDebug ?? null
    };
  });
  assert.equal(defaultView.count, 60, JSON.stringify(defaultView));
  assert.ok(Number(defaultView.lastVisibleTime) <= Number(defaultView.latestTime), JSON.stringify(defaultView));
  assert.equal(defaultView.timeZone, 'Europe/Prague');
  assert.equal(defaultView.volumeVisible, true, JSON.stringify(defaultView));
  assert.match(defaultView.axisDate, /^\d{2}\.\d{2}$/);
  assert.match(defaultView.axisTime, /^\d{2}:\d{2}$/);
  assert.match(defaultView.crosshairTime, /^\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}$/);
  assert.equal(defaultView.gridVertical, 'rgba(145,160,184,.06)');
  assert.equal(defaultView.gridHorizontal, 'rgba(145,160,184,.08)');

  const result = await page.evaluate(() => ({
    timeZone: window.tradeCanvasMirrorChart.getTimeZone(),
    bars: window.tradeCanvasMirrorChart.getData(),
    markers: window.tradeCanvasMirrorChart.getSignalMarkers(),
    indicatorsActive: document.body.classList.contains('tradecanvas-indicators-active'),
    legacyRsiHidden: getComputedStyle(document.querySelector('#rsiPanel')).display === 'none',
    legacyChartHidden: document.querySelector('[data-chart-engine="lightweight"]').hidden || getComputedStyle(document.querySelector('[data-chart-engine="lightweight"]')).display === 'none',
    tradeCanvasVisible: !document.querySelector('[data-chart-engine="tradecanvas"]').hidden,
    selectionToolbarEnabled: window.tradeCanvasMirrorWidget?.isFeatureOn?.('selectionToolbar') ?? null,
    toolbarEnabled: window.tradeCanvasMirrorWidget?.isFeatureOn?.('toolbar') ?? null,
    settingsEnabled: window.tradeCanvasMirrorWidget?.isFeatureOn?.('settings') ?? null,
    indicatorLegendEnabled: window.tradeCanvasMirrorWidget?.isFeatureOn?.('indicatorLegend') ?? null,
    ukLocaleAvailable: !!window.TradeCanvasBundle?.uk,
    ukChartType: window.TradeCanvasBundle?.uk?.['chartType.bar'],
    ukSettingsTitle: window.TradeCanvasBundle?.uk?.['settings.title'],
    nativeToolbarCompact: !!document.querySelector('#tradeCanvasMirror [data-tcw-part~="toolbar.chartType"]') && !!document.querySelector('#tradeCanvasMirror [data-tcw-part~="toolbar.settings"]') && [...document.querySelectorAll('#tradeCanvasMirror [data-tcw-part~="toolbar.indicators"]')].every(node => getComputedStyle(node).display === 'none'),
    hostHeight: document.querySelector('#tradeCanvasMirror').getBoundingClientRect().height
  }));

  assert.equal(result.timeZone, 'Europe/Prague');
  assert.equal(result.toolbarEnabled, true);
  assert.equal(result.settingsEnabled, true);
  assert.equal(result.indicatorLegendEnabled, false);
  assert.equal(result.ukLocaleAvailable, true);
  assert.equal(result.ukChartType, 'Стовпці');
  assert.equal(result.ukSettingsTitle, 'Налаштування графіка');
  assert.equal(result.nativeToolbarCompact, true);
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
  assert.ok(result.markers.every(marker => Number(marker.price) < 50000), 'Signal marker prices must use their Binance candle close, not stale strategy price');
  assert.deepEqual(result.markers.map(marker => marker.direction), ['long', 'short', 'neutral']);
  assert.ok(result.indicatorsActive);
  assert.ok(result.legacyRsiHidden);
  assert.ok(result.legacyChartHidden);
  assert.ok(result.tradeCanvasVisible);
  assert.equal(result.selectionToolbarEnabled, false);
  assert.ok(result.hostHeight > 200);

  await page.evaluate(() => {
    window.tradeCanvasIndicatorPlacements = [];
    const chart = window.tradeCanvasMirrorChart;
    const original = chart.addIndicator.bind(chart);
    chart.addIndicator = (id, params, position) => {
      window.tradeCanvasIndicatorPlacements.push({ id, position: position ?? null });
      return original(id, params, position);
    };
  });
  const indicatorConsoleErrors = [];
  page.on('console', message => { if (message.type() === 'error') indicatorConsoleErrors.push(message.text()); });
  try {
    for (const type of ['rsi', 'macd', 'kdj', 'obv', 'stochrsi', 'cci']) {
      const button = page.locator('[data-chart-panel="' + type + '"]');
      if (await button.getAttribute('aria-pressed') === 'true') await button.click();
      await button.click();
      await page.waitForFunction(name => !!window.tradeCanvasIndicatorIds?.[name], type, { timeout: 5000 });
    }
  } catch (error) {
    const diagnostics = await page.evaluate(() => ({
      ids: window.tradeCanvasIndicatorIds || {},
      buttons: Object.fromEntries(['rsi','macd','kdj','obv','stochrsi','cci'].map(type => [type, document.querySelector('[data-chart-panel="' + type + '"]')?.getAttribute('aria-pressed')])),
    }));
    console.error('TradeCanvas indicator diagnostics', JSON.stringify(diagnostics), indicatorConsoleErrors.join(' | '));
    throw error;
  }
  await page.evaluate(() => {
    const chart = window.tradeCanvasMirrorChart;
    const bars = chart.getData();
    const firstTime = bars[Math.max(0, bars.length - 60)].time;
    const oneEarlierTime = bars[Math.max(0, bars.length - 61)].time;
    const lastTime = bars.at(-1).time;
    window.tradeCanvasViewportEvent = null;
    chart.on('visibleRangeChange', event => {
      window.tradeCanvasViewportEvent = event.payload || event;
    });
    // Move one bar out and back so the event is tested even when the default is already 60 bars.
    chart.setVisibleRange(oneEarlierTime, lastTime);
    chart.setVisibleRange(firstTime, lastTime);
  });
  await page.waitForFunction(() => {
    const range = window.tradeCanvasViewportEvent;
    return range && Number.isFinite(Number(range.from)) && Number.isFinite(Number(range.to)) && Number(range.to) > Number(range.from);
  }, null, { timeout: 5000 });
  const indicatorLayout = await page.evaluate(() => {
    const host = document.querySelector('#tradeCanvasMirror');
    const chart = window.tradeCanvasMirrorChart;
    const bars = chart.getData();
    const viewport = window.tradeCanvasViewportEvent;
    // visibleRangeChange reports viewport bar indices, including empty future space.
    const ratio = viewport ? (bars.length - 1 - Number(viewport.from)) / 59 : 0;
    const sidebar = host.querySelector('[data-tcw-part~="sidebar"]');
    return {
      placements: window.tradeCanvasIndicatorPlacements,
      indicatorCount: Number(host.dataset.indicatorPanels),
      hostHeight: host.getBoundingClientRect().height,
      hostWidth: host.getBoundingClientRect().width,
      scrollWidth: host.scrollWidth,
      latestBarRatio: ratio,
      viewportEvent: viewport,
      visibleTimeRange: chart.getVisibleTimeRange(),
      barsCount: bars.length,
      latestBarTime: bars.at(-1).time,
      sidebarWidth: sidebar ? sidebar.getBoundingClientRect().width : null,
      sidebarButtons: sidebar ? [...sidebar.querySelectorAll('button')].map(button => button.getBoundingClientRect().width) : []
    };
  });
  assert.equal(indicatorLayout.indicatorCount, 6, JSON.stringify(indicatorLayout));
  assert.ok(indicatorLayout.hostHeight <= 520 + 6 * 104 + 2, JSON.stringify(indicatorLayout));
  assert.ok(indicatorLayout.hostHeight >= 420 + 6 * 82 - 2, JSON.stringify(indicatorLayout));
  assert.equal(indicatorLayout.placements.length, 6, JSON.stringify(indicatorLayout));
  assert.ok(indicatorLayout.placements.every(item => item.position === 'bottom'), JSON.stringify(indicatorLayout));
  assert.ok(Number(indicatorLayout.viewportEvent.to) <= indicatorLayout.barsCount - 1, JSON.stringify(indicatorLayout));
  assert.ok(Number(indicatorLayout.visibleTimeRange.to) <= Number(indicatorLayout.latestBarTime), JSON.stringify(indicatorLayout));
  assert.ok(indicatorLayout.scrollWidth <= indicatorLayout.hostWidth + 2, JSON.stringify(indicatorLayout));
  if (indicatorLayout.sidebarWidth !== null) assert.ok(indicatorLayout.sidebarWidth <= 40, JSON.stringify(indicatorLayout));
  assert.ok(indicatorLayout.sidebarButtons.every(width => width <= 32), JSON.stringify(indicatorLayout));
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.waitForTimeout(300);
  const desktop = await page.evaluate(() => ({ width: innerWidth, hostWidth: document.querySelector('#tradeCanvasMirror').getBoundingClientRect().width }));
  assert.ok(desktop.hostWidth > 700 && desktop.hostWidth <= desktop.width, JSON.stringify(desktop));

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

  await page.evaluate(() => {
    const chart = window.tradeCanvasMirrorChart;
    const bars = chart.getData();
    chart.setAutoScale(true);
    chart.setVisibleRange(bars.at(-60).time, bars.at(-1).time);
  });
  const settingsButtonCount = await page.locator('#tradeCanvasMirror [data-tcw-part~="toolbar.settings"]:visible').count();
  assert.ok(settingsButtonCount > 0);
  await page.locator('#chartSettingsToggle').click();
  await page.locator('.tcw-modal-backdrop:visible').first().waitFor({ timeout: 5000 });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(300);
  await page.evaluate(() => {
    const chart = window.tradeCanvasMirrorChart;
    const bars = chart.getData();
    chart.setAutoScale(true);
    chart.setVisibleRange(bars.at(-60).time, bars.at(-1).time);
  });
  await page.waitForTimeout(160);
  const mobile = await page.evaluate(() => {
    const host = document.querySelector('#tradeCanvasMirror');
    const settings = document.querySelector('.tcw-modal-backdrop:not([hidden])');
    const sidebar = host.querySelector('[data-tcw-part~="sidebar"]');
    return {
      viewport: innerWidth, viewportHeight: innerHeight, width: host.getBoundingClientRect().width,
      scrollWidth: host.scrollWidth, height: host.getBoundingClientRect().height,
      settingsWidth: settings.getBoundingClientRect().width,
      settingsScrollWidth: settings.scrollWidth,
      nativeToolbarCompact: !!host.querySelector('[data-tcw-part~="toolbar.chartType"]') && !!host.querySelector('[data-tcw-part~="toolbar.settings"]'),
      sidebarWidth: sidebar ? sidebar.getBoundingClientRect().width : null,
      visibleCandles: (() => {
        const bars = window.tradeCanvasMirrorChart.getData();
        const range = window.tradeCanvasMirrorChart.getVisibleTimeRange();
        return range ? bars.filter(bar => Number(bar.time) >= Number(range.from) && Number(bar.time) <= Number(range.to)).length : 0;
      })(),
      latestTime: window.tradeCanvasMirrorChart.getData().at(-1).time,
      visibleTo: window.tradeCanvasMirrorChart.getVisibleTimeRange()?.to ?? null,
      volumeVisible: window.tradeCanvasMirrorChart.isVolumeVisible?.() ?? null,
      timeZone: window.tradeCanvasMirrorChart.getTimeZone(),
      axisDate: window.tradeCanvasAxisFormat?.(window.tradeCanvasMirrorChart.getData().at(-1).time, 'day') ?? '',
      axisTime: window.tradeCanvasAxisFormat?.(window.tradeCanvasMirrorChart.getData().at(-1).time, 'time') ?? ''
    };
  });
  assert.equal(mobile.viewport, 390);
  assert.equal(mobile.viewportHeight, 844);
  assert.ok(mobile.width > 0 && mobile.width <= mobile.viewport, JSON.stringify(mobile));
  assert.ok(mobile.scrollWidth <= mobile.width + 2, JSON.stringify(mobile));
  assert.ok(mobile.height <= 420 + 6 * 82 + 2, JSON.stringify(mobile));
  assert.equal(mobile.nativeToolbarCompact, true);
  assert.equal(mobile.visibleCandles, 60, JSON.stringify(mobile));
  assert.ok(Number(mobile.visibleTo) <= Number(mobile.latestTime), JSON.stringify(mobile));
  assert.equal(mobile.volumeVisible, true, JSON.stringify(mobile));
  assert.equal(mobile.timeZone, 'Europe/Prague');
  assert.match(mobile.axisDate, /^\d{2}\.\d{2}$/);
  assert.match(mobile.axisTime, /^\d{2}:\d{2}$/);
  assert.ok(mobile.settingsWidth <= mobile.viewport && mobile.settingsScrollWidth <= mobile.settingsWidth + 2, JSON.stringify(mobile));
  if (mobile.sidebarWidth !== null) assert.ok(mobile.sidebarWidth <= 40, JSON.stringify(mobile));

  // Close the settings dialog before testing strategy and coin controls behind it.
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => !document.querySelector('.tcw-modal-backdrop:not([hidden])'), null, { timeout: 5000 });

  for (const scenario of [
    { id: 'swing', name: 'Swing', interval: '1d', rows: dailyRows, count: 260 },
    { id: 'scalping', name: 'Scalping', interval: '30m', rows: thirtyMinuteRows, count: 240 },
    { id: 'classic_4h', name: 'Medium-term', interval: '4h', rows: fourHourRows, count: 260 }
  ]) {
    await page.locator('button[aria-controls="strategyChoicePanel"]').click();
    await page.waitForFunction(() => !document.querySelector('#strategyChoicePanel')?.hidden, null, { timeout: 5000 });
    await page.locator('[data-strategy-select="' + scenario.id + '"]').click();
    await page.waitForFunction(({ name, count }) => {
      const chart = window.tradeCanvasMirrorChart;
      return chart && chart.getData().length === count &&
        document.querySelector('#chartTitle')?.textContent.includes(name);
    }, { name: scenario.name, count: scenario.count }, { timeout: 30000 });
    const strategyView = await page.evaluate(({ interval }) => {
      const chart = window.tradeCanvasMirrorChart;
      const markers = chart.getSignalMarkers().map(marker => marker.direction);
      const candles = chart.getData().map(bar => ({ ...bar, time: Math.floor(Number(bar.time) / 1000) }));
      const generated = typeof window.buildStrategySignalMarkers === 'function'
        ? window.buildStrategySignalMarkers('BTC', candles, interval).map(marker => marker.side || marker.position)
        : null;
      return {
        title: document.querySelector('#chartTitle').textContent,
        zone: chart.getTimeZone(),
        markers,
        markerLabels: chart.getSignalMarkers().map(marker => marker.label),
        generated,
        axisDate: window.tradeCanvasAxisFormat?.(chart.getData().at(-1).time, 'day') ?? '',
        axisTime: window.tradeCanvasAxisFormat?.(chart.getData().at(-1).time, 'time') ?? ''
      };
    }, { interval: scenario.interval });
    assert.match(strategyView.title, new RegExp(scenario.interval));
    assert.equal(strategyView.zone, 'Europe/Prague');
    assert.deepEqual(strategyView.markers, ['long', 'short', 'neutral'], 'signal markers for ' + scenario.id + ': ' + JSON.stringify(strategyView));
    assert.ok(strategyView.markerLabels.every(label => /^(LONG|EXIT|HOLD)\s/.test(label)), JSON.stringify(strategyView));
    assert.ok(!strategyView.markerLabels.some(label => label.includes(' · ')), JSON.stringify(strategyView));
    if (scenario.id === 'swing') assert.match(strategyView.axisDate, /^\d{2}\.\d{2}\.\d{4}$/);
    else {
      assert.match(strategyView.axisDate, /^\d{2}\.\d{2}$/);
      assert.match(strategyView.axisTime, /^\d{2}:\d{2}$/);
    }

    await page.locator('[data-chart-interval="1h"]').click();
    await page.waitForFunction(() => document.querySelector('#chartTitle')?.textContent.includes('1h'), null, { timeout: 30000 });
    assert.equal(await page.evaluate(() => window.tradeCanvasMirrorChart.getSignalMarkers().length), 0);
    await page.locator('button[aria-controls="strategyChoicePanel"]').click();
    await page.waitForFunction(() => !document.querySelector('#strategyChoicePanel')?.hidden, null, { timeout: 5000 });
    await page.locator('[data-strategy-select="' + scenario.id + '"]').click();
    await page.waitForFunction(({ name, interval }) => {
      const chart = window.tradeCanvasMirrorChart;
      return chart && document.querySelector('#chartTitle')?.textContent.includes(name) &&
        document.querySelector('#chartTitle')?.textContent.includes(interval);
    }, { name: scenario.name, interval: scenario.interval }, { timeout: 30000 });

    await page.evaluate(() => {
      const rows = document.querySelector('#rows');
      const row = document.createElement('tr');
      row.dataset.s = 'ETH';
      row.innerHTML = '<td>ETH</td>';
      rows.appendChild(row);
      row.click();
    });
    await page.waitForFunction(({ name, interval }) => {
      const title = document.querySelector('#chartTitle')?.textContent || '';
      return title.includes('ETH/USDT') && title.includes(name) && title.includes(interval);
    }, { name: scenario.name, interval: scenario.interval }, { timeout: 30000 });
    assert.equal(await page.evaluate(() => window.tradeCanvasMirrorChart.getSignalMarkers().length), 3);
  }
  assert.deepEqual(pageErrors, []);
  console.log('TradeCanvas layout smoke passed: 390x844 and 1440px; default 60 candles; Europe/Prague Ukrainian time labels for 4h, 1d and 30m; visible volume band; faint grid; compact signal labels; six independent bottom indicator panes; history scroll and strategy timeframe gate.');
} finally {
  await browser.close();
  await new Promise(resolveClose => server.close(resolveClose));
}
