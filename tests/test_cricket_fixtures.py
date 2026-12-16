import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from src.sports.cricket.fixtures import (
    FixtureFeedCache,
    SupabaseFixtureProvider,
    UnavailableFixtureProvider,
    VerifiedFixtureRegistry,
    normalize_fixture,
    normalize_fixtures,
)


NOW = datetime(2026, 10, 18, 12, tzinfo=timezone.utc)
REGISTRY_CHECK_NOW = datetime(2026, 12, 13, 14, 35, tzinfo=timezone.utc)


@pytest.fixture
def registry_dir():
    # Keep temporary fixtures inside the writable repository on sandboxed Windows.
    with TemporaryDirectory(dir=Path(__file__).parent) as directory:
        yield Path(directory)


def fixture(fmt="ODI", **changes):
    row = {
        "id": "internal-fixture-17", "gender": "men", "competition_type": "international",
        "team_level": "senior", "format": fmt, "teams": ["India", "South Africa"],
        "scheduled_start": "2026-11-01T10:30:00+05:30", "status": "scheduled",
        "source_url": "https://example.test/official-fixture", "verified_at": "2026-10-18T10:00:00Z",
        "verification_status": "verified", "venue": "Eden Gardens",
    }
    row.update(changes)
    return row


@pytest.mark.parametrize("fmt", ["TEST", "ODI", "T20I"])
def test_normalizes_supported_verified_formats(fmt):
    result = normalize_fixture(fixture(fmt), now=NOW)
    assert result["format"] == fmt
    assert result["opponent"] == "South Africa"
    assert result["start_time"] == "2026-11-01T05:00:00+00:00"
    assert result["data_label"] == "VERIFIED FIXTURE"
    assert result["fixture_source"] == "VERIFIED_FIXTURE_REGISTRY"
    assert result["source_url"].startswith("https://")
    assert result["verified_at"] == "2026-10-18T10:00:00+00:00"


@pytest.mark.parametrize("changes", [
    {"source_url": None}, {"verified_at": None}, {"verified_at": "2026-10-18T10:00:00"},
    {"format": "unknown"}, {"teams": ["India", ""]}, {"teams": ["India A", "Australia"]},
    {"teams": ["India", "Australia Women"]}, {"gender": None}, {"team_level": "youth"},
    {"competition_type": "domestic"}, {"status": "finished"},
    {"verification_status": "pending"}, {"scheduled_start": "not-a-date"},
    {"scheduled_start": "2026-11-01T10:00:00"}, {"id": ""},
])
def test_rejects_missing_or_unverified_registry_fields(changes):
    with pytest.raises(ValueError):
        normalize_fixture(fixture(**changes), now=NOW)


def test_rejects_past_and_stale_fixtures():
    with pytest.raises(ValueError, match="future"):
        normalize_fixture(fixture(scheduled_start="2026-10-18T11:00:00Z"), now=NOW)
    with pytest.raises(ValueError, match="stale"):
        normalize_fixture(fixture(verified_at="2026-10-01T10:00:00Z"), now=NOW)


def test_duplicate_ids_are_rejected_by_normalizer_and_registry(registry_dir):
    with pytest.raises(ValueError, match="duplicate"):
        normalize_fixtures([fixture(), fixture()], now=NOW)
    registry = registry_dir / "registry.json"
    registry.write_text(json.dumps({"schema_version": 1, "verification_max_age_days": 7, "fixtures": [fixture(), fixture()]}))
    response = VerifiedFixtureRegistry(registry, now_fn=lambda: NOW).upcoming()
    assert response["status"] == "unavailable"
    assert response["fixtures"] == []


def test_empty_registry_remains_unavailable_without_fabricated_fixtures(registry_dir):
    registry = registry_dir / "registry.json"
    registry.write_text(json.dumps({"schema_version": 1, "verification_max_age_days": 7, "fixtures": []}))
    response = VerifiedFixtureRegistry(registry, now_fn=lambda: NOW).upcoming()
    assert response["status"] == "unavailable"
    assert response["fixtures"] == []
    assert "No verified future" in response["reason"]


def test_registry_excludes_invalid_records_but_keeps_valid_verified_fixture(registry_dir):
    registry = registry_dir / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1, "verification_max_age_days": 7,
        "fixtures": [fixture(format="IPL"), fixture(id="valid-1")],
    }))
    response = VerifiedFixtureRegistry(registry, now_fn=lambda: NOW).upcoming()
    assert response["status"] == "available"
    assert [row["match_id"] for row in response["fixtures"]] == ["valid-1"]


