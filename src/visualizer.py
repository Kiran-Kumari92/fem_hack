"""Charts: interactive Plotly figures for the dashboard + static Matplotlib PNGs for export."""
import io

import matplotlib
matplotlib.use("Agg")                       # no display needed (works on servers / Streamlit Cloud)
import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .data_cleaner import area_columns, parse_prices, price_columns, price_validity

NAVY, GREEN, LIGHT_GREEN = "#142B43", "#218B50", "#EAF5EE"
BLUE, PURPLE, ORANGE, RED = "#2F6DB5", "#9B8FD6", "#E58A3A", "#D64545"
SERIES = [GREEN, BLUE, PURPLE, ORANGE, "#5BBF8A", "#6C8EAD", NAVY]
FONT = "Inter, Segoe UI, Roboto, Helvetica, Arial, sans-serif"


def _layout(fig, title=None, height=330):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=10, r=10, t=44 if title else 14, b=10),
                      title=dict(text=title, font=dict(size=15, color=NAVY), x=0.01) if title else None,
                      font=dict(family=FONT, size=12, color="#1E293B"), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=1.12, x=0.5, xanchor="center"))
    fig.update_xaxes(showgrid=False, linecolor="#E2E8F0")
    fig.update_yaxes(gridcolor="#EEF2F6", zeroline=False)
    return fig


# ---------------------------------------------------------------- data helpers
def _price_series(df):
    """Valid (positive, non-extreme) prices from the first price column, plus counts."""
    cols = price_columns(df)
    if not cols:
        return None, None, 0
    num, _, _ = parse_prices(df[cols[0]])
    nonpos, extreme, _ = price_validity(num)
    bad = nonpos.fillna(False) | extreme.fillna(False)
    return cols[0], num[num.notna() & ~bad], int(bad.sum() + num.isna().sum())


def _category_series(df, reference):
    """Best 'type of service' view: service category via the services table, else a categorical column."""
    services = (reference or {}).get("services")
    if services is not None and "service_id" in df.columns and "category" in services.columns:
        m = df["service_id"].map(services.set_index("service_id")["category"])
        if m.notna().any():
            return "Service category", m.dropna()
    for name in ("status", "method", "channel", "preferred_language", "gender"):
        if name in df.columns:
            return name.replace("_", " ").title(), df[name].dropna()
    return None, None


def _second_categorical(df, exclude=""):
    for name in ("status", "channel", "method", "preferred_language", "gender"):
        if name in df.columns and name.replace("_", " ").title() != exclude:
            return name.replace("_", " ").title(), df[name].dropna()
    return None, None


# ---------------------------------------------------------------- plotly figures
def fig_before_after(report):
    issues = report["issues"]
    labels = [i["issue"] for i in issues]
    fig = go.Figure()
    fig.add_bar(name="Before cleaning", x=labels, y=[i["before"] for i in issues], marker_color=NAVY,
                hovertemplate="%{x}<br>Before: %{y:,}<extra></extra>")
    fig.add_bar(name="After cleaning", x=labels, y=[i["after"] for i in issues], marker_color=GREEN,
                hovertemplate="%{x}<br>After: %{y:,}<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.35, xaxis_title="Issue type (records affected)", yaxis_title="Records")
    return _layout(fig, height=330)


def fig_quality_donut(score):
    fig = go.Figure(go.Pie(values=[score, max(0, 100 - score)], hole=0.74, sort=False, direction="clockwise",
                           marker=dict(colors=[GREEN, LIGHT_GREEN]), textinfo="none", hoverinfo="skip"))
    fig.add_annotation(text=f"<b>{score:.1f}%</b><br><span style='font-size:12px;color:#64748B'>Data Quality<br>Score</span>",
                       showarrow=False, font=dict(size=26, color=NAVY))
    fig.update_layout(showlegend=False, height=210, margin=dict(l=0, r=0, t=0, b=0), paper_bgcolor="rgba(0,0,0,0)")
    return fig


def fig_area_distribution(df):
    cols = area_columns(df)
    if not cols:
        return None
    s = df[cols[0]].dropna().value_counts().sort_values()
    fig = go.Figure(go.Bar(x=s.values, y=s.index, orientation="h", marker_color=GREEN,
                           hovertemplate="%{y}<br>%{x:,} records<extra></extra>"))
    fig.update_layout(xaxis_title="Number of records", yaxis_title="Area")
    return _layout(fig, height=360)


def fig_price_hist(df):
    col, prices, _ = _price_series(df)
    if col is None or prices is None or prices.empty:
        return None
    fig = px.histogram(prices, nbins=40, color_discrete_sequence=[GREEN])
    fig.update_traces(hovertemplate="PKR %{x}<br>%{y:,} records<extra></extra>", marker_line_color="white", marker_line_width=1)
    fig.add_vline(x=float(prices.median()), line_dash="dash", line_color=NAVY,
                  annotation_text=f"Median {prices.median():,.0f}", annotation_position="top right")
    fig.update_layout(xaxis_title="Price (PKR)", yaxis_title="Count", showlegend=False, bargap=0.05)
    return _layout(fig, height=330)


def fig_category_pie(df, reference):
    name, s = _category_series(df, reference)
    if s is None:
        return None, None
    vc = s.value_counts()
    fig = go.Figure(go.Pie(labels=vc.index, values=vc.values, hole=0.0, sort=False, marker=dict(colors=SERIES),
                           textinfo="percent", hovertemplate="%{label}<br>%{value:,} records (%{percent})<extra></extra>"))
    _layout(fig, height=320)
    fig.update_layout(legend=dict(orientation="h", x=0.5, xanchor="center", y=-0.02, yanchor="top"))
    return fig, name


def fig_second_categorical(df, exclude=""):
    name, s = _second_categorical(df, exclude)
    if s is None:
        return None, None
    vc = s.value_counts().sort_values(ascending=False)
    fig = go.Figure(go.Bar(x=vc.index, y=vc.values, marker_color=SERIES[: len(vc)] if len(vc) > 1 else GREEN,
                           hovertemplate="%{x}<br>%{y:,} records<extra></extra>"))
    fig.update_layout(xaxis_title=name, yaxis_title="Records")
    return _layout(fig, height=330), name


def fig_missing(report):
    mb = {c: v for c, v in report["missing_by_column"].items() if v["before"] or v["after"]}
    if not mb:
        return None
    fig = go.Figure()
    fig.add_bar(name="Before", x=list(mb), y=[v["before"] for v in mb.values()], marker_color=NAVY)
    fig.add_bar(name="After", x=list(mb), y=[v["after"] for v in mb.values()], marker_color=ORANGE)
    fig.update_layout(barmode="group", xaxis_title="Column", yaxis_title="Blank cells", bargap=0.35)
    return _layout(fig, height=330)


def fig_operations(report):
    ops = report["operations"]
    fig = go.Figure()
    for key, colour, label in (("corrected", GREEN, "Corrected"), ("removed", NAVY, "Removed"), ("flagged", ORANGE, "Flagged")):
        fig.add_bar(name=label, y=[o["name"] for o in ops], x=[o[key] for o in ops], orientation="h", marker_color=colour)
    fig.update_layout(barmode="stack", xaxis_title="Values / records affected", yaxis=dict(autorange="reversed"))
    return _layout(fig, height=320)


# ---------------------------------------------------------------- charts + insights bundle
def build_charts(df, report=None, reference=None):
    """Return a list of {key,title,fig,insight}. `df` = cleaned data (or raw if not cleaned yet)."""
    charts = []
    if report and report["issues"]:
        i = max(report["issues"], key=lambda x: x["before"])
        reduced = sum(x["before"] - x["after"] for x in report["issues"] if x["after"] < x["before"])
        charts.append({"key": "before_after", "title": "Before vs After: Data-Quality Issues", "fig": fig_before_after(report),
                       "insight": f"'{i['issue']}' was the largest issue ({i['before']:,} records); cleaning cleared {reduced:,} issue-records in total, "
                                  f"while blanks and unmatched IDs remain because they cannot be fixed without guessing."})
    fig = fig_area_distribution(df)
    if fig is not None:
        s = df[area_columns(df)[0]].dropna().value_counts()
        charts.append({"key": "area", "title": "Area-wise Record Distribution", "fig": fig,
                       "insight": f"{s.index[0]} has the most records ({s.iloc[0]:,}, {100 * s.iloc[0] / s.sum():.1f}%); {s.index[-1]} has the fewest ({s.iloc[-1]:,})."})
    fig = fig_price_hist(df)
    if fig is not None:
        col, p, bad = _price_series(df)
        charts.append({"key": "price", "title": f"Price Distribution ({col})", "fig": fig,
                       "insight": f"Median price is PKR {p.median():,.0f}; 50% of valid prices fall between PKR {p.quantile(.25):,.0f} and {p.quantile(.75):,.0f} "
                                  f"({len(p):,} valid values; {bad:,} blank/invalid excluded)."})
    fig, name = fig_category_pie(df, reference)
    if fig is not None:
        _, s = _category_series(df, reference)
        vc = s.value_counts()
        charts.append({"key": "category", "title": f"{name} Distribution", "fig": fig,
                       "insight": f"'{vc.index[0]}' is the largest group with {vc.iloc[0]:,} records ({100 * vc.iloc[0] / vc.sum():.1f}%)."})
    cat_name = _category_series(df, reference)[0] or ""
    fig, name = fig_second_categorical(df, exclude=cat_name)
    if fig is not None:
        _, s = _second_categorical(df, exclude=cat_name)
        vc = s.value_counts()
        charts.append({"key": "second_cat", "title": f"Records by {name}", "fig": fig,
                       "insight": f"'{vc.index[0]}' accounts for {100 * vc.iloc[0] / vc.sum():.1f}% of records ({vc.iloc[0]:,} of {vc.sum():,})."})
    if report:
        fig = fig_missing(report)
        if fig is not None:
            mb = report["missing_by_column"]
            top = max(mb, key=lambda k: mb[k]["after"])
            charts.append({"key": "missing", "title": "Missing-Value Breakdown by Column", "fig": fig,
                           "insight": f"'{top}' has the most blanks after cleaning ({mb[top]['after']:,}); blanked invalid values add to this count - nothing was invented."})
        charts.append({"key": "operations", "title": "Cleaning Operations Summary", "fig": fig_operations(report),
                       "insight": f"{report['totals']['corrected_values']:,} values corrected, {report['totals']['records_removed']:,} records removed, "
                                  f"{report['totals']['values_flagged']:,} values flagged for follow-up."})
    return charts


# ---------------------------------------------------------------- static PNGs (Matplotlib)
def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return buf.getvalue()


def static_charts(df, report, reference=None):
    """Return {filename: png_bytes} for at least 4 charts. Errors in one chart never stop the others."""
    out, plt.rcParams["font.size"] = {}, 11
    try:                                                              # 1 before vs after
        fig, ax = plt.subplots(figsize=(9, 4.5))
        iss = report["issues"]; x = range(len(iss)); w = 0.38
        ax.bar([i - w / 2 for i in x], [i["before"] for i in iss], w, label="Before cleaning", color=NAVY)
        ax.bar([i + w / 2 for i in x], [i["after"] for i in iss], w, label="After cleaning", color=GREEN)
        ax.set_xticks(list(x)); ax.set_xticklabels([i["issue"].replace(" ", "\n", 1) for i in iss], fontsize=8)
        ax.set_ylabel("Records affected"); ax.set_xlabel("Issue type"); ax.legend(frameon=False)
        ax.set_title("Before vs After: Data-Quality Issues", color=NAVY, fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
        out["01_before_vs_after.png"] = _png(fig)
    except Exception as exc:
        print(f"[chart error] before/after: {exc}")
    try:                                                              # 2 area distribution
        cols = area_columns(df)
        if cols:
            s = df[cols[0]].dropna().value_counts().sort_values()
            fig, ax = plt.subplots(figsize=(8, 5))
            ax.barh(s.index, s.values, color=GREEN); ax.set_xlabel("Number of records"); ax.set_ylabel("Area")
            ax.set_title("Area-wise Record Distribution", color=NAVY, fontweight="bold")
            ax.spines[["top", "right"]].set_visible(False)
            out["02_area_distribution.png"] = _png(fig)
    except Exception as exc:
        print(f"[chart error] area: {exc}")
    try:                                                              # 3 price distribution
        col, p, _ = _price_series(df)
        if col is not None and not p.empty:
            fig, ax = plt.subplots(figsize=(8, 4.5))
            ax.hist(p, bins=40, color=GREEN, edgecolor="white")
            ax.axvline(p.median(), color=NAVY, ls="--", label=f"Median PKR {p.median():,.0f}")
            ax.set_xlabel("Price (PKR)"); ax.set_ylabel("Count"); ax.legend(frameon=False)
            ax.set_title(f"Price Distribution ({col})", color=NAVY, fontweight="bold")
            ax.spines[["top", "right"]].set_visible(False)
            out["03_price_distribution.png"] = _png(fig)
    except Exception as exc:
        print(f"[chart error] price: {exc}")
    try:                                                              # 4 category distribution
        name, s = _category_series(df, reference)
        if s is not None:
            vc = s.value_counts()
            fig, ax = plt.subplots(figsize=(7, 5))
            ax.pie(vc.values, labels=vc.index, autopct="%1.1f%%", colors=SERIES[: len(vc)], startangle=90,
                   wedgeprops=dict(edgecolor="white"))
            ax.set_title(f"{name} Distribution", color=NAVY, fontweight="bold")
            out["04_category_distribution.png"] = _png(fig)
    except Exception as exc:
        print(f"[chart error] category: {exc}")
    return out
