# Two-Minute Demo Script
**0:00-0:15 Problem.** "Sahulat's booking data is messy: 8,133 rows, 727 with issues - duplicates, mixed dates, bad prices."
**0:15-0:30 Load.** Open `streamlit run app.py`. Click *Load sample dataset* (bookings_messy.csv). Point at Overview KPIs.
**0:30-0:55 Explore.** *Dataset Explorer* → search "C99999" (orphan ID), show Columns & Missing tabs.
**0:55-1:20 Clean.** *Data Cleaning* → show 6 operations with counts, open one *Preview changes* (dates 28/05/2026 → 2026-05-28). Click **CLEAN DATA**; watch the progress bar.
**1:20-1:40 Results.** *Overview*: 8,133 → 8,073 rows, quality 91.1% → 97.5%. *Analytics*: area chart, price histogram, insight lines. Say honestly: "202 records remain flagged - we never invent prices."
**1:40-2:00 Export.** *Export Center* → **Generate all outputs** → download cleaned CSV and ZIP. Close: "Original data untouched, every number computed live, 28 tests pass."
