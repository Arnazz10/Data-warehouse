# Streaming Data Warehouse in DuckDB

Small analytics warehouse project built on a star schema for streaming-platform viewing behavior. The project models ratings activity with one fact table and three dimensions, then answers business questions with SQL on top of DuckDB.

## Project Overview

- Warehouse engine: DuckDB
- Modeling approach: star schema
- Fact table: `fact_ratings`
- Dimension tables: `dim_dates`, `dim_shows`, `dim_users`
- Source files: CSV extracts loaded into DuckDB

## Schema Summary

### Fact table

`fact_ratings` stores one row per rating event with:

- `fact_id`
- `show_id`
- `user_id`
- `date_id`
- `rating`
- `watch_duration_mins`
- `completed_series`

### Dimension tables

- `dim_dates`: calendar attributes such as year, month, quarter, day of week, and weekend flag
- `dim_shows`: title, genre, platform, country, release metadata
- `dim_users`: age group, subscription tier, signup date key

The star schema diagram is available in [star_schema_diagram.txt](/home/arnab/datawarehouse_project/star_schema_diagram.txt).

## Dataset Size

- `fact_ratings`: 1,000 rows
- `dim_users`: 100 rows
- `dim_shows`: 20 rows
- `dim_dates`: 500 rows

## Project Files

- [queries.sql](/home/arnab/datawarehouse_project/queries.sql): reusable analysis queries
- [scripts/load_to_duckdb.py](/home/arnab/datawarehouse_project/scripts/load_to_duckdb.py): ETL/load script from CSV to DuckDB
- [scripts/generate_charts.py](/home/arnab/datawarehouse_project/scripts/generate_charts.py): generates SVG charts from warehouse data
- `output/`: generated artifacts including terminal summaries, query results, exported tables, and charts

## How To Run

### Quick start

Run the whole project from one command:

```bash
cd /home/arnab/datawarehouse_project
python3 app.py
```

That command now also creates a clean `output/` folder with:

- `output/terminal/warehouse_summary.txt`
- `output/query_results/*.csv`
- `output/db_tables/*.csv`

Rebuild from CSV and generate charts in one go:

```bash
python3 app.py --rebuild --charts
```

That additionally creates:

- `output/charts/top_shows_avg_rating.svg`
- `output/charts/subscription_completion_rate.svg`
- `output/charts/monthly_avg_rating_trend.svg`

### 1. Rebuild the warehouse from CSV files

```bash
cd /home/arnab/datawarehouse_project
python3 scripts/load_to_duckdb.py
```

If `warehouse.db` is already open in another Python session, load into a new file instead:

```bash
python3 scripts/load_to_duckdb.py --db warehouse_rebuilt.db
```

### 2. Query the warehouse interactively

```bash
cd /home/arnab/datawarehouse_project
python3
```

```python
import duckdb
con = duckdb.connect("warehouse.db", read_only=True)
print(con.sql("SHOW TABLES").fetchall())
print(con.sql("SELECT COUNT(*) FROM fact_ratings").fetchall())
```

### 3. Generate chart files

```bash
cd /home/arnab/datawarehouse_project
python3 scripts/generate_charts.py
```

## Business Questions And Answers

The answers below are based on the current contents of `warehouse.db`.

### 1. What does the warehouse look like at a high level?

The warehouse contains 1,000 rating events, 100 users, 20 shows, and 500 date records. Across all viewing events, the average rating is `5.50`, the average watch duration is `165.33` minutes, and the completion rate is `52.10%`.

### 2. Which shows perform best by average rating?

Among shows with at least 30 rating events, the top five are:

1. `You` with an average rating of `5.98`
2. `Lucifer` with an average rating of `5.92`
3. `Dark` with an average rating of `5.85`
4. `Stranger Things` with an average rating of `5.76`
5. `Breaking Bad` with an average rating of `5.68`

### 3. Which platform gets the strongest ratings?

`Prime Video` leads on average rating at `5.86`, followed by `HBO Max` at `5.57`. `Prime Video` also has the highest average watch duration at `167.72` minutes, while `Disney+` leads completion rate at `56.65%`.

### 4. How do subscription tiers differ?

`Standard` users give the highest average ratings at `5.70`. `Premium` users are close behind at `5.48` and generate the most rating events with `421`. `Basic` users have the highest completion rate at `53.91%`, despite having the lowest average rating at `5.26`.

### 5. Which genres are rated most favorably?

`Drama` leads with an average rating of `5.70`, followed by `Sci-Fi` at `5.58` and `Fantasy` at `5.56`. `Documentary` has the largest volume with `209` rating events, but its average rating is slightly lower at `5.53`.

### 6. How do ratings trend over time?

Ratings were strongest in `2021-04` with an average of `6.11`, and also performed well in `2020-01` at `5.97` and `2021-02` at `5.87`. The weakest month in this sample is `2021-01` at `5.07`.

### 7. Which age groups are most engaged?

The `25-34` group posts the highest average rating at `5.67` and the highest average watch duration at `169.32` minutes. The `18-24` group has the highest completion rate at `56.81%`, suggesting stronger follow-through even with a lower average rating of `5.37`.

### 8. Is there a weekday versus weekend difference?

Weekday viewing slightly outperforms weekend viewing in rating quality, with `5.52` versus `5.45`. Weekend sessions are longer on average, `167.77` minutes compared with `164.32`, but they do not score higher.

### 9. Which content countries perform best?

Shows tagged as originating from `France` lead with an average rating of `5.68`, followed by `Japan` at `5.57` and `India` at `5.52`. The largest volume comes from `Japan` with `255` rating events.

### 10. What does the quarterly trend say?

The strongest period in the warehouse is `2021 Q2`, with an average rating of `5.98` and a completion rate of `58.54%`. The weakest average rating appears in `2020 Q3` at `5.33`, while `2020 Q2` already shows a relatively strong completion rate of `57.07%`.

## Suggested Resume Bullets

- Built a streaming analytics warehouse in DuckDB using a star schema with one fact table and three dimensions for users, shows, and dates.
- Developed SQL analysis queries to evaluate ratings, watch duration, completion rate, content performance, and subscriber behavior across 1,000 fact rows.
- Automated CSV-to-DuckDB loading and generated reusable chart outputs to document analytical findings for a portfolio-ready data project.

## Notes

- The show metadata appears synthetic, so this project should be framed as a modeling and analytics exercise rather than a production-grade domain dataset.
- The chart outputs are generated as SVG files so they can be viewed directly in a browser or embedded in a portfolio README.
