import os

# SSM parameter name -> the env var name the pipeline expects
PARAMS = {
    "/city-air-tracker/dev/openweather-api-key": "OPENWEATHER_API_KEY",
    "/city-air-tracker/dev/supabase-url": "SUPABASE_URL",
    "/city-air-tracker/dev/supabase-key": "SUPABASE_KEY",
}


def load_ssm_params():
    """Fetch secrets from SSM and put them in env vars."""
    import boto3  # only available on Lambda, so import here

    client = boto3.client("ssm", region_name="us-east-2")

    # fetch each parameter one at a time (role allows GetParameter)
    for name, env_var in PARAMS.items():
        response = client.get_parameter(Name=name, WithDecryption=True)
        os.environ[env_var] = response["Parameter"]["Value"]
