import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  await page.setContent('<!doctype html><html><body style="margin:0;background:#05070c"><div id="chart" style="width:1100px;height:620px"></div></body></html>');
  await page.addScriptTag({ path: 'dist/tradecanvas.bundle.js' });
  const setup = await page.evaluate(async () => {
    const host = document.querySelector('#chart');
    const widget = new window.TradeCanvasBundle.ChartWidget(host, {
      symbol: 'BTCUSDT',
      timeframe: '4h',
      theme: 'dark',
      chartOptions: { pageScroll: false },
      features: {
        'toolbar.symbol': false,
        'toolbar.symbolInfo': false,
        'toolbar.timeframes': false,
        'toolbar.timeframeMenu': false
      }
    });
    const chart = widget.getChart();
    chart.setTimeZone('Europe/Prague');
    const base = Date.UTC(2026, 11, 19, 0, 0, 0);
    const bars = Array.from({ length: 80 }, (_, i) => ({
      time: base + i * 4 * 60 * 60 * 1000,
      open: 90000 + i * 100,
      high: 90200 + i * 100,
      low: 89900 + i * 100,
      close: 90100 + i * 100,
      volume: 12 + i
    }));
    widget.setData(bars);
    chart.setDataTimeframe('4h');
    const signal = {
      id: 'smoke-long',
      time: bars[2].time,
      price: bars[2].close,
      direction: 'long',
      confidence: 1,
      source: 'browser-smoke'
    };
    chart.setSignalMarkerStyle({longColor:'#32e0a1',shortColor:'#ff647f',neutralColor:'#79adff',arrowSize:12,showLabel:true,showConfidence:false});
    chart.setSignalMarkers([signal,{id:'smoke-exit',time:bars[3].time,price:bars[3].close,direction:'short',confidence:1,source:'browser-smoke'},{id:'smoke-hold',time:bars[4].time,price:bars[4].close,direction:'neutral',confidence:1,source:'browser-smoke'}]);
    const probe = { chart, widget, bars, base, beforeWheel: null, rangeEvents: 0 };
    chart.on('visibleRangeChange', () => { probe.rangeEvents++; });
    chart.fitContent();
    chart.setPageScroll(false);
    await new Promise(resolve => setTimeout(resolve, 150));
    chart.setVisibleRange(bars[10].time, bars[50].time);
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    probe.beforeWheel = chart.getVisibleTimeRange();
    probe.wheelCleanup = window.TradeCanvasBundle.attachSmoothWheelZoom(host, chart);
    window.__tradeCanvasWheelProbe = probe;
    return { ready: true };
  });
  assert.equal(setup.ready, true);
  const plotCanvas = page.locator('#chart canvas').first();
  const plotBounds = await plotCanvas.boundingBox();
  assert.ok(plotBounds && plotBounds.width > 0 && plotBounds.height > 0, 'TradeCanvas plot canvas must be rendered');
  const wheelTarget = await page.evaluate(({ x, y }) => { const el = document.elementFromPoint(x, y); window.__wheelObserved = 0; window.__wheelPrevented = 0; document.addEventListener('wheel', event => { window.__wheelObserved++; if (event.defaultPrevented) window.__wheelPrevented++; }, true); return { tag: el?.tagName, id: el?.id, className: el?.className?.toString?.(), inHost: !!el && document.querySelector('#chart').contains(el) }; }, { x: plotBounds.x + plotBounds.width / 2, y: plotBounds.y + plotBounds.height / 2 });
  await page.mouse.move(plotBounds.x + plotBounds.width / 2, plotBounds.y + plotBounds.height / 2);
  for (let tick = 0; tick < 12; tick++) await page.mouse.wheel(0, -120);
  await page.waitForTimeout(500);
  await page.evaluate(() => { window.__tradeCanvasWheelProbe.afterWheelIn = window.__tradeCanvasWheelProbe.chart.getVisibleTimeRange(); window.__tradeCanvasWheelProbe.wheelObserved = window.__wheelObserved; window.__tradeCanvasWheelProbe.wheelPrevented = window.__wheelPrevented; window.__tradeCanvasWheelProbe.viewportDebug = { rect: window.__tradeCanvasWheelProbe.chart.viewport?.getState?.().chartRect, barWidth: window.__tradeCanvasWheelProbe.chart.viewport?.getState?.().barWidth, visibleRange: window.__tradeCanvasWheelProbe.chart.viewport?.getState?.().visibleRange }; });
  for (let tick = 0; tick < 12; tick++) await page.mouse.wheel(0, 120);
  await page.waitForTimeout(500);
  const result = await page.evaluate(async () => {
    const probe = window.__tradeCanvasWheelProbe;
    const { chart, widget, bars, base, beforeWheel } = probe;
    const host = document.querySelector('#chart');
    const afterWheel = probe.afterWheelIn;
    const afterWheelOut = chart.getVisibleTimeRange();
    const wheelZoomedIn = !!beforeWheel && !!afterWheel && (afterWheel.to - afterWheel.from) < (beforeWheel.to - beforeWheel.from);
    const wheelZoomedOut = !!afterWheel && !!afterWheelOut && (afterWheelOut.to - afterWheelOut.from) > (afterWheel.to - afterWheel.from);
    chart.prependBars([{
      time: base - 4 * 60 * 60 * 1000,
      open: 89900, high: 90100, low: 89800, close: 90000, volume: 11
    }]);
    chart.updateLastBar({ ...bars[79], close: bars[79].close + 25 });
    chart.appendBar({
      time: base + 80 * 4 * 60 * 60 * 1000,
      open: 90500, high: 90700, low: 90400, close: 90600, volume: 18
    });
    window.TradeCanvasBundle.registerKDJ(chart);
    const indicatorIds = ['rsi', 'macd', 'obv', 'stochrsi', 'cci'].map(id => chart.addIndicator(id));
    indicatorIds.push(chart.addIndicator('cspKdj'));
    if (indicatorIds.some(id => !id)) throw new Error('TradeCanvas failed to add one of the six requested indicators');
    for (const id of indicatorIds) chart.removeIndicator(id);
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    const data = chart.getData();
    const markers = chart.getSignalMarkers();
    const output = {
      timeZone: chart.getTimeZone(),
      data,
      markers,
      indicatorIds,
      hasSettingsButton: !!host.querySelector('[data-tcw-part~="toolbar.settings"]'),
      hasIndicatorsButton: !!host.querySelector('[data-tcw-part~="toolbar.indicators"]'),
      rangeEvents: probe.rangeEvents,
      wheelZoomedIn,
      wheelRangeBefore: beforeWheel,
      wheelRangeAfter: afterWheel,
      wheelRangeAfterZoomOut: afterWheelOut,
      wheelZoomedOut,
      wheelObserved: probe.wheelObserved,
      wheelPrevented: probe.wheelPrevented,
      viewportDebug: probe.viewportDebug,
      hostChildren: host.childElementCount,
      hostHeight: host.getBoundingClientRect().height
    };
    probe.wheelCleanup();
    widget.destroy();
    return output;
  });
  assert.equal(result.timeZone, 'Europe/Prague');
  assert.equal(result.data.length, 82);
  for (let i = 0; i < 5; i++) {
    for (const key of ['time', 'open', 'high', 'low', 'close', 'volume']) {
      let expected = [
        Date.UTC(2026, 11, 19, 0, 0, 0) + i * 4 * 60 * 60 * 1000,
        90000 + i * 100, 90200 + i * 100, 89900 + i * 100, 90100 + i * 100, 12 + i
      ][['time', 'open', 'high', 'low', 'close', 'volume'].indexOf(key)];
      if (i === 4 && key === 'close') expected += 0;
      assert.equal(Number(result.data[i + 1][key]), Number(expected), `bar ${i} ${key}`);
    }
  }
  assert.equal(result.markers.length, 3);
  assert.equal(result.markers[0].time, result.data[3].time);
  assert.equal(result.indicatorIds.length, 6);
  assert.equal(result.data.length, 82);
  assert.equal(result.data[0].time, Date.UTC(2026, 11, 18, 20, 0, 0));
  assert.equal(result.data.at(-2).close, 90100 + 79 * 100 + 25);
  assert.equal(result.data.at(-1).close, 90600);
  assert.ok(result.rangeEvents > 0);
  assert.ok(result.wheelObserved > 0, `Chromium should dispatch real wheel input to the chart; target=${JSON.stringify(wheelTarget)}`);
  assert.ok(result.wheelPrevented > 0, `TradeCanvas smooth zoom handler should consume the chart wheel event; target=${JSON.stringify(wheelTarget)}`);
  assert.equal(result.wheelZoomedIn, true, `desktop mouse wheel should zoom in; target=${JSON.stringify(wheelTarget)} before=${JSON.stringify(result.wheelRangeBefore)} after=${JSON.stringify(result.wheelRangeAfter)} viewport=${JSON.stringify(result.viewportDebug)}`);
  assert.equal(result.wheelZoomedOut, true, `desktop mouse wheel should zoom out; afterIn=${JSON.stringify(result.wheelRangeAfter)} afterOut=${JSON.stringify(result.wheelRangeAfterZoomOut)}`);
  assert.equal(result.hasSettingsButton, true);
  assert.equal(result.hasIndicatorsButton, true);
  assert.ok(result.hostChildren > 0 && result.hostHeight > 0);
  assert.deepEqual(pageErrors, []);
  const mobile = await browser.newPage({
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
    deviceScaleFactor: 1
  });
  const mobileErrors = [];
  mobile.on('pageerror', error => mobileErrors.push(error.message));
  await mobile.setContent('<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"></head><body style="margin:0;min-height:2200px;background:#05070c"><div style="height:180px"></div><div id="chart" style="width:390px;height:560px"></div><div style="height:1200px"></div></body></html>');
  await mobile.addScriptTag({ path: 'dist/tradecanvas.bundle.js' });
  const mobileSetup = await mobile.evaluate(async () => {
    const host = document.querySelector('#chart');
    const widget = new window.TradeCanvasBundle.ChartWidget(host, {
      symbol: 'BTCUSDT', timeframe: '4h', theme: 'dark',
      chartOptions: { pageScroll: true },
      features: { 'toolbar.symbol': false, 'toolbar.symbolInfo': false, 'toolbar.timeframes': false, 'toolbar.timeframeMenu': false }
    });
    const chart = widget.getChart();
    const base = Date.UTC(2026, 11, 1);
    const bars = Array.from({ length: 120 }, (_, i) => ({
      time: base + i * 4 * 60 * 60 * 1000,
      open: 90000 + i * 100, high: 90200 + i * 100,
      low: 89900 + i * 100, close: 90100 + i * 100, volume: 12 + i
    }));
    widget.setData(bars);
    chart.setDataTimeframe('4h');
    chart.fitContent();
    await new Promise(resolve => setTimeout(resolve, 150));
    chart.setVisibleRange(bars[30].time, bars[70].time);
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    window.__mobileTradeCanvas = { widget, chart, bars };
    return {
      pageScroll: chart.getPageScroll(),
      range: chart.getVisibleTimeRange(),
      chartRect: chart.viewport.getState().chartRect,
      features: chart.getFeatures(),
      touchAction: getComputedStyle(host.querySelector('.tcw-chart-container')).touchAction
    };
  });
  assert.equal(mobileSetup.pageScroll, true, '390x844 touch profile must enable TradeCanvas pageScroll');
  assert.equal(mobileSetup.features.panning, true, 'TradeCanvas horizontal panning must remain enabled');
  assert.equal(mobileSetup.touchAction, 'pan-y', 'TradeCanvas must expose only vertical browser panning on the touch surface');
  const mobileCdp = await mobile.context().newCDPSession(mobile);
  const dispatchTouch = (type, touchPoints) => mobileCdp.send('Input.dispatchTouchEvent', { type, touchPoints });
  const dispatchChartTouch = (type, points) => mobile.evaluate(({ type, points }) => {
    const target = document.querySelector('#chart .tcw-chart-container');
    const touches = points.map(point => ({ identifier: point.id, clientX: point.x, clientY: point.y, target }));
    const event = new Event(type, { bubbles: true, cancelable: true });
    Object.defineProperty(event, 'touches', { value: touches });
    Object.defineProperty(event, 'changedTouches', { value: touches });
    target.dispatchEvent(event);
    return { prevented: event.defaultPrevented, targetClass: target.className };
  }, { type, points });
  const mobileCanvas = mobile.locator('#chart canvas').first();
  const mobileCanvasBounds = await mobileCanvas.boundingBox();
  assert.ok(mobileCanvasBounds && mobileCanvasBounds.width > 0 && mobileCanvasBounds.height > 0, 'mobile TradeCanvas canvas must render at 390x844');
  const interactionSurface = mobile.locator('#chart .tcw-chart-container');
  const interactionBounds = await interactionSurface.boundingBox();
  const chartRect = mobileSetup.chartRect;
  const verticalX = interactionBounds.x + chartRect.x + chartRect.width / 2;
  const verticalY = interactionBounds.y + chartRect.y + chartRect.height * 0.65;
  const beforeVertical = await mobile.evaluate(() => ({ scrollY: window.scrollY, range: window.__mobileTradeCanvas.chart.getVisibleTimeRange() }));
  await dispatchTouch('touchStart', [{ id: 1, x: verticalX, y: verticalY, radiusX: 8, radiusY: 8, force: 1 }]);
  await dispatchTouch('touchMove', [{ id: 1, x: verticalX, y: verticalY - 45, radiusX: 8, radiusY: 8, force: 1 }]);
  await dispatchTouch('touchMove', [{ id: 1, x: verticalX, y: verticalY - 105, radiusX: 8, radiusY: 8, force: 1 }]);
  await dispatchTouch('touchEnd', []);
  await mobile.waitForTimeout(120);
  const afterVertical = await mobile.evaluate(() => ({ scrollY: window.scrollY, range: window.__mobileTradeCanvas.chart.getVisibleTimeRange() }));
  assert.ok(afterVertical.scrollY > beforeVertical.scrollY + 25, `one-finger vertical drag must scroll the page: before=${beforeVertical.scrollY}, after=${afterVertical.scrollY}`);
  assert.deepEqual(afterVertical.range, beforeVertical.range, 'vertical page scroll must not move chart history or price scale');

  await mobile.waitForTimeout(500); // let the native vertical-scroll fling settle before the next gesture
  await mobile.evaluate(() => window.scrollTo(0, 0));
  await mobile.waitForTimeout(100);
  const horizontalBounds = await interactionSurface.boundingBox();
  const horizontalY = horizontalBounds.y + chartRect.y + chartRect.height * 0.5;
  const horizontalStart = horizontalBounds.x + chartRect.x + chartRect.width * 0.75;
  const horizontalEnd = horizontalBounds.x + chartRect.x + chartRect.width * 0.25;
  const beforeHorizontal = await mobile.evaluate(() => ({ scrollY: window.scrollY, range: window.__mobileTradeCanvas.chart.getVisibleTimeRange() }));
  await dispatchChartTouch('touchstart', [{ id: 2, x: horizontalStart, y: horizontalY }]);
  await dispatchChartTouch('touchmove', [{ id: 2, x: horizontalStart - 45, y: horizontalY }]);
  await dispatchChartTouch('touchmove', [{ id: 2, x: horizontalEnd, y: horizontalY }]);
  await dispatchChartTouch('touchend', []);
  await mobile.waitForTimeout(120);
  const afterHorizontal = await mobile.evaluate(() => ({ scrollY: window.scrollY, range: window.__mobileTradeCanvas.chart.getVisibleTimeRange() }));
  assert.equal(afterHorizontal.scrollY, beforeHorizontal.scrollY, 'horizontal chart drag must not scroll the page vertically');
  assert.notDeepEqual(afterHorizontal.range, beforeHorizontal.range, 'horizontal drag must pan chart history');

  const pinchBounds = await interactionSurface.boundingBox();
  const pinchX = pinchBounds.x + chartRect.x + chartRect.width / 2;
  const pinchY = pinchBounds.y + chartRect.y + chartRect.height * 0.5;
  const beforePinch = await mobile.evaluate(() => ({ scrollY: window.scrollY, range: window.__mobileTradeCanvas.chart.getVisibleTimeRange() }));
  await dispatchChartTouch('touchstart', [
    { id: 3, x: pinchX - 28, y: pinchY },
    { id: 4, x: pinchX + 28, y: pinchY }
  ]);
  await dispatchChartTouch('touchmove', [
    { id: 3, x: pinchX - 48, y: pinchY },
    { id: 4, x: pinchX + 48, y: pinchY }
  ]);
  await dispatchChartTouch('touchmove', [
    { id: 3, x: pinchX - 68, y: pinchY },
    { id: 4, x: pinchX + 68, y: pinchY }
  ]);
  await dispatchChartTouch('touchend', []);
  await mobile.waitForTimeout(120);
  const afterPinch = await mobile.evaluate(() => ({ scrollY: window.scrollY, range: window.__mobileTradeCanvas.chart.getVisibleTimeRange() }));
  const beforePinchSpan = beforePinch.range.to - beforePinch.range.from;
  const afterPinchSpan = afterPinch.range.to - afterPinch.range.from;
  assert.ok(afterPinchSpan < beforePinchSpan, `two-finger pinch must zoom the chart: before=${beforePinchSpan}, after=${afterPinchSpan}`);
  assert.equal(afterPinch.scrollY, beforePinch.scrollY, 'two-finger pinch must not scroll the page');
  await mobile.evaluate(() => window.__mobileTradeCanvas.widget.destroy());
  assert.deepEqual(mobileErrors, []);
  await mobile.close();
  console.log('TradeCanvas Chromium smoke tests passed: desktop wheel zoom and 390x844 mobile vertical scroll, horizontal pan, and two-finger pinch.');
} finally {
  await browser.close();
}
