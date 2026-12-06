# Viva Preparation

## Function guide
- `data_loader.load_csv_path/bytes` - reads everything as text (`dtype=str`) so nothing is silently changed; raises `DataLoadError` with plain messages (missing file, wrong extension, empty, undecodable).
- `data_cleaner.run_pipeline` - copies the data, runs selected operations in order, wraps failures in a clear error.
- `op_text / op_area / op_dates / op_price / op_duplicates / op_missing` - the six operations; each returns (data, log with corrected/removed/flagged counts + before/after examples).
- `parse_dates` - tries ISO and day-first formats; impossible dates (31/02) become NaT → blank + flag.
- `parse_prices` + `price_validity` - strips PKR/Rs/commas; non-positive and > Q3+10·IQR values are invalid.
- `detect_issues` - the same rules used on raw and cleaned data, so before/after numbers are comparable.
- `analyzer.build_report` - before/after snapshot, issue table, totals, auto insights.
- `visualizer.build_charts / static_charts` - Plotly for dashboard, Matplotlib for PNG files.
- `exporter` - CSV/JSON/ZIP bytes; `write_outputs` saves under `output/`.
- `app.py` - UI only; session state keeps data, results and activity.

## Likely questions
1. **Why not fill missing prices with the median?** It would fabricate data and distort revenue; the brief forbids it. We flag instead.
2. **Why are blank cells higher after cleaning (149→178)?** 30 invalid prices were blanked (29 survive duplicate removal). Honest reporting.
3. **How do you avoid merging Nazimabad and North Nazimabad?** Mapping keys are the full normalised names; only exact-after-normalisation matches map.
4. **Why day-first dates?** Pakistan convention; verified: 402 values like 28/05/2026 have day > 12, so mm/dd is impossible.
5. **Why that outlier rule?** Q3+10·IQR is very lenient: flags only 9,999,999 sentinels (10), not real high bills.
6. **Is the original preserved?** Yes - `df.copy()`; a test asserts equality; original CSV is never written.
7. **What is the quality score?** % of records with no outstanding issue (dup, blank, bad format, orphan).
8. **What is `dq_flags`?** Per-row text listing unresolved problems for human follow-up.
9. **How is the dashboard kept in sync?** All metrics come from `build_report`; changing the dataset resets session state.
10. **Why reference tables?** To detect orphan IDs and map service_id → category.

## Limitations
Fixed area dictionary; day-first assumption; statistical price rule; flagged values need humans; single-user session; synthetic data only.
