# The Long Term Housing Yield

A static version of the public [Google Sites page](https://sites.google.com/view/ystar-dynamics/home). The website builder uses the Python 3.10+ standard library. The research import uses pandas from the `ystar-dynamics` environment.

The published page uses the monthly estimates and both figures from the research release. The latest observation appears beside the main chart, followed by the previous four estimates.

## Project structure

```text
ystar-website/
├── build.py                   # Generate static HTML / import new data and charts
├── update_site.py             # Import the monthly estimates and finished charts
├── data/
│   └── estimates.csv          # Monthly data; edit or export from your pipeline
├── templates/
│   └── index.html             # Editable text and page layout
├── docs/                      # GitHub Pages publication directory
│   ├── .nojekyll
│   ├── index.html              # Generated: do not edit by hand
│   └── assets/
│       ├── style.css          # Editable styling
│       └── images/            # Local chart exports
└── README.md
```

## 1. Preview locally

From the website checkout:

```bash
python3 build.py --strict
python3 -m http.server 8000 --directory docs
```

Visit <http://localhost:8000>. Stop the server with Ctrl+C. Rebuild and refresh the browser after a change. You can also double-click `docs/index.html` to view it without a server.

## 2. Build from a research update

Run your usual `ystar-dynamics/code/update.py` from `ystar-dynamics/code` with the `ystar` environment activated. Its last step renders both figures in Python and writes them under the release's `figures/` directory. Then run this from the website checkout in the same environment, using the path to that completed release:

```bash
conda activate ystar
python update_site.py \
  --update-dir "/absolute/path/to/ystar-data/data/update_DD_MM_YY"
```

The website import reads `clean/ystar_monthly_estimates.dta`, copies `figures/ystar_timeseries.png` and `figures/realtime_updates_with_forward_monthly.png`, and runs `build.py --strict`. Each import replaces the full website estimate history so revisions carry through.

The comparison uses `uk10y15_real`, the UK 15-year real forward rate starting 10 years ahead. The research update uses the release's `clean/uk_interest_rates.dta` when available and falls back to `original/clean/uk_interest_rates.dta`. It prints the latest months for each series and for their overlap.

To refresh the rates for a release, place the monthly nominal and real workbooks in `raw/boe/glcnominalmonthedata/` and `raw/boe/glcrealmonthedata/` under that release. Use the [Bank of England monthly government liability curve archives](https://www.bankofengland.co.uk/statistics/yield-curves). Run the rate cleaner from `ystar-dynamics/code`:

```bash
python -c 'import sys; from clean.clean_interest_rates import get_boe_interest_rates; get_boe_interest_rates(sys.argv[1])' \
  "/absolute/path/to/ystar-data/data/update_DD_MM_YY"
```

To redraw an existing release with refreshed rates, run this from `ystar-dynamics/code`:

```bash
python analysis/update_figures.py \
  --update-dir "/absolute/path/to/ystar-data/data/update_DD_MM_YY" \
  --rates-file "/absolute/path/to/ystar-data/data/update_DD_MM_YY/clean/uk_interest_rates.dta"
```

## 3. Supply figures and estimates manually

### Figures

Copy your existing image files into `docs/assets/images/` using the following base names:

- `housing_yield.png` — the main time-series graph.
- `forward_rate.png` — the UK 10-year, 15-year real forward-rate comparison.

SVG, WebP and JPEG also work. Use one file per base name and run `python3 build.py --strict` to check both figures before publishing.

Alternatively let the script copy the images from your research output directory:

```bash
python3 build.py \
  --yield-chart /path/to/figures/ystar.png \
  --forward-chart /path/to/figures/forward.png \
  --strict
```

Only the published copies belong in the website repository. Your original source images remain unchanged.

### Monthly estimates

`data/estimates.csv` has three columns:

```csv
month,yield_pct,se_pct
2024-06,2.52,0.12
2024-07,2.75,0.15
2024-08,2.96,0.23
2024-09,2.77,0.18
2024-10,2.69,
```

- Use `YYYY-MM` for months and percentage units, not decimal fractions (2.69, not 0.0269).
- The standard error is in percentage points; leave the field blank if unavailable.
- Add new rows or replace values for revised months. Duplicate months are rejected.
- The builder sorts by month, selects the latest estimate and displays the previous four available observations. To display more, use `--history 8`.

To import a prepared CSV and chart files in one step, run:

```bash
python3 build.py \
  --estimates /path/to/output/monthly_estimates.csv \
  --yield-chart /path/to/output/ystar.png \
  --forward-chart /path/to/output/forward.png \
  --strict
```

This replaces the local website's input CSV and figure copies and rebuilds `docs/index.html`. To revise the static prose or links, edit `templates/index.html`. To change appearance, edit `docs/assets/style.css`.

## 4. Publish to GitHub Pages

Use the `ystar-website` GitHub repository. Check the existing remote with `git remote -v`. If you are starting from a folder without Git, run `git init -b main` first. If you need to add the remote, use `git remote add origin https://github.com/YOUR_USERNAME/ystar-website.git`.

Once the estimates and figures are in place, run these commands from the website checkout:

```bash
python3 build.py --strict
git add .gitignore README.md build.py update_site.py templates/ data/ docs/
git commit -m "Initial housing yield website"
git push -u origin main
```

On GitHub open **Settings → Pages → Build and deployment**. Choose **Deploy from a branch**, branch `main`, folder `/docs`, and Save. The site will be available at:

```text
https://YOUR_USERNAME.github.io/ystar-website/
```

A public repository is the simplest setup. GitHub Pages availability for private repositories depends on your plan. Make sure only public research outputs are committed (not underlying restricted data or credentials).

## 5. Publish subsequent updates

Run the research import in section 2 and review the result in `docs/index.html`. Then:

```bash
git add data/ docs/
git commit -m "Update monthly housing yield estimates"
git push
```

If you also changed the prose or code, stage the changed files. GitHub Pages rebuilds after the push. You can link to the GitHub Pages site from the original Google Sites page.
