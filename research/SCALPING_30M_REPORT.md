# TASK-032 — Scalping 30m: історичне дослідження

- Період: 2025-12-15T00:00:00+00:00 — 2026-12-15T21:04:54.657000+00:00
- Джерело: Binance Spot public klines only; без fallback на інші біржі.
- Універсум: BTCUSDT, ETHUSDT, SOLUSDT, ZECUSDT, XRPUSDT, BNBUSDT, NEARUSDT, HYPEUSDT, PEPEUSDT, DOGEUSDT, UNIUSDT, TRXUSDT, ENAUSDT, SUIUSDT, STRKUSDT; придатні: BTCUSDT, ETHUSDT, SOLUSDT, ZECUSDT, XRPUSDT, BNBUSDT, NEARUSDT, HYPEUSDT, PEPEUSDT, DOGEUSDT, UNIUSDT, TRXUSDT, ENAUSDT, SUIUSDT, STRKUSDT.
- Початковий портфель: 10 000 USDT; позиція 500 USDT (5%); максимум 15 одночасних позицій.
- Комісія: 0,10% на вхід + 0,10% на вихід; прослизання 5 bps на кожну сторону.

## Покриття історії

| Монета | Статус | 30m | 4h | Діапазон |
|---|---:|---:|---:|---|
| BTCUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| ETHUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| SOLUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| ZECUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| XRPUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| BNBUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| NEARUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| HYPEUSDT | OK | 3956 | 495 | 2026-09-24T11:00:00+00:00 — 2026-12-15T20:30:00+00:00 (обмежена історія HYPE) |
| PEPEUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| DOGEUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| UNIUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| TRXUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| ENAUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| SUIUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |
| STRKUSDT | OK | 17562 | 2195 | 2025-12-15T00:00:00+00:00 — 2026-12-15T20:30:00+00:00 |

## Портфельні результати

| Стратегія | Угоди | Win rate | PF | Net PnL | Net % | Max DD | H1 | H2 | Комісії USDT (% капіталу) | Прослизання USDT (% капіталу) | Вердикт |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| donchian_20_10 | 1983 | 30.21% | 0.980 | -265.00 | -2.65% | 17.59% | -1.25% | -1.40% | 1984.72 (19.847%) | 992.36 (9.924%) | НЕ ПРОЙШЛА |
| ema_9_21 | 2286 | 22.27% | 0.847 | -1894.69 | -18.95% | 24.47% | -10.76% | -8.19% | 2286.39 (22.864%) | 1143.20 (11.432%) | НЕ ПРОЙШЛА |
| vwap_reclaim | 1294 | 19.01% | 0.677 | -1626.72 | -16.27% | 19.15% | -6.01% | -10.26% | 1293.67 (12.937%) | 646.83 (6.468%) | НЕ ПРОЙШЛА |
| volume_breakout | 1775 | 31.66% | 1.054 | 506.58 | 5.07% | 10.77% | 6.23% | -1.16% | 1777.28 (17.773%) | 888.64 (8.886%) | НЕ ПРОЙШЛА |

## Результати по монетах

