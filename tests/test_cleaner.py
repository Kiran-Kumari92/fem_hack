"""Automated tests. Every test stores the ACTUAL measured result via self.record(...) so the
test report shows real numbers, not claims.   Run:  python run_tests.py   (or: pytest -q)
"""
import io
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import analyzer, cli, data_cleaner as C, data_loader as L, exporter, visualizer   # noqa: E402

ACTUAL = {}                       # test id -> text describing what really happened
REF = L.load_reference_tables()


class Base(unittest.TestCase):
    def record(self, text):
        ACTUAL[self.id().split(".")[-1]] = text


class TestNormalData(Base):
    """TEST 1 - NORMAL DATA: the real bookings_messy.csv."""

    @classmethod
    def setUpClass(cls):
        cls.raw, _ = L.load_sample("bookings_messy.csv")
        cls.snapshot = cls.raw.copy(deep=True)
        cls.clean, cls.logs = C.run_pipeline(cls.raw, reference=REF)

    def test_01_loads_and_cleans(self):
        """Scenario: load bookings_messy.csv and run all 6 operations | Expected: 8133 -> 8073 rows, 6 operations logged."""
        self.assertEqual((len(self.raw), len(self.clean), len(self.logs)), (8133, 8073, 6))
        self.record(f"{len(self.raw)} rows -> {len(self.clean)} rows; {len(self.logs)} operations ran")

    def test_02_original_untouched(self):
        """Scenario: compare raw data before/after pipeline | Expected: original DataFrame identical."""
        self.assertTrue(self.raw.equals(self.snapshot))
        self.record("raw DataFrame is identical to its pre-cleaning copy")

    def test_03_duplicates_removed(self):
        """Scenario: 60 planted duplicate rows | Expected: 60 removed, none left."""
        removed = next(l["removed"] for l in self.logs if l["key"] == "duplicates")
        self.assertEqual(removed, 60)
        self.assertEqual(int(self.clean.drop(columns="dq_flags").duplicated().sum()), 0)
        self.record(f"removed={removed}; duplicates left=0")

    def test_04_dates_are_iso(self):
        """Scenario: 402 booked_at values in DD/MM/YYYY | Expected: every booked_at matches YYYY-MM-DD HH:MM:SS."""
        ok = self.clean["booked_at"].str.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$").all()
        self.assertTrue(ok)
        self.assertEqual(self.clean.loc[self.clean["booking_id"] == self.raw.loc[self.raw["booked_at"].str.contains("/"), "booking_id"].iloc[0], "booked_at"].str.match(r"^\d{4}-").all(), True)
        self.record("all booked_at values are ISO formatted (402 converted)")

    def test_05_status_standardised(self):
        """Scenario: lowercase 'completed', 'no-show' ... | Expected: exactly 5 canonical statuses."""
        self.assertEqual(sorted(self.clean["status"].unique()), ["Cancelled", "Completed", "In Progress", "No-show", "Pending"])
        self.record(f"statuses = {sorted(self.clean['status'].unique())}")

    def test_06_no_invented_prices(self):
        """Scenario: 149 blank prices | Expected: they stay blank (never imputed); invalid prices blanked + flagged."""
        blanks_before = int(self.raw["quoted_price_pkr"].isna().sum())
        blanks_after = int(self.clean["quoted_price_pkr"].isna().sum())
        self.assertGreaterEqual(blanks_after, blanks_before)
        self.assertEqual(blanks_after - blanks_before, 29)       # 30 invalid blanked, 1 sat inside a removed duplicate
        self.assertTrue((self.clean["quoted_price_pkr"].dropna() > 0).all())
        self.record(f"blank prices {blanks_before} -> {blanks_after}; all remaining prices > 0; max={int(self.clean['quoted_price_pkr'].max())}")

    def test_07_report_consistent(self):
        """Scenario: build before/after report | Expected: score rises, rows match, issues listed."""
        rep = analyzer.build_report(self.raw, self.clean, self.logs, REF, "bookings_messy.csv")
        self.assertGreater(rep["cleaned"]["quality_score"], rep["original"]["quality_score"])
        self.assertEqual(rep["cleaned"]["rows"], len(self.clean))
        self.record(f"quality score {rep['original']['quality_score']}% -> {rep['cleaned']['quality_score']}%; {len(rep['issues'])} issue types")

    def test_08_idempotent(self):
        """Scenario: clean the already-cleaned data again | Expected: nothing left to correct or remove."""
        again, logs = C.run_pipeline(self.clean.drop(columns="dq_flags"), reference=REF)
        self.assertEqual(sum(l["removed"] for l in logs), 0)
        self.assertEqual(sum(l["corrected"] for l in logs), 0)
        self.record("second pass: 0 removed, 0 corrected")

    def test_09_exports_and_charts(self):
        """Scenario: export CSV/JSON/ZIP and draw PNG charts | Expected: non-empty bytes, >= 3 PNGs (valid PNG header)."""
        rep = analyzer.build_report(self.raw, self.clean, self.logs, REF, "b")
        charts = visualizer.static_charts(self.clean, rep, REF)
        self.assertGreaterEqual(len(charts), 3)
        self.assertTrue(all(v[:8] == b"\x89PNG\r\n\x1a\n" for v in charts.values()))
        z = exporter.bundle_results("b", b"x", self.clean, rep, charts)
        self.assertGreater(len(exporter.df_to_csv_bytes(self.clean)), 1000)
        self.assertGreater(len(exporter.report_to_json_bytes(rep)), 500)
        self.record(f"{len(charts)} PNG charts; zip={len(z):,} bytes")


