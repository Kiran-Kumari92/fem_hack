"""Data-cleaning engine (no UI code here).

Six operations, each a small function that returns (cleaned_df, log_dict):
    text -> area -> dates -> price -> duplicates -> missing/invalid handling

Golden rules (from the competition brief):
  * the original DataFrame is NEVER modified (we always work on a copy)
  * we never invent data: unfixable values become blank and are FLAGGED in `dq_flags`
  * every operation reports exactly how many cells/records it corrected, removed or flagged
Columns are detected by name patterns, so the engine adapts to bookings / customers / payments.
"""
import re

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- column detection
DATE_HINTS = ("date", "_at", "_for")
PRICE_HINTS = ("price", "amount")
SKIP_CATEGORICAL = ("email", "phone", "name", "dq_flags")
MAX_CATEGORIES = 30           # a text column with <= 30 distinct values is treated as categorical
FLAG_COL = "dq_flags"

CANONICAL_AREAS = [
    "Clifton", "DHA", "FB Area", "Gulistan-e-Johar", "Gulshan-e-Iqbal", "Korangi",
    "Lyari", "Malir", "Nazimabad", "North Nazimabad", "PECHS", "Saddar",
]
CITY_ALIASES = {"khi": "Karachi", "karachi": "Karachi", "krachi": "Karachi"}


def _key(text):
    """Comparison key: lower-case letters/digits only ('Gulshan e Iqbal' -> 'gulshaneiqbal')."""
    return re.sub(r"[^a-z0-9]", "", str(text).lower())


# 'Nazimabad' and 'North Nazimabad' have different keys, so they are never merged.
AREA_LOOKUP = {_key(a): a for a in CANONICAL_AREAS}

ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}( \d{2}:\d{2}(:\d{2})?)?$")
DATE_FORMATS = [
    "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
    "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y",          # day-first (Pakistan convention)
    "%d-%m-%Y %H:%M", "%d-%m-%Y", "%d.%m.%Y", "%Y/%m/%d",
    "%d %b %Y", "%d %B %Y", "%b %d, %Y",
]
MIN_YEAR, MAX_YEAR = 2000, 2035
REFERENCE_KEYS = {"customer_id": "customers", "provider_id": "providers",
                  "service_id": "services", "booking_id": "bookings"}


def date_columns(df):
    return [c for c in df.columns if any(h in c.lower() for h in DATE_HINTS)]


def price_columns(df):
    return [c for c in df.columns if any(h in c.lower() for h in PRICE_HINTS)]


def area_columns(df):
    return [c for c in df.columns if c.lower() == "area" or c.lower().endswith("_area")]


def city_columns(df):
    return [c for c in df.columns if c.lower() == "city"]


def id_columns(df):
    return [c for c in df.columns if c.lower().endswith("_id")]


def categorical_columns(df):
    special = set(date_columns(df) + price_columns(df) + area_columns(df) + city_columns(df) + id_columns(df))
    cols = []
    for c in df.columns:
        if c in special or any(s in c.lower() for s in SKIP_CATEGORICAL):
            continue
        if df[c].dtype == object or str(df[c].dtype).startswith(("str", "string")):
            if df[c].nunique(dropna=True) <= MAX_CATEGORIES:
                cols.append(c)
    return cols


def plain_text_columns(df):
    """Text columns that only get whitespace trimming (names, emails, phones, IDs)."""
    special = set(date_columns(df) + price_columns(df) + area_columns(df) + city_columns(df)
                  + categorical_columns(df) + [FLAG_COL])
    return [c for c in df.columns if c not in special]


# ---------------------------------------------------------------- value-level helpers
def _squash(series):
    """Trim and collapse repeated spaces. Missing values stay missing."""
    s = series.astype("string")
    return s.str.strip().str.replace(r"\s+", " ", regex=True)


