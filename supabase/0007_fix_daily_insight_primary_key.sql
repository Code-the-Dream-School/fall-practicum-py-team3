-- Migratoin: 0007_fix_daily_insight_primary_key
-- Purpose: Enforce one daily insight per city and date

-- Remove old primary key
ALTER TABLE daily_insight 
DROP CONSTRAINT daily_insight_pkey;

-- Remove redundant non-unique index
DROP INDEX IF EXISTS daily_insight_city_date_idx;

-- Add new primary key
ALTER TABLE daily_insight
ADD CONSTRAINT daily_insight_pkey
PRIMARY KEY (city, date);