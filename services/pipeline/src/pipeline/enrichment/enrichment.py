import json
import re
from datetime import datetime, timezone

from openai import OpenAI

from pipeline.config import settings
from pipeline.db import get_supabase_client
from pipeline.log import get_logger
from pipeline.run_tracking import fail_run, finish_run, start_run
from pipeline.transform.transform import aqi_category

logger = get_logger(__name__)

SENTENCE_BREAK_PATTERN = r"(?<=[.!?])\s+(?=[A-Z])"

ABBREVIATION_PATTERN = r"\b(?:U\.S\.|U\.K\.|D\.C\.|St\.|Mt\.|Ft\.|Dr\.|No\.)"


class LLMConfigError(RuntimeError):
    """The LLM cannot be used at all (for example a missing key). Stops the whole run."""


def fallback_template(record):
    category = aqi_category(round(record["aqi_24h_avg"]))
    date = record.get("date") or str(record["timestamp"])[:10]
    return (
        f"{record['city']}'s air quality on {date} was {category}, "
        f"with a 24-hour average AQI of {record['aqi_24h_avg']}."
    )


def check_record(record):
    """Return a short reason if the record can't be enriched, otherwise None."""
    if not record.get("city"):
        return "missing city"

    value = record.get("aqi_24h_avg")
    if value is None:
        return "missing aqi_24h_avg"
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return "invalid aqi_24h_avg (not a number)"
    if not 1 <= value <= 5:
        return "invalid aqi_24h_avg (must be between 1 and 5)"
    return None


BLOCKLIST = [
    "mask",
    "indoors",
    "outdoors",
    "asthma",
    "symptoms",
    "health",
    "exercise",
    "should",
    "avoid",
    "recommend",
]


def is_single_sentence(text):
    text = re.sub(ABBREVIATION_PATTERN, lambda m: m.group(0).replace(".", ""), text.strip())
    parts = [p for p in re.split(SENTENCE_BREAK_PATTERN, text) if p.strip()]
    return len(parts) == 1


def is_usable_insight(text):
    if not text or not isinstance(text, str):
        return False

    if not text.strip():
        return False

    # 300 characters max
    if len(text) > 300:
        return False

    # the prompt asks for exactly one sentence
    if not is_single_sentence(text):
        return False

    # reject words in the blocklist
    lowered = text.lower()
    for word in BLOCKLIST:
        if word in lowered:
            return False

    return True


# LLM stuff
PROMPT_VERSION = "insight-v1"
MODEL = "gpt-4o-mini"

# pagination for supabase
PAGE_SIZE = 1000

WRITER_PROMPT = (
    "You write exactly one plain-language sentence about one U.S. city's air "
    "quality for one day, for a general reader. You are given the city, the "
    "date, the 24-hour average AQI, and its category. Use only these facts. "
    "Do not add numbers, causes, places or dates that are not in the input. "
    "Do not compare with other days. Do not give health advice, predict air "
    "quality, or tell people what to do. "
    'Reply only as JSON: {"insight_text": "..."}.'
)

FEW_SHOT_EXAMPLES = [
    (
        {"city": "Boston", "date": "2026-11-05", "aqi_24h_avg": 1.2, "category": "Good"},
        "Boston's air was in the Good range on November 5, with a 24-hour average AQI of 1.2.",
    ),
    (
        {"city": "Denver", "date": "2026-11-06", "aqi_24h_avg": 2.0, "category": "Fair"},
        "A Fair day for air quality in Denver on November 6, averaging an AQI of 2.0 over 24 hours.",
    ),
    (
        {"city": "Houston", "date": "2026-11-07", "aqi_24h_avg": 3.0, "category": "Moderate"},
        "Houston's 24-hour average AQI came in at 3.0 on November 7, putting the day in the Moderate category.",
    ),
    (
        {"city": "Phoenix", "date": "2026-11-08", "aqi_24h_avg": 3.6, "category": "Poor"},
        "Phoenix recorded Poor air quality on November 8, with a 24-hour average AQI of 3.6.",
    ),
    (
        {"city": "Fresno", "date": "2026-11-09", "aqi_24h_avg": 4.8, "category": "Very Poor"},
        "Fresno's air quality on November 9 was Very Poor, based on a 24-hour average AQI of 4.8.",
    ),
]


def call_llm(record, client=None):
    if client is None:
        api_key = settings.openai_api_key
        if not api_key:
            raise LLMConfigError("OpenAI API key is not set. Check .env.")
        # timeout and retries are handled by the client for temporary API problems
        client = OpenAI(api_key=api_key, timeout=30.0, max_retries=2)

    facts = {
        "city": record["city"],
        "date": str(record.get("date") or record["timestamp"])[:10],
        "aqi_24h_avg": record["aqi_24h_avg"],
        "category": aqi_category(round(record["aqi_24h_avg"])),
    }

    messages = [{"role": "system", "content": WRITER_PROMPT}]

    for example_facts, example_text in FEW_SHOT_EXAMPLES:
        messages.append({"role": "user", "content": json.dumps(example_facts)})
        messages.append({"role": "assistant", "content": json.dumps({"insight_text": example_text})})

    messages.append({"role": "user", "content": json.dumps(facts)})

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        response_format={"type": "json_object"},
    )

    return json.loads(response.choices[0].message.content)


