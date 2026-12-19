import base64
import gzip
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
FIXTURE = json.loads(gzip.decompress(base64.b64decode(
    (ROOT / "tests/fixtures/arrows-real-data-fixture.json.gz.b64").read_text(encoding="ascii")
)))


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
            elif char == "\\":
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


class Task067StrategyArrowVisibilityTests(unittest.TestCase):
    def test_medium_term_4h_and_scalping_30m_have_real_markers(self):
        builder = js_function(HTML, "buildStrategySignalMarkers")
        matcher = js_function(HTML, "strategySignalTimeframeMatches")
        script = r'''const fs=require('fs');
const zlib=require('zlib');
const fixture=JSON.parse(zlib.gunzipSync(Buffer.from(fs.readFileSync(process.argv[1],'utf8'),'base64')).toString('utf8'));
const [buildSource,matchSource]=fs.readFileSync(0,'utf8').split('MATCHER_SEPARATOR_067');
const matcher=new Function('return ('+matchSource+')')();
const factory=new Function('state','fmtPrice','strategySignalTimeframeMatches','return ('+buildSource+')');
const end=Math.floor(Date.parse(fixture.snapshot.generatedAt)/1000);
const configs=[
 {key:'strategyA',id:'classic_4h',coin:'BTC',interval:'4h',seconds:14400,bars:1000},
 {key:'swing',id:'swing',coin:'ETH',interval:'1d',seconds:86400,bars:1000},
 {key:'scalping',id:'scalping',coin:'BTC',interval:'30m',seconds:1800,bars:3600}
];
const result={};
for(const c of configs){
 const state={activeStrategyId:c.id,strategyA:fixture.strategies.strategyA,swing:fixture.strategies.swing,scalping:fixture.strategies.scalping,chartSignalDetails:[]};
 const candles=[];const first=Math.floor(end/c.seconds)*c.seconds-c.bars*c.seconds;
 for(let t=first;t<end;t+=c.seconds)candles.push({time:t,close:90000});
 const build=factory(state,()=> 'price',matcher);
 const markers=build(c.coin,candles,c.interval);
 if(!markers.length)throw Error(c.key+'/'+c.coin+' has no real-data markers on '+c.interval);
 const wrong=build(c.coin,candles,'2h');
 if(wrong.length)throw Error(c.key+' leaked '+wrong.length+' markers to 2h');
 result[c.key]={count:markers.length,interval:c.interval,latest:markers[markers.length-1].time};
}
const scalp=fixture.strategies.scalping.states.BTC;
const shortState={activeStrategyId:'scalping',strategyA:fixture.strategies.strategyA,swing:fixture.strategies.swing,scalping:fixture.strategies.scalping,chartSignalDetails:[]};
const shortCandles=[];const shortFirst=Math.floor(end/1800)*1800-1000*1800;
for(let t=shortFirst;t<end;t+=1800)shortCandles.push({time:t,close:90000});
const shortMarkers=factory(shortState,()=> 'price',matcher)('BTC',shortCandles,'30m');
if(shortMarkers.length!==0)throw Error('Baseline 1,000-bar Scalping window should not contain the old BTC signals');
console.log(JSON.stringify({result,scalpingFirst1000:shortMarkers.length}));
'''
        result = subprocess.run(
            ["node", "-e", script, str(ROOT / "tests/fixtures/arrows-real-data-fixture.json.gz.b64")],
            input=builder + "MATCHER_SEPARATOR_067" + matcher,
            text=True,
            capture_output=True,
            check=True,
        )
        output = json.loads(result.stdout)
        self.assertGreater(output["result"]["strategyA"]["count"], 0)
        self.assertGreater(output["result"]["swing"]["count"], 0)
        self.assertGreater(output["result"]["scalping"]["count"], 0)
        self.assertEqual(output["scalpingFirst1000"], 0)

    def test_signal_markers_are_directly_visible_without_a_mobile_jump_hint(self):
        for stale in ("chartSignalHint", "chartSignalJump", "jumpToLatestChartSignal", "syncChartSignalHint", "Показати стрілку"):
            self.assertNotIn(stale, HTML)

    def test_scalping_initial_history_expands_without_changing_strategy_rules(self):
        history = js_function(HTML, "fetchBinanceChartHistory")
        self.assertIn("const initialBars=state.activeStrategyId==='scalping'&&interval==='30m'?240:1000", history)
        self.assertIn("const requestLimit=Math.min(1000,initialBars+1)", history)
        self.assertIn(".slice(-initialBars)", history)
        self.assertIn("Older signal candles load in the background", history)
        batch = js_function(HTML, "fetchSignalHistoryBackfillBatch")
        self.assertIn("page<6", batch)
        self.assertIn("Promise.all(urls.map", batch)
        self.assertIn("state.chartHistoryStartMs=historyStartMs", history)
        self.assertIn("state.activeStrategyId!=='scalping'", js_function(HTML, "rebuildActiveChartMarkers"))
        self.assertIn("fetchOlderBinanceChartHistory", HTML)

    def test_phone_chart_layout_positions_latest_candles(self):
        medium = js_function(HTML, "loadCandlestickChart")
        scalping = js_function(HTML, "loadScalpingCandlestickChart")
        self.assertIn("positionLatestCandleCenter()", medium)
        self.assertIn("fitPriceChart(pc,el,candles,50,360)", scalping)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_only_native_strategy_timeframes_show_arrows_and_swing_is_preserved(self):
        matcher = js_function(HTML, "strategySignalTimeframeMatches")
        self.assertIn("classic_4h:'4h'", matcher)
        self.assertIn("swing:'1d'", matcher)
        self.assertIn("scalping:'30m'", matcher)
        apply = js_function(HTML, "applyChartMarkers")
        self.assertIn("setMarkers(showSignals&&timeframeMatches?", apply)
        self.assertIn("if(!timeframeMatches){state.chartSignalMarkers=[];state.chartSignalDetails=[];}", apply)

    def test_one_inline_script_and_no_strategy_engine_or_workflow_changes(self):
        tags = re.findall(r"<script\b([^>]*)>", HTML, re.I)
        self.assertEqual(sum(not re.search(r"\bsrc=", tag, re.I) for tag in tags), 1)
        self.assertIn("state.strategyA=data.strategyA||null", HTML)
        self.assertIn("state.swing=data.swing||null", HTML)
        self.assertIn("state.scalping=data.scalping||null", HTML)


if __name__ == "__main__":
    unittest.main()
