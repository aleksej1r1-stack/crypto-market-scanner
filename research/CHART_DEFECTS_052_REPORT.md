# TASK-052 — Chart defects and removal of explanatory comment blocks

## Scope and safeguards

- Base: `main` at `214a504367568a5a186935490193d22207eee6c9`.
- Working branch: `fix/chart-defects-052`.
- No strategy calculations, entry/exit rules, signal scoring, or data-engine workflows were changed.
- The dashboard still has exactly one inline script and retains its external Lightweight Charts script.
- Strategy LONG / HOLD / EXIT ⓘ popovers remain available on demand.

## Removed visible comment and explanation blocks

### Static blocks
1. `ПЕРЕВІРЕНА СТАТИСТИКА / Ще формується…` banner above Medium-term signals.
2. Legal/disclaimer paragraphs below Medium-term, Swing, and Scalping signal boards.
3. Scalping experimental-warning banner.
4. Six long `.flow-note` blocks: BTC market-regime explanation; trade-flow/CVD methodology; whale-activity methodology; capital-flow methodology; early-detection methodology; signal-history caveats.
5. Full `Коментар ринку` panel, including AI commentary, metadata, and disclaimer.
6. Technical-assessment paragraph under the chart-side asset details.
7. Long footer disclaimer.

### Dynamically generated blocks and text
1. AI commentary text and metadata DOM writes. AI-market data loading remains in place because the same feed supplies the news list.
2. Whale warning boxes and the explanatory Futures disclaimer below metrics.
3. Early-signal explanatory flow-evidence and flow-only warning blocks, missing-points warnings, and long summary banner.
4. Flow-card explanatory reason paragraphs; numeric component labels and scores remain.
5. Fear & Greed and technical-indicator explanatory captions; gauges and indicator values remain.
6. Per-coin data-source explanatory paragraph.
7. Long empty-state explanations in coin information, coin data, whale activity, and periodic whale data; concise states remain.
8. LONG/SHORT candidate reason paragraphs and per-coin entry-plan explanations; numeric score components and entry / SL / TP / R/R values remain.
9. Early-signal R/R disclaimer and candle-help paragraph; concise R/R value and the short “Натисни на свічку” prompt remain.

### Deliberately retained
- Short headings, labels, values, timestamps, LONG / HOLD / EXIT, score and metric rows.
- RSI, volume, MA and flow values.
- The three coin tabs and all strategy controls.
- The strategy LONG / HOLD / EXIT `ⓘ` controls and their hidden explanations, which only appear after user interaction.
- News list and source-health status.

## Chart and data defects corrected

1. **Candles occupying only the left side:** all three strategy chart render paths now place the latest candle at the right edge and use the available chart width instead of reserving half the viewport for empty future space. Chart containers use measured full width and resize with their parent.
2. **24-hour high/low missing:** the REST ticker response uses `lastPrice`, `highPrice`, `lowPrice`, `priceChangePercent`, and `quoteVolume`, while the WebSocket uses abbreviated keys. The ticker adapter now accepts both formats. This restores the REST fallback path for live price, 24-hour high/low, change, and quote volume.
3. **RSI scale and thresholds:** RSI series now constrain the displayed range to 0–100 and use 30 / 50 / 70 reference levels in both strategy indicator panels and the main chart.
4. **Price label spacing:** the price hero now lays out symbol, price, and 24-hour change vertically with explicit spacing.
5. **Empty strip under tabs:** an empty price-summary container is hidden until it has content.
6. **TOP-100 0/0 timeout:** source health now displays the timeout/unavailable state without a misleading `0/0` count when the expected count is zero. The old duplicated health renderer was removed so it cannot overwrite this state.

## CI result

- GitHub Actions workflow: **SUCCESS**.
- Run: `#365` / `49975849063`.
- Tested code and regression-test commit: `65a5de7a25b987a8658bfa1900bedc54b8efaf42`.
- Pull request: `#107`, still open and not merged.

## Verification added

- Regression test checks the removed visible block classes and IDs, the retained ⓘ controls, protected tabs/strategies, the single inline script, REST ticker field mapping, RSI bounds, right-edge candle range, and removed reason/disclaimer text.
- The existing `Scanner tests` workflow is configured to run on pull requests that change `index.html` or `tests/**`.
- Workflow files were not modified.
- GitHub Actions result is recorded after the PR run completes.
