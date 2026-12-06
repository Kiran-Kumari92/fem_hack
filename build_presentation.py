"""Builds docs/Sahulat_Presentation.pptx (5 slides) from the REAL report in output/reports/. Run: python build_presentation.py"""
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

R = Path(__file__).resolve().parent
rep = json.loads((R / "output/reports/bookings_messy_quality_report.json").read_text())
o, c, t = rep["original"], rep["cleaned"], rep["totals"]
iss = {i["key"]: i for i in rep["issues"]}
NAVY, GREEN, LIGHT, MUTED = RGBColor(0x14, 0x2B, 0x43), RGBColor(0x21, 0x8B, 0x50), RGBColor(0xEA, 0xF5, 0xEE), RGBColor(0x64, 0x74, 0x8B)

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def slide(title, n):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bar = s.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(1.15)); bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    tb = s.shapes.add_textbox(Inches(0.6), Inches(0.2), Inches(11), Inches(0.8)).text_frame
    tb.text = title; tb.paragraphs[0].font.size = Pt(32); tb.paragraphs[0].font.bold = True; tb.paragraphs[0].font.color.rgb = RGBColor(255, 255, 255)
    ft = s.shapes.add_textbox(Inches(0.6), Inches(7.05), Inches(12), Inches(0.3)).text_frame
    ft.text = f"Sahulat Data Intelligence · synthetic competition data · {n}/5"; ft.paragraphs[0].font.size = Pt(10); ft.paragraphs[0].font.color.rgb = MUTED
    return s


def bullets(s, items, x, y, w, h, size=20):
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "•  " + it; p.font.size = Pt(size); p.font.color.rgb = NAVY; p.space_after = Pt(10)


def stat(s, x, y, big, small, w=2.9):
    b = s.shapes.add_shape(5, Inches(x), Inches(y), Inches(w), Inches(1.45)); b.fill.solid(); b.fill.fore_color.rgb = LIGHT; b.line.fill.background()
    tf = b.text_frame; tf.text = big; p = tf.paragraphs[0]; p.font.size = Pt(34); p.font.bold = True; p.font.color.rgb = GREEN
    q = tf.add_paragraph(); q.text = small; q.font.size = Pt(13); q.font.color.rgb = NAVY


def pic(s, path, x, y, w):
    if (R / path).exists():
        s.shapes.add_picture(str(R / path), Inches(x), Inches(y), width=Inches(w))


s = slide("1 · The Problem", 1)
bullets(s, ["Sahulat books, pays for and tracks everyday services - every report depends on its booking data.",
            f"Our bookings file has {o['rows']:,} rows and {o['records_with_issues']:,} of them ({100 * o['records_with_issues'] / o['rows']:.1f}%) have a data-quality issue.",
            "Wrong totals, double-counted bookings, unusable prices and areas that do not group together mislead managers.",
            "Manual clean-up in Excel is slow, silent and cannot be audited."], 0.7, 1.5, 7.0, 5, 20)
stat(s, 8.2, 1.6, f"{iss['duplicate_rows']['before']}", "duplicate rows"); stat(s, 8.2, 3.2, f"{iss['mixed_date_formats']['before']}", "dates in a different format")
stat(s, 8.2, 4.8, f"{iss['invalid_prices']['before']}", "negative / extreme prices"); stat(s, 11.2, 1.6, f"{iss['missing_values']['before']}", "missing prices", 1.9)
stat(s, 11.2, 3.2, f"{iss['inconsistent_text']['before']}", "inconsistent text", 1.9); stat(s, 11.2, 4.8, f"{iss['orphan_ids']['before']}", "orphan customer IDs", 1.9)

s = slide("2 · Our Solution", 2)
bullets(s, ["Sahulat Data Intelligence: an offline Streamlit dashboard + Python cleaning engine.",
            "Load CSV → detect problems → choose & preview operations → clean → review report → export.",
            "Original data is never changed. Nothing is invented: unfixable values are blanked and flagged."], 0.6, 1.4, 5.0, 5, 17)
pic(s, "docs/screenshots/03_overview_after_cleaning.png", 6.2, 1.4, 6.3)

s = slide("3 · Technical Implementation", 3)
bullets(s, ["Text normalization (case / spacing variants)", "Area standardization (mapping dictionary)", "Date normalization (mixed → YYYY-MM-DD)",
            "Price conversion & validation (text, negative, extreme)", "Duplicate removal", "Missing / invalid handling (flag, never impute)"], 0.7, 1.5, 6.3, 5, 19)
bullets(s, ["Python 3 · Pandas · NumPy", "Plotly (interactive) · Matplotlib (PNG)", "Streamlit dashboard, session state",
            "Modules: loader · cleaner · analyzer · visualizer · exporter", "28 automated tests (unittest)"], 7.4, 1.5, 5.5, 5, 19)

s = slide("4 · Results and Insights (actual run)", 4)
stat(s, 0.6, 1.4, f"{o['rows']:,} → {c['rows']:,}", "rows (60 duplicates removed)", 3.6)
stat(s, 4.4, 1.4, f"{o['quality_score']}% → {c['quality_score']}%", "quality score (records with no issue)", 3.9)
stat(s, 8.5, 1.4, f"{t['corrected_values']:,}", "values corrected", 2.0); stat(s, 10.7, 1.4, f"{t['values_flagged']:,}", "values flagged, not guessed", 2.2)
pic(s, "output/charts/01_before_vs_after.png", 0.6, 3.1, 5.6); pic(s, "output/charts/03_price_distribution.png", 6.5, 3.1, 4.4)
bullets(s, [f"{c['records_with_issues']} records still need human review (blank prices, orphan IDs) - reported honestly."], 0.6, 6.4, 12, 0.6, 14)

s = slide("5 · Impact and Future Scope", 5)
bullets(s, ["Impact: trustworthy booking counts, revenue and area demand; auditable cleaning; faster reporting.",
            "Flags tell operations teams exactly which bookings need follow-up.",
            "Future: fuzzy matching for unknown area spellings, validate prices against the service catalogue, database/API integration, "
            "scheduled cleaning, Urdu / Roman Urdu text support, user accounts and audit history."], 0.7, 1.6, 12, 5, 22)
prs.save(R / "docs" / "Sahulat_Presentation.pptx")
print("saved docs/Sahulat_Presentation.pptx")
