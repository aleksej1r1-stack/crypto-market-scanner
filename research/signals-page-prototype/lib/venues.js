import { buildStrategyASignals } from "./indicators.js";

export const SYMBOLS = ["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"];
const BASE = {
  binance: "https://api.binance.com",
  okx: "https://www.okx.com",
  bitget: "https://api.bitget.com"
};
const cache = new Map();
let lastRequestAt = 0;
let rateLimitUntil = 0;
const PAUSE_MS = 350;
const CACHE_MS = 5 * 60 * 1000;

export class RateLimitError extends Error {
  constructor(venue) { super("HTTP 429: " + venue + " — оновлення зупинено, щоб не посилювати ліміт"); this.name = "RateLimitError"; }
}
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
function intervalMs(interval) { return interval === "4h" ? 14400000 : 86400000; }

async function requestJson(url, venue, signal) {
  if (Date.now() < rateLimitUntil) throw new RateLimitError(venue);
  const key = venue + "|" + url;
  const cached = cache.get(key);
  if (cached && Date.now() - cached.at < CACHE_MS) return cached.rows;
  const delay = Math.max(0, PAUSE_MS - (Date.now() - lastRequestAt));
  if (delay) await wait(delay);
  if (Date.now() < rateLimitUntil) throw new RateLimitError(venue);
  lastRequestAt = Date.now();
  let response;
  try { response = await fetch(url, { signal, headers: { "Accept": "application/json" } }); }
  catch (error) { throw new Error("Мережа/CORS: " + error.message); }
  if (response.status === 429 || response.status === 418) { rateLimitUntil = Date.now() + 60000; throw new RateLimitError(venue); }
  if (!response.ok) throw new Error("HTTP " + response.status + " (" + venue + ")");
  const body = await response.json();
  if (venue === "okx" && body.code !== "0") {
    if (body.code === "50011") { rateLimitUntil = Date.now() + 60000; throw new RateLimitError(venue); }
    throw new Error("OKX API: " + (body.msg || body.code));
  }
  if (venue === "bitget" && body.code !== "00000") {
    if (body.code === "40006") { rateLimitUntil = Date.now() + 60000; throw new RateLimitError(venue); }
    throw new Error("Bitget API: " + (body.msg || body.code));
  }
  cache.set(key, { at: Date.now(), rows: body });
  return body;
}

function parseRows(venue, body, interval) {
  const now = Date.now(), duration = intervalMs(interval);
  let rows;
  if (venue === "binance") rows = body.map(r => ({ openTime:+r[0], closeTime:+r[6], open:+r[1], high:+r[2], low:+r[3], close:+r[4], volume:+r[5], confirmed:+r[6] < now }));
  else if (venue === "okx") rows = body.data.map(r => ({ openTime:+r[0], closeTime:+r[0]+duration-1, open:+r[1], high:+r[2], low:+r[3], close:+r[4], volume:+r[6], confirmed:r[8] === "1" }));
  else rows = body.data.map(r => ({ openTime:+r[0], closeTime:+r[0]+duration-1, open:+r[1], high:+r[2], low:+r[3], close:+r[4], volume:+r[5], confirmed:+r[0]+duration <= now }));
  return rows.filter(r => r.confirmed && r.closeTime < now && Number.isFinite(r.close) && r.close > 0).sort((a,b) => a.openTime-b.openTime);
}

export async function fetchCandles(venue, symbol, interval, signal) {
  const marketSymbol = venue === "okx" ? symbol + "-USDT" : symbol + "USDT";
  let url;
  if (venue === "binance") url = BASE.binance + "/api/v3/klines?symbol=" + marketSymbol + "&interval=" + interval + "&limit=" + (interval === "1d" ? 260 : 260);
  if (venue === "okx") url = BASE.okx + "/api/v5/market/candles?instId=" + marketSymbol + "&bar=" + (interval === "4h" ? "4H" : "1D") + "&limit=300";
  if (venue === "bitget") url = BASE.bitget + "/api/v2/spot/market/candles?symbol=" + marketSymbol + "&granularity=" + (interval === "4h" ? "4H" : "1D") + "&limit=300";
  const body = await requestJson(url, venue, signal);
  return parseRows(venue, body, interval);
}

export async function scanVenue(venue, signal, onProgress) {
  const results = [];
  for (let i = 0; i < SYMBOLS.length; i += 1) {
    if (signal?.aborted) throw new DOMException("Скасовано", "AbortError");
    const symbol = SYMBOLS[i];
    try {
      const fourHour = await fetchCandles(venue, symbol, "4h", signal);
      const daily = await fetchCandles(venue, symbol, "1d", signal);
      if (fourHour.length < 60 || daily.length < 230) throw new Error("Недостатньо закритої історії для розрахунку SMA200");
      const calculated = buildStrategyASignals(fourHour, daily);
      results.push({ symbol, price: calculated.latestPrice, rsi: calculated.latestRsi, events: calculated.events, error: null, candleTime: fourHour.at(-1)?.closeTime ?? null });
    } catch (error) {
      if (error instanceof RateLimitError) throw error;
      results.push({ symbol, price: null, rsi: null, events: [], error: error.message, candleTime: null });
    }
    onProgress?.({ completed: i + 1, total: SYMBOLS.length, symbol });
  }
  return results;
}