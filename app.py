#!/usr/bin/env python3

"""Simple entry point for the streaming data warehouse project."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

from scripts.generate_charts import generate_charts
from scripts.load_to_duckdb import load_database


ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "output"
TERMINAL_DIR = OUTPUT_DIR / "terminal"
QUERY_DIR = OUTPUT_DIR / "query_results"
TABLE_DIR = OUTPUT_DIR / "db_tables"


def ensure_database(db_name: str, rebuild: bool) -> Path:
    db_path = ROOT / db_name
    if rebuild or not db_path.exists():
        load_database(ROOT, db_path)
    return db_path


def print_section(title: str) -> None:
    print(f"\n{title}")
    print("-" * len(title))


def fetch_dashboard_data(con: duckdb.DuckDBPyConnection) -> dict[str, object]:
    tables = [row[0] for row in con.sql("SHOW TABLES").fetchall()]
    counts = con.sql(
        """
        SELECT 'fact_ratings' AS table_name, COUNT(*) AS row_count FROM fact_ratings
        UNION ALL
        SELECT 'dim_users', COUNT(*) FROM dim_users
        UNION ALL
        SELECT 'dim_shows', COUNT(*) FROM dim_shows
        UNION ALL
        SELECT 'dim_dates', COUNT(*) FROM dim_dates
        """
    ).fetchall()
    kpis = con.sql(
        """
        SELECT
            ROUND(AVG(rating), 2) AS avg_rating,
            ROUND(AVG(watch_duration_mins), 2) AS avg_watch_duration_mins,
            ROUND(100.0 * AVG(CASE WHEN completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct
        FROM fact_ratings
        """
    ).fetchone()
    top_shows = con.sql(
        """
        SELECT
            s.title,
            ROUND(AVG(f.rating), 2) AS avg_rating,
            COUNT(*) AS rating_events
        FROM fact_ratings f
        JOIN dim_shows s ON f.show_id = s.show_id
        GROUP BY s.title
        HAVING COUNT(*) >= 30
        ORDER BY avg_rating DESC, rating_events DESC
        LIMIT 5
        """
    ).fetchall()
    return {
        "tables": tables,
        "counts": counts,
        "kpis": kpis,
        "top_shows": top_shows,
    }


def render_dashboard(db_path: Path, data: dict[str, object]) -> str:
    tables = data["tables"]
    counts = data["counts"]
    kpis = data["kpis"]
    top_shows = data["top_shows"]

    lines = [
        "Streaming Data Warehouse",
        "========================",
        f"Database: {db_path.name}",
        "",
        "Tables",
        "------",
        ", ".join(tables),
        "",
        "Row Counts",
        "----------",
    ]
    for table_name, row_count in counts:
        lines.append(f"{table_name:15} {row_count}")

    lines.extend(
        [
            "",
            "Core KPIs",
            "---------",
            f"Average rating        : {kpis[0]}",
            f"Average watch minutes : {kpis[1]}",
            f"Completion rate (%)   : {kpis[2]}",
            "",
            "Top 5 Shows",
            "-----------",
        ]
    )
    for title, avg_rating, rating_events in top_shows:
        lines.append(f"{title:18} rating={avg_rating}  events={rating_events}")

    return "\n".join(lines)


def export_outputs(db_path: Path) -> dict[str, Path]:
    TERMINAL_DIR.mkdir(parents=True, exist_ok=True)
    QUERY_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect(str(db_path), read_only=True)
    try:
        dashboard_data = fetch_dashboard_data(con)
        terminal_output = render_dashboard(db_path, dashboard_data)
        terminal_path = TERMINAL_DIR / "warehouse_summary.txt"
        terminal_path.write_text(f"{terminal_output}\n", encoding="utf-8")

        query_exports = {
            "core_kpis.csv": """
                SELECT
                    ROUND(AVG(rating), 2) AS avg_rating,
                    ROUND(AVG(watch_duration_mins), 2) AS avg_watch_duration_mins,
                    ROUND(100.0 * AVG(CASE WHEN completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct
                FROM fact_ratings
            """,
            "top_shows.csv": """
                SELECT
                    s.title,
                    ROUND(AVG(f.rating), 2) AS avg_rating,
                    COUNT(*) AS rating_events
                FROM fact_ratings f
                JOIN dim_shows s ON f.show_id = s.show_id
                GROUP BY s.title
                HAVING COUNT(*) >= 30
                ORDER BY avg_rating DESC, rating_events DESC
                LIMIT 10
            """,
            "platform_performance.csv": """
                SELECT
                    s.platform,
                    ROUND(AVG(f.rating), 2) AS avg_rating,
                    ROUND(AVG(f.watch_duration_mins), 2) AS avg_watch_duration_mins,
                    ROUND(100.0 * AVG(CASE WHEN f.completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct,
                    COUNT(*) AS rating_events
                FROM fact_ratings f
                JOIN dim_shows s ON f.show_id = s.show_id
                GROUP BY s.platform
                ORDER BY avg_rating DESC
            """,
            "subscription_tier_performance.csv": """
                SELECT
                    u.subscription_tier,
                    ROUND(AVG(f.rating), 2) AS avg_rating,
                    ROUND(AVG(f.watch_duration_mins), 2) AS avg_watch_duration_mins,
                    ROUND(100.0 * AVG(CASE WHEN f.completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct,
                    COUNT(*) AS rating_events
                FROM fact_ratings f
                JOIN dim_users u ON f.user_id = u.user_id
                GROUP BY u.subscription_tier
                ORDER BY avg_rating DESC
            """,
            "monthly_rating_trend.csv": """
                SELECT
                    STRFTIME(d.date, '%Y-%m') AS month_key,
                    ROUND(AVG(f.rating), 2) AS avg_rating,
                    COUNT(*) AS rating_events
                FROM fact_ratings f
                JOIN dim_dates d ON f.date_id = d.date_id
                GROUP BY month_key
                ORDER BY month_key
            """,
        }

        for filename, query in query_exports.items():
            target = QUERY_DIR / filename
            con.execute(f"COPY ({query}) TO '{target}' (HEADER, DELIMITER ',')")

        for table_name in dashboard_data["tables"]:
            target = TABLE_DIR / f"{table_name}.csv"
            con.execute(f"COPY {table_name} TO '{target}' (HEADER, DELIMITER ',')")
    finally:
        con.close()

    return {
        "terminal": terminal_path,
        "queries": QUERY_DIR,
        "tables": TABLE_DIR,
    }


def run_dashboard(db_path: Path) -> dict[str, Path]:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        dashboard_data = fetch_dashboard_data(con)
    finally:
        con.close()

    dashboard_text = render_dashboard(db_path, dashboard_data)
    print(dashboard_text)
    return export_outputs(db_path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the streaming data warehouse project from one command."
    )
    parser.add_argument(
        "--db",
        default="warehouse.db",
        help="DuckDB database file to use. Defaults to warehouse.db",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Rebuild the database from CSV source files before running.",
    )
    parser.add_argument(
        "--charts",
        action="store_true",
        help="Generate SVG charts after printing the dashboard.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    db_path = ensure_database(args.db, args.rebuild)
    output_paths = run_dashboard(db_path)

    print("\nOutput Folder")
    print("-------------")
    print(f"Terminal summary : {output_paths['terminal'].relative_to(ROOT)}")
    print(f"Query results    : {output_paths['queries'].relative_to(ROOT)}")
    print(f"DB table exports : {output_paths['tables'].relative_to(ROOT)}")

    if args.charts:
        chart_dir = generate_charts(db_path=db_path, chart_dir=OUTPUT_DIR / "charts")
        print(f"Charts           : {chart_dir.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
