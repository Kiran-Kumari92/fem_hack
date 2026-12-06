"""Data loading: reading + validating CSV files (path or uploaded buffer).

Everything is read as TEXT (dtype=str) so no value is silently altered by pandas
before our cleaning rules see it (e.g. '1500 PKR' or '28/05/2026 19:45').
"""
import hashlib
import io
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent          # project root (relative paths only)
ORIGINAL_DIR = BASE_DIR / "data" / "original"
REFERENCE_DIR = BASE_DIR / "data" / "reference"


class DataLoadError(Exception):
    """Raised for any problem we can explain to the user in plain words."""


def list_sample_files():
    """CSV files shipped in data/original (the untouched starter data)."""
    return sorted(p.name for p in ORIGINAL_DIR.glob("*.csv"))


def _parse_csv(source, label):
    try:
        df = pd.read_csv(source, dtype=str, keep_default_na=True, skipinitialspace=False)
    except pd.errors.EmptyDataError:
        raise DataLoadError(f"'{label}' is empty - it has no rows or columns.")
    except pd.errors.ParserError as exc:
        raise DataLoadError(f"'{label}' is not a valid CSV file: {exc}")
    except UnicodeDecodeError:
        raise DataLoadError(f"'{label}' could not be decoded as text (is it really a CSV?).")
    if df.shape[1] == 0 or len(df) == 0:
        raise DataLoadError(f"'{label}' contains no data rows.")
    if df.columns.duplicated().any():
        raise DataLoadError(f"'{label}' has duplicate column names.")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def load_csv_path(path):
    """Load a CSV from a file path. Original file is only read, never written."""
    p = Path(path)
    if not p.exists():
        raise DataLoadError(f"File not found: {p}")
    if p.suffix.lower() != ".csv":
        raise DataLoadError(f"Expected a .csv file but got '{p.suffix}'.")
    df = _parse_csv(p, p.name)
    return df, p.read_bytes()


def load_csv_bytes(raw_bytes, label="uploaded file"):
    """Load a CSV from raw bytes (Streamlit upload). Returns (DataFrame, bytes)."""
    if not raw_bytes:
        raise DataLoadError(f"'{label}' is empty.")
    return _parse_csv(io.BytesIO(raw_bytes), label), raw_bytes


def load_sample(name):
    """Load one of the bundled starter files by name."""
    if name not in list_sample_files():
        raise DataLoadError(f"Unknown sample file: {name}")
    return load_csv_path(ORIGINAL_DIR / name)


def load_reference_tables():
    """Clean reference tables (used only to check IDs / add service categories)."""
    ref = {}
    for name in ("customers", "services", "providers", "bookings"):
        f = REFERENCE_DIR / f"{name}.csv"
        try:
            if f.exists():
                ref[name] = pd.read_csv(f, dtype=str)
        except Exception:        # reference data is optional - never block the app
            continue
    return ref


def file_fingerprint(raw_bytes):
    """Short hash used to detect that a *different* dataset was loaded."""
    return hashlib.md5(raw_bytes).hexdigest()[:12]