def test_registry_excludes_past_and_stale_entries(registry_dir):
    registry = registry_dir / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1,
        "verification_max_age_days": 7,
        "fixtures": [
            fixture(id="past-fixture", scheduled_start="2026-10-18T11:00:00Z"),
            fixture(id="stale-fixture", verified_at="2026-10-01T10:00:00Z"),
            fixture(id="upcoming-fixture"),
        ],
    }))

    response = VerifiedFixtureRegistry(registry, now_fn=lambda: NOW).upcoming()

    assert response["status"] == "available"
    assert [row["match_id"] for row in response["fixtures"]] == ["upcoming-fixture"]


def test_supabase_successful_read_returns_normalized_verified_fixtures():
    provider = SupabaseFixtureProvider(
        fetch_rows=lambda: ([fixture(id="supabase-odi")], True),
        now_fn=lambda: NOW,
    )

    response = provider.upcoming()

    assert response["status"] == "available"
    assert response["source"] == "Supabase cricket fixture database"
    assert response["fixtures"][0]["match_id"] == "supabase-odi"
    assert response["fixtures"][0]["fixture_source"] == "VERIFIED_FIXTURE_REGISTRY"
    assert response["fixtures"][0]["data_label"] == "VERIFIED FIXTURE"
    assert response["fixtures"][0]["data_source"] == "Supabase cricket_fixtures"


def test_supabase_successful_empty_read_does_not_resurrect_json_fixtures():
    class Fallback:
        name = "json-fallback"

        def upcoming(self):
            raise AssertionError("JSON fallback must not run after a successful empty database read")

    provider = SupabaseFixtureProvider(
        fetch_rows=lambda: ([], True), fallback=Fallback(), now_fn=lambda: NOW
    )

    response = provider.upcoming()

    assert response["status"] == "unavailable"
    assert response["fixtures"] == []
    assert "Supabase" in response["reason"]


def test_supabase_unavailable_read_uses_existing_json_registry(registry_dir):
    registry = registry_dir / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1,
        "verification_max_age_days": 7,
        "fixtures": [fixture(id="json-fallback-odi")],
    }))
    provider = SupabaseFixtureProvider(
        fetch_rows=lambda: ([], False),
        fallback=VerifiedFixtureRegistry(registry, now_fn=lambda: NOW),
        now_fn=lambda: NOW,
    )

    response = provider.upcoming()

    assert response["status"] == "available"
    assert response["source"] == "Verified fixture registry"
    assert [row["match_id"] for row in response["fixtures"]] == ["json-fallback-odi"]


def test_missing_supabase_configuration_uses_json_fallback(registry_dir, monkeypatch):
    from src.ingestion import supabase_store

    registry = registry_dir / "registry.json"
    registry.write_text(json.dumps({
        "schema_version": 1,
        "verification_max_age_days": 7,
        "fixtures": [fixture(id="missing-config-fallback")],
    }))
    monkeypatch.setattr(supabase_store, "SUPABASE_URL", None)
    monkeypatch.setattr(supabase_store, "SUPABASE_KEY", None)
    supabase_store._client.cache_clear()
    try:
        provider = SupabaseFixtureProvider(
            fetch_rows=supabase_store.fetch_cricket_fixtures,
            fallback=VerifiedFixtureRegistry(registry, now_fn=lambda: NOW),
            now_fn=lambda: NOW,
        )
        response = provider.upcoming()
    finally:
        supabase_store._client.cache_clear()

    assert response["status"] == "available"
    assert [row["match_id"] for row in response["fixtures"]] == ["missing-config-fallback"]


def test_supabase_invalid_rows_are_excluded_while_valid_rows_remain():
    provider = SupabaseFixtureProvider(
        fetch_rows=lambda: ([fixture(id="invalid", format="IPL"), fixture(id="valid")], True),
        now_fn=lambda: NOW,
    )

    response = provider.upcoming()

    assert response["status"] == "available"
    assert [row["match_id"] for row in response["fixtures"]] == ["valid"]


def test_supabase_stale_verification_is_excluded():
    provider = SupabaseFixtureProvider(
        fetch_rows=lambda: ([fixture(id="stale", verified_at="2026-10-01T10:00:00Z")], True),
        now_fn=lambda: NOW,
    )

    response = provider.upcoming()

    assert response["status"] == "unavailable"
    assert response["fixtures"] == []


def test_supabase_duplicate_ids_are_excluded_without_affecting_other_rows():
    provider = SupabaseFixtureProvider(
        fetch_rows=lambda: ([
            fixture(id="duplicate"),
            fixture(id="duplicate", teams=["India", "Australia"]),
            fixture(id="unique"),
        ], True),
        now_fn=lambda: NOW,
    )

    response = provider.upcoming()

    assert response["status"] == "available"
    assert [row["match_id"] for row in response["fixtures"]] == ["unique"]


