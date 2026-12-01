import os

from pipeline.aws.ssm import load_ssm_params

if os.environ.get("USE_SSM") == "true":
    load_ssm_params()

from pipeline.run_tracking import get_last_successful_run 
from pipeline.load.load import load_raw_backfill, load_raw_incremental
from pipeline.load.load_gold import load_gold
from pipeline.load.load_insight import load_insight
from pipeline.log import get_logger

logger = get_logger(__name__)


# Required by AWS Lambda: keep this func name and signature unchanged.
# Do not modify name or parameters.
# This handler is referenced in the dockerfile, so any
# changes here; must also be reflected in dockerfile.
def lambda_handler(event, context):

    try:
        logger.info("Starting pipeline.")

        if get_last_successful_run() is None:
            load_raw_backfill()
        else:
            load_raw_incremental()

        # calls transformation and load gold table
        load_gold()

        # transform hourly into daily data and load daily insight table
        load_insight()

        logger.info("Pipeline completed successfully.")

        return {"statusCode": 200, "body": "ok"}

    except Exception:
        logger.exception("Pipeline failed to complete.")
        raise