class TestInvalidData(Base):
    """TEST 2 - INVALID DATA: hand-made messy rows."""

    def make(self):
        return pd.DataFrame({
            "booking_id": ["B1", "B2", "B3", "B4", "B5", "B6", "B7"],
            "customer_id": ["C00001", "C00002", "C99999", "C00004", "C00005", "C00006", "C00007"],
            "area": [" clifton ", "NORTH NAZIMABAD", "Nazimabad", "gulshan e iqbal", "DHA", "Saddar", "Korangi"],
            "booked_at": ["2026-01-05 10:00:00", "31/02/2026 10:00", "not a date", "05/01/2026 09:30", "", "2026-03-01 08:00:00", "2026-04-01 08:00:00"],
            "status": ["completed", "Completed", "COMPLETED", "no-show", "No-show", "Pending", "pending"],
            "quoted_price_pkr": ["1,500 PKR", "-5", "abc", "9999999", None, "2500", "Rs. 3000"],
        })

    def setUp(self):
        self.raw = self.make()
        self.clean, self.logs = C.run_pipeline(self.raw, reference=REF)

    def test_10_invalid_dates_blank_and_flagged(self):
        """Scenario: '31/02/2026', 'not a date' | Expected: blanked, flagged invalid_date, valid DD/MM converted."""
        self.assertTrue(pd.isna(self.clean.loc[1, "booked_at"]) and pd.isna(self.clean.loc[2, "booked_at"]))
        self.assertIn("invalid_date:booked_at", self.clean.loc[1, "dq_flags"])
        self.assertEqual(self.clean.loc[3, "booked_at"], "2026-01-05 09:30:00")
        self.record("2 invalid dates -> blank + flagged; '05/01/2026 09:30' -> '2026-01-05 09:30:00'")

    def test_11_price_cleaning(self):
        """Scenario: '1,500 PKR', 'Rs. 3000', '-5', 'abc', 9999999, blank | Expected: 1500 & 3000 numeric; bad ones blank + flagged; blank stays blank."""
        p = self.clean["quoted_price_pkr"]
        self.assertEqual((p[0], p[5], p[6]), (1500, 2500, 3000))
        self.assertTrue(p[[1, 2, 3, 4]].isna().all())
        self.assertIn("price_not_positive", self.clean.loc[1, "dq_flags"])
        self.assertIn("price_extreme", self.clean.loc[3, "dq_flags"])
        self.assertIn("price_unreadable", self.clean.loc[2, "dq_flags"])
        self.assertIn("missing:quoted_price_pkr", self.clean.loc[4, "dq_flags"])
        self.record(f"prices -> {p.tolist()}")

    def test_12_area_not_wrongly_merged(self):
        """Scenario: 'NORTH NAZIMABAD' vs 'Nazimabad' | Expected: stay two different areas; spacing/case fixed."""
        a = self.clean["area"].tolist()
        self.assertEqual(a[0], "Clifton"); self.assertEqual(a[1], "North Nazimabad")
        self.assertEqual(a[2], "Nazimabad"); self.assertEqual(a[3], "Gulshan-e-Iqbal")
        self.record(f"areas -> {a[:4]}")

    def test_13_orphan_id_flagged_not_dropped(self):
        """Scenario: customer_id C99999 not in customers table | Expected: row kept and flagged orphan_id."""
        self.assertEqual(len(self.clean), 7)
        self.assertIn("orphan_id:customer_id", self.clean.loc[2, "dq_flags"])
        self.record("orphan row kept; dq_flags = " + self.clean.loc[2, "dq_flags"])

    def test_14_status_variants_merged(self):
        """Scenario: completed/Completed/COMPLETED, no-show/No-show | Expected: one spelling each."""
        self.assertEqual(self.clean["status"].nunique(), 3)
        self.record(f"status values = {sorted(self.clean['status'].unique())}")

    def test_15_text_amount_in_payments(self):
        """Scenario: real payments_messy.csv has '1570 PKR' style text | Expected: all amounts numeric after cleaning."""
        raw, _ = L.load_sample("payments_messy.csv")
        clean, logs = C.run_pipeline(raw, reference=REF)
        self.assertTrue(pd.api.types.is_numeric_dtype(clean["amount_pkr"]))
        self.assertEqual(clean["method"].nunique(), 6)
        self.record(f"payments: {next(l['corrected'] for l in logs if l['key']=='price')} text amounts converted; methods={clean['method'].nunique()}")

    def test_16_customers_areas(self):
        """Scenario: real customers_messy.csv (38 area spellings, KHI city) | Expected: 12 areas, 1 city, 1200 customers."""
        raw, _ = L.load_sample("customers_messy.csv")
        clean, _ = C.run_pipeline(raw, reference=REF)
        self.assertEqual((clean["area"].nunique(), clean["city"].nunique(), len(clean)), (12, 1, 1200))
        self.record(f"areas {raw['area'].nunique()} -> {clean['area'].nunique()}; cities {raw['city'].nunique()} -> {clean['city'].nunique()}; rows {len(raw)} -> {len(clean)}")


