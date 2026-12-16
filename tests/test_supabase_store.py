from src.ingestion import supabase_store


def test_is_reachable_false_when_unconfigured(monkeypatch):
    supabase_store._client.cache_clear()
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_KEY", raising=False)
    monkeypatch.setattr(supabase_store, "SUPABASE_URL", None)
    monkeypatch.setattr(supabase_store, "SUPABASE_KEY", None)
    assert supabase_store.is_reachable() is False


def test_is_reachable_true_when_query_succeeds(monkeypatch):
    supabase_store._client.cache_clear()

    class FakeQuery:
        def select(self, *_a, **_k):
            return self

        def limit(self, *_a, **_k):
            return self

        def execute(self):
            return None

    class FakeClient:
        def table(self, name):
            return FakeQuery()

    monkeypatch.setattr(supabase_store, "_client", lambda: FakeClient())
    assert supabase_store.is_reachable() is True


def test_is_reachable_false_when_query_raises(monkeypatch):
    supabase_store._client.cache_clear()

    class FakeQuery:
        def select(self, *_a, **_k):
            return self

        def limit(self, *_a, **_k):
            return self

        def execute(self):
            raise RuntimeError("unreachable")

    class FakeClient:
        def table(self, name):
            return FakeQuery()

    monkeypatch.setattr(supabase_store, "_client", lambda: FakeClient())
    assert supabase_store.is_reachable() is False


def test_fetch_match_predictions_returns_existing_append_only_rows(monkeypatch):
    rows = [{"home_team": "India", "away_team": "Australia"}]

    class FakeQuery:
        def select(self, *_args):
            return self

        def order(self, *_args):
            return self

        def execute(self):
            return type("Response", (), {"data": rows})()

    class FakeClient:
        def table(self, _name):
            return FakeQuery()

    monkeypatch.setattr(supabase_store, "_client", lambda: FakeClient())
    assert supabase_store.fetch_match_predictions() == rows


def test_fetch_cricket_fixtures_uses_a_read_only_select(monkeypatch):
    rows = [{"id": "fixture-1", "teams": ["India", "Australia"]}]

    class FakeQuery:
        def select(self, columns):
            assert columns == (
                "id,teams,format,gender,competition_type,team_level,"
                "scheduled_start,venue,source_url,verification_status,verified_at,status"
            )
            return self

        def order(self, column):
            assert column == "scheduled_start"
            return self

        def execute(self):
            return type("Response", (), {"data": rows})()

    class FakeClient:
        def table(self, name):
            assert name == "cricket_fixtures"
            return FakeQuery()

    monkeypatch.setattr(supabase_store, "_client", lambda: FakeClient())

    actual_rows, available = supabase_store.fetch_cricket_fixtures()

    assert available is True
    assert actual_rows == rows


def test_fetch_cricket_fixtures_distinguishes_empty_and_unavailable(monkeypatch):
    class EmptyQuery:
        def select(self, *_args):
            return self

        def order(self, *_args):
            return self

        def execute(self):
            return type("Response", (), {"data": []})()

    class EmptyClient:
        def table(self, _name):
            return EmptyQuery()

    monkeypatch.setattr(supabase_store, "_client", lambda: EmptyClient())
    assert supabase_store.fetch_cricket_fixtures() == ([], True)

    monkeypatch.setattr(supabase_store, "_client", lambda: None)
    assert supabase_store.fetch_cricket_fixtures() == ([], False)


def test_fetch_cricket_fixtures_reports_query_errors_as_unavailable(monkeypatch):
    class FailedQuery:
        def select(self, *_args):
            return self

        def order(self, *_args):
            return self

        def execute(self):
            raise RuntimeError("database unavailable")

    class FailedClient:
        def table(self, _name):
            return FailedQuery()

    monkeypatch.setattr(supabase_store, "_client", lambda: FailedClient())
    assert supabase_store.fetch_cricket_fixtures() == ([], False)