def fix_categorical(series):
    """Merge variants that differ only by case/spaces/punctuation into the most common spelling."""
    s = _squash(series)
    keys = s.map(lambda v: _key(v) if pd.notna(v) else None)
    canon = {}
    for k, grp in s.groupby(keys):
        canon[k] = grp.value_counts().idxmax()
    return pd.Series([canon[k] if k is not None and pd.notna(k) else v for k, v in zip(keys, s)],
                     index=series.index, dtype="string")


def fix_area(series):
    s = _squash(series)
    return s.map(lambda v: AREA_LOOKUP.get(_key(v), v) if pd.notna(v) else v).astype("string")


def fix_city(series):
    s = _squash(series)
    return s.map(lambda v: CITY_ALIASES.get(_key(v), v) if pd.notna(v) else v).astype("string")


def parse_dates(series):
    """Return (parsed datetimes, mask_nonblank, mask_already_iso). Unparseable -> NaT."""
    s = series.astype("string").str.strip()
    nonblank = s.notna() & (s != "")
    iso = nonblank & s.str.match(ISO_RE).fillna(False)
    parsed = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in DATE_FORMATS:
        todo = nonblank & parsed.isna()
        if not todo.any():
            break
        got = pd.to_datetime(s[todo], format=fmt, errors="coerce").astype("datetime64[ns]")
        parsed.loc[todo] = got
    out_of_range = parsed.notna() & ~parsed.dt.year.between(MIN_YEAR, MAX_YEAR)
    parsed[out_of_range] = pd.NaT
    return parsed, nonblank, iso


def parse_prices(series):
    """Return (numeric values, mask_text_amount_converted, mask_unparseable)."""
    s = series.astype("string").str.strip()
    nonblank = s.notna() & (s != "")
    stripped = (s.str.replace(r"(?i)pkr|rs\.?|₨|/-", "", regex=True)
                 .str.replace(",", "", regex=False).str.replace(r"\s+", "", regex=True))
    num = pd.to_numeric(stripped, errors="coerce")
    plain = pd.to_numeric(s, errors="coerce")
    text_converted = nonblank & plain.isna() & num.notna()
    unparseable = nonblank & num.isna()
    return num, text_converted, unparseable


def price_validity(num):
    """Return (non_positive_mask, extreme_mask, threshold). Outliers use Q3 + 10*IQR (very lenient)."""
    pos = num[num > 0].dropna()
    threshold = 1_000_000.0
    if len(pos) >= 10:
        q1, q3 = pos.quantile([0.25, 0.75])
        threshold = min(max(q3 + 10 * (q3 - q1), 5 * pos.median()), 1_000_000.0)
    return (num <= 0), (num > threshold), threshold


# ---------------------------------------------------------------- flags + logging
def _add_flag(df, mask, label):
    if FLAG_COL not in df.columns:
        df[FLAG_COL] = pd.Series([""] * len(df), index=df.index, dtype=object)
    mask = mask.reindex(df.index, fill_value=False).astype(bool)
    if mask.any():
        cur = df.loc[mask, FLAG_COL].astype(object)
        df.loc[mask, FLAG_COL] = np.where(cur == "", label, cur + "; " + label)


def _examples(pairs, limit=8):
    """pairs: iterable of (row_number, column, before, after) -> small preview DataFrame."""
    rows, seen = [], set()
    for r, c, b, a in pairs:
        if (c, str(b), str(a)) in seen:
            continue
        seen.add((c, str(b), str(a)))
        rows.append({"row": r, "column": c, "before": b, "after": a})
        if len(rows) >= limit:
            break
    return pd.DataFrame(rows, columns=["row", "column", "before", "after"])


def _log(key, name, description, corrected=0, removed=0, flagged=0, examples=None, details=None):
    return {
        "key": key, "name": name, "description": description,
        "corrected": int(corrected), "removed": int(removed), "flagged": int(flagged),
        "affected": int(corrected + removed + flagged),
        "examples": examples if examples is not None else pd.DataFrame(columns=["row", "column", "before", "after"]),
        "details": details or {},
    }


def _changed_pairs(before, after, col):
    ch = before.notna() & (before.astype("string") != after.astype("string"))
    return ch, [(i + 2, col, before[i], after[i]) for i in before.index[ch]]   # +2 = CSV line number


