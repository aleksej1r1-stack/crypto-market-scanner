import test from "node:test";
import assert from "node:assert/strict";
import { SYMBOLS } from "../lib/venues.js";

test("prototype universe contains exactly the requested 15 unique assets", () => {
  assert.equal(SYMBOLS.length,15);
  assert.equal(new Set(SYMBOLS).size,15);
  assert.deepEqual(SYMBOLS,["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]);
});