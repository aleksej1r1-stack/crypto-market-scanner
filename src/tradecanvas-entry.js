// Both chart engines are bundled locally for the static GitHub Pages site.
// Lightweight Charts remains the active renderer until the TradeCanvas migration
// and signal parity checks are complete.
import * as LightweightCharts from 'lightweight-charts';
import { ChartWidget } from '@tradecanvas/chart/widget';

if (typeof window !== 'undefined') {
  window.LightweightCharts = LightweightCharts;
}

export { ChartWidget };
