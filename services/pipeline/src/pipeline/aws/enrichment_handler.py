"""AWS Lambda entry point for the LLM enrichment step.

Runs separately from the ETL Lambda (lambda_handler.py), so ingest and
enrichment can run and fail independently. Both Lambdas use the same container
image. This one is selected by overriding the image's handler with:
    pipeline.aws.enrichment_handler.enrichment_handler
"""

import json
import os

from pipeline.aws.ssm import ENRICHMENT_PARAMS, load_ssm_params

if os.environ.get("USE_SSM") == "true":
    load_ssm_params(ENRICHMENT_PARAMS)

from pipeline.db import get_supabase_client
from pipeline.enrichment.enrichment import run_enrichment
from pipeline.log import get_logger

logger = get_logger(__name__)

DEFAULT_LIMIT = 25
MAX_LIMIT = 300


def get_limit(event):
    """Read "limit" from the event: a whole number of 1 or more, capped at MAX_LIMIT."""
    if not isinstance(event, dict) or "limit" not in event:
        return DEFAULT_LIMIT
    value = event["limit"]
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("limit must be a whole number of 1 or more")
    return min(value, MAX_LIMIT)


def enrichment_handler(event, context):
    try:
        limit = get_limit(event)
        logger.info("Starting enrichment (limit=%s).", limit)

        # only rows without an insight are read, and results are upserted on
        # (city, timestamp), so running this again never repeats work
        results = run_enrichment(get_supabase_client(), limit=limit)

        failed = [r for r in results if r.get("enrichment_error")]
        summary = {
            "limit": limit,
            "processed": len(results),
            "enriched": len(results) - len(failed),
            "failed": len(failed),
        }

        # If every record failed, the whole run is probably broken (an invalid key,
        # an API outage). Raise, so it shows up as a Lambda error in logs and alarms.
        if results and len(failed) == len(results):
            raise RuntimeError(f"Enrichment failed for all {len(results)} records.")

        logger.info("Enrichment finished: %s", summary)
        return {"statusCode": 200, "body": json.dumps(summary)}

    except Exception:
        logger.exception("Enrichment failed to complete.")
        raise
