# SAHULAT DATA INTELLIGENCE

**Smart Data Cleaning \& Analytics Platform** - Sahulat Python AI \& Data Science challenge (Data Cleaning track)

> The dataset is \*\*synthetic\*\* and supplied for the competition. No real people. No external APIs. Works offline.
> \*\*AI assistance disclosure:\*\* this project was built with the help of an AI coding assistant (Claude by Anthropic). I reviewed and can explain all code (see `docs/VIVA\_PREP.md`).

## Problem statement

Sahulat is a proposed Pakistani super app for booking, paying for and tracking everyday services. The starter `bookings\_messy.csv` (8,133 rows) contains duplicate rows, mixed date formats, missing/negative/extreme prices, inconsistent text and orphan customer IDs.
**Selected dataset:** `bookings\_messy.csv` - it has the richest mix of planted issues (the customers file mainly has area spelling problems, payments mainly text amounts). The engine also works on the other two files.

## Why it matters

Managers use bookings to decide pricing, provider supply and area demand. Duplicates inflate counts, bad prices distort revenue and inconsistent spellings split one area into many.

## Objectives \& features

Load/validate CSV · inspect · detect problems · choose + preview operations · clean (original preserved) · before/after report · 7 interactive Plotly charts with insights · export CSV/JSON/PNG/ZIP · text-menu CLI · 28 automated tests.

## Quick start (Windows CMD)

```
cd path\\to\\sahulat\_data\_intelligence
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

Browser opens at http://localhost:8501. Click **Load sample dataset** → **Data Cleaning** → **CLEAN DATA**.
Other commands: `python run\_tests.py` (tests + report) · `python run\_pipeline.py` (batch outputs) · `python -m src.cli` (text menu) · `python build\_presentation.py`.

## Project structure

```
sahulat\_data\_intelligence/
├── app.py                  Streamlit dashboard (UI only)
├── src/data\_loader.py      load + validate CSV
├── src/data\_cleaner.py     6 cleaning operations + issue detection
├── src/analyzer.py         before/after metrics, report, insights
├── src/visualizer.py       Plotly figures + Matplotlib PNGs
├── src/exporter.py         CSV / JSON / ZIP export
├── src/ui.py               CSS + HTML components
├── src/cli.py              optional text menu
├── data/original/          untouched starter files (3 messy CSVs)
├── data/reference/         clean tables used to check IDs / service categories
├── data/cleaned/           cleaned CSVs
├── output/charts/          PNG charts      output/reports/  JSON + CSV reports
├── tests/                  test\_cleaner.py, test\_app.py
├── docs/                   flowchart.md/.png, TEST\_REPORT.md, Sahulat\_Presentation.pptx,
│                           DEMO\_SCRIPT.md, VIVA\_PREP.md, DEPLOYMENT.md, screenshots/
├── run\_tests.py · run\_pipeline.py · build\_presentation.py
└── requirements.txt · .streamlit/config.toml · .gitignore
```

## Cleaning operations (run in this order)

1. **Text normalization** - trim spaces; merge case/spelling variants of categories (`completed`→`Completed`, `jazz cash`→`JazzCash`).
2. **Area standardization** - dictionary of the 12 Karachi areas; `KHI`→`Karachi`. `Nazimabad` and `North Nazimabad` are never merged.
3. **Date normalization** - mixed formats → `YYYY-MM-DD HH:MM:SS` (day-first). Unreadable dates → blank + flagged.
4. **Price conversion \& validation** - strips PKR/Rs/commas; negative, zero, unreadable or extreme (> Q3 + 10×IQR) → blank + flagged.
5. **Duplicate removal** - exact duplicate rows (after normalization), first copy kept.
6. **Missing \& invalid handling** - **no imputation**. Blanks and IDs missing from reference tables are flagged in `dq\_flags`.

Terms: *corrected* = repaired · *removed* = duplicate dropped · *flagged* = detected but NOT repaired.

## Actual results (bookings\_messy.csv)

|Metric|Before|After|
|-|-|-|
|Rows|8,133|8,073|
|Duplicate rows|60|0|
|Mixed-format dates|402|0|
|Inconsistent text|81|0|
|Invalid prices (20 ≤0, 10 extreme)|30|0 (blanked + flagged)|
|Blank cells (prices)|149|178 (blanks rise: invalid values are blanked, not guessed)|
|Orphan customer IDs|26|25 (1 sat in a removed duplicate)|
|Quality score (records with no issue)|91.1%|97.5%|

## Output files

`data/cleaned/\*\_cleaned.csv`, `output/reports/\*\_quality\_report.json`, `\*\_summary.csv`, `output/charts/\*.png`, `docs/TEST\_REPORT.md`.

## Testing

`python run\_tests.py` → 28 tests (normal, invalid, edge, dashboard) with recorded actual results in `docs/TEST\_REPORT.md`.

## Limitations \& future work

Dates assumed day-first; area dictionary is fixed (unknown spellings are left untouched); extreme-price rule is statistical, not catalogue-based; orphan check needs `data/reference/`; no persistence between sessions. Future: fuzzy area matching, price vs service-catalogue validation, database input, scheduled cleaning.                      **Author: Kiran Kumari**

