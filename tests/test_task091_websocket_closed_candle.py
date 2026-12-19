from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def js_function(source, name):
    start = source.index(f"function {name}(")
    opening = source.index("{", start)
    depth = 0
    quote = None
    escaped = False
    for index in range(opening, len(source)):
        char = source[index]
        if quote:
            if escaped:
                escaped = False
            elif char == chr(92):
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"', "`"):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task091WebSocketClosedCandleTests(unittest.TestCase):
    def test_websocket_ignores_finalized_and_out_of_order_klines(self):
        websocket = js_function(HTML, "connectChartKline")
        self.assertIn("if(k.x===true)return;", websocket)
        self.assertIn("if(lastRaw&&Number(k.t)<Number(lastRaw[0]))return;", websocket)

        script = r"""
const fs = require('fs');
const source = fs.readFileSync(0, 'utf8');
const state = {
  chartKlineSocket: null, chartRequest: 7, chartCoin: 'BTC',
  chartLoadedInterval: '1m',
  chartRaw: [[1000,'10','12','9','11','5',60999,'55','3','2','22','0']],
  chartCandles: [{time:1,open:10,high:12,low:9,close:11}],
  candleMeta: new Map(), selectedCandleTime: null,
  candleSeries: { updates: [], update(value) { this.updates.push(value); } },
  volumeSeries: { updates: [], update(value) { this.updates.push(value); } }
};
let socket;
class MockWebSocket { constructor(url) { this.url=url; socket=this; } close() {} }
const context = {
  state, WebSocket: MockWebSocket,
  binanceSpotSymbolForCoin: coin => coin+'USDT',
  $: () => null,
  refreshChartTimeAnchors: () => {},
  refreshLiveChartIndicators: () => {},
  showCandleInfo: () => {},
  window: {}
};
const connect = new Function('state','WebSocket','binanceSpotSymbolForCoin','$',
  'refreshChartTimeAnchors','refreshLiveChartIndicators','showCandleInfo','window',
  'return ('+source+')')(
    context.state, context.WebSocket, context.binanceSpotSymbolForCoin,
    context.$, context.refreshChartTimeAnchors, context.refreshLiveChartIndicators,
    context.showCandleInfo, context.window
  );
connect('BTC','1m',7);
const send = k => socket.onmessage({data:JSON.stringify({k})});
const base = {t:1000,T:60999,o:'10',h:'12',l:'9',c:'11',v:'5',q:'55',n:3,V:'2',Q:'22'};
send({...base,x:true,c:'99',h:'99'});
if(state.chartRaw.length!==1 || state.chartRaw[0][4]!=='11' ||
   state.chartCandles[0].close!==11 || state.candleSeries.updates.length!==0) {
  throw Error('finalized kline mutated the closed candle');
}
send({...base,x:false,c:'11.5',h:'13'});
if(state.chartRaw[0][4]!=='11.5' || state.chartCandles[0].close!==11.5 ||
   state.candleSeries.updates.length!==1) {
  throw Error('open kline did not update the current candle');
}
send({...base,t:0,x:false,c:'77'});
if(state.chartRaw.length!==1 || state.chartRaw[0][4]!=='11.5') {
  throw Error('out-of-order older kline changed chart history');
}
send({...base,t:61000,T:120999,x:false,c:'12',h:'14'});
if(state.chartRaw.length!==2 || state.chartRaw[1][0]!==61000 ||
   state.chartCandles.length!==2 || state.chartCandles[1].close!==12) {
  throw Error('new current open candle was not appended');
}
console.log('closed, open, stale and next-candle WebSocket cases verified');
"""
        result = subprocess.run(
            ["node", "-e", script], input=websocket, text=True,
            capture_output=True, check=True
        )
        self.assertIn("closed, open, stale and next-candle WebSocket cases verified", result.stdout)

    def test_binance_websocket_symbol_and_chart_request_guards_remain(self):
        websocket = js_function(HTML, "connectChartKline")
        self.assertIn("binanceSpotSymbolForCoin(coin).toLowerCase()", websocket)
        self.assertIn("request!==state.chartRequest", websocket)
        self.assertIn("coin!==state.chartCoin", websocket)
        self.assertIn("interval!==state.chartLoadedInterval", websocket)


if __name__ == "__main__":
    unittest.main()
