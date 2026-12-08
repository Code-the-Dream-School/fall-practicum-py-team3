# City Air Tracker Runbook

# Trigger

Trigger the run. From the repository root, activate the team’s configured Python environment. Confirm it points to the same Supabase project the dashboard uses, then run:
`python -m pipeline.orchestration.flow`

# Logs

Check the logs. In the same terminal, look for Extracted records for and note one city from this run. Use Portland if it appears. Wait for Pipeline succeeded. If you see Pipeline failed during, record the stage named in that message and stop there.

# Table

Check the table. Open the team project’s Supabase Table Editor. Select daily_insight and filter city to the city you noted in step 2. Choose a row and write down its date and aqi_24h_avg.

# Dashboard

Verify the dashboard. Open the City Air Tracker dashboard, select Daily, and choose the same city. Find the date you recorded. The check passes when the dashboard’s AQI matches aqi_24h_avg for that city and date.