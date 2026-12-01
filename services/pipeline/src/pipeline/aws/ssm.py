import os

# SSM parameter name -> the env var name the pipeline expects
PARAMS = {
    "/city-air-tracker/dev/openweather-api-key": "OPENWEATHER_API_KEY",
    "/city-air-tracker/dev/supabase-url": "SUPABASE_URL",
    "/city-air-tracker/dev/supabase-key": "SUPABASE_KEY",
}

ENRICHMENT_PARAMS = {
    "/city-air-tracker/dev/supabase-url": "SUPABASE_URL",
    "/city-air-tracker/dev/supabase-key": "SUPABASE_KEY",
    "/city-air-tracker/dev/openai-api-key": "OPENAI_API_KEY",
}


def load_ssm_params(params=None):
    """Fetch secrets from SSM and put them in env vars.

    params maps SSM parameter name -> env var name. Defaults to PARAMS (the ETL Lambda).
    """
    import boto3  # only available on Lambda, so import here

    if params is None:
        params = PARAMS

    client = boto3.client("ssm", region_name="us-east-2")

    # fetch each parameter one at a time (role allows GetParameter)
    for name, env_var in params.items():
        response = client.get_parameter(Name=name, WithDecryption=True)
        os.environ[env_var] = response["Parameter"]["Value"]
