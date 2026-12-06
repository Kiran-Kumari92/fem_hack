"""Data analysis: before/after metrics, the data-quality report and auto-generated insights."""
from datetime import datetime

import pandas as pd

from .data_cleaner import FLAG_COL, detect_issues, parse_prices, price_columns, price_validity

ISSUE_META = {
    # key: (label, treatment)
    "duplicate_rows": ("Duplicate rows", "Removed"),
    "missing_values": ("Records with blanks", "Left blank by design"),
    "mixed_date_formats": ("Mixed date formats", "Corrected"),
    "invalid_dates": ("Invalid dates", "Blanked + flagged"),
    "text_amounts": ("Text amounts ('1500 PKR')", "Corrected"),
    "invalid_prices": ("Invalid / extreme prices", "Blanked + flagged"),
    "inconsistent_text": ("Inconsistent text / areas", "Corrected"),
    "orphan_ids": ("Orphan IDs", "Flagged only"),
}


def _data_cols(df):
    return [c for c in df.columns if c != FLAG_COL]


def missing_cells(df):
    cols = _data_cols(df)
    blank = df[cols].isna() | (df[cols].astype("string").apply(lambda s: s.str.strip()) == "")
    return int(blank.to_numpy().sum())


def missing_by_column(df):
    cols = _data_cols(df)
    blank = df[cols].isna() | (df[cols].astype("string").apply(lambda s: s.str.strip()) == "")
    return {c: int(blank[c].sum()) for c in cols}


def quality_snapshot(df, reference=None):
    """All headline numbers for ONE dataframe (used for raw and for cleaned)."""
    masks = detect_issues(df, reference)
    any_issue = pd.Series(False, index=df.index)
    for m in masks.values():
        any_issue |= m
    total = len(df)
    clean_rows = int((~any_issue).sum())
    return {
        "rows": total, "columns": len(_data_cols(df)),
        "missing_cells": missing_cells(df),
        "issue_records": {k: int(v.sum()) for k, v in masks.items()},
        "records_with_issues": int(any_issue.sum()),
        "clean_records": clean_rows,
        "quality_score": round(100 * clean_rows / total, 1) if total else 0.0,
    }


def build_report(raw, clean, logs, reference=None, dataset_name="dataset"):
    """Full before/after report as a plain dict (JSON-serialisable)."""
    before, after = quality_snapshot(raw, reference), quality_snapshot(clean, reference)
    issues = []
    for key, (label, treatment) in ISSUE_META.items():
        b, a = before["issue_records"][key], after["issue_records"][key]
        if b == 0 and a == 0:
            continue
        if treatment in ("Removed", "Corrected"):
            status = "Resolved" if a == 0 else "Partly resolved"
        elif treatment == "Blanked + flagged":
            status = "Flagged (blank)" if a == 0 else "Unresolved"
        else:
            status = "Unresolved" if a else "Resolved"
        issues.append({"key": key, "issue": label, "before": b, "after": a, "treatment": treatment, "status": status})
    mb, ma = missing_by_column(raw), missing_by_column(clean)
    ops = [{"name": l["name"], "corrected": l["corrected"], "removed": l["removed"], "flagged": l["flagged"],
            "affected": l["affected"], "description": l["description"]} for l in logs]
    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "dataset_name": dataset_name,
        "note": "Synthetic Sahulat competition data. Missing values are never invented.",
        "original": before, "cleaned": after, "issues": issues, "operations": ops,
        "totals": {"corrected_values": sum(o["corrected"] for o in ops),
                   "records_removed": sum(o["removed"] for o in ops),
                   "values_flagged": sum(o["flagged"] for o in ops),
                   "operations_performed": len(ops)},
        "missing_by_column": {c: {"before": mb.get(c, 0), "after": ma.get(c, 0)} for c in mb},
        "flagged_records": int((clean[FLAG_COL] != "").sum()) if FLAG_COL in clean else 0,
    }
    report["insights"] = generate_insights(raw, clean, report)
    return report


def generate_insights(raw, clean, report):
    """Plain-English facts computed from the actual numbers (no hardcoded values)."""
    o, c, t = report["original"], report["cleaned"], report["totals"]
    out = [f"{o['records_with_issues']:,} of {o['rows']:,} records ({100 * o['records_with_issues'] / o['rows']:.1f}%) "
           f"had at least one data-quality issue; after cleaning {c['records_with_issues']:,} of {c['rows']:,} remain "
           f"(blank or unmatched values that cannot be fixed without guessing)."]
    by_key = {i["key"]: i for i in report["issues"]}
    if t["records_removed"]:
        out.append(f"{t['records_removed']:,} duplicate rows were removed, leaving {c['rows']:,} unique records.")
    if "mixed_date_formats" in by_key:
        out.append(f"{by_key['mixed_date_formats']['before']:,} records used a non-ISO date format (e.g. DD/MM/YYYY) and were converted to YYYY-MM-DD.")
    if "invalid_prices" in by_key:
        d = {k: v for col in price_columns(raw) for k, v in _price_detail(raw[col]).items()}
        out.append(f"{by_key['invalid_prices']['before']:,} invalid prices ({d.get('non_positive', 0)} not positive, "
                   f"{d.get('extreme', 0)} extreme) were blanked and flagged - not replaced with guesses.")
    if "text_amounts" in by_key:
        out.append(f"{by_key['text_amounts']['before']:,} text amounts such as '1500 PKR' were converted to numbers.")
    if "orphan_ids" in by_key:
        out.append(f"{by_key['orphan_ids']['after']:,} records reference IDs missing from the reference tables and are flagged.")
    mb = report["missing_by_column"]
    worst = max(mb, key=lambda k: mb[k]["after"]) if mb else None
    if worst and mb[worst]["after"]:
        out.append(f"'{worst}' has the most blanks after cleaning ({mb[worst]['after']:,}); they were kept blank on purpose.")
    out.append(f"Data-quality score moved from {o['quality_score']}% to {c['quality_score']}% "
               f"(share of records with no outstanding issue).")
    return out


def _price_detail(series):
    num, _, unparse = parse_prices(series)
    nonpos, extreme, _ = price_validity(num)
    return {"non_positive": int(nonpos.sum()), "extreme": int(extreme.sum()), "unreadable": int(unparse.sum())}


def dataset_overview(df):
    """Small dict for the dataset-summary card."""
    cols = _data_cols(df)
    return {"rows": len(df), "columns": len(cols), "missing_cells": missing_cells(df),
            "duplicate_rows": int(df.duplicated(subset=cols).sum()),
            "memory_kb": round(df.memory_usage(deep=True).sum() / 1024, 1)}


def column_info(df):
    """Per-column table: inferred type, non-null, missing %, unique values, example."""
    rows = []
    for c in _data_cols(df):
        s = df[c]
        num = pd.to_numeric(s, errors="coerce")
        if s.notna().any() and num.notna().sum() >= 0.9 * s.notna().sum():
            kind = "Numeric"
        elif s.notna().any() and s.astype("string").str.match(r"^\d{4}-\d{2}-\d{2}").fillna(False).mean() > 0.5:
            kind = "Date / time"
        else:
            kind = "Text"
        miss = int(s.isna().sum())
        rows.append({"column": c, "type": kind, "non_null": int(s.notna().sum()), "missing": miss,
                     "missing_%": round(100 * miss / len(df), 1) if len(df) else 0,
                     "unique": int(s.nunique(dropna=True)), "example": "" if s.dropna().empty else str(s.dropna().iloc[0])})
    return pd.DataFrame(rows)
