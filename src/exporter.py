"""Exporting: cleaned CSV, original CSV, JSON/CSV reports, chart PNGs and a ZIP bundle."""
import io
import json
import zipfile
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"


def df_to_csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8")


def report_to_json_bytes(report):
    return json.dumps(report, indent=2, default=str, ensure_ascii=False).encode("utf-8")


def report_to_summary_csv_bytes(report):
    """Flat CSV summary: one row per issue, then operations and totals."""
    rows = [{"section": "issue", "name": i["issue"], "before": i["before"], "after": i["after"],
             "detail": f"{i['treatment']} / {i['status']}"} for i in report["issues"]]
    rows += [{"section": "operation", "name": o["name"], "before": "", "after": "",
              "detail": f"corrected={o['corrected']}, removed={o['removed']}, flagged={o['flagged']}"} for o in report["operations"]]
    for k, v in (("rows", "rows"), ("missing_cells", "missing_cells"), ("clean_records", "clean_records"), ("quality_score_%", "quality_score")):
        rows.append({"section": "summary", "name": k, "before": report["original"][v], "after": report["cleaned"][v], "detail": ""})
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8")


def build_zip(files):
    """files: {path_in_zip: bytes}. Returns zip bytes."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


def write_outputs(dataset_stem, clean_df, report, charts=None, out_dir=None):
    """Save everything under output/ (relative to the project). Returns {label: Path}. Raises OSError on failure."""
    out = Path(out_dir) if out_dir else OUTPUT_DIR
    (out / "charts").mkdir(parents=True, exist_ok=True)
    (out / "reports").mkdir(parents=True, exist_ok=True)
    (BASE_DIR / "data" / "cleaned").mkdir(parents=True, exist_ok=True)
    paths = {}
    paths["cleaned_csv"] = BASE_DIR / "data" / "cleaned" / f"{dataset_stem}_cleaned.csv"
    paths["cleaned_csv"].write_bytes(df_to_csv_bytes(clean_df))
    paths["report_json"] = out / "reports" / f"{dataset_stem}_quality_report.json"
    paths["report_json"].write_bytes(report_to_json_bytes(report))
    paths["summary_csv"] = out / "reports" / f"{dataset_stem}_summary.csv"
    paths["summary_csv"].write_bytes(report_to_summary_csv_bytes(report))
    for name, data in (charts or {}).items():
        p = out / "charts" / name
        p.write_bytes(data)
        paths[f"chart:{name}"] = p
    return paths


def bundle_results(dataset_stem, raw_bytes, clean_df, report, charts):
    files = {f"original/{dataset_stem}.csv": raw_bytes,
             f"cleaned/{dataset_stem}_cleaned.csv": df_to_csv_bytes(clean_df),
             f"reports/{dataset_stem}_quality_report.json": report_to_json_bytes(report),
             f"reports/{dataset_stem}_summary.csv": report_to_summary_csv_bytes(report)}
    files.update({f"charts/{n}": d for n, d in (charts or {}).items()})
    return build_zip(files)
