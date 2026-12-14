export function sma(values, period) {
  const out = Array(values.length).fill(null);
  if (!Number.isInteger(period) || period < 1) throw new Error("Період SMA має бути додатним цілим числом");
  let sum = 0;
  for (let i = 0; i < values.length; i += 1) {
    sum += Number(values[i]);
    if (i >= period) sum -= Number(values[i - period]);
    if (i >= period - 1) out[i] = sum / period;
  }
  return out;
}

export function rsi(values, period = 14) {
  const out = Array(values.length).fill(null);
  if (values.length <= period) return out;
  let gains = 0, losses = 0;
  for (let i = 1; i <= period; i += 1) {
    const delta = values[i] - values[i - 1];
    if (delta > 0) gains += delta; else losses -= delta;
  }
  let avgGain = gains / period, avgLoss = losses / period;
  out[period] = avgLoss === 0 ? (avgGain === 0 ? 50 : 100) : 100 - 100 / (1 + avgGain / avgLoss);
  for (let i = period + 1; i < values.length; i += 1) {
    const delta = values[i] - values[i - 1];
    avgGain = (avgGain * (period - 1) + Math.max(delta, 0)) / period;
    avgLoss = (avgLoss * (period - 1) + Math.max(-delta, 0)) / period;
    out[i] = avgLoss === 0 ? (avgGain === 0 ? 50 : 100) : 100 - 100 / (1 + avgGain / avgLoss);
  }
  return out;
}

export function latestClosedDailyIndex(daily, timestamp) {\n  let low = 0, high = daily.length - 1, best = -1;\n  while (low <= high) {\n    const mid = Math.floor((low + high) / 2);\n    if (daily[mid].closeTime <= timestamp) { best = mid; low = mid + 1; }\n    else high = mid - 1;\n  }\n  return best;\n}\n\nexport function buildStrategyASignals(fourHour, daily) {
  const closes = fourHour.map(c => c.close);
  const dayCloses = daily.map(c => c.close);
  const ma20 = sma(closes, 20), ma50 = sma(closes, 50), rsi14 = rsi(closes, 14);
  const sma200 = sma(dayCloses, 200);
  const events = [];
  let inTrade = false;
  let dailyIndex = -1;
  for (let i = 1; i < fourHour.length; i += 1) {
    const candle = fourHour[i], previous = fourHour[i - 1];
    while (dailyIndex + 1 < daily.length && daily[dailyIndex + 1].closeTime <= candle.closeTime) dailyIndex += 1;
    const d = dailyIndex;
    if (daily[d]?.closeTime > candle.closeTime || d < 230) continue;
    if (ma20[i] == null || ma50[i] == null || ma20[i - 1] == null || ma50[i - 1] == null || rsi14[i] == null || sma200[d] == null || sma200[d - 30] == null) continue;
    const crossedDown = ma20[i - 1] >= ma50[i - 1] && ma20[i] < ma50[i];
    if (inTrade && crossedDown) {
      events.push({ type: "exit", time: candle.closeTime, price: candle.close, reason: "MA20 перетнула MA50 вниз на закритій 4H свічці." });
      inTrade = false;
      continue;
    }
    const trend = dayCloses[d] > sma200[d] && sma200[d] > sma200[d - 30];
    const entry = ma20[i] > ma50[i] && previous.close < ma20[i - 1] && candle.close > ma20[i] && rsi14[i] >= 45 && rsi14[i] <= 65 && trend;
    if (!inTrade && entry) {
      events.push({ type: "entry", time: candle.closeTime, price: candle.close, reason: "MA20 вище MA50; закриття повернулося над MA20; RSI у межах 45–65; денний тренд вище зростаючої SMA200." });
      inTrade = true;
    }
  }
  return { events: events.slice(-30), latestPrice: closes.at(-1) ?? null, latestRsi: rsi14.at(-1) ?? null, latestMa20: ma20.at(-1) ?? null, latestMa50: ma50.at(-1) ?? null };
}