# ---------------------------------------------------------------- the six operations
def op_text(df, ctx):
    """Trim/collapse whitespace everywhere; merge case variants in categorical columns."""
    changed_cells, pairs, cols = 0, [], 0
    for c in categorical_columns(df):
        before, after = df[c], fix_categorical(df[c])
        ch, p = _changed_pairs(before, after, c)
        df[c], changed_cells, pairs = after, changed_cells + ch.sum(), pairs + p
        cols += int(ch.any())
    for c in plain_text_columns(df):
        before, after = df[c], _squash(df[c])
        ch, p = _changed_pairs(before, after, c)
        df[c], changed_cells, pairs = after, changed_cells + ch.sum(), pairs + p
        cols += int(ch.any())
    return df, _log("text", "Text Normalization",
                    "Trims spaces and merges spelling/case variants in categorical columns "
                    "(e.g. 'completed' -> 'Completed', 'jazz cash' -> 'JazzCash').",
                    corrected=changed_cells, examples=_examples(pairs), details={"columns_changed": cols})


def op_area(df, ctx):
    """Standardise area and city names using a dictionary of known Karachi areas."""
    changed, pairs = 0, []
    for c in area_columns(df):
        after = fix_area(df[c])
        ch, p = _changed_pairs(df[c], after, c)
        df[c], changed, pairs = after, changed + ch.sum(), pairs + p
    for c in city_columns(df):
        after = fix_city(df[c])
        ch, p = _changed_pairs(df[c], after, c)
        df[c], changed, pairs = after, changed + ch.sum(), pairs + p
    return df, _log("area", "Area Name Standardization",
                    "Fixes spacing, capitalisation and spelling of known area/city names using a mapping "
                    "dictionary. Different areas (e.g. Nazimabad vs North Nazimabad) are never merged.",
                    corrected=changed, examples=_examples(pairs),
                    details={"known_areas": len(CANONICAL_AREAS)})


def op_dates(df, ctx):
    """Convert mixed date formats to ISO (YYYY-MM-DD[ HH:MM:SS]); blank + flag invalid dates."""
    converted, invalid, pairs, per_col = 0, 0, [], {}
    for c in date_columns(df):
        parsed, nonblank, iso = parse_dates(df[c])
        bad = nonblank & parsed.isna()
        has_time = df[c].astype("string").str.contains(":", na=False).any()
        fmt = "%Y-%m-%d %H:%M:%S" if has_time else "%Y-%m-%d"
        new = parsed.dt.strftime(fmt).astype("string")
        moved = nonblank & ~iso & parsed.notna()
        pairs += [(i + 2, c, df.at[i, c], new[i]) for i in df.index[moved]]
        _add_flag(df, bad, f"invalid_date:{c}")
        df[c] = new
        converted += int(moved.sum()); invalid += int(bad.sum())
        per_col[c] = {"converted": int(moved.sum()), "invalid": int(bad.sum())}
    return df, _log("dates", "Date Normalization",
                    "Detects mixed formats (e.g. 28/05/2026 19:45), assumes day-first, and rewrites every "
                    "valid date as YYYY-MM-DD. Unreadable dates are blanked and flagged, not guessed.",
                    corrected=converted, flagged=invalid, examples=_examples(pairs), details=per_col)


