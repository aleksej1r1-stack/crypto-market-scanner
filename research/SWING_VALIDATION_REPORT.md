# TASK-026 — Swing independent validation

Generated: 2026-12-15 18:40 UTC

Period: 2021-01-01 00:00 UTC to 2026-12-15 00:00 UTC (end exclusive). Initial shared equity: 10,000 USDT. Fee: 10 bps/side. Base slippage: 5 bps/side; sensitivity: 10 bps/side.

## Frozen methodology

- Candidate signal definitions are unchanged from TASK-025: Donchian 55/20 + daily SMA200 and weekly 4-week momentum + daily SMA200. No thresholds or candidate rules were adjusted.
- Binance Spot is the primary source. OKX Spot is a separately fetched validation source; no exchange fallback or synthetic gap filling.
- Spot long-only, 5% of current equity per new position, max 15, one position per asset, shared 10,000 USDT account, next-open fills, 10 bps fee per side, no stops.
- The three leader assets are selected separately per candidate by highest net realized trade PnL in its full-universe Binance baseline; those three are then removed and the remaining universe is replayed.
- BTC+ETH-only scenario keeps only those two assets and the same sizing rules.
- Strategy A comparison uses the exact main-branch `strategy_a.py` 4H rules on the same UTC evaluation window; BTC buy-and-hold uses same fee/slippage assumptions.
- Annual returns are extracted from the continuous baseline equity curve, not independently reset yearly.

## Candidate validation results

| Candidate | Binance baseline | No top-3 leaders | OKX Spot | 10 bps slippage | BTC+ETH only | Losing years | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|---|
| SW-DON55 | +219.97% / DD 29.08% / 109 trades | +27.14% / DD 32.33% / 77 trades | +71.72% / DD 22.30% / 72 trades | +217.95% / DD 29.10% / 109 trades | +20.46% / DD 11.94% / 27 trades | 2/6 | PASS |
| SW-WMOM4 | +277.12% / DD 31.85% / 180 trades | +18.98% / DD 32.46% / 134 trades | +50.35% / DD 26.57% / 122 trades | +273.43% / DD 31.93% / 180 trades | +24.85% / DD 6.64% / 41 trades | 2/6 | PASS |

## Annual returns — Binance baseline

| Year | SW-DON55 | SW-WMOM4 |
|---:|---:|---:|
| 2021 | +70.54% | +72.43% |
| 2022 | -5.41% | -3.28% |
| 2023 | +72.27% | +83.10% |
| 2024 | +2.98% | +8.72% |
| 2025 | +20.28% | +20.39% |
| 2026 | -7.04% | -5.65% |

## Benchmark comparison

| Benchmark | Net return | Max DD | Trades | Win rate | PF |
|---|---:|---:|---:|---:|---:|
| Strategy A 4H (main-branch rules) | +71.78% | 24.42% | 345 | 30.14% | 1.6057306829031024 |
| BTC buy-and-hold | +57.67% | n/a | 1 | n/a | n/a |

## Leader attribution

- **SW-DON55:** removed ZEC, FET, SOL. Net realized PnL contribution: ZEC +8996.21 USDT, FET +6986.83 USDT, SOL +4276.88 USDT, NEAR +2850.82 USDT, INJ +2708.92 USDT, ETH +2062.99 USDT, GRT +1913.29 USDT, BTC +799.09 USDT, RENDER -923.72 USDT, SEI -935.46 USDT, APT -974.93 USDT, TAO -1067.52 USDT, ACE -1076.03 USDT, APE -1458.63 USDT, VIRTUAL -2161.81 USDT.
- **SW-WMOM4:** removed ZEC, FET, SOL. Net realized PnL contribution: ZEC +12825.17 USDT, FET +8924.08 USDT, SOL +6043.42 USDT, INJ +2944.37 USDT, ETH +2188.24 USDT, BTC +2172.74 USDT, NEAR +1830.57 USDT, GRT +1676.22 USDT, ACE -1095.15 USDT, RENDER -1187.26 USDT, APT -1249.38 USDT, SEI -1393.86 USDT, TAO -1544.85 USDT, VIRTUAL -2168.43 USDT, APE -2253.46 USDT.

## OKX coverage

Valid OKX Spot datasets: 14/15 — BTC, TAO, FET, RENDER, VIRTUAL, GRT, ETH, SOL, INJ, NEAR, APT, SEI, ZEC, APE.

- ACE: unavailable/invalid — OKX ACE-USDT: {'code': '51001', 'data': [], 'msg': "Instrument ID, Instrument ID code, or Spread ID doesn't exist."}

## Decision

At least one candidate passed all four frozen TASK-026 gates: SW-DON55, SW-WMOM4. This is a research result only; it is not an automatic production enablement.

## Reproducibility

- Binance successful requests: 205; OKX successful requests: 216.
- Validated datasets with SHA-256: 44. Full manifest is in `research/results/task026_swing_validation_summary.json`.
- OKX coverage is reported explicitly; unavailable/invalid assets were not substituted with Binance data.
- All internal candle gaps abort that dataset; no missing candles are filled.
- Strategy A is recalculated on the same period from the exact frozen main-branch rule implementation, rather than reusing the historical +37.08% figure from a different interval/sample.

No production code, scanner workflow, or production configuration was changed.
