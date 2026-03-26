#!/usr/bin/env python3

"""Generate simple SVG charts from the DuckDB warehouse."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import duckdb


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CHART_DIR = ROOT / "output" / "charts"
DEFAULT_DB_PATH = ROOT / "warehouse.db"


def save_svg(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def format_number(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


def bar_chart_svg(
    title: str,
    labels: Iterable[str],
    values: Iterable[float],
    color: str,
    x_label: str,
) -> str:
    labels = list(labels)
    values = list(values)
    width = 920
    height = 540
    left = 90
    right = 40
    top = 80
    bottom = 110
    plot_width = width - left - right
    plot_height = height - top - bottom
    bar_gap = 22
    bar_width = max(24, (plot_width - bar_gap * (len(values) - 1)) / max(len(values), 1))
    max_value = max(values) if values else 1

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#f7f4ec"/>',
        f'<text x="{left}" y="42" font-size="28" font-family="Arial, sans-serif" fill="#1f2933">{title}</text>',
        f'<text x="{left}" y="68" font-size="14" font-family="Arial, sans-serif" fill="#52606d">{x_label}</text>',
        f'<line x1="{left}" y1="{top + plot_height}" x2="{left + plot_width}" y2="{top + plot_height}" stroke="#7b8794" stroke-width="2"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_height}" stroke="#7b8794" stroke-width="2"/>',
    ]

    for i in range(6):
        value = max_value * i / 5
        y = top + plot_height - (plot_height * i / 5)
        parts.append(
            f'<line x1="{left}" y1="{y}" x2="{left + plot_width}" y2="{y}" stroke="#d9e2ec" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left - 10}" y="{y + 5}" text-anchor="end" font-size="12" font-family="Arial, sans-serif" fill="#52606d">{format_number(value)}</text>'
        )

    for idx, (label, value) in enumerate(zip(labels, values)):
        x = left + idx * (bar_width + bar_gap)
        bar_height = 0 if max_value == 0 else (value / max_value) * plot_height
        y = top + plot_height - bar_height
        parts.append(
            f'<rect x="{x}" y="{y}" width="{bar_width}" height="{bar_height}" rx="6" fill="{color}"/>'
        )
        parts.append(
            f'<text x="{x + bar_width / 2}" y="{y - 8}" text-anchor="middle" font-size="12" font-family="Arial, sans-serif" fill="#1f2933">{format_number(value)}</text>'
        )
        parts.append(
            f'<text x="{x + bar_width / 2}" y="{top + plot_height + 20}" text-anchor="middle" font-size="11" font-family="Arial, sans-serif" fill="#52606d" transform="rotate(35 {x + bar_width / 2} {top + plot_height + 20})">{label}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def line_chart_svg(title: str, labels: Iterable[str], values: Iterable[float], color: str) -> str:
    labels = list(labels)
    values = list(values)
    width = 980
    height = 540
    left = 80
    right = 30
    top = 80
    bottom = 80
    plot_width = width - left - right
    plot_height = height - top - bottom
    min_value = min(values) if values else 0
    max_value = max(values) if values else 1
    value_span = max(max_value - min_value, 0.01)

    def x_pos(index: int) -> float:
        if len(values) == 1:
            return left + plot_width / 2
        return left + (plot_width * index / (len(values) - 1))

    def y_pos(value: float) -> float:
        return top + plot_height - ((value - min_value) / value_span) * plot_height

    points = " ".join(f"{x_pos(i)},{y_pos(v)}" for i, v in enumerate(values))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#eef7f1"/>',
        f'<text x="{left}" y="42" font-size="28" font-family="Arial, sans-serif" fill="#102a43">{title}</text>',
        f'<line x1="{left}" y1="{top + plot_height}" x2="{left + plot_width}" y2="{top + plot_height}" stroke="#7b8794" stroke-width="2"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_height}" stroke="#7b8794" stroke-width="2"/>',
    ]

    for i in range(5):
        value = min_value + value_span * i / 4
        y = y_pos(value)
        parts.append(
            f'<line x1="{left}" y1="{y}" x2="{left + plot_width}" y2="{y}" stroke="#d9e2ec" stroke-width="1"/>'
        )
        parts.append(
            f'<text x="{left - 10}" y="{y + 5}" text-anchor="end" font-size="12" font-family="Arial, sans-serif" fill="#52606d">{format_number(value)}</text>'
        )

    parts.append(
        f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>'
    )

    for idx, (label, value) in enumerate(zip(labels, values)):
        x = x_pos(idx)
        y = y_pos(value)
        parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>')
        parts.append(
            f'<text x="{x}" y="{y - 10}" text-anchor="middle" font-size="12" font-family="Arial, sans-serif" fill="#1f2933">{format_number(value)}</text>'
        )
        parts.append(
            f'<text x="{x}" y="{top + plot_height + 24}" text-anchor="middle" font-size="11" font-family="Arial, sans-serif" fill="#52606d">{label}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


def generate_charts(db_path: Path = DEFAULT_DB_PATH, chart_dir: Path = DEFAULT_CHART_DIR) -> Path:
    chart_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path), read_only=True)

    top_shows = con.sql(
        """
        SELECT s.title, ROUND(AVG(f.rating), 2) AS avg_rating
        FROM fact_ratings f
        JOIN dim_shows s ON f.show_id = s.show_id
        GROUP BY s.title
        HAVING COUNT(*) >= 30
        ORDER BY avg_rating DESC, COUNT(*) DESC
        LIMIT 5
        """
    ).fetchall()

    tier_completion = con.sql(
        """
        SELECT
            u.subscription_tier,
            ROUND(100.0 * AVG(CASE WHEN f.completed_series THEN 1 ELSE 0 END), 2) AS completion_rate_pct
        FROM fact_ratings f
        JOIN dim_users u ON f.user_id = u.user_id
        GROUP BY u.subscription_tier
        ORDER BY completion_rate_pct DESC
        """
    ).fetchall()

    monthly_trend = con.sql(
        """
        SELECT
            STRFTIME(d.date, '%Y-%m') AS month_key,
            ROUND(AVG(f.rating), 2) AS avg_rating
        FROM fact_ratings f
        JOIN dim_dates d ON f.date_id = d.date_id
        GROUP BY month_key
        ORDER BY month_key
        """
    ).fetchall()

    con.close()

    save_svg(
        chart_dir / "top_shows_avg_rating.svg",
        bar_chart_svg(
            "Top 5 Shows by Average Rating",
            [row[0] for row in top_shows],
            [float(row[1]) for row in top_shows],
            "#d97706",
            "Shows with at least 30 rating events",
        ),
    )

    save_svg(
        chart_dir / "subscription_completion_rate.svg",
        bar_chart_svg(
            "Completion Rate by Subscription Tier",
            [row[0] for row in tier_completion],
            [float(row[1]) for row in tier_completion],
            "#0f766e",
            "Percentage of viewing events marked as completed",
        ),
    )

    save_svg(
        chart_dir / "monthly_avg_rating_trend.svg",
        line_chart_svg(
            "Monthly Average Rating Trend",
            [row[0] for row in monthly_trend],
            [float(row[1]) for row in monthly_trend],
            "#2563eb",
        ),
    )

    return chart_dir


def main() -> None:
    chart_dir = generate_charts()
    print(f"Generated charts in {chart_dir}")


if __name__ == "__main__":
    main()