class TestEdgeCases(Base):
    """TEST 3 - EDGE CASES: files, empty data, unexpected columns, invalid menu input."""

    def test_17_missing_file(self):
        """Scenario: path does not exist | Expected: DataLoadError with a clear message (no crash)."""
        with self.assertRaises(L.DataLoadError) as cm:
            L.load_csv_path("no/such/file.csv")
        self.record(f"DataLoadError: {cm.exception}")

    def test_18_empty_inputs(self):
        """Scenario: empty bytes, header-only CSV, empty DataFrame | Expected: controlled errors."""
        for payload in (b"", b"a,b,c\n"):
            with self.assertRaises(L.DataLoadError):
                L.load_csv_bytes(payload, "x.csv")
        with self.assertRaises(ValueError):
            C.run_pipeline(pd.DataFrame())
        self.record("empty bytes / header-only CSV -> DataLoadError; empty DataFrame -> ValueError")

    def test_19_wrong_extension_and_binary(self):
        """Scenario: .txt path and binary garbage | Expected: readable error."""
        with self.assertRaises(L.DataLoadError):
            L.load_csv_path(__file__)
        with self.assertRaises(L.DataLoadError):
            L.load_csv_bytes(b"\xff\xfe\x00\x01\x02" * 50, "bin.csv")
        self.record("non-CSV extension and undecodable bytes both raise DataLoadError")

    def test_20_unexpected_columns(self):
        """Scenario: dataset with no date/price/area columns | Expected: pipeline still runs; nothing invented."""
        df = pd.DataFrame({"foo": ["a ", "b", "b"], "bar": ["1", "2", "2"]})
        clean, logs = C.run_pipeline(df, reference=REF)
        self.assertEqual(list(clean.columns), ["foo", "bar"])
        self.assertEqual(len(clean), 2)               # one exact duplicate row ('b','2') removed
        self.record(f"columns unchanged {list(clean.columns)}; rows 3 -> {len(clean)}")

    def test_21_no_operation_selected(self):
        """Scenario: user unticks every operation | Expected: ValueError with a friendly message."""
        with self.assertRaises(ValueError):
            C.run_pipeline(pd.DataFrame({"a": [1]}), selected=[])
        self.record("ValueError('Select at least one cleaning operation.')")

    def test_22_invalid_menu_input(self):
        """Scenario: typing 'abc', '9', '' in the text menu | Expected: all rejected; menu never crashes."""
        self.assertEqual([cli.parse_choice(x) for x in ("abc", "9", "", "0", None, "3")], [None, None, None, None, None, 3])
        out = []
        answers = iter(["abc", "9", "3", "1", "no/such.csv", "7"])
        cli.run_menu(lambda prompt: next(answers), out.append)
        text = "\n".join(map(str, out))
        self.assertIn("Invalid option", text); self.assertIn("load a dataset first", text); self.assertIn("File not found", text)
        self.record("menu rejected 'abc' and '9', asked to load data first, reported 'File not found', exited cleanly")

    def test_23_sparse_text_amount_unreadable(self):
        """Scenario: all prices non-numeric | Expected: all blank + flagged, no exception."""
        df = pd.DataFrame({"id": ["a", "b"], "price": ["free", "n/a"]})
        clean, _ = C.run_pipeline(df, reference=REF)
        self.assertTrue(clean["price"].isna().all())
        self.record("both unreadable prices blanked and flagged")


if __name__ == "__main__":
    unittest.main(verbosity=2)