| Стратегія | Монета | Угоди | Net PnL USDT | Win rate | Комісії | Прослизання |
|---|---|---:|---:|---:|---:|---:|
| donchian_20_10 | BTCUSDT | 158 | -352.57 | 24.68% | 157.81 | 78.90 |
| donchian_20_10 | ETHUSDT | 140 | -129.54 | 26.43% | 140.01 | 70.01 |
| donchian_20_10 | SOLUSDT | 151 | -227.37 | 29.80% | 150.92 | 75.46 |
| donchian_20_10 | ZECUSDT | 135 | 815.94 | 38.52% | 135.95 | 67.98 |
| donchian_20_10 | XRPUSDT | 113 | 54.37 | 29.20% | 113.17 | 56.58 |
| donchian_20_10 | BNBUSDT | 161 | -229.65 | 30.43% | 160.93 | 80.47 |
| donchian_20_10 | NEARUSDT | 147 | 276.68 | 38.78% | 147.42 | 73.71 |
| donchian_20_10 | HYPEUSDT | 22 | -45.84 | 36.36% | 21.98 | 10.99 |
| donchian_20_10 | PEPEUSDT | 124 | -204.06 | 27.42% | 123.92 | 61.96 |
| donchian_20_10 | DOGEUSDT | 125 | -170.75 | 23.20% | 124.95 | 62.48 |
| donchian_20_10 | UNIUSDT | 153 | -132.59 | 30.72% | 153.02 | 76.51 |
| donchian_20_10 | TRXUSDT | 178 | -227.42 | 28.65% | 177.95 | 88.98 |
| donchian_20_10 | ENAUSDT | 136 | -117.46 | 33.09% | 136.02 | 68.01 |
| donchian_20_10 | SUIUSDT | 127 | 3.23 | 28.35% | 127.13 | 63.57 |
| donchian_20_10 | STRKUSDT | 113 | 422.02 | 32.74% | 113.54 | 56.77 |
| ema_9_21 | BTCUSDT | 153 | -245.46 | 20.26% | 152.91 | 76.45 |
| ema_9_21 | ETHUSDT | 175 | -226.76 | 17.71% | 174.95 | 87.47 |
| ema_9_21 | SOLUSDT | 166 | -253.81 | 21.69% | 165.91 | 82.96 |
| ema_9_21 | ZECUSDT | 157 | 809.80 | 29.94% | 157.97 | 78.98 |
| ema_9_21 | XRPUSDT | 121 | -281.06 | 19.83% | 120.84 | 60.42 |
| ema_9_21 | BNBUSDT | 188 | -395.60 | 23.40% | 187.79 | 93.90 |
| ema_9_21 | NEARUSDT | 173 | 79.12 | 26.59% | 173.25 | 86.63 |
| ema_9_21 | HYPEUSDT | 24 | -51.42 | 25.00% | 23.97 | 11.99 |
| ema_9_21 | PEPEUSDT | 193 | -434.60 | 21.24% | 192.76 | 96.38 |
| ema_9_21 | DOGEUSDT | 127 | -387.49 | 17.32% | 126.74 | 63.37 |
| ema_9_21 | UNIUSDT | 156 | -30.00 | 25.00% | 156.13 | 78.06 |
| ema_9_21 | TRXUSDT | 206 | -255.38 | 24.27% | 205.95 | 102.98 |
| ema_9_21 | ENAUSDT | 168 | -571.54 | 20.83% | 167.60 | 83.80 |
| ema_9_21 | SUIUSDT | 152 | -269.79 | 18.42% | 151.88 | 75.94 |
| ema_9_21 | STRKUSDT | 127 | 619.30 | 22.83% | 127.75 | 63.87 |
| vwap_reclaim | BTCUSDT | 88 | -220.70 | 15.91% | 87.87 | 43.93 |
| vwap_reclaim | ETHUSDT | 89 | -73.89 | 16.85% | 89.02 | 44.51 |
| vwap_reclaim | SOLUSDT | 112 | -225.25 | 20.54% | 111.89 | 55.94 |
| vwap_reclaim | ZECUSDT | 96 | -61.25 | 22.92% | 96.03 | 48.02 |
| vwap_reclaim | XRPUSDT | 53 | -128.30 | 16.98% | 52.92 | 26.46 |
| vwap_reclaim | BNBUSDT | 82 | -157.74 | 20.73% | 81.92 | 40.96 |
| vwap_reclaim | NEARUSDT | 88 | -141.28 | 19.32% | 87.95 | 43.97 |
| vwap_reclaim | HYPEUSDT | 20 | -68.97 | 10.00% | 19.95 | 9.98 |
| vwap_reclaim | PEPEUSDT | 112 | -71.23 | 16.96% | 112.04 | 56.02 |
| vwap_reclaim | DOGEUSDT | 66 | -59.96 | 24.24% | 66.01 | 33.00 |
| vwap_reclaim | UNIUSDT | 103 | -198.74 | 20.39% | 102.90 | 51.45 |
| vwap_reclaim | TRXUSDT | 157 | -201.83 | 17.83% | 156.96 | 78.48 |
| vwap_reclaim | ENAUSDT | 86 | -199.59 | 18.60% | 85.89 | 42.94 |
| vwap_reclaim | SUIUSDT | 70 | -60.51 | 17.14% | 70.01 | 35.00 |
| vwap_reclaim | STRKUSDT | 72 | 242.51 | 20.83% | 72.31 | 36.16 |
| volume_breakout | BTCUSDT | 135 | -209.38 | 27.41% | 134.93 | 67.46 |
| volume_breakout | ETHUSDT | 140 | -82.33 | 29.29% | 140.06 | 70.03 |
| volume_breakout | SOLUSDT | 131 | -208.37 | 30.53% | 130.92 | 65.46 |
| volume_breakout | ZECUSDT | 135 | 753.73 | 39.26% | 135.89 | 67.95 |
| volume_breakout | XRPUSDT | 110 | 88.67 | 34.55% | 110.20 | 55.10 |
| volume_breakout | BNBUSDT | 138 | -208.09 | 26.09% | 137.93 | 68.96 |
| volume_breakout | NEARUSDT | 123 | 291.85 | 32.52% | 123.42 | 61.71 |
| volume_breakout | HYPEUSDT | 21 | -51.49 | 19.05% | 20.97 | 10.48 |
| volume_breakout | PEPEUSDT | 119 | 179.00 | 32.77% | 119.30 | 59.65 |
| volume_breakout | DOGEUSDT | 113 | -34.67 | 30.09% | 113.08 | 56.54 |
| volume_breakout | UNIUSDT | 134 | -219.22 | 28.36% | 133.91 | 66.96 |
| volume_breakout | TRXUSDT | 151 | -182.22 | 31.13% | 150.97 | 75.48 |
| volume_breakout | ENAUSDT | 111 | 190.05 | 39.64% | 111.30 | 55.65 |
| volume_breakout | SUIUSDT | 117 | -76.79 | 30.77% | 117.04 | 58.52 |
| volume_breakout | STRKUSDT | 97 | 275.85 | 36.08% | 97.37 | 48.69 |