def enrich_record(record):
    if record.get("enriched_at"):
        return record

    result = dict(record)

    # missing or invalid data: don't call the LLM, record why
    problem = check_record(record)
    if problem:
        result["enriched_at"] = None
        result["enrichment_error"] = problem
        return result

    try:
        data = call_llm(record)
    except LLMConfigError:
        raise  # nothing can be enriched, so stop the run with a clear message
    except json.JSONDecodeError:
        data = None  # the reply wasn't valid JSON: handled as an invalid response below
    except Exception as e:
        # API failure (timeout, rate limit, network): leave it for the next run
        result["enriched_at"] = None
        result["enrichment_error"] = str(e)
        return result

    text = data.get("insight_text") if isinstance(data, dict) else None

    if is_usable_insight(text):
        result["insight_source"] = "llm"
        result["model"] = MODEL
    else:
        text = fallback_template(record)
        result["insight_source"] = "template"
        result["model"] = None

    result["insight_text"] = text
    result["prompt_version"] = PROMPT_VERSION
    result["enriched_at"] = datetime.now(timezone.utc).isoformat()
    result["enrichment_error"] = None  # clear any previous error if enrichment succeeds

    return result


def enrich_records(records):
    # run enrich_record on every record in the list
    results = []
    for r in records:
        try:
            results.append(enrich_record(r))
        except LLMConfigError:
            raise
        except Exception as e:
            # last safety net: one bad record never stops the batch
            failed = dict(r)
            failed["enriched_at"] = None
            failed["enrichment_error"] = f"unexpected error: {e}"
            results.append(failed)
    return results


# unenriched
def get_unenriched_records(client, limit=None):
    rows = []
    offset = 0

    while True:
        page = (
            client.table("daily_insight")
            .select("*")
            .is_("enriched_at", "null")
            .lt("date", datetime.now(timezone.utc).date().isoformat())
            .order("city")
            .order("date")
            .range(offset, offset + PAGE_SIZE - 1)
            .execute()
            .data
            or []
        )

        if limit is not None:
            remaining = limit - len(rows)
            page = page[:remaining]

        rows.extend(page)

        if limit is not None and len(rows) >= limit:
            break

        if len(page) < PAGE_SIZE:
            break

        offset += PAGE_SIZE

    return rows


def run_enrichment(client, batch_size=25, limit=None):
    run_id = start_run()
    rows_extracted = 0
    rows_transformed = 0
    rows_loaded = 0

    try:
        # read only rows that haven't been enriched yet (this is what makes reruns safe)
        # query = (
        #     client.table("daily_insight")
        #     .select("*")
        #     .is_("enriched_at", "null")
        # )
        # if limit:
        #     query = query.limit(limit)  # small test runs
        # rows = query.execute().data

        rows = get_unenriched_records(client, limit)

        # pipeline runs
        rows_extracted = len(rows)

        if not rows:
            logger.info("Nothing to enrich.")
            finish_run(
                run_id,
                rows_extracted=rows_extracted,
                rows_transformed=rows_transformed,
                rows_loaded=rows_loaded,
            )
            return []

        results = []
        for start in range(0, len(rows), batch_size):
            batch = rows[start : start + batch_size]
            batch_results = enrich_records(batch)
            results.extend(batch_results)

            rows_transformed += len(batch_results)

            # save enriched results to supabase
            client.table("daily_insight").upsert(batch_results, on_conflict="city,date").execute()
            rows_loaded += len(batch_results)

            logger.info("Enriched %s of %s", len(results), len(rows))

        failed = [r for r in results if r.get("enrichment_error")]
        logger.info("Enriched %s, failed %s.", len(results) - len(failed), len(failed))
        for r in failed[:10]:  # show the first few reasons
            logger.warning("  %s %s: %s", r.get("city"), r.get("timestamp"), r["enrichment_error"])
        finish_run(
            run_id,
            rows_extracted=rows_extracted,
            rows_transformed=rows_transformed,
            rows_loaded=rows_loaded,
        )
        return results

    except Exception as error:
        fail_run(
            run_id,
            error,
            rows_extracted=rows_extracted,
            rows_transformed=rows_transformed,
            rows_loaded=rows_loaded,
        )
        raise


if __name__ == "__main__":
    run_enrichment(get_supabase_client(), batch_size=25, limit=None)
