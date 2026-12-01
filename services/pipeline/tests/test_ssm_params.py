import os
import sys
from types import SimpleNamespace

from pipeline.aws import ssm


def fake_boto3(asked):
    def get_parameter(Name, WithDecryption):
        asked.append(Name)
        return {"Parameter": {"Value": "fake-value"}}

    client = SimpleNamespace(get_parameter=get_parameter)
    return SimpleNamespace(client=lambda service, region_name=None: client)


def test_default_loads_the_etl_parameters(monkeypatch):
    asked = []
    monkeypatch.setitem(sys.modules, "boto3", fake_boto3(asked))
    for env_var in ssm.PARAMS.values():
        monkeypatch.setenv(env_var, "before")

    ssm.load_ssm_params()

    assert asked == list(ssm.PARAMS)
    for env_var in ssm.PARAMS.values():
        assert os.environ[env_var] == "fake-value"


def test_enrichment_loads_only_what_it_needs(monkeypatch):
    asked = []
    monkeypatch.setitem(sys.modules, "boto3", fake_boto3(asked))
    for env_var in ssm.ENRICHMENT_PARAMS.values():
        monkeypatch.setenv(env_var, "before")
    monkeypatch.setenv("OPENWEATHER_API_KEY", "untouched")

    ssm.load_ssm_params(ssm.ENRICHMENT_PARAMS)

    assert asked == list(ssm.ENRICHMENT_PARAMS)
    assert os.environ["OPENAI_API_KEY"] == "fake-value"
    assert os.environ["OPENWEATHER_API_KEY"] == "untouched"
