// Both chart engines are bundled locally for the static GitHub Pages site.
// Lightweight Charts remains the active renderer until the TradeCanvas migration
// and signal parity checks are complete.
import * as LightweightCharts from 'lightweight-charts';
import { ChartWidget } from '@tradecanvas/chart/widget';
import { IndicatorBase, IndicatorValueMap } from '@tradecanvas/chart';

class CryptoScannerKDJ extends IndicatorBase {
  descriptor = {
    id: 'cspKdj',
    name: 'KDJ (9, 3, 3)',
    shortName: 'KDJ',
    placement: 'panel',
    defaultConfig: {},
    plots: [
      { key: 'k', title: 'K', color: 0 },
      { key: 'd', title: 'D', color: 1 },
      { key: 'j', title: 'J', color: 2 }
    ],
    levels: [20, 80],
    defaultStyle: {
      colors: ['#42e5f5', '#7ea8ff', '#f4bd63'],
      lineWidths: [1.8, 1.8, 1.8]
    }
  };

  calculate(data) {
    const values = new IndicatorValueMap();
    let k = 50;
    let d = 50;
    const series = data.map((bar, index) => {
      if (index < 8) return null;
      const window = data.slice(index - 8, index + 1);
      const high = Math.max(...window.map(item => item.high));
      const low = Math.min(...window.map(item => item.low));
      const rsv = high === low ? 50 : ((bar.close - low) / (high - low)) * 100;
      k = (2 * k + rsv) / 3;
      d = (2 * d + k) / 3;
      const point = { k, d, j: 3 * k - 2 * d };
      values.set(bar.time, point);
      return point;
    });
    return { values, series };
  }
}

if (typeof window !== 'undefined') {
  window.LightweightCharts = LightweightCharts;
}

function registerKDJ(chart) {
  chart.registerIndicator(new CryptoScannerKDJ());
}

export { ChartWidget, registerKDJ };
