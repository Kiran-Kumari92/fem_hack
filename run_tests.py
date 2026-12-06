"""Runs the whole test-suite and writes docs/TEST_REPORT.md (+ output/reports/test_results.json) from the REAL results."""
import json
import sys
import time
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from tests import test_app as TA   # noqa: E402
from tests import test_cleaner as T   # noqa: E402


class Collect(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.rows = []

    def _add(self, test, status, detail=""):
        doc = (test._testMethodDoc or "").strip()
        scen, _, exp = doc.partition("| Expected:")
        self.rows.append({"id": test.id().split(".")[-1], "group": test.__class__.__name__,
                          "scenario": scen.replace("Scenario:", "").strip(), "expected": exp.strip(),
                          "actual": T.ACTUAL.get(test.id().split(".")[-1], detail or "-"), "status": status})

    def addSuccess(self, test): super().addSuccess(test); self._add(test, "PASS")
    def addFailure(self, test, err): super().addFailure(test, err); self._add(test, "FAIL", str(err[1])[:200])
    def addError(self, test, err): super().addError(test, err); self._add(test, "ERROR", str(err[1])[:200])


def main():
    suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromModule(T), unittest.defaultTestLoader.loadTestsFromModule(TA)])
    t0 = time.time()
    res = unittest.TextTestRunner(resultclass=Collect, verbosity=2).run(suite)
    secs = time.time() - t0
    rows = sorted(res.rows, key=lambda r: r["id"])
    passed = sum(r["status"] == "PASS" for r in rows)
    md = [f"# Test Report - Sahulat Data Intelligence", "",
          f"Executed: {datetime.now():%Y-%m-%d %H:%M:%S} · Runner: Python unittest · Duration: {secs:.1f}s",
          f"**Result: {passed}/{len(rows)} passed**", "",
          "Every 'Actual result' below was recorded by the test while it ran (not typed by hand).", "",
          "| # | Test | Scenario | Expected | Actual result | Status |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        md.append(f"| {i} | `{r['id']}` ({r['group'].replace('Test', '')}) | {r['scenario']} | {r['expected']} | {r['actual']} | **{r['status']}** |".replace("\n", " "))
    md += ["", "## The three mandatory test groups", "",
           "- **Test 1 - Normal data**: `TestNormalData` (real bookings_messy.csv)",
           "- **Test 2 - Invalid data**: `TestInvalidData` (invalid dates, text/negative/extreme prices, orphan IDs, case variants)",
           "- **Test 3 - Edge cases**: `TestEdgeCases` (missing file, empty data, unexpected columns, invalid menu input)",
           "- **Bonus - Dashboard**: `TestDashboard` (Streamlit app driven headlessly: load, clean, navigate, export)", "",
           "Re-run with `python run_tests.py` (or `pytest -q`)."]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "TEST_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    (ROOT / "output" / "reports").mkdir(parents=True, exist_ok=True)
    (ROOT / "output" / "reports" / "test_results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(f"\n{passed}/{len(rows)} tests passed. Report: docs/TEST_REPORT.md")
    return 0 if res.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
