#!/usr/bin/env python3
"""Build docs/index.html from data/estimates.csv and local figures.

No third-party packages required. Run `python3 build.py --help` for options.
"""
from __future__ import annotations

import argparse
import csv
import re
import shutil
import sys
from datetime import date
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / "docs"
ESTIMATES = ROOT / "data" / "estimates.csv"
IMAGES = DOCS / "assets" / "images"
EXTENSIONS = (".png", ".svg", ".webp", ".jpg", ".jpeg")
FIGURES = {
    "housing_yield": "Time series of the expected long-term housing yield",
    "forward_rate": "Comparison of the long-term housing yield and the UK 10-year, 15-year real forward rate",
}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def parse_number(value: str, field: str, line: int) -> Decimal:
    try:
        result = Decimal(value.strip())
    except (InvalidOperation, AttributeError):
        raise ValueError(f"CSV line {line}: invalid {field}: {value!r}") from None
    if not result.is_finite():
        raise ValueError(f"CSV line {line}: {field} must be finite")
    return result


def read_estimates(path: Path) -> list[tuple[date, Decimal, Decimal | None]]:
    rows = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required = {"month", "yield_pct", "se_pct"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("CSV must have month,yield_pct,se_pct columns")
        for line, row in enumerate(reader, start=2):
            month = (row["month"] or "").strip()
            if not re.fullmatch(r"\d{4}-\d{2}", month):
                raise ValueError(f"CSV line {line}: month must be YYYY-MM")
            try:
                period = date.fromisoformat(month + "-01")
            except ValueError:
                raise ValueError(f"CSV line {line}: invalid month {month!r}") from None
            if period in seen:
                raise ValueError(f"CSV line {line}: duplicate month {month}; revise existing row instead")
            seen.add(period)
            value = parse_number(row["yield_pct"], "yield_pct", line)
            se_raw = row["se_pct"]
            if se_raw is None:
                raise ValueError(f"CSV line {line}: missing se_pct field; use a trailing comma if unavailable")
            se = parse_number(se_raw, "se_pct", line) if se_raw.strip() else None
            if se is not None and se < 0:
                raise ValueError(f"CSV line {line}: standard error cannot be negative")
            rows.append((period, value, se))
    if not rows:
        raise ValueError("No estimates in CSV")
    return sorted(rows, key=lambda row: row[0], reverse=True)


def month_name(period: date) -> str:
    return f"{MONTHS[period.month - 1]} {period.year}"


def figure_path(stem: str) -> Path | None:
    matches = [IMAGES / (stem + ext) for ext in EXTENSIONS if (IMAGES / (stem + ext)).is_file()]
    if len(matches) > 1:
        raise ValueError(f"Multiple files for {stem}; keep only one: {', '.join(p.name for p in matches)}")
    return matches[0] if matches else None


def figure_html(stem: str, alt: str) -> str:
    path = figure_path(stem)
    if path is None:
        print(f"Warning: missing figure {stem}; showing a labeled placeholder.", file=sys.stderr)
        return (f'<div class="image-placeholder" role="img" aria-label="{escape(alt)} — image not supplied">'
                f'<strong>{escape(alt)}</strong><span>Local figure not supplied</span>'
                f'<code>assets/images/{stem}.png</code></div>')
    relative = path.relative_to(DOCS).as_posix()
    return f'<img src="{escape(relative)}" alt="{escape(alt)}">'


def validate_source(source: Path, *, image: bool = False) -> None:
    if not source.is_file() or not source.stat().st_size:
        raise ValueError(f"File missing or empty: {source}")
    if image and source.suffix.lower() not in EXTENSIONS:
        raise ValueError(f"Unsupported image format: {source.suffix}; use PNG, SVG, WebP or JPEG")


def install_figure(source: Path, stem: str) -> None:
    target = IMAGES / (stem + source.suffix.lower())
    IMAGES.mkdir(parents=True, exist_ok=True)
    if source.resolve() != target.resolve():
        shutil.copyfile(source, target)
    # Remove an old alternative format only after the replacement succeeds.
    for ext in EXTENSIONS:
        other = IMAGES / (stem + ext)
        if other != target and other.exists():
            other.unlink()


def build(rows: list[tuple[date, Decimal, Decimal | None]], history_count: int) -> None:
    period, value, se = rows[0]
    current = f"{month_name(period)}: {value:.2f}%"
    if se is not None:
        current += f' <span class="standard-error">({se:.2f})</span>'
    history = []
    for old_period, old_value, old_se in rows[1:history_count + 1]:
        text = f"{month_name(old_period)}: {old_value:.2f}%"
        if old_se is not None:
            text += f" ({old_se:.2f})"
        history.append(f"<li>{text}</li>")
    history_html = '<ul class="history">\n' + '\n'.join(history) + '\n</ul>' if history else ''
    template = Template((ROOT / "templates" / "index.html").read_text(encoding="utf-8"))
    html = template.substitute(
        latest_estimate=current,
        latest_month=month_name(period),
        history=history_html,
        yield_chart=figure_html("housing_yield", FIGURES["housing_yield"]),
        forward_chart=figure_html("forward_rate", FIGURES["forward_rate"]),
    )
    DOCS.mkdir(parents=True, exist_ok=True)
    target = DOCS / "index.html"
    target.write_text(html, encoding="utf-8")
    print(f"Built {target.relative_to(ROOT)} — {month_name(period)}: {value:.2f}% ({len(rows)} monthly observations)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--estimates", type=Path, help="Copy a replacement CSV into data/estimates.csv")
    parser.add_argument("--yield-chart", type=Path, help="Copy a replacement housing-yield figure")
    parser.add_argument("--forward-chart", type=Path, help="Copy a replacement forward-rate figure")
    parser.add_argument("--history", type=int, default=4, help="Number of previous months displayed (default: 4)")
    parser.add_argument("--strict", action="store_true", help="Fail if either figure is missing or empty")
    args = parser.parse_args()
    try:
        if args.history < 0:
            raise ValueError("--history must be nonnegative")
        source = args.estimates if args.estimates is not None else ESTIMATES
        rows = read_estimates(source)
        replacements = {"housing_yield": args.yield_chart, "forward_rate": args.forward_chart}
        # Validate all inputs before copying replacements or writing the page.
        for stem, incoming in replacements.items():
            if incoming is not None:
                validate_source(incoming, image=True)
            else:
                existing = figure_path(stem)
                if args.strict and (existing is None or not existing.stat().st_size):
                    raise ValueError(f"Missing or empty figure: {stem}; supply a local file")
                if existing is not None:
                    validate_source(existing, image=True)
        if source.resolve() != ESTIMATES.resolve():
            ESTIMATES.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, ESTIMATES)
        for stem, incoming in replacements.items():
            if incoming is not None:
                install_figure(incoming, stem)
        build(rows, args.history)
    except (OSError, ValueError, KeyError) as error:
        print(f"Build failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
