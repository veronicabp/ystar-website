#!/usr/bin/env python3
"""Build the website from a completed ystar-dynamics release."""

import argparse
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd


ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--update-dir", type=Path, required=True,
        help="Research release folder containing clean/ and figures/",
    )
    args = parser.parse_args()

    try:
        source = args.update_dir / "clean" / "ystar_monthly_estimates.dta"
        monthly = pd.read_stata(source, columns=["year", "month", "ystar_monthly", "se_monthly"])
        monthly = monthly.dropna(subset=["ystar_monthly"]).sort_values(["year", "month"])
        dates = pd.to_datetime(monthly[["year", "month"]].assign(day=1))
        estimates = monthly.assign(month=dates.dt.strftime("%Y-%m")).rename(columns={
            "ystar_monthly": "yield_pct",
            "se_monthly": "se_pct",
        })
        figures = args.update_dir / "figures"
        with TemporaryDirectory(prefix="ystar-site-") as temp:
            csv_path = Path(temp) / "estimates.csv"
            estimates.to_csv(csv_path, columns=["month", "yield_pct", "se_pct"], index=False)
            result = subprocess.run(
                [
                    sys.executable, str(ROOT / "build.py"),
                    "--estimates", str(csv_path),
                    "--yield-chart", str(figures / "ystar_timeseries.png"),
                    "--forward-chart", str(figures / "realtime_updates_with_forward_monthly.png"),
                    "--strict",
                ],
                check=False,
            )
            return result.returncode
    except (OSError, ValueError, KeyError) as error:
        print(f"Website update failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
