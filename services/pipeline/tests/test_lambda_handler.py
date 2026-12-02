from pipeline.aws.lambda_handler import lambda_handler


def test_lambda_handler(monkeypatch):
    calls = []

    monkeypatch.setattr("pipeline.aws.lambda_handler.get_last_successful_run", lambda: {"run_id": 60})
    monkeypatch.setattr("pipeline.aws.lambda_handler.load_raw_incremental", lambda: calls.append("raw"))
    monkeypatch.setattr("pipeline.aws.lambda_handler.load_gold", lambda: calls.append("gold"))
    monkeypatch.setattr("pipeline.aws.lambda_handler.load_insight", lambda: calls.append("insight"))

    # sample event
    event = {}

    # call handler
    response = lambda_handler(event, None)

    # check response
    assert response["statusCode"] == 200
    assert response["body"] == "ok"

    # check execution order
    assert calls == ["raw", "gold", "insight"]


def test_empty_database_runs_backfill(monkeypatch):
    calls = []
    monkeypatch.setattr("pipeline.aws.lambda_handler.get_last_successful_run", lambda: None)
    monkeypatch.setattr("pipeline.aws.lambda_handler.load_raw_backfill", lambda: calls.append("backfill"))
    monkeypatch.setattr("pipeline.aws.lambda_handler.load_gold", lambda: calls.append("gold"))
    monkeypatch.setattr("pipeline.aws.lambda_handler.load_insight", lambda: calls.append("insight"))

    lambda_handler({}, None)

    assert calls == ["backfill", "gold", "insight"]
