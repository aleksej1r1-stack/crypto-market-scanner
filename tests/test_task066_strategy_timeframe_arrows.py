import base64
import gzip
import json
from pathlib import Path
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
            elif char == "\\\\":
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


class Task066StrategyTimeframeArrowTests(unittest.TestCase):
    def test_strategy_timeframe_map_is_exact(self):
        matcher = js_function(HTML, "strategySignalTimeframeMatches")
        self.assertIn("classic_4h:'4h'", HTML)
        self.assertIn("swing:'1d'", HTML)
        self.assertIn("scalping:'30m'", HTML)
        self.assertIn("strategyIntervals[strategyId]===interval", matcher)

    def test_real_signals_show_on_native_timeframe_and_never_on_2h(self):
        builder = js_function(HTML, "buildStrategySignalMarkers")
        matcher = js_function(HTML, "strategySignalTimeframeMatches")
        script = r'''const fs=require('fs');
const zlib=require('zlib');
const fixture=JSON.parse(zlib.gunzipSync(Buffer.from(fs.readFileSync(process.argv[1],'utf8'),'base64')).toString('utf8'));
const [buildSource,matchSource]=fs.readFileSync(0,'utf8').split('MATCHER_SEPARATOR_066');
const matcher=new Function('return ('+matchSource+')')();
const builderFactory=new Function('state','fmtPrice','strategySignalTimeframeMatches','return ('+buildSource+')');
const configs={strategyA:['classic_4h','4h',14400,30],swing:['swing','1d',86400,30],scalping:['scalping','30m',1800,6]};
for(const [key,[id,interval,seconds,expected]] of Object.entries(configs)){
 const states=fixture.strategies[key].states;
 const state={activeStrategyId:id,strategyA:fixture.strategies.strategyA,swing:fixture.strategies.swing,scalping:fixture.strategies.scalping,chartSignalDetails:[]};
 const build=builderFactory(state,()=> 'price',matcher);
 let total=0;
 for(const [symbol,item] of Object.entries(states)){
  const opens=[...new Set(item.signal_history.map(e=>Math.floor(Date.parse(e.time)/1000/seconds)*seconds))].sort((a,b)=>a-b);
  const candles=opens.map(time=>({time,close:1}));
  total+=build(symbol,candles,interval).length;
  for(const otherInterval of ['1m','15m','1h','2h','4h','6h','1d','1w'])if(otherInterval!==interval&&build(symbol,candles,otherInterval).length!==0)throw Error(key+'/'+symbol+' leaked arrows to '+otherInterval);
 }
 if(total!==expected)throw Error(key+': expected '+expected+' native markers, got '+total);
 console.log(key+': native '+interval+'='+total+', non-native intervals=0');
}'''
        result = subprocess.run(
            ["node", "-e", script,
             str(ROOT / "tests/fixtures/arrows-real-data-fixture.json.gz.b64")],
            input=builder + "MATCHER_SEPARATOR_066" + matcher,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertIn("strategyA: native 4h=30, non-native intervals=0", result.stdout)
        self.assertIn("swing: native 1d=30, non-native intervals=0", result.stdout)
        self.assertIn("scalping: native 30m=6, non-native intervals=0", result.stdout)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_marker_application_also_blocks_stale_or_cached_wrong_interval_markers(self):
        apply = js_function(HTML, "applyChartMarkers")
        self.assertIn("state.chartLoadedInterval||state.chartInterval", apply)
        self.assertIn("strategySignalTimeframeMatches(state.activeStrategyId,interval)", apply)
        self.assertIn("if(!timeframeMatches){state.chartSignalMarkers=[];state.chartSignalDetails=[];}", apply)
        self.assertIn("setMarkers(showSignals&&timeframeMatches?", apply)

    def test_strategy_engines_and_data_contract_are_not_modified(self):
        self.assertIn("state.strategyA=data.strategyA||null", HTML)
        self.assertIn("state.swing=data.swing||null", HTML)
        self.assertIn("state.scalping=data.scalping||null", HTML)
        self.assertEqual(HTML.count("state.chartSignalMarkers=buildStrategySignalMarkers(coin,candles,interval)"), 3)

    def test_one_inline_script_and_history_loading_are_preserved(self):
        import re
        tags = re.findall(r"<script\b([^>]*)>", HTML, re.I)
        self.assertEqual(sum(not re.search(r"\bsrc=", tag, re.I) for tag in tags), 1)
        self.assertIn("attachChartHistoryLoader", HTML)
        self.assertIn("loadOlderChartHistory", HTML)


if __name__ == "__main__":
    unittest.main()
