-- UP
-- allow gold and insight steps to label their runs
ALTER TABLE pipeline_runs DROP CONSTRAINT pipeline_runs_run_mode_check;

ALTER TABLE pipeline_runs
ADD CONSTRAINT pipeline_runs_run_mode_check
    CHECK (run_mode IN ('backfill', 'incremental', 'gold', 'insight'));