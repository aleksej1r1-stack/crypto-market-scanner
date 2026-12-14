import test from "node:test";
import assert from "node:assert/strict";
import { sma, rsi, buildStrategyASignals, latestClosedDailyIndex } from "../lib/indicators.js";

test("SMA uses only the requested trailing window", () => {
  assert.deepEqual(sma([1,2,3,4,5],3), [null,null,2,3,4]);
});
test("RSI is null until warmup and 100 for a monotonic rise", () => {
  const values = Array.from({length:16},(_,i)=>i+1);
  const result = rsi(values,14);
  assert.equal(result[13],null);
  assert.equal(result[14],100);
  assert.equal(result[15],100);
});
test("strategy ignores unconfirmed candles supplied after the cutoff", () => {
  const daily = Array.from({length:260},(_,i)=>({openTime:i*86400000,closeTime:(i+1)*86400000-1,close:100+i/10}));
  const fourHour = Array.from({length:260},(_,i)=>({openTime:i*14400000,closeTime:(i+1)*14400000-1,close:100+i/100}));
  const baseline = buildStrategyASignals(fourHour,daily);
  const futureDaily = [...daily,{openTime:260*86400000,closeTime:261*86400000-1,close:999999}];
  const futureFourHour = [...fourHour,{openTime:260*14400000,closeTime:261*14400000-1,close:999999}];
  const extended = buildStrategyASignals(futureFourHour,futureDaily);
  assert.deepEqual(extended.events.slice(0,baseline.events.length),baseline.events);
});
test("strategy emits no events without 230 closed daily candles", () => {
  const daily = Array.from({length:229},(_,i)=>({openTime:i,closeTime:i,close:100}));
  const fourHour = Array.from({length:100},(_,i)=>({openTime:i,closeTime:i,close:100}));
  assert.deepEqual(buildStrategyASignals(fourHour,daily).events,[]);
});
test("RSI is neutral for a flat price series", () => {
  assert.equal(rsi(Array(20).fill(42),14).at(-1),50);
});

test("daily candles are aligned by timestamp when 4H history is shorter", () => {
  const daily = Array.from({length:260},(_,i)=>({openTime:i*86400000,closeTime:(i+1)*86400000-1,close:100}));
  const fourHourClose = 220*86400000 + 4*3600000 - 1;
  assert.equal(latestClosedDailyIndex(daily,fourHourClose),220);
  assert.equal(latestClosedDailyIndex(daily,220*86400000-1),219);
});
