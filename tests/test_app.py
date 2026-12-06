"""Dashboard test: drives the real Streamlit app headlessly (load -> clean -> visit every page)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from streamlit.testing.v1 import AppTest   # noqa: E402

from tests.test_cleaner import Base   # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app.py")
PAGES = [":material/home: Overview", ":material/database: Dataset Explorer", ":material/auto_fix_high: Data Cleaning",
         ":material/bar_chart: Analytics & Insights", ":material/description: Data Quality Report",
         ":material/download: Export Center", ":material/info: About Project"]


class TestDashboard(Base):
    """TEST 4 - DASHBOARD: the Streamlit app end to end."""

    def test_24_empty_state_every_page(self):
        """Scenario: open the app with no dataset and visit all 7 pages | Expected: no exceptions; empty-state shown."""
        at = AppTest.from_file(APP, default_timeout=60).run()
        for p in PAGES:
            at.session_state["nav"] = p
            at.run()
            self.assertEqual(len(at.exception), 0, f"{p}: {[e.value for e in at.exception]}")
        self.record("7 pages rendered with no dataset and 0 exceptions")

    def test_25_load_clean_and_browse(self):
        """Scenario: load sample, press CLEAN DATA with all operations, visit all pages | Expected: 8133 -> 8073 rows, 0 exceptions."""
        at = AppTest.from_file(APP, default_timeout=90).run()
        at.button(key="btn_sample").click().run()
        self.assertIsNotNone(at.session_state["raw_df"])
        at.session_state["nav"] = PAGES[2]
        at.run()
        at.button(key="btn_clean").click().run()
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        rep = at.session_state["report"]
        self.assertEqual((rep["original"]["rows"], rep["cleaned"]["rows"]), (8133, 8073))
        for p in PAGES:
            at.session_state["nav"] = p
            at.run()
            self.assertEqual(len(at.exception), 0, f"{p}: {[e.value for e in at.exception]}")
        self.record(f"rows {rep['original']['rows']} -> {rep['cleaned']['rows']}; quality {rep['original']['quality_score']}% -> {rep['cleaned']['quality_score']}%; 7 pages OK")

    def test_26_partial_operations_and_reset(self):
        """Scenario: untick all but duplicate removal, clean, then reset | Expected: only 60 rows removed; reset clears results."""
        at = AppTest.from_file(APP, default_timeout=90).run()
        at.button(key="btn_sample").click().run()
        at.session_state["nav"] = PAGES[2]
        at.run()
        for k in ("text", "area", "dates", "price", "missing"):
            at.checkbox(key=f"sel_{k}").uncheck()
        at.run()
        at.button(key="btn_clean").click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.session_state["clean_df"]), 8073)
        self.assertEqual(len(at.session_state["logs"]), 1)
        at.button(key="btn_reset").click().run()
        self.assertIsNone(at.session_state["clean_df"])
        self.record("only 'Duplicate Removal' ran (1 log, 8073 rows); reset cleared clean_df")

    def test_27_export_center_enables_downloads(self):
        """Scenario: after cleaning press 'Generate all outputs' | Expected: report, charts and ZIP bytes exist in state."""
        at = AppTest.from_file(APP, default_timeout=120).run()
        at.button(key="btn_sample").click().run()
        at.session_state["nav"] = PAGES[2]; at.run()
        at.button(key="btn_clean").click().run()
        at.session_state["nav"] = PAGES[5]; at.run()
        at.button(key="gen_all").click().run()
        self.assertEqual(len(at.exception), 0, [e.value for e in at.exception])
        ss = at.session_state
        self.assertTrue(ss["report_files"] and ss["charts_png"] and ss["bundle"])
        self.record(f"report files={len(ss['report_files'])}, charts={len(ss['charts_png'])}, zip={len(ss['bundle']):,} bytes")

    def test_28_state_survives_navigation(self):
        """Scenario: clean, then switch between pages | Expected: cleaning results are kept in session state."""
        at = AppTest.from_file(APP, default_timeout=90).run()
        at.button(key="btn_sample").click().run()
        at.session_state["nav"] = PAGES[2]; at.run()
        at.button(key="btn_clean").click().run()
        at.session_state["nav"] = PAGES[1]; at.run()
        at.session_state["nav"] = PAGES[0]; at.run()
        self.assertIsNotNone(at.session_state["clean_df"])      # survives navigation
        self.record("cleaning results survived navigation between pages")


if __name__ == "__main__":
    unittest.main(verbosity=2)
