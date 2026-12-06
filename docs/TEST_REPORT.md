# Test Report - Sahulat Data Intelligence

Executed: 2026-12-06 15:26:45 · Runner: Python unittest · Duration: 82.7s
**Result: 28/28 passed**

Every 'Actual result' below was recorded by the test while it ran (not typed by hand).

| # | Test | Scenario | Expected | Actual result | Status |
|---|---|---|---|---|---|
| 1 | `test_01_loads_and_cleans` (NormalData) | load bookings_messy.csv and run all 6 operations | 8133 -> 8073 rows, 6 operations logged. | 8133 rows -> 8073 rows; 6 operations ran | **PASS** |
| 2 | `test_02_original_untouched` (NormalData) | compare raw data before/after pipeline | original DataFrame identical. | raw DataFrame is identical to its pre-cleaning copy | **PASS** |
| 3 | `test_03_duplicates_removed` (NormalData) | 60 planted duplicate rows | 60 removed, none left. | removed=60; duplicates left=0 | **PASS** |
| 4 | `test_04_dates_are_iso` (NormalData) | 402 booked_at values in DD/MM/YYYY | every booked_at matches YYYY-MM-DD HH:MM:SS. | all booked_at values are ISO formatted (402 converted) | **PASS** |
| 5 | `test_05_status_standardised` (NormalData) | lowercase 'completed', 'no-show' ... | exactly 5 canonical statuses. | statuses = ['Cancelled', 'Completed', 'In Progress', 'No-show', 'Pending'] | **PASS** |
| 6 | `test_06_no_invented_prices` (NormalData) | 149 blank prices | they stay blank (never imputed); invalid prices blanked + flagged. | blank prices 149 -> 178; all remaining prices > 0; max=24940 | **PASS** |
| 7 | `test_07_report_consistent` (NormalData) | build before/after report | score rises, rows match, issues listed. | quality score 91.1% -> 97.5%; 6 issue types | **PASS** |
| 8 | `test_08_idempotent` (NormalData) | clean the already-cleaned data again | nothing left to correct or remove. | second pass: 0 removed, 0 corrected | **PASS** |
| 9 | `test_09_exports_and_charts` (NormalData) | export CSV/JSON/ZIP and draw PNG charts | non-empty bytes, >= 3 PNGs (valid PNG header). | 4 PNG charts; zip=320,002 bytes | **PASS** |
| 10 | `test_10_invalid_dates_blank_and_flagged` (InvalidData) | '31/02/2026', 'not a date' | blanked, flagged invalid_date, valid DD/MM converted. | 2 invalid dates -> blank + flagged; '05/01/2026 09:30' -> '2026-01-05 09:30:00' | **PASS** |
| 11 | `test_11_price_cleaning` (InvalidData) | '1,500 PKR', 'Rs. 3000', '-5', 'abc', 9999999, blank | 1500 & 3000 numeric; bad ones blank + flagged; blank stays blank. | prices -> [1500, <NA>, <NA>, <NA>, <NA>, 2500, 3000] | **PASS** |
| 12 | `test_12_area_not_wrongly_merged` (InvalidData) | 'NORTH NAZIMABAD' vs 'Nazimabad' | stay two different areas; spacing/case fixed. | areas -> ['Clifton', 'North Nazimabad', 'Nazimabad', 'Gulshan-e-Iqbal'] | **PASS** |
| 13 | `test_13_orphan_id_flagged_not_dropped` (InvalidData) | customer_id C99999 not in customers table | row kept and flagged orphan_id. | orphan row kept; dq_flags = invalid_date:booked_at; price_unreadable:quoted_price_pkr; missing:booked_at; missing:quoted_price_pkr; orphan_id:customer_id | **PASS** |
| 14 | `test_14_status_variants_merged` (InvalidData) | completed/Completed/COMPLETED, no-show/No-show | one spelling each. | status values = ['Pending', 'completed', 'no-show'] | **PASS** |
| 15 | `test_15_text_amount_in_payments` (InvalidData) | real payments_messy.csv has '1570 PKR' style text | all amounts numeric after cleaning. | payments: 30 text amounts converted; methods=6 | **PASS** |
| 16 | `test_16_customers_areas` (InvalidData) | real customers_messy.csv (38 area spellings, KHI city) | 12 areas, 1 city, 1200 customers. | areas 38 -> 12; cities 2 -> 1; rows 1225 -> 1200 | **PASS** |
| 17 | `test_17_missing_file` (EdgeCases) | path does not exist | DataLoadError with a clear message (no crash). | DataLoadError: File not found: no\such\file.csv | **PASS** |
| 18 | `test_18_empty_inputs` (EdgeCases) | empty bytes, header-only CSV, empty DataFrame | controlled errors. | empty bytes / header-only CSV -> DataLoadError; empty DataFrame -> ValueError | **PASS** |
| 19 | `test_19_wrong_extension_and_binary` (EdgeCases) | .txt path and binary garbage | readable error. | non-CSV extension and undecodable bytes both raise DataLoadError | **PASS** |
| 20 | `test_20_unexpected_columns` (EdgeCases) | dataset with no date/price/area columns | pipeline still runs; nothing invented. | columns unchanged ['foo', 'bar']; rows 3 -> 2 | **PASS** |
| 21 | `test_21_no_operation_selected` (EdgeCases) | user unticks every operation | ValueError with a friendly message. | ValueError('Select at least one cleaning operation.') | **PASS** |
| 22 | `test_22_invalid_menu_input` (EdgeCases) | typing 'abc', '9', '' in the text menu | all rejected; menu never crashes. | menu rejected 'abc' and '9', asked to load data first, reported 'File not found', exited cleanly | **PASS** |
| 23 | `test_23_sparse_text_amount_unreadable` (EdgeCases) | all prices non-numeric | all blank + flagged, no exception. | both unreadable prices blanked and flagged | **PASS** |
| 24 | `test_24_empty_state_every_page` (Dashboard) | open the app with no dataset and visit all 7 pages | no exceptions; empty-state shown. | 7 pages rendered with no dataset and 0 exceptions | **PASS** |
| 25 | `test_25_load_clean_and_browse` (Dashboard) | load sample, press CLEAN DATA with all operations, visit all pages | 8133 -> 8073 rows, 0 exceptions. | rows 8133 -> 8073; quality 91.1% -> 97.5%; 7 pages OK | **PASS** |
| 26 | `test_26_partial_operations_and_reset` (Dashboard) | untick all but duplicate removal, clean, then reset | only 60 rows removed; reset clears results. | only 'Duplicate Removal' ran (1 log, 8073 rows); reset cleared clean_df | **PASS** |
| 27 | `test_27_export_center_enables_downloads` (Dashboard) | after cleaning press 'Generate all outputs' | report, charts and ZIP bytes exist in state. | report files=2, charts=4, zip=485,585 bytes | **PASS** |
| 28 | `test_28_state_survives_navigation` (Dashboard) | clean, then switch between pages | cleaning results are kept in session state. | cleaning results survived navigation between pages | **PASS** |

## The three mandatory test groups

- **Test 1 - Normal data**: `TestNormalData` (real bookings_messy.csv)
- **Test 2 - Invalid data**: `TestInvalidData` (invalid dates, text/negative/extreme prices, orphan IDs, case variants)
- **Test 3 - Edge cases**: `TestEdgeCases` (missing file, empty data, unexpected columns, invalid menu input)
- **Bonus - Dashboard**: `TestDashboard` (Streamlit app driven headlessly: load, clean, navigate, export)

Re-run with `python run_tests.py` (or `pytest -q`).