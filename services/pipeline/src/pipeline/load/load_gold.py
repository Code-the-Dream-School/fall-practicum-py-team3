from datetime import datetime, timedelta

from pipeline.db import get_supabase_client
from pipeline.extract.extract import CITIES
from pipeline.log import get_logger
from pipeline.run_tracking import fail_run, finish_run, start_run
from pipeline.transform.transform import REQUIRED, transform

logger = get_logger(__name__)


def _latest_gold_time(supabase, city):
    """Return the newest timestamp already in gold for this city, or None if empty."""
    rows = (
        supabase.table("gold_air_quality")
        .select("timestamp")
        .eq("city", city)
        .order("timestamp", desc=True)
        .limit(1)
        .execute()
        .data
    )
    return datetime.fromisoformat(rows[0]["timestamp"]) if rows else None


def load_gold():
    run_id = start_run(run_mode="gold")
    rows_extracted = 0
    rows_transformed = 0
    rows_loaded = 0
    supabase = get_supabase_client()

    try:
        # Pull one city at a time, walking forward by timestamp.
        # No OFFSET, so Postgres never skips rows and every page is an index lookup.
        raw_records = []
        latest_by_city = {}
        page_size = 1000

        for city in CITIES:
            before = len(raw_records)
            cursor = None

            # gold needs 24h of history for the rolling AQI average,
            # start reading 24h before the newest gold row (or from the beginning)
            latest = _latest_gold_time(supabase, city)
            latest_by_city[city] = latest
            cursor = (latest - timedelta(hours=24)).isoformat() if latest else None

            while True:
                query = (
                    supabase.table("raw_air_quality").select("*").eq("city", city).order("timestamp").limit(page_size)
                )
                # after the first page, pick up just past the last row we saw
                if cursor is not None:
                    query = query.gt("timestamp", cursor)

                batch = query.execute().data or []
                if not batch:
                    break

                raw_records.extend(batch)
                rows_extracted += len(batch)
                cursor = batch[-1]["timestamp"]

                if len(batch) < page_size:
                    break

            # no rows for a city usually means the name here doesn't match the table
            if len(raw_records) == before:
                logger.warning("No raw rows found for '%s'", city)
        logger.info("Fetched %s raw records.", len(raw_records))

        # transform rejects the whole batch if any row is missing a required
        # value, so drop incomplete rows first and report how many were skipped
        complete_records = [
            record for record in raw_records if all(record.get(field) is not None for field in REQUIRED)
        ]
        skipped = len(raw_records) - len(complete_records)
        if skipped:
            logger.warning("Skipped %s raw records with missing values.", skipped)
        raw_records = complete_records

        if not raw_records:
            logger.info("No raw records to transform.")
            finish_run(
                run_id,
                rows_extracted=rows_extracted,
                rows_transformed=rows_transformed,
                rows_loaded=rows_loaded,
            )
            return

        # transform raw records into gold records
        gold_records = transform(raw_records)

        rows_transformed = len(gold_records)

        if not gold_records:
            logger.info("No gold records to load.")
            finish_run(
                run_id,
                rows_extracted=rows_extracted,
                rows_transformed=rows_transformed,
                rows_loaded=rows_loaded,
            )
            return

        # keep one record per city and timestamp/remove duplicates
        unique_records = {}

        for record in gold_records:
            key = (record.city, record.timestamp)
            unique_records[key] = record

        gold_records = list(unique_records.values())

        # only save rows newer than what's already in gold; older rows were
        # fetched only as history for the 24h rolling average
        gold_records = [
            record
            for record in gold_records
            if latest_by_city.get(record.city) is None or record.timestamp > latest_by_city[record.city]
        ]

        # convert GoldAirQuality models to dictionaries
        gold_records = [record.model_dump(mode="json") for record in gold_records]

        # upsert gold records in batches of 500
        batch_size = 500

        for start in range(0, len(gold_records), batch_size):
            batch = gold_records[start : start + batch_size]
            supabase.table("gold_air_quality").upsert(batch, on_conflict="city,timestamp").execute()

            rows_loaded += len(batch)

        logger.info("Loaded %s gold records.", len(gold_records))

        finish_run(
            run_id,
            rows_extracted=rows_extracted,
            rows_transformed=rows_transformed,
            rows_loaded=rows_loaded,
        )

    except Exception as error:
        fail_run(
            run_id,
            error,
            rows_extracted=rows_extracted,
            rows_transformed=rows_transformed,
            rows_loaded=rows_loaded,
        )
        logger.error("Failed to load gold air quality records: %s.", error)
        raise


if __name__ == "__main__":
    load_gold()
