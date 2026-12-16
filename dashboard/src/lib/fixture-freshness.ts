const SEVEN_DAYS_MS = 7 * 24 * 60 * 60 * 1000;

/** Recheck cached fixture verification timestamps at the moment the feed is served. */
export function isFreshFixtureVerification(value: unknown, now = Date.now()): boolean {
  if (typeof value !== "string") return false;
  const verifiedAt = Date.parse(value);
  return Number.isFinite(verifiedAt)
    && verifiedAt <= now
    && now - verifiedAt <= SEVEN_DAYS_MS;
}