def op_price(df, ctx):
    """Convert text amounts ('1500 PKR') to numbers; blank + flag negative/zero/extreme/unreadable prices."""
    converted, invalid, pairs, per_col = 0, 0, [], {}
    for c in price_columns(df):
        num, text_conv, unparse = parse_prices(df[c])
        nonpos, extreme, thr = price_validity(num)
        bad = nonpos.fillna(False) | extreme.fillna(False) | unparse
        pairs += [(i + 2, c, df.at[i, c], num[i]) for i in df.index[text_conv & ~bad]]
        pairs += [(i + 2, c, df.at[i, c], "blank (flagged)") for i in df.index[bad & df[c].notna()]]
        _add_flag(df, nonpos.fillna(False), f"price_not_positive:{c}")
        _add_flag(df, extreme.fillna(False), f"price_extreme:{c}")
        _add_flag(df, unparse, f"price_unreadable:{c}")
        num = num.mask(bad)
        if num.dropna().eq(num.dropna().round()).all():
            num = num.round().astype("Int64")
        df[c] = num
        converted += int((text_conv & ~bad).sum()); invalid += int(bad.sum())
        per_col[c] = {"text_converted": int((text_conv & ~bad).sum()), "non_positive": int(nonpos.sum()),
                      "extreme": int(extreme.sum()), "unreadable": int(unparse.sum()),
                      "extreme_threshold_pkr": round(float(thr))}
    return df, _log("price", "Price Conversion & Validation",
                    "Strips 'PKR', 'Rs', commas and converts amounts to numbers. Negative, zero and absurd "
                    "values (above Q3 + 10 x IQR) are blanked and flagged - never replaced by a guess.",
                    corrected=converted, flagged=invalid, examples=_examples(pairs), details=per_col)


def op_duplicates(df, ctx):
    """Remove exact duplicate rows (keeps the first copy)."""
    check_cols = [c for c in df.columns if c != FLAG_COL]
    dup = df.duplicated(subset=check_cols, keep="first")
    pairs = [(i + 2, "(entire row)", " | ".join(str(v) for v in df.loc[i, check_cols].tolist()[:4]) + " ...",
              "removed") for i in df.index[dup]]
    removed = int(dup.sum())
    return df.loc[~dup].copy(), _log("duplicates", "Duplicate Removal",
                                     "Finds rows that are identical in every column (after the steps above "
                                     "normalised them) and keeps only the first copy.",
                                     removed=removed, examples=_examples(pairs))


def op_missing(df, ctx):
    """Document (never fill) missing values and broken ID links by flagging the rows."""
    ref, flagged_rows, per_col, orphan_total = ctx.get("reference") or {}, pd.Series(False, index=df.index), {}, 0
    for c in df.columns:
        if c == FLAG_COL:
            continue
        blank = df[c].isna() | (df[c].astype("string").str.strip() == "")
        if blank.any():
            per_col[c] = int(blank.sum())
            _add_flag(df, blank, f"missing:{c}")
            flagged_rows |= blank
    orphans = orphan_mask_by_column(df, ref)
    for c, m in orphans.items():
        _add_flag(df, m, f"orphan_id:{c}")
        flagged_rows |= m
        orphan_total += int(m.sum())
    pairs = [(i + 2, c, "(blank)", "kept blank + flagged") for c, n in per_col.items()
             for i in df.index[df[c].isna()][:3]]
    return df, _log("missing", "Missing & Invalid Value Handling",
                    "Rule: no imputation. Blank values and IDs that do not exist in the reference tables "
                    "stay as they are and the row is flagged in the 'dq_flags' column for follow-up.",
                    flagged=int(flagged_rows.sum()), examples=_examples(pairs),
                    details={"missing_by_column": per_col, "orphan_ids": orphan_total})


OPERATIONS = [
    {"key": "text", "name": "Text Normalization", "icon": "text_fields", "func": op_text},
    {"key": "area", "name": "Area Name Standardization", "icon": "location_on", "func": op_area},
    {"key": "dates", "name": "Date Normalization", "icon": "event", "func": op_dates},
    {"key": "price", "name": "Price Conversion & Validation", "icon": "payments", "func": op_price},
    {"key": "duplicates", "name": "Duplicate Removal", "icon": "content_copy", "func": op_duplicates},
    {"key": "missing", "name": "Missing & Invalid Value Handling", "icon": "rule", "func": op_missing},
]
OP_KEYS = [o["key"] for o in OPERATIONS]