def test_checked_in_registry_contains_only_recently_verified_future_bcci_fixtures():
    registry = Path(__file__).resolve().parents[1] / "data" / "cricket" / "verified_fixtures.json"
    response = VerifiedFixtureRegistry(registry, now_fn=lambda: REGISTRY_CHECK_NOW).upcoming()

    expected_ids = {
        "registry-india-sri-lanka-odi-2026-12-16-2",
        "registry-india-sri-lanka-odi-2026-12-19-3",
        "registry-india-sri-lanka-t20i-2026-12-22-1",
        "registry-india-sri-lanka-t20i-2026-12-24-2",
        "registry-india-sri-lanka-t20i-2026-12-27-3",
        "registry-india-zimbabwe-odi-2027-01-03-1",
        "registry-india-zimbabwe-odi-2027-01-06-2",
        "registry-india-zimbabwe-odi-2027-01-09-3",
        "registry-india-australia-test-2027-01-21-1",
        "registry-india-australia-test-2027-01-29-2",
        "registry-india-australia-test-2027-02-11-3",
        "registry-india-australia-test-2027-02-19-4",
        "registry-india-australia-test-2027-02-27-5",
    }
    fixtures = response["fixtures"]

    assert response["status"] == "available"
    assert {item["match_id"] for item in fixtures} == expected_ids
    assert len(fixtures) == 13
    assert {fmt: sum(item["format"] == fmt for item in fixtures) for fmt in ("TEST", "ODI", "T20I")} == {
        "TEST": 5, "ODI": 5, "T20I": 3,
    }
    assert all(datetime.fromisoformat(item["start_time"]) > REGISTRY_CHECK_NOW for item in fixtures)
    assert all(item["verified_at"] == "2026-12-13T14:34:22+00:00" for item in fixtures)
    assert all(item["verification_status"] == "verified" for item in fixtures)
    assert all(item["source_url"].startswith("https://www.bcci.tv/") for item in fixtures)


def test_unavailable_provider_keeps_empty_state():
    response = UnavailableFixtureProvider().upcoming()
    assert response["status"] == "unavailable"
    assert response["source"] is None
    assert response["fixtures"] == []


def test_fixture_feed_cache_limits_refreshes():
    now = [100.0]

    class CountingProvider:
        name = "verified-test-provider"

        def __init__(self):
            self.calls = 0

        def upcoming(self):
            self.calls += 1
            return {"status": "unavailable", "fixtures": []}

    provider = CountingProvider()
    cache = FixtureFeedCache(clock=lambda: now[0])
    cache.get(provider)
    now[0] += 3599
    cache.get(provider)
    assert provider.calls == 1
    now[0] += 2
    cache.get(provider)
    assert provider.calls == 2


def test_fixture_feed_cache_can_be_invalidated_immediately():
    class CountingProvider:
        name = "cache-invalidation-test"

        def __init__(self):
            self.calls = 0

        def upcoming(self):
            self.calls += 1
            return {"status": "available", "fixtures": [], "generation": self.calls}

    provider = CountingProvider()
    cache = FixtureFeedCache(clock=lambda: 100.0)
    assert cache.get(provider)["generation"] == 1
    cache.clear()
    assert cache.get(provider)["generation"] == 2


def test_fixture_feed_cache_expires_at_earliest_seven_day_verification_deadline():
    wall_now = [datetime(2026, 10, 20, 10, tzinfo=timezone.utc)]
    monotonic_now = [100.0]
    verified_at = (wall_now[0] - timedelta(days=7) + timedelta(hours=1)).isoformat()

    class ExpiringProvider:
        name = "verification-deadline-provider"

        def __init__(self):
            self.calls = 0

        def upcoming(self):
            self.calls += 1
            if wall_now[0] - datetime.fromisoformat(verified_at) > timedelta(days=7):
                return {"status": "unavailable", "fixtures": []}
            return {
                "status": "available",
                "fixtures": [{"verified_at": verified_at}],
            }

    provider = ExpiringProvider()
    cache = FixtureFeedCache(
        clock=lambda: monotonic_now[0],
        wall_clock=lambda: wall_now[0],
    )

    assert cache.get(provider)["status"] == "available"
    # The ordinary one-hour cache lifetime is shortened to just before the
    # fixture's seven-day freshness deadline.
    monotonic_now[0] += 3601
    wall_now[0] += timedelta(hours=1, seconds=1)
    assert cache.get(provider)["status"] == "unavailable"
    assert provider.calls == 2
