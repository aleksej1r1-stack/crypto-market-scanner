import ast
import re
import subprocess
import unittest
from pathlib import Path


class DashboardContractTests(unittest.TestCase):
    def test_dashboard_coin_list_matches_backend_watchlist(self):
        scanner = Path("scanner.py").read_text(encoding="utf-8")
        dashboard = Path("index.html").read_text(encoding="utf-8")

        backend_match = re.search(r"^COINS=(\[.*?\])$", scanner, re.MULTILINE)
        dashboard_match = re.search(
            r"const COINS=(\[.*?\]);", dashboard
        )
        self.assertIsNotNone(backend_match, "Backend COINS list was not found")
        self.assertIsNotNone(dashboard_match, "Dashboard COINS list was not found")

        backend_coins = ast.literal_eval(backend_match.group(1))
        dashboard_coins = ast.literal_eval(dashboard_match.group(1))

        self.assertEqual(
            dashboard_coins,
            backend_coins,
            "Dashboard and backend must expose the same ordered asset list",
        )

    def test_irys_is_removed_from_all_active_watchlists(self):
        scanner = Path("scanner.py").read_text(encoding="utf-8")
        dashboard = Path("index.html").read_text(encoding="utf-8")
        brief = Path("ai_market_brief.py").read_text(encoding="utf-8")

        self.assertNotIn('"IRYS"', scanner)
        self.assertNotIn("'IRYS'", dashboard)
        self.assertNotIn('"IRYS"', brief)
        self.assertNotIn("ws.okx.com", dashboard)

    def test_global_market_medium_change_uses_yellow_strength_color(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("strength==='СЕРЕДНЯ ЗМІНА'?'var(--yellow)'", dashboard)

    def test_log_scale_toggle_is_connected_to_price_scale(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn('data-indicator="logScale"', dashboard)
        self.assertIn("mode:enabled.logScale?1:0", dashboard)

    def test_indicator_panels_follow_visibility_toggles(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("function syncLowerIndicatorPanelVisibility()", dashboard)
        self.assertIn("macd:'macdPanel'",  dashboard)
        self.assertIn("$('adxPanel').hidden=!enabled.adx", dashboard)
        self.assertIn("show('rsi',enabled.rsi)", dashboard)
        self.assertIn("['macdHist','macdLine','macdSignal'].forEach(k=>show(k,enabled.macd))", dashboard)
        self.assertIn("['adx','diPlus','diMinus'].forEach(k=>show(k,enabled.adx))", dashboard)

    def test_chart_panels_share_time_range_and_keep_binance_right_space(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("syncChartTimeScales([pc,rc,mc,ac])", dashboard)
        self.assertIn("target.timeScale().setVisibleLogicalRange(range)", dashboard)
        self.assertIn("setBinanceCandleRange(chart,el,candles,48,360)", dashboard)
        self.assertIn("to:lastIndex+rightBars", dashboard)

    def test_live_candle_updates_price_volume_and_indicators(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("state.candleSeries?.update(candle)", dashboard)
        self.assertIn("state.volumeSeries?.update({time,value:+k.v", dashboard)
        self.assertIn("refreshLiveChartIndicators(time)", dashboard)

    def test_chart_resize_tracks_responsive_height_as_well_as_width(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("height=Math.floor(el?.getBoundingClientRect().height||el?.clientHeight||0)", dashboard)
        self.assertIn("size=width+'x'+height", dashboard)
        self.assertIn("chart.applyOptions({width,height})", dashboard)



    def test_btc_full_data_is_scored_without_relative_change_or_server_score(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        long_status = re.search(
            r"function setupStatus\(d,btc\)\{[\s\S]*?\n\}",
            dashboard,
        ).group(0)
        short_status = re.search(
            r"function shortStatus\(d,btc\)\{[\s\S]*?\n\}",
            dashboard,
        ).group(0)
        script = """
        function signalDriftLimit(){return 1;}
        function riskMetrics(){return {rr:null};}
        """ + long_status + "\n" + short_status + """
        const btc = {
          price: 100, signalPrice: 100, ma20: 95, ma50: 90,
          rsi: 60, volRatio: 1.5, atr14: 5, support: 80, resistance: 120
        };
        const long = setupStatus(btc, btc);
        const short = shortStatus(btc, btc);
        if (long.key === "unknown" || short.key === "unknown") {
          throw new Error("Complete BTC data was classified as insufficient");
        }
        const incomplete = {...btc, atr14: null};
        if (setupStatus(incomplete, incomplete).key !== "unknown") {
          throw new Error("Genuinely incomplete BTC data must remain unknown");
        }
        console.log("BTC full-data and missing-data checks passed");
        """
        subprocess.run(["node", "-e", script], check=True, capture_output=True, text=True)


    def test_market_status_is_in_first_screen_and_data_health_remains_in_footer(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        footer_start = dashboard.index(
            "const footer=document.createElement('section');footer.className='strong-system-footer'"
        )
        footer_end = dashboard.index("main.insertBefore(hero", footer_start)
        footer = dashboard[footer_start:footer_end]
        self.assertIn("[nodes.top,nodes.error,nodes.btc,nodes.traffic,nodes.context]", dashboard)
        self.assertNotIn("footer.appendChild(nodes.terminal)", footer)
        self.assertIn("footer.appendChild(nodes.health)", footer)
        self.assertNotIn("footer.appendChild(nodes.foot)", footer)
        self.assertIn(
            ".strong-system-footer .data-health{display:block;font-size:9px;",
            dashboard,
        )
        self.assertIn("color:var(--muted)", dashboard)
        self.assertNotIn("nodes.health", dashboard[dashboard.index("const definitions="):footer_start])

    def test_dashboard_has_exactly_one_inline_script_and_empty_external_script(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        scripts = re.findall(r"<script\b([^>]*)>([\s\S]*?)</script>", dashboard, re.IGNORECASE)
        inline = [(attrs, body) for attrs, body in scripts if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in scripts if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertEqual(len(external), 1)
        self.assertEqual(external[0][1].strip(), "")

    def test_strategy_signal_arrows_are_display_only_and_toggleable(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        for strategy in ("classic_4h", "swing", "scalping"):
            self.assertRegex(dashboard, strategy + r":\{[^}]*strategySignals:true")
        self.assertIn('data-indicator="strategySignals" aria-pressed="true"', dashboard)
        self.assertIn("function buildStrategySignalMarkers(coin,candles,interval)", dashboard)
        self.assertIn("item.signal_history", dashboard)
        self.assertIn("shape:'arrowUp'", dashboard)
        self.assertIn("shape:'arrowDown'", dashboard)
        self.assertIn("HOLD:{position:'aboveBar',color:'#f6c65b',shape:'arrowDown'}", dashboard)
        self.assertIn("function showChartSignalDetails(time)", dashboard)
        self.assertIn("size:1", dashboard)
        self.assertNotIn("text:side+' · '+fmtPrice(price,coin)", dashboard)
        self.assertIn("applyChartMarkers()", dashboard)
        self.assertIn("state.chartSignalMarkers=buildStrategySignalMarkers", dashboard)

    def test_signal_history_is_exported_without_changing_strategy_state_rules(self):
        strategy_a = Path("strategy_a.py").read_text(encoding="utf-8")
        swing = Path("swing_donchian.py").read_text(encoding="utf-8")
        scalping = Path("scalping_donchian.py").read_text(encoding="utf-8")
        scanner = Path("scanner.py").read_text(encoding="utf-8")
        for source in (strategy_a, swing, scalping):
            self.assertIn('"signal_history": signal_history', source)
        self.assertIn('event["time"] = datetime.fromtimestamp', scanner)

    def test_chart_mouse_wheel_zoom_is_enabled_without_wheel_scrolling(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("handleScale:{axisPressedMouseMove:true,mouseWheel:true,pinch:true}", dashboard)
        self.assertIn("handleScroll:{", dashboard)
        self.assertIn("mouseWheel:false", dashboard)



    def test_strategy_statistics_show_independent_coin_breakdowns_for_each_strategy(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertEqual(len(re.findall(r'<div class="strategy-coin-list" data-stat-by-symbol>', dashboard)), 3)
        self.assertEqual(dashboard.count('class="strategy-coin-details"'), 3)
        self.assertIn("statistics.by_symbol&&typeof statistics.by_symbol==='object'", dashboard)
        self.assertIn("item.windows?.[windowKey]", dashboard)
        self.assertIn("profitFactor(coin.profit_factor)", dashboard)
        self.assertIn("percent(coin.max_drawdown_pct)", dashboard)
        self.assertIn("money(coin.average_net_pnl_usdt)", dashboard)
        self.assertIn("coin.open_positions", dashboard)
        self.assertIn("недостатньо даних", dashboard)
        self.assertIn("Статистика за монетами", dashboard)

    def test_strategy_statistics_keep_experimental_scalping_disclaimer(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        scalping_start = dashboard.index('data-strategy-statistics="scalping"')
        note_start = dashboard.index('class="strategy-stat-note"', scalping_start)
        scalping_end = dashboard.index("</p>", note_start)
        scalping_panel = dashboard[scalping_start:scalping_end + 4]
        self.assertIn("ЕКСПЕРИМЕНТАЛЬНА", dashboard[dashboard.index('id="scalpingBoard"'):scalping_start])
        self.assertIn("Бектест", scalping_panel)
        self.assertIn("не реальна прибутковість", scalping_panel)

    def test_tradingview_logo_is_scaled_not_hidden_on_every_chart(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        style = dashboard.split("</style>", 1)[0]
        for chart_id in ("priceChart", "rsiChart", "macdChart", "adxChart"):
            self.assertIn(
                f'#{chart_id} a[href*="tradingview.com"]',
                style,
            )
        marker = "/* Keep the Lightweight Charts TradingView attribution"
        rule_start = style.index(marker)
        rule_end = style.index("/* TASK-031", rule_start)
        rule = style[rule_start:rule_end]
        self.assertIn("transform:scale(.6)", rule)
        self.assertIn("transform-origin:bottom left", rule)
        self.assertNotIn("display:none", rule)
        self.assertNotIn("visibility:hidden", rule)
        self.assertNotIn("pointer-events:none", rule)


    def test_scalping_30m_loads_small_recent_window_and_pages_history_on_scroll(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn(
            "const initialBars=state.activeStrategyId==='scalping'&&interval==='30m'?240:1000;",
            dashboard,
        )
        self.assertIn("const requestLimit=Math.min(1000,initialBars+1);", dashboard)
        self.assertIn(".slice(-initialBars)", dashboard)
        self.assertIn(
            "state.activeStrategyId==='scalping'&&interval==='30m'?250:1000",
            dashboard,
        )
        self.assertIn(
            "const pageSize=state.activeStrategyId==='scalping'&&interval==='30m'?250:1000;",
            dashboard,
        )

    def test_scalping_does_not_eagerly_backfill_all_signal_history(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn(
            "if(state.activeStrategyId!=='scalping'&&(state.chartSignalMarkers.length||earliestStrategySignalTimeMs(state.selected,state.chartLoadedInterval||state.chartInterval)!=null))ensureChartHistoryForSignals();",
            dashboard,
        )
        self.assertIn("state.chartSignalMarkers=buildStrategySignalMarkers", dashboard)
        self.assertIn("updateChartSeriesForHistory();", dashboard)



    def test_rsi_panel_toggle_is_independent_and_controls_its_series(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("const enabled=button.getAttribute('aria-pressed')!=='true'", dashboard)
        self.assertIn("const panelToggle=document.querySelector('[data-chart-panel=", dashboard)
        self.assertIn("show('rsi',enabled.rsi)", dashboard)
        self.assertIn("panel.hidden=!visible", dashboard)
        self.assertNotIn("state.activeLowerIndicator=type", dashboard)

    def test_rsi_uses_a_fixed_zero_to_one_hundred_scale_in_all_strategy_charts(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        provider = "autoscaleInfoProvider:()=>({priceRange:{minValue:0,maxValue:100}})"
        self.assertGreaterEqual(dashboard.count(provider), 2)
        self.assertGreaterEqual(dashboard.count("priceScaleId:'right'"), 2)
        self.assertGreaterEqual(dashboard.count("mode:0,borderVisible:true,ticksVisible:true,scaleMargins:{top:0,bottom:0}"), 2)

    def test_rsi_chart_realigns_to_price_chart_after_becoming_visible_and_resizing(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("function syncRsiChartToPrice()", dashboard)
        self.assertIn("price.timeScale().getVisibleLogicalRange()", dashboard)
        self.assertIn("rsi.timeScale().setVisibleLogicalRange(range)", dashboard)
        self.assertIn("if(!$('rsiPanel').hidden||!$('macdPanel').hidden", dashboard)
        self.assertIn("syncRsiChartToPrice();", dashboard)



    def test_macd_panel_toggle_is_independent_and_controls_its_series(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("const enabled=button.getAttribute('aria-pressed')!=='true'", dashboard)
        self.assertIn("const toggle=document.querySelector('[data-indicator=", dashboard)
        self.assertIn("macd:'macdPanel'", dashboard)
        self.assertIn("['macdHist','macdLine','macdSignal'].forEach(k=>show(k,enabled.macd))", dashboard)

    def test_extra_indicator_charts_follow_price_range_and_resize_independently(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("function syncExtraChartToPrice(type)", dashboard)
        self.assertIn("state.extraCharts[type]=chart", dashboard)
        self.assertIn("state.extraIndicatorSeriesByType[type]", dashboard)
        self.assertIn("Object.entries(state.extraIndicatorSeriesByType||{})", dashboard)
        self.assertIn("syncChartTimeScales([state.priceChart,chart])", dashboard)
        self.assertIn("extraCharts.'+type", dashboard)
        self.assertIn("refreshExtraIndicatorData();", dashboard)

    def test_rsi_levels_have_single_integer_axis_labels(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("priceFormat:{type:'price',precision:0,minMove:1}", dashboard)
        self.assertIn("axisLabelVisible:true}));", dashboard)
        self.assertIn("rs.applyOptions({priceFormat:{type:'price',precision:0,minMove:1}})", dashboard)
        self.assertNotIn("rs.createPriceLine({price:70,color:'rgba(255,100,124,.9)',lineWidth:1,lineStyle:2,axisLabelVisible:true,title:'70'})", dashboard)
        self.assertNotIn("rsiLine.createPriceLine({price:level,color:'rgba(145,160,184,.5)',lineWidth:1,lineStyle:2,axisLabelVisible:true,title:String(level)})", dashboard)



    def test_kdj_obv_stochrsi_and_cci_have_separate_panels(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        for indicator in ("kdj", "obv", "stochrsi", "cci"):
            self.assertIn(f'id="{indicator}Panel" class="indicator-panel" hidden', dashboard)
            self.assertIn(f'id="{indicator}Chart"', dashboard)
        self.assertIn(
            "const ids={kdj:['kdjPanel','kdjCaption','kdjChart'],obv:['obvPanel','obvCaption','obvChart'],stochrsi:['stochrsiPanel','stochrsiCaption','stochrsiChart'],cci:['cciPanel','cciCaption','cciChart']}[type]",
            dashboard,
        )
        self.assertNotIn('id="extraIndicatorPanel"', dashboard)



    def test_lower_indicator_panels_toggle_independently_and_stack(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        self.assertIn('id="rsiPanel" class="indicator-panel" hidden', dashboard)
        self.assertIn("function syncLowerIndicatorPanelVisibility()", dashboard)
        self.assertIn("const visible=toggle.getAttribute('aria-pressed')==='true'", dashboard)
        self.assertNotIn("const selected=state.activeLowerIndicator", dashboard)
        self.assertNotIn("const visible=type===selected", dashboard)
        self.assertNotIn("activeLowerIndicator", dashboard)
        self.assertIn("state.extraCharts[type]=chart", dashboard)
        self.assertIn("state.extraCharts={}", dashboard)
        for indicator in ("macd", "rsi", "kdj", "obv", "stochrsi", "cci"):
            self.assertIn(f"{indicator}:'{indicator}Panel'", dashboard)
            self.assertIn(f'data-chart-panel="{indicator}"', dashboard)

    def test_mobile_chart_touch_keeps_horizontal_chart_and_page_scroll(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("touch-action:pan-y", dashboard)
        self.assertIn("overscroll-behavior-x:contain", dashboard)
        self.assertIn("horzTouchDrag:true,vertTouchDrag:false", dashboard)
        self.assertIn("mouseWheel:false", dashboard)

    def test_all_extra_indicator_charts_join_the_shared_time_scale_group(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("chartTimeScaleCharts:[]", dashboard)
        self.assertIn("const known=state.chartTimeScaleCharts", dashboard)
        self.assertIn("state.chartTimeScaleCharts=[]", dashboard)
        self.assertIn("for(const target of known)", dashboard)




    def test_chart_indicator_palette_has_unique_colors_and_avoids_signal_colors(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        names = (
            "ma20", "ma50", "ma100", "ma200", "ema20", "ema50",
            "bollinger", "vwap", "ichiSpanA", "ichiSpanB", "supertrend",
        )
        palette = dict(re.findall(
            r"--chart-indicator-([A-Za-z0-9]+):(#[0-9A-Fa-f]{6})",
            dashboard,
        ))
        self.assertEqual(set(palette), set(names))
        self.assertEqual(len(set(palette.values())), len(names))
        self.assertNotEqual(palette["ema50"], palette["ma200"])
        signal_colors = {
            "#35D49A", "#37E2A5", "#32E0A1",
            "#F6C65B", "#FFD078", "#FFC968",
            "#FF647C", "#FF667F", "#F05268",
        }
        self.assertTrue(set(palette.values()).isdisjoint(signal_colors))

    def test_indicator_menu_swatches_use_the_same_named_chart_palette(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        names = (
            "ma20", "ma50", "ma100", "ma200", "ema20", "ema50",
            "bollinger", "vwap", "ichiSpanA", "ichiSpanB", "supertrend",
        )
        self.assertIn("background:var(--indicator-swatch)", dashboard)
        for name in names:
            self.assertIn(f'data-indicator="{name}"', dashboard)
            self.assertIn(
                f'--indicator-swatch:var(--chart-indicator-{name})',
                dashboard,
            )
            self.assertIn(f"chartIndicatorColor('{name}')", dashboard)

    def test_all_three_chart_builders_use_the_indicator_palette(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")
        common = re.search(
            r"function addCommonChartOverlays\([\s\S]*?\n\}",
            dashboard,
        ).group(0)
        for name in ("ma20", "ma50", "ma100", "ema20", "ema50", "bollinger", "vwap"):
            self.assertIn(f"chartIndicatorColor('{name}')", common)
        self.assertIn("{p:200,c:chartIndicatorColor('ma200'),key:'ma200'}", dashboard)
        self.assertIn("state.chartSeries.swingSma200=smaLine", dashboard)
        self.assertIn("state.chartSeries.scalpingSma200=smaLine", dashboard)
        for name in ("ichiSpanA", "ichiSpanB", "supertrend"):
            self.assertIn(f"chartIndicatorColor('{name}')", dashboard)

if __name__ == "__main__":
    unittest.main()
