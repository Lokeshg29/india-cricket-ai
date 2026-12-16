import assert from "node:assert/strict";
import { test } from "node:test";
import { isFreshFixtureVerification } from "./fixture-freshness.ts";

test("accepts a verification timestamp within the seven-day window", () => {
  const now = Date.parse("2026-12-16T12:00:00.000Z");
  assert.equal(isFreshFixtureVerification("2026-12-10T12:00:00.000Z", now), true);
});

test("rejects cached verification timestamps once they exceed seven days", () => {
  const now = Date.parse("2026-12-16T12:00:00.000Z");
  assert.equal(isFreshFixtureVerification("2026-12-09T11:59:59.999Z", now), false);
});

test("rejects missing, invalid, and future verification timestamps", () => {
  const now = Date.parse("2026-12-16T12:00:00.000Z");
  assert.equal(isFreshFixtureVerification(undefined, now), false);
  assert.equal(isFreshFixtureVerification("not-a-date", now), false);
  assert.equal(isFreshFixtureVerification("2026-12-16T12:00:01.000Z", now), false);
});