## Заморожене правило відбору

Усі умови обов'язкові: net PnL >0 в обох половинах, max DD <35%, PF >1,1, щонайменше 50 завершених угод. Параметри не оптимізувалися під результат.

## Методологія
- **source:** Binance Spot public klines only; no cross-exchange fallback.
- **execution:** Completed 30m signal candle close; entry/exit at next 30m open. Positions remaining at symbol data end close at final close.
- **fee:** 0.10% on entry and 0.10% on exit.
- **slippage:** Adverse 5 bps on entry and 5 bps on exit; separate from fees.
- **portfolio:** 10,000 USDT start; fixed 500 USDT notional per symbol (5%); one open position per symbol; maximum 15 simultaneous.
- **drawdown:** Portfolio mark-to-market each 30m timestamp; open positions marked to adverse hypothetical liquidation including exit slippage and fee.
- **split:** Trade PnL attributed to half containing its exit; midpoint divides requested UTC interval.
- **donchian:** Enter close above prior 20 completed 30m highs; exit below prior 10 completed 30m lows.
- **ema:** EMA9 crosses above EMA21 to enter; crosses below to exit.
- **vwap:** Rolling 20-bar typical-price VWAP; enter close reclaim above VWAP with current volume >1.5x prior 20-bar average; exit close crossing below VWAP.
- **volume_breakout:** Enter close above prior 20 highs with volume >2x prior 20-bar average; exit close below current 20-bar SMA.
- **htf:** 30m close above SMA50 of latest fully closed 4h candle.
- **risk:** Spot LONG only; no leverage, shorts, stop-loss, take-profit or trailing stop.
- **selection:** Net PnL positive in both halves, max DD <35%, PF >1.1, at least 50 completed trades; all required.
- **limits:** Fixed universe has survivorship/listing bias; Binance pair history begins at listing; HYPE coverage reported separately.

## SHA-256 наборів даних

| Файл | Рядки | SHA-256 |
|---|---:|---|
| BTCUSDT_30m.csv | 17562 | 5e21c4804215e33e301ec508119bdf42785c703418b6665d4549eafac3583062 |
| BTCUSDT_4h.csv | 2195 | 0d2df58df10bd1ab039ea1121d3bb23426c40aedfff3b760b97e7967a563228f |
| ETHUSDT_30m.csv | 17562 | a323e791fade95ad9fe896ec9885afc71b03fbc973be4f12e43b7422bb1f02dc |
| ETHUSDT_4h.csv | 2195 | 41e5bc65777dc4b0793de99fb49f1e4d6cd21941a09c3fb58dd70f28e4454291 |
| SOLUSDT_30m.csv | 17562 | 70c044d0ec77141719331229a35b32fc6e6ebcdd1ea49c52f649f1f1dcddf19c |
| SOLUSDT_4h.csv | 2195 | 4c9d69e90c6d4eca6bfa5d3b8a57d8c86ef206a2a34047a2ed313d708e5aed57 |
| ZECUSDT_30m.csv | 17562 | 281a8afbc8cfc7237a67a0b9ee12cc49b89ec40bc1a657754ff27760b2e3eddf |
| ZECUSDT_4h.csv | 2195 | 436d8f7d36acf276bfbfc03d70aa15b29eabb2c0d5eadb778ac5cbda763d15be |
| XRPUSDT_30m.csv | 17562 | 464ba25cb9715c6b39c438ddf96a2606133ea587b782e8b1eea7c9cdd7937257 |
| XRPUSDT_4h.csv | 2195 | 5ae2c7694bba9d4bbf79583193918865232941808ad0bdf1ec6afafd12314b6e |
| BNBUSDT_30m.csv | 17562 | c49e3e7d11d599a3f90dfe30d53f83d070e54ad0d879fab19fe7b81a40d8fbab |
| BNBUSDT_4h.csv | 2195 | 6799c81420601a23efb08380374807622490f700d622e92ed5e731bd06cb9ba2 |
| NEARUSDT_30m.csv | 17562 | 846fa9da38e9701ba403cc0849daa1dbdb90620b19ea989659b728f90b2d08dc |
| NEARUSDT_4h.csv | 2195 | b9b0a3309f380c489e24f4321ddd6db408c00957a0483aa21fdddfa8a53d39c9 |
| HYPEUSDT_30m.csv | 3956 | fdebb9a79420020707ff7eaf45d7987355d18475f53b998eaba1506907d754b4 |
| HYPEUSDT_4h.csv | 495 | 63ae82d698e9be1d9f0219eabe609a55803fee79db0fa0f4614acbd2de3a26a2 |
| PEPEUSDT_30m.csv | 17562 | b51af392fda4c7f77c2c96d9cdba40e4f3ad8f711177db27e87b409a301f4f65 |
| PEPEUSDT_4h.csv | 2195 | 4dbec395ce226666ddf7869b64fa3560a38aec598bb296726217faa06d9660ce |
| DOGEUSDT_30m.csv | 17562 | cea0c2d45e22465361af373ebc2ff858ea3f113abb61c0993f1d40dea58e0d0a |
| DOGEUSDT_4h.csv | 2195 | 54c600340207878589264b960a717a4081657e07b45c3d7bbb82508db8a2e2fd |
| UNIUSDT_30m.csv | 17562 | 9f9181a944180f79ff6f7e4a377eb07aee931d4ac4e218923028780c31de9925 |
| UNIUSDT_4h.csv | 2195 | bdd1d3ff6b41a82ec680b91d2f7bffa92ac9411ace3dd9a1e63f61c1af28b1e4 |
| TRXUSDT_30m.csv | 17562 | f02e52e50705219c8db3029f6a99ca9b2c2b5bfa25094d7aba711bc4208ab883 |
| TRXUSDT_4h.csv | 2195 | 7d9bddd12e2a8706f1ae642d6731ec8b4004d7558289150a13966d4a313b3435 |
| ENAUSDT_30m.csv | 17562 | f25d6849848555c99f82059ba4a15dce36de84adddd2bff5b67d58f777a37f0c |
| ENAUSDT_4h.csv | 2195 | 07b924c904b399afd2ed401230dc1cf4e298cb6ebe97f902176b23495579980a |
| SUIUSDT_30m.csv | 17562 | e09b0ae6d86d50f20258c93f4f8b338ba9f6193aae45c3bf5993b265bf4a2d37 |
| SUIUSDT_4h.csv | 2195 | 100d6d5f761e21653d5919dee0af3d32e436d880357670bd9ffb22942b962a80 |
| STRKUSDT_30m.csv | 17562 | dd3b9960e6a9039d974bcbc69ab3a4d760397728fbd657dc9e1c68a9cfeecd2e |
| STRKUSDT_4h.csv | 2195 | 788e48447e212e47efc27944ed391ef1845024d1dd04f71535466de47d5f10e8 |

Повний ledger: 7338 угод у trades.csv; повні числа в results.json та GitHub Actions artifact.

## Відтворюваність запуску

- Commit дослідницького коду: fa2bfd68bbbc892013fd9669e4aff24ce2aa2a1d
- GitHub Actions Run ID: 49647078681
- Run URL: https://github.com/aleksej1r1-stack/crypto-market-scanner/actions/runs/49647078681
- Artifact ID: 16931186759 (CSV історії Binance Spot, повний ledger угод, results.json).
- Тимчасовий workflow видаляється з гілки перед створенням PR; production-workflow не змінювався.
