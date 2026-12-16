import type { DataLabel, Upcoming } from "@/lib/cricket";

type FixtureFeedStatus = {
  status: "available" | "unavailable";
  fixtures: unknown[];
};

type DataQuality = {
  checks: { name: string; status: string }[];
  data_label: DataLabel;
};

export type AdminFixtureFeed = {
  status: "available" | "unavailable";
  source: string | null;
  reason: string | null;
  fixtures: Upcoming[];
};

/** Only present records from the validated, available fixture feed to admins. */
export function getAdminFixtureRows(feed: AdminFixtureFeed): Upcoming[] {
  return feed.status === "available" && Array.isArray(feed.fixtures) ? feed.fixtures : [];
}

export function getAdminDataQuality(dataQuality: DataQuality, fixtureFeed: FixtureFeedStatus) {
  const hasVerifiedFixtures = fixtureFeed.status === "available" && fixtureFeed.fixtures.length > 0;
  return {
    ...dataQuality,
    checks: dataQuality.checks.map((check) => check.name === "upcoming fixture feed"
      ? { ...check, status: hasVerifiedFixtures ? "pass" : "unavailable" }
      : check),
  };
}

export function statusGeneratedAt(now: Date = new Date()): string {
  return now.toISOString();
}

