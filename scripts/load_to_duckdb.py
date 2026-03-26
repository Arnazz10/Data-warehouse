#!/usr/bin/env python3

"""Load the streaming warehouse CSV files into a DuckDB database."""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb


TABLES = {
    "dim_dates": "dim_dates.csv",
    "dim_shows": "dim_shows.csv",
    "dim_users": "dim_users.csv",
    "fact_ratings": "fact_ratings.csv",
}


def load_database(base_dir: Path, db_path: Path) -> None:
    con = duckdb.connect(str(db_path))

    try:
        con.execute("DROP TABLE IF EXISTS fact_ratings")
        con.execute("DROP TABLE IF EXISTS dim_users")
        con.execute("DROP TABLE IF EXISTS dim_shows")
        con.execute("DROP TABLE IF EXISTS dim_dates")

        con.execute(
            """
            CREATE TABLE dim_dates (
                date_id INTEGER PRIMARY KEY,
                date DATE NOT NULL,
                year INTEGER NOT NULL,
                month INTEGER NOT NULL,
                month_name VARCHAR NOT NULL,
                quarter INTEGER NOT NULL,
                day_of_week VARCHAR NOT NULL,
                is_weekend BOOLEAN NOT NULL
            )
            """,
        )
        con.execute(
            """
            INSERT INTO dim_dates
            SELECT
                CAST(date_id AS INTEGER) AS date_id,
                CAST(date AS DATE) AS date,
                CAST(year AS INTEGER) AS year,
                CAST(month AS INTEGER) AS month,
                month_name,
                CAST(quarter AS INTEGER) AS quarter,
                day_of_week,
                CAST(is_weekend AS BOOLEAN) AS is_weekend
            FROM read_csv_auto(?, HEADER=TRUE)
            """,
            [str(base_dir / TABLES["dim_dates"])],
        )

        con.execute(
            """
            CREATE TABLE dim_shows (
                show_id INTEGER PRIMARY KEY,
                title VARCHAR NOT NULL,
                genre VARCHAR NOT NULL,
                platform VARCHAR NOT NULL,
                country VARCHAR NOT NULL,
                release_year INTEGER NOT NULL,
                seasons INTEGER NOT NULL,
                total_episodes INTEGER NOT NULL
            )
            """,
        )
        con.execute(
            """
            INSERT INTO dim_shows
            SELECT
                CAST(show_id AS INTEGER) AS show_id,
                title,
                genre,
                platform,
                country,
                CAST(release_year AS INTEGER) AS release_year,
                CAST(seasons AS INTEGER) AS seasons,
                CAST(total_episodes AS INTEGER) AS total_episodes
            FROM read_csv_auto(?, HEADER=TRUE)
            """,
            [str(base_dir / TABLES["dim_shows"])],
        )

        con.execute(
            """
            CREATE TABLE dim_users (
                user_id INTEGER PRIMARY KEY,
                age_group VARCHAR NOT NULL,
                subscription_tier VARCHAR NOT NULL,
                signup_date_id INTEGER NOT NULL
            )
            """,
        )
        con.execute(
            """
            INSERT INTO dim_users
            SELECT
                CAST(user_id AS INTEGER) AS user_id,
                age_group,
                subscription_tier,
                CAST(signup_date_id AS INTEGER) AS signup_date_id
            FROM read_csv_auto(?, HEADER=TRUE)
            """,
            [str(base_dir / TABLES["dim_users"])],
        )

        con.execute(
            """
            CREATE TABLE fact_ratings (
                fact_id INTEGER PRIMARY KEY,
                show_id INTEGER NOT NULL REFERENCES dim_shows(show_id),
                user_id INTEGER NOT NULL REFERENCES dim_users(user_id),
                date_id INTEGER NOT NULL REFERENCES dim_dates(date_id),
                rating DECIMAL(3,1) NOT NULL,
                watch_duration_mins INTEGER NOT NULL,
                completed_series BOOLEAN NOT NULL
            )
            """,
        )
        con.execute(
            """
            INSERT INTO fact_ratings
            SELECT
                CAST(fact_id AS INTEGER) AS fact_id,
                CAST(show_id AS INTEGER) AS show_id,
                CAST(user_id AS INTEGER) AS user_id,
                CAST(date_id AS INTEGER) AS date_id,
                CAST(rating AS DECIMAL(3,1)) AS rating,
                CAST(watch_duration_mins AS INTEGER) AS watch_duration_mins,
                CAST(completed_series AS BOOLEAN) AS completed_series
            FROM read_csv_auto(?, HEADER=TRUE)
            """,
            [str(base_dir / TABLES["fact_ratings"])],
        )
    finally:
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Load CSV source files into a DuckDB warehouse."
    )
    parser.add_argument(
        "--db",
        default="warehouse.db",
        help="Output DuckDB database path. Defaults to warehouse.db",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent.parent
    db_path = (base_dir / args.db).resolve()

    try:
        load_database(base_dir, db_path)
    except duckdb.IOException as exc:
        message = str(exc)
        if "Could not set lock on file" in message:
            raise SystemExit(
                "DuckDB could not write to the target database because it is "
                "open in another session. Close any Python or DuckDB process "
                "using the file, or load into a new file such as:\n"
                "python3 scripts/load_to_duckdb.py --db warehouse_rebuilt.db"
            ) from exc
        raise

    print(f"Loaded warehouse into {db_path}")


if __name__ == "__main__":
    main()
