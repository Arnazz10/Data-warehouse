-- Streaming Data Warehouse: analysis query pack
-- Run from Python:
-- import duckdb
-- con = duckdb.connect("warehouse.db", read_only=True)
-- con.sql(open("queries.sql").read())

-- 1. Row counts by table
SELECT 'dim_dates' AS table_name, COUNT(*) AS row_count FROM dim_dates
UNION ALL
SELECT 'dim_shows', COUNT(*) FROM dim_shows
UNION ALL
SELECT 'dim_users', COUNT(*) FROM dim_users
UNION ALL
SELECT 'fact_ratings', COUNT(*) FROM fact_ratings;

-- 2. Core warehouse KPIs
SELECT
    ROUND(AVG(rating), 2) AS avg_rating,
    ROUND(AVG(watch_duration_mins), 2) AS avg_watch_duration_mins,
    ROUND(100.0 * AVG(CASE WHEN completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct
FROM fact_ratings;

-- 3. Top shows by average rating
SELECT
    s.title,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    COUNT(*) AS rating_events
FROM fact_ratings f
JOIN dim_shows s ON f.show_id = s.show_id
GROUP BY s.title
HAVING COUNT(*) >= 30
ORDER BY avg_rating DESC, rating_events DESC
LIMIT 10;

-- 4. Performance by platform
SELECT
    s.platform,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    ROUND(AVG(f.watch_duration_mins), 2) AS avg_watch_duration_mins,
    ROUND(100.0 * AVG(CASE WHEN f.completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct,
    COUNT(*) AS rating_events
FROM fact_ratings f
JOIN dim_shows s ON f.show_id = s.show_id
GROUP BY s.platform
ORDER BY avg_rating DESC;

-- 5. Subscription tier engagement
SELECT
    u.subscription_tier,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    ROUND(AVG(f.watch_duration_mins), 2) AS avg_watch_duration_mins,
    ROUND(100.0 * AVG(CASE WHEN f.completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct,
    COUNT(*) AS rating_events
FROM fact_ratings f
JOIN dim_users u ON f.user_id = u.user_id
GROUP BY u.subscription_tier
ORDER BY avg_rating DESC;

-- 6. Monthly trend in ratings
SELECT
    STRFTIME(d.date, '%Y-%m') AS month_key,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    COUNT(*) AS rating_events
FROM fact_ratings f
JOIN dim_dates d ON f.date_id = d.date_id
GROUP BY month_key
ORDER BY month_key;

-- 7. Genre mix by rating quality
SELECT
    s.genre,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    COUNT(*) AS rating_events
FROM fact_ratings f
JOIN dim_shows s ON f.show_id = s.show_id
GROUP BY s.genre
ORDER BY avg_rating DESC, rating_events DESC;

-- 8. Age-group viewing behavior
SELECT
    u.age_group,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    ROUND(AVG(f.watch_duration_mins), 2) AS avg_watch_duration_mins,
    ROUND(100.0 * AVG(CASE WHEN f.completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct,
    COUNT(*) AS rating_events
FROM fact_ratings f
JOIN dim_users u ON f.user_id = u.user_id
GROUP BY u.age_group
ORDER BY avg_rating DESC;

-- 9. Weekend versus weekday behavior
SELECT
    d.is_weekend,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    ROUND(AVG(f.watch_duration_mins), 2) AS avg_watch_duration_mins,
    COUNT(*) AS rating_events
FROM fact_ratings f
JOIN dim_dates d ON f.date_id = d.date_id
GROUP BY d.is_weekend
ORDER BY d.is_weekend;

-- 10. Quarterly trend for rating and completion
SELECT
    d.year,
    d.quarter,
    ROUND(AVG(f.rating), 2) AS avg_rating,
    ROUND(AVG(f.watch_duration_mins), 2) AS avg_watch_duration_mins,
    ROUND(100.0 * AVG(CASE WHEN f.completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct,
    COUNT(*) AS rating_events
FROM fact_ratings f
JOIN dim_dates d ON f.date_id = d.date_id
GROUP BY d.year, d.quarter
ORDER BY d.year, d.quarter;