# ---------------------------------------------------------------- issue detection (used before AND after)
def orphan_mask_by_column(df, reference):
    """For every *_id column that has a clean reference table, mark IDs not found there."""
    out = {}
    own_key = df.columns[0] if len(df.columns) else None
    for c in id_columns(df):
        table = REFERENCE_KEYS.get(c.lower())
        if c == own_key or table not in (reference or {}) or c not in reference[table].columns:
            continue
        valid = set(reference[table][c].dropna())
        m = df[c].notna() & ~df[c].isin(valid)
        if m.any():
            out[c] = m
    return out


def detect_issues(df, reference=None):
    """Return {issue_name: boolean row mask} using the same rules as the cleaning operations."""
    n = df.index
    data_cols = [c for c in df.columns if c != FLAG_COL]
    masks = {k: pd.Series(False, index=n) for k in
             ("duplicate_rows", "missing_values", "mixed_date_formats", "invalid_dates",
              "text_amounts", "invalid_prices", "inconsistent_text", "orphan_ids")}
    masks["duplicate_rows"] = df.duplicated(subset=data_cols, keep="first")
    masks["missing_values"] = (df[data_cols].isna() | (df[data_cols].astype("string").apply(lambda s: s.str.strip()) == "")).any(axis=1)
    for c in date_columns(df):
        parsed, nonblank, iso = parse_dates(df[c])
        masks["mixed_date_formats"] |= nonblank & ~iso & parsed.notna()
        masks["invalid_dates"] |= nonblank & parsed.isna()
    for c in price_columns(df):
        num, text_conv, unparse = parse_prices(df[c])
        nonpos, extreme, _ = price_validity(num)
        masks["text_amounts"] |= text_conv
        masks["invalid_prices"] |= nonpos.fillna(False) | extreme.fillna(False) | unparse
    for c in categorical_columns(df):
        masks["inconsistent_text"] |= df[c].notna() & (df[c].astype("string") != fix_categorical(df[c]))
    for c in area_columns(df):
        masks["inconsistent_text"] |= df[c].notna() & (df[c].astype("string") != fix_area(df[c]))
    for c in city_columns(df):
        masks["inconsistent_text"] |= df[c].notna() & (df[c].astype("string") != fix_city(df[c]))
    for c in plain_text_columns(df):
        masks["inconsistent_text"] |= df[c].notna() & (df[c].astype("string") != _squash(df[c]))
    for m in orphan_mask_by_column(df, reference).values():
        masks["orphan_ids"] |= m
    return masks


# ---------------------------------------------------------------- pipeline
def validate_dataframe(df):
    """Raise ValueError with a plain message if the data cannot be cleaned at all."""
    if df is None or not isinstance(df, pd.DataFrame):
        raise ValueError("No dataset loaded.")
    if df.empty or df.shape[1] == 0:
        raise ValueError("The dataset is empty - there is nothing to clean.")


def run_pipeline(df, selected=None, reference=None, progress=None):
    """Run the selected operations in order on a COPY. Returns (clean_df, logs)."""
    validate_dataframe(df)
    work = df.copy(deep=True)
    ops = [o for o in OPERATIONS if selected is None or o["key"] in selected]
    if not ops:
        raise ValueError("Select at least one cleaning operation.")
    logs = []
    for i, op in enumerate(ops, start=1):
        if progress:
            progress(i - 1, len(ops), op["name"])
        try:
            work, log = op["func"](work, {"reference": reference})
        except Exception as exc:     # never hide the error - record it and stop with a clear message
            raise RuntimeError(f"Operation '{op['name']}' failed: {exc}") from exc
        log["icon"] = op["icon"]
        logs.append(log)
    if progress:
        progress(len(ops), len(ops), "Done")
    return work.reset_index(drop=True), logs


def preview_operation(df, key, reference=None):
    """Dry-run ONE operation on a copy of the raw data (nothing is stored or applied)."""
    op = next((o for o in OPERATIONS if o["key"] == key), None)
    if op is None:
        raise KeyError(f"Unknown operation: {key}")
    _, log = op["func"](df.copy(deep=True), {"reference": reference})
    log["icon"] = op["icon"]
    return log
