import os

# SSM parameter name -> the env var name the pipeline expects
PARAMS = {
    "/cityairtracker/dev/openweather-api-key": "OPENWEATHER_API_KEY",
    "/cityairtracker/dev/supabase-url": "SUPABASE_URL",
    "/cityairtracker/dev/supabase-key": "SUPABASE_KEY",
}


def load_ssm_params():
    """Fetch secrets from SSM and put them in env vars."""
    import boto3
    
    client = boto3.client("ssm", region_name="us-east-2")

    response = client.get_parameters(
        Names=list(PARAMS.keys()),
        WithDecryption=True,
    )

    # stop early if any parameter is missing
    if response["InvalidParameters"]:
        raise RuntimeError(f"Missing SSM params: {response['InvalidParameters']}")

    for param in response["Parameters"]:
        os.environ[PARAMS[param["Name"]]] = param["Value"]