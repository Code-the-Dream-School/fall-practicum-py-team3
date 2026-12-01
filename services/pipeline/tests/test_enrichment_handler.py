import json
from types import SimpleNamespace

import pytest

from pipeline.aws import enrichment_handler as eh

OK = {
    "city": "Boston",
    "enriched_at": "2026-11-05T00:00:00+00:00",
    "enrichment_error": None,
}
BAD = {"city": "Denver", "enriched_at": None, "enrichment_error": "timed out"}


@pytest.fixture
def run(monkeypatch):
    """Replaces the database and the enrichment run: no 【entity-AWS¦canonical_name=AWS】, no key, no network."""
    state = SimpleNamespace(limits=[], results=[])
    monkeypatch.setattr(eh, "get_supabase_client", lambda: "fake-client")

    def fake_run(client, limit=None, **_):
        assert client == "fake-client"
        state.limits.append(limit)
        return state.results

    monkeypatch.setattr(eh, "run_enrichment", fake_run)
    return state


def body(response):
    return json.loads(response["body"])


def test_default_limit_is_small(run):
    response = eh.enrichment_handler({}, None)
    assert run.limits == [eh.DEFAULT_LIMIT]
    assert response["statusCode"] == 200
    assert body(response)["limit"] == eh.DEFAULT_LIMIT


def test_limit_comes_from_the_event(run):
    eh.enrichment_handler({"limit": 5}, None)
    assert run.limits == [5]


def test_limit_is_capped(run):
    eh.enrichment_handler({"limit": 10_000}, None)
    assert run.limits == [eh.MAX_LIMIT]


@pytest.mark.parametrize("event", [None, "text", []])
def test_event_without_a_limit_uses_the_default(run, event):
    eh.enrichment_handler(event, None)
    assert run.limits == [eh.DEFAULT_LIMIT]


@pytest.mark.parametrize("bad_limit", [0, -5, "10", 1.5, None, True])
def test_invalid_limit_is_rejected_before_any_work(run, bad_limit):
    with pytest.raises(ValueError):
        eh.enrichment_handler({"limit": bad_limit}, None)
    assert run.limits == []


def test_summary_counts_successes_and_failures(run):
    run.results = [OK, OK, BAD]
    response = eh.enrichment_handler({"limit": 3}, None)
    assert response["statusCode"] == 200
    assert body(response) == {"limit": 3, "processed": 3, "enriched": 2, "failed": 1}


def test_nothing_to_enrich_is_a_normal_result(run):
    run.results = []
    response = eh.enrichment_handler({}, None)
    assert response["statusCode"] == 200
    assert body(response)["processed"] == 0


def test_all_records_failing_raises(run):
    run.results = [BAD, BAD]
    with pytest.raises(RuntimeError, match="all 2 records"):
        eh.enrichment_handler({}, None)


def test_errors_from_the_run_are_not_swallowed(monkeypatch, run):
    def broken(client, limit=None, **_):
        raise RuntimeError("db down")

    monkeypatch.setattr(eh, "run_enrichment", broken)
    with pytest.raises(RuntimeError, match="db down"):
        eh.enrichment_handler({}, None)


def test_response_never_contains_error_text(run):
    leaky = {**BAD, "enrichment_error": "Incorrect API key: sk-secret-1234"}
    run.results = [OK, leaky]
    response = eh.enrichment_handler({}, None)
    assert "sk-secret" not in response["body"]
