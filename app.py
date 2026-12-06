"""SAHULAT DATA INTELLIGENCE - Streamlit dashboard.

Run:  streamlit run app.py
UI code only: all cleaning / analysis logic lives in src/.
"""
import traceback
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from src import analyzer as A
from src import data_cleaner as C
from src import data_loader as L
from src import exporter as X
from src import ui
from src import visualizer as V
from src.ui import card_title, esc, h, insight, kpi

st.set_page_config(page_title="Sahulat Data Intelligence", page_icon="🟢", layout="wide", initial_sidebar_state="expanded")
st.markdown(ui.CSS, unsafe_allow_html=True)

NAV = {
    ":material/home: Overview": "overview",
    ":material/database: Dataset Explorer": "explorer",
    ":material/auto_fix_high: Data Cleaning": "cleaning",
    ":material/bar_chart: Analytics & Insights": "analytics",
    ":material/description: Data Quality Report": "report",
    ":material/download: Export Center": "export",
    ":material/info: About Project": "about",
}
OP_BY_KEY = {o["key"]: o for o in C.OPERATIONS}


# ====================================================================== state
@st.cache_resource(show_spinner=False)
def get_reference():
    return L.load_reference_tables()


def init_state():
    defaults = {"raw_df": None, "raw_bytes": None, "ds_name": None, "ds_id": None, "last_upload_fp": None,
                "raw_snap": None, "clean_df": None, "logs": None, "report": None, "previews": {},
                "activity": [], "report_files": None, "charts_png": None, "bundle": None, "nav": list(NAV)[0]}
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)
    # Streamlit forgets widget values for widgets that are not drawn on a page -> re-assign to keep them.
    for k in list(st.session_state.keys()):
        if k.startswith(("sel_", "view_", "nav", "sample_choice")):
            st.session_state[k] = st.session_state[k]


def log_activity(text, icon="✓"):
    st.session_state.activity.insert(0, {"text": text, "icon": icon, "time": datetime.now().strftime("%I:%M %p")})


def load_dataset(df, raw_bytes, name):
    """Install a new dataset and reset EVERYTHING derived from the previous one."""
    ss = st.session_state
    ss.update(raw_df=df, raw_bytes=raw_bytes, ds_name=name, ds_id=L.file_fingerprint(raw_bytes), clean_df=None,
              logs=None, report=None, previews={}, report_files=None, charts_png=None, bundle=None, activity=[])
    ss.raw_snap = A.quality_snapshot(df, get_reference())
    for k in [k for k in ss.keys() if k.startswith("sel_")]:
        del ss[k]
    log_activity(f"Data loaded successfully ({name})", "✓")


def go(page_label):
    st.session_state["nav"] = page_label


def has_data():
    return st.session_state.raw_df is not None


def is_clean():
    return st.session_state.clean_df is not None


def selected_ops():
    return [k for k in C.OP_KEYS if st.session_state.get(f"sel_{k}", True)]


def run_cleaning(selected):
    """Run the pipeline with a progress bar; store results in session state."""
    ss, bar = st.session_state, st.progress(0.0, text="Preparing...")

    def cb(i, n, name):
        bar.progress(min(i / n, 1.0), text=f"Step {min(i + 1, n)}/{n}: {name}" if i < n else "Finishing up...")

    try:
        clean, logs = C.run_pipeline(ss.raw_df, selected, get_reference(), cb)
        report = A.build_report(ss.raw_df, clean, logs, get_reference(), ss.ds_name)
    except (ValueError, RuntimeError) as exc:
        bar.empty()
        st.error(f"Cleaning stopped: {exc}")
        return False
    except Exception as exc:                         # unexpected: show it, never hide it
        bar.empty()
        st.error(f"Unexpected error while cleaning: {exc}")
        with st.expander("Technical details"):
            st.code(traceback.format_exc())
        return False
    ss.update(clean_df=clean, logs=logs, report=report, report_files=None, charts_png=None, bundle=None)
    bar.progress(1.0, text="Cleaning complete")
    log_activity(f"Cleaning completed ({len(logs)} operations)", "✦")
    return True


# ====================================================================== small UI parts
def card(key):
    return st.container(border=True, key=f"card_{key}")


def header(title_html, subtitle):
    ss = st.session_state
    st.markdown(ui.page_header(title_html, subtitle, ss.ds_name if has_data() else None,
                               "Dataset Loaded" if has_data() else "No Dataset"), unsafe_allow_html=True)


def dataset_picker():
    """Sample selector + CSV uploader. Handles bad files with readable messages."""
    ss = st.session_state
    c1, c2 = st.columns(2, gap="medium")
    with c1, card("pick_sample"):
        st.markdown(card_title("Use a bundled sample", "folder_open"), unsafe_allow_html=True)
        st.caption("Untouched starter files from the Sahulat data pack (data/original/).")
        name = st.selectbox("Starter file", L.list_sample_files(), key="sample_choice", label_visibility="collapsed")
        if st.button("Load sample dataset", type="primary", key="btn_sample", width="stretch"):
            try:
                with st.spinner("Loading..."):
                    df, raw = L.load_sample(name)
                    load_dataset(df, raw, name)
                st.rerun()
            except L.DataLoadError as exc:
                st.error(str(exc))
    with c2, card("pick_upload"):
        st.markdown(card_title("Upload your own CSV", "upload_file"), unsafe_allow_html=True)
        up = st.file_uploader("Upload CSV", type=["csv"], label_visibility="collapsed", key="uploader")
        if up is not None:
            raw = up.getvalue()
            fp = L.file_fingerprint(raw) if raw else "empty"
            if fp != ss.last_upload_fp:
                ss.last_upload_fp = fp
                try:
                    with st.spinner("Analysing dataset..."):
                        df, raw = L.load_csv_bytes(raw, up.name)
                        load_dataset(df, raw, up.name)
                    st.rerun()
                except L.DataLoadError as exc:
                    st.error(str(exc))


def empty_state(title="No dataset loaded yet"):
    with card("empty"):
        st.markdown(h(f'<div class="empty"><div class="big">📂</div><h2>{esc(title)}</h2>'
                      '<p>Load a Sahulat CSV (for example <b>bookings_messy.csv</b>) and the dashboard will analyse it automatically.</p>'
                      '<div class="steps"><div><b>1</b> Load a CSV</div><div><b>2</b> Review detected problems</div>'
                      '<div><b>3</b> Choose operations &amp; preview</div><div><b>4</b> Clean</div>'
                      '<div><b>5</b> Download results</div></div></div>'), unsafe_allow_html=True)
    dataset_picker()


def need_data():
    if not has_data():
        empty_state()
        return False
    return True


def need_clean(msg="Run the cleaning pipeline first to see this section."):
    if not is_clean():
        st.info(msg)
        st.button("Go to Data Cleaning", on_click=go, args=(":material/auto_fix_high: Data Cleaning",), key=f"goclean_{msg[:8]}")
        return False
    return True


def view_df():
    return st.session_state.clean_df if is_clean() else st.session_state.raw_df


# ====================================================================== pages
def page_overview():
    ss, ref = st.session_state, get_reference()
    header('Welcome to <span class="g">Sahulat</span> Data Intelligence', "Clean. Analyze. Gain Insights.")
    if not need_data():
        return
    snap, rep = ss.raw_snap, ss.report
    cl = rep["cleaned"] if rep else None
    t = rep["totals"] if rep else None
    iss = snap["issue_records"]
    cols = st.columns(6, gap="small")
    cards = [
        kpi("db", "blue", f"{snap['rows']:,}", "Total Records", f"→ {cl['rows']:,} after cleaning" if cl else "Original dataset", "mute"),
        kpi("check", "green", f"{(cl or snap)['clean_records']:,}", "Clean Records",
            f"{(cl or snap)['quality_score']}% of records" + ("" if cl else " (before cleaning)"), "good" if cl else "mute"),
        kpi("copy", "purple", f"{iss['duplicate_rows']:,}", "Duplicates Found", f"{t['records_removed']:,} removed" if t else "Not removed yet", "good" if t else "warn"),
        kpi("warn", "red", f"{snap['missing_cells']:,}", "Missing Values", f"{cl['missing_cells']:,} after (kept blank)" if cl else "Blank cells", "warn" if cl else "mute"),
        kpi("flag", "orange", f"{snap['records_with_issues']:,}", "Quality Issues", f"{cl['records_with_issues']:,} remaining" if cl else "Records with ≥1 issue", "good" if cl else "warn"),
        kpi("wand", "teal", f"{len(ss.logs) if ss.logs else 0}", "Cleaning Steps", f"of {len(C.OP_KEYS)} available" if ss.logs else "Not run yet", "good" if ss.logs else "mute"),
    ]
    for col, c in zip(cols, cards):
        col.markdown(c, unsafe_allow_html=True)
    st.write("")
    a, b = st.columns([1, 1.45], gap="medium")
    with a, card("ov_quality"):
        st.markdown(card_title("Data Quality Overview", "balance"), unsafe_allow_html=True)
        d1, d2 = st.columns([1, 1.15])
        score = cl["quality_score"] if cl else snap["quality_score"]
        d1.plotly_chart(V.fig_quality_donut(score), width="stretch", config={"displayModeBar": False})
        logs = {l["key"]: l for l in (ss.logs or [])}

        def row(label, key, field, extra=None):
            ran = key in logs
            n = sum(logs[k][field] for k in ([key] if isinstance(key, str) else key) if k in logs) if ran or not isinstance(key, str) else 0
            ok = ran if isinstance(key, str) else any(k in logs for k in key)
            return f'<div class="check"><span class="ok {"" if ok else "no"}">{"✓" if ok else "–"}</span>{label}<b>{f"{n:,}" if ok else "not run"}</b></div>'
        d2.markdown(h(row("Duplicates removed", "duplicates", "removed")
                      + row("Values standardized", ("text", "area", "dates", "price"), "corrected")
                      + row("Invalid values blanked + flagged", ("dates", "price"), "flagged")
                      + row("Blank / orphan records flagged", "missing", "flagged")), unsafe_allow_html=True)
        msg = (f"Quality score improved from <b>{snap['quality_score']}%</b> to <b>{cl['quality_score']}%</b> after cleaning."
               if cl else f"Current quality score is <b>{snap['quality_score']}%</b>. Run cleaning to improve it.")
        st.markdown(f'<div class="tip">💡 <span>{msg}</span></div>', unsafe_allow_html=True)
    with b, card("ov_ba"):
        st.markdown(card_title("Before vs After Comparison", "compare_arrows"), unsafe_allow_html=True)
        if rep:
            st.plotly_chart(V.fig_before_after(rep), width="stretch", config={"displayModeBar": False})
        else:
            st.info("Run the cleaning pipeline to compare the dataset before and after.")
            q1, q2 = st.columns(2)
            if q1.button("⚡ Quick Clean (all operations)", type="primary", key="quick", width="stretch"):
                with st.spinner("Cleaning..."):
                    run_cleaning(C.OP_KEYS)
                st.rerun()
            q2.button("Choose operations", on_click=go, args=(":material/auto_fix_high: Data Cleaning",), key="choose_ops", width="stretch")
    st.write("")
    df = view_df()
    c1, c2, c3 = st.columns([1, 1, 0.9], gap="medium")
    with c1, card("ov_cat"):
        fig, name = V.fig_category_pie(df, ref)
        st.markdown(card_title(f"{name or 'Category'} Distribution", "pie_chart"), unsafe_allow_html=True)
        if fig is not None:
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        else:
            st.caption("No categorical column available.")
    with c2, card("ov_price"):
        st.markdown(card_title("Price Distribution", "bar_chart"), unsafe_allow_html=True)
        fig = V.fig_price_hist(df)
        if fig is not None:
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        else:
            st.caption("No price/amount column in this dataset.")
    with c3, card("ov_act"):
        st.markdown(card_title("Recent Activity", "history"), unsafe_allow_html=True)
        st.markdown(h("".join(f'<div class="act"><div class="ai">{a["icon"]}</div><div><div class="tx">{esc(a["text"])}</div>'
                              f'<div class="tm">Today, {a["time"]}</div></div></div>' for a in ss.activity[:5])), unsafe_allow_html=True)
    st.write("")
    s1, s2 = st.columns([1, 1.6], gap="medium")
    with s1, card("ov_summary"):
        ov = A.dataset_overview(ss.raw_df)
        st.markdown(card_title("Dataset Summary", "dataset"), unsafe_allow_html=True)
        st.markdown(ui.table(["Property", "Value"], [["File", esc(ss.ds_name)], ["Rows", f"{ov['rows']:,}"], ["Columns", ov["columns"]],
                                                     ["Blank cells", f"{ov['missing_cells']:,}"], ["Exact duplicate rows", f"{ov['duplicate_rows']:,}"],
                                                     ["Status", ui.badge("Cleaned", "green") if is_clean() else ui.badge("Not cleaned", "orange")]], num_cols=(1,)),
                    unsafe_allow_html=True)
    with s2, card("ov_insights"):
        st.markdown(card_title("Key Insights (auto-generated)", "lightbulb"), unsafe_allow_html=True)
        if rep:
            for s in rep["insights"]:
                st.markdown(insight(s), unsafe_allow_html=True)
        else:
            labels = {k: v[0] for k, v in A.ISSUE_META.items()}
            for k, n in iss.items():
                if n:
                    st.markdown(insight(f"{n:,} record(s) flagged for: {labels[k]}."), unsafe_allow_html=True)
            if not any(iss.values()):
                st.success("No data-quality issues detected.")


def page_explorer():
    ss = st.session_state
    header("Dataset Explorer", "Inspect, search and filter the original and cleaned datasets.")
    if not need_data():
        return
    with st.expander("Load a different dataset", expanded=False):
        dataset_picker()
    opts = ["Original dataset"] + (["Cleaned dataset"] if is_clean() else [])
    view = st.radio("Dataset view", opts, horizontal=True, key="view_explorer")
    if not is_clean():
        st.caption("The cleaned dataset appears here after you run the cleaning pipeline.")
    df = ss.clean_df if view == "Cleaned dataset" else ss.raw_df
    ov = A.dataset_overview(df)
    m = st.columns(5)
    for col, (v, l) in zip(m, [(f"{ov['rows']:,}", "Rows"), (ov["columns"], "Columns"), (f"{ov['missing_cells']:,}", "Blank cells"),
                               (f"{ov['duplicate_rows']:,}", "Duplicate rows"), (f"{ov['memory_kb']:,} KB", "Memory")]):
        col.markdown(f'<div class="mini"><div class="n">{v}</div><div class="l">{l}</div></div>', unsafe_allow_html=True)
    st.write("")
    t1, t2, t3, t4, t5 = st.tabs(["Preview & Search", "Columns & Types", "Missing Values", "Duplicates", "Summaries"])
    with t1:
        f1, f2, f3 = st.columns([1.4, 1, 1.4])
        q = f1.text_input("Search all columns", placeholder="e.g. Clifton, S004, 9999999 ...", key=f"search_{view}")
        show = f2.multiselect("Columns to show", list(df.columns), default=list(df.columns), key=f"cols_{view}")
        cat_cols = [c for c in df.columns if 1 < df[c].nunique() <= 30 and c != C.FLAG_COL]
        fcol = f3.selectbox("Filter by column", ["(none)"] + cat_cols, key=f"fcol_{view}")
        out = df
        if q:
            mask = out.astype("string").apply(lambda s: s.str.contains(q, case=False, regex=False, na=False)).any(axis=1)
            out = out[mask]
        if fcol != "(none)":
            vals = st.multiselect(f"Values of {fcol}", sorted(df[fcol].dropna().astype(str).unique()), key=f"fval_{view}_{fcol}")
            if vals:
                out = out[out[fcol].astype(str).isin(vals)]
        st.caption(f"Showing {len(out):,} of {len(df):,} rows")
        st.dataframe(out[show] if show else out, width="stretch", height=380)
    with t2:
        st.dataframe(A.column_info(df), width="stretch", hide_index=True)
    with t3:
        mc = A.missing_by_column(df)
        mdf = pd.DataFrame({"column": list(mc), "missing": list(mc.values())})
        mdf["missing_%"] = (100 * mdf["missing"] / max(len(df), 1)).round(2)
        if mdf["missing"].sum() == 0:
            st.success("No blank values in this view.")
        else:
            c1, c2 = st.columns([1, 1])
            c1.dataframe(mdf.sort_values("missing", ascending=False), width="stretch", hide_index=True)
            c2.bar_chart(mdf[mdf["missing"] > 0].set_index("column")["missing"], color="#218B50")
    with t4:
        cols = [c for c in df.columns if c != C.FLAG_COL]
        dup = df[df.duplicated(subset=cols, keep=False)].sort_values(cols[0])
        st.metric("Rows involved in exact duplication", f"{len(dup):,}", help="Includes the first copy and every repeat.")
        if len(dup):
            st.dataframe(dup, width="stretch", height=330)
        else:
            st.success("No exact duplicate rows.")
    with t5:
        num = {}
        for c in df.columns:
            s = pd.to_numeric(df[c], errors="coerce")
            if s.notna().sum() >= 0.9 * df[c].notna().sum() and df[c].notna().any() and not c.endswith("_id"):
                num[c] = s
        if num:
            st.markdown("**Numerical summary**")
            st.dataframe(pd.DataFrame(num).describe().T.round(2), width="stretch")
        cats = [c for c in df.columns if c not in num and 1 < df[c].nunique() <= 30 and c != C.FLAG_COL]
        if cats:
            st.markdown("**Categorical summary** (top values)")
            sel = st.selectbox("Column", cats, key=f"catsum_{view}")
            vc = df[sel].value_counts(dropna=False).rename_axis(sel).reset_index(name="records")
            c1, c2 = st.columns([1, 1])
            c1.dataframe(vc, width="stretch", hide_index=True)
            c2.bar_chart(vc.set_index(sel)["records"], color="#218B50")


def page_cleaning():
    ss, ref = st.session_state, get_reference()
    header("Data Cleaning", "Detect problems, choose operations, preview the changes, then apply them.")
    if not need_data():
        return
    snap = ss.raw_snap
    labels = {k: v[0] for k, v in A.ISSUE_META.items()}
    found = {k: n for k, n in snap["issue_records"].items() if n}
    with card("cl_detect"):
        st.markdown(card_title("Detected data-quality issues (original data)", "search"), unsafe_allow_html=True)
        if found:
            cols = st.columns(min(len(found), 4))
            for i, (k, n) in enumerate(found.items()):
                cols[i % len(cols)].markdown(f'<div class="mini"><div class="n">{n:,}</div><div class="l">{labels[k]}</div></div>', unsafe_allow_html=True)
                if i % 4 == 3 and i < len(found) - 1:
                    cols = st.columns(min(len(found) - i - 1, 4))
        else:
            st.success("No issues detected - this dataset already looks clean.")
    st.write("")
    st.markdown("##### 1 · Select operations and preview what each will change")
    for op in C.OPERATIONS:
        k = op["key"]
        if k not in ss.previews:
            try:
                ss.previews[k] = C.preview_operation(ss.raw_df, k, ref)
            except Exception as exc:
                ss.previews[k] = {"affected": 0, "corrected": 0, "removed": 0, "flagged": 0, "examples": pd.DataFrame(),
                                  "description": f"Preview unavailable: {exc}", "details": {}}
        pv = ss.previews[k]
        with card(f"op_{k}"):
            a, b, c = st.columns([0.35, 3.4, 1.25], vertical_alignment="center")
            a.checkbox(op["name"], value=True, key=f"sel_{k}", label_visibility="collapsed")
            b.markdown(f"**{op['name']}**  \n<span style='color:#64748B;font-size:13.5px'>{esc(pv['description'])}</span>", unsafe_allow_html=True)
            parts = []
            if pv["corrected"]: parts.append(f"{pv['corrected']:,} to correct")
            if pv["removed"]: parts.append(f"{pv['removed']:,} to remove")
            if pv["flagged"]: parts.append(f"{pv['flagged']:,} to flag")
            c.markdown(ui.badge(" · ".join(parts) if parts else "Nothing to change", "green" if parts else "gray"), unsafe_allow_html=True)
            if len(pv["examples"]):
                with st.expander("Preview changes"):
                    st.dataframe(pv["examples"], width="stretch", hide_index=True)
                    st.caption("Row numbers are CSV line numbers. Preview shows this operation alone on the original data.")
    st.write("")
    st.markdown("##### 2 · Apply")
    sel = selected_ops()
    b1, b2, _ = st.columns([1.2, 1, 2.5])
    if b1.button("🧹 CLEAN DATA", type="primary", key="btn_clean", width="stretch", disabled=not sel):
        if run_cleaning(sel):
            st.success("Cleaning finished. Original data is untouched; every metric below is calculated from the real result.")
    if not sel:
        st.warning("Select at least one operation.")
    if is_clean() and b2.button("Reset cleaning", key="btn_reset", width="stretch"):
        ss.update(clean_df=None, logs=None, report=None, report_files=None, charts_png=None, bundle=None)
        log_activity("Cleaning results reset", "↺")
        st.rerun()
    if is_clean():
        st.write("")
        st.markdown("##### 3 · Results")
        rep = ss.report
        rows = [[esc(l["name"]), f"{l['corrected']:,}", f"{l['removed']:,}", f"{l['flagged']:,}"] for l in ss.logs]
        with card("cl_results"):
            st.markdown(ui.table(["Operation", "Values corrected", "Records removed", "Values flagged (not fixed)"], rows, num_cols=(1, 2, 3)), unsafe_allow_html=True)
            st.caption(f"Rows: {rep['original']['rows']:,} → {rep['cleaned']['rows']:,}. "
                       f"'Flagged' means the problem was detected and recorded in the dq_flags column but NOT repaired.")
        r1, r2 = st.columns(2)
        r1.button("View quality report →", on_click=go, args=(":material/description: Data Quality Report",), key="to_rep", width="stretch")
        r2.button("View analytics →", on_click=go, args=(":material/bar_chart: Analytics & Insights",), key="to_ana", width="stretch")


def page_analytics():
    ss, ref = st.session_state, get_reference()
    header("Analytics & Insights", "Interactive charts built from the actual data, each with a factual insight.")
    if not need_data():
        return
    opts = (["Cleaned data"] if is_clean() else []) + ["Original data"]
    view = st.radio("Data shown", opts, horizontal=True, key="view_analytics")
    if not is_clean():
        st.caption("Before-vs-after charts appear once the data has been cleaned.")
    df = ss.clean_df if view == "Cleaned data" else ss.raw_df
    charts = V.build_charts(df, ss.report, ref)
    if view == "Original data":
        charts = [c for c in charts if c["key"] in ("area", "price", "category", "second_cat")]
    cols = st.columns(2, gap="medium")
    for i, ch in enumerate(charts):
        with cols[i % 2], card(f"an_{ch['key']}"):
            st.markdown(card_title(ch["title"]), unsafe_allow_html=True)
            st.plotly_chart(ch["fig"], width="stretch", key=f"pc_{ch['key']}_{view}")
            st.markdown(insight(ch["insight"]), unsafe_allow_html=True)


def page_report():
    ss = st.session_state
    header("Data Quality Report", "What was found, what was fixed, what was removed and what is still unresolved.")
    if not need_data() or not need_clean("Clean the dataset to generate the quality report."):
        return
    rep = ss.report
    o, c = rep["original"], rep["cleaned"]
    a, b = st.columns(2, gap="medium")
    for col, title, d, key in ((a, "Original dataset", o, "orig"), (b, "Cleaned dataset", c, "clean")):
        with col, card(f"rp_{key}"):
            st.markdown(card_title(title, "dataset"), unsafe_allow_html=True)
            m = st.columns(4)
            for mc, (v, l) in zip(m, [(f"{d['rows']:,}", "Records"), (f"{d['missing_cells']:,}", "Blank cells"),
                                      (f"{d['clean_records']:,}", "Clean records"), (f"{d['quality_score']}%", "Quality score")]):
                mc.markdown(f'<div class="mini"><div class="n">{v}</div><div class="l">{l}</div></div>', unsafe_allow_html=True)
    st.write("")
    t = rep["totals"]
    k = st.columns(4, gap="small")
    k[0].markdown(kpi("check", "green", f"{t['corrected_values']:,}", "Values corrected", "Fixed in place", "good"), unsafe_allow_html=True)
    k[1].markdown(kpi("copy", "purple", f"{t['records_removed']:,}", "Records removed", "Duplicates", "mute"), unsafe_allow_html=True)
    k[2].markdown(kpi("flag", "orange", f"{t['values_flagged']:,}", "Values flagged", "Detected, not repaired", "warn"), unsafe_allow_html=True)
    k[3].markdown(kpi("warn", "red", f"{c['records_with_issues']:,}", "Issues remaining", "Records still needing review", "bad" if c["records_with_issues"] else "good"), unsafe_allow_html=True)
    st.write("")
    tone = {"Resolved": "green", "Flagged (blank)": "orange", "Partly resolved": "orange", "Unresolved": "red"}
    with card("rp_issues"):
        st.markdown(card_title("Issues: identified, resolved and remaining", "fact_check"), unsafe_allow_html=True)
        st.markdown(ui.table(["Issue", "Before", "After", "Treatment", "Status"],
                             [[esc(i["issue"]), f"{i['before']:,}", f"{i['after']:,}", esc(i["treatment"]), ui.badge(i["status"], tone.get(i["status"], "gray"))]
                              for i in rep["issues"]], num_cols=(1, 2)), unsafe_allow_html=True)
        st.caption("Corrected = value repaired · Removed = duplicate row dropped · Blanked + flagged = invalid value removed and marked (not repaired) · "
                   "Blank cells can rise after cleaning because invalid values are blanked instead of guessed.")
    st.write("")
    m1, m2 = st.columns(2, gap="medium")
    with m1, card("rp_missing"):
        st.markdown(card_title("Missing-value changes by column", "table_chart"), unsafe_allow_html=True)
        rows = [[esc(col), f"{v['before']:,}", f"{v['after']:,}", f"{v['after'] - v['before']:+,}"] for col, v in rep["missing_by_column"].items() if v["before"] or v["after"]]
        st.markdown(ui.table(["Column", "Before", "After", "Change"], rows or [["No blanks", "0", "0", "0"]], num_cols=(1, 2, 3)), unsafe_allow_html=True)
    with m2, card("rp_ops"):
        st.markdown(card_title("Cleaning operations performed", "build"), unsafe_allow_html=True)
        st.markdown(ui.table(["Operation", "Corrected", "Removed", "Flagged"], [[esc(x["name"]), f"{x['corrected']:,}", f"{x['removed']:,}", f"{x['flagged']:,}"] for x in rep["operations"]], num_cols=(1, 2, 3)), unsafe_allow_html=True)
    with st.expander(f"Flagged records ({rep['flagged_records']:,}) - the dq_flags column explains each one"):
        fl = ss.clean_df[ss.clean_df[C.FLAG_COL] != ""] if C.FLAG_COL in ss.clean_df else pd.DataFrame()
        st.dataframe(fl, width="stretch", height=300)
    st.write("")
    if st.button("📄 Generate report files", type="primary", key="gen_report"):
        generate_report_files()
        st.success("Report generated (JSON + summary CSV). Download them from the Export Center.")
    if ss.report_files:
        with st.expander("Report preview (JSON)"):
            st.json({k: v for k, v in rep.items() if k != "insights"} | {"insights": rep["insights"]}, expanded=False)


def generate_report_files():
    ss = st.session_state
    ss.report_files = {"json": X.report_to_json_bytes(ss.report), "csv": X.report_to_summary_csv_bytes(ss.report)}
    log_activity("Report generated", "▥")


def generate_everything():
    ss, ref = st.session_state, get_reference()
    with st.spinner("Generating report, charts and ZIP archive..."):
        generate_report_files()
        try:
            ss.charts_png = V.static_charts(ss.clean_df, ss.report, ref)
            log_activity(f"Generated {len(ss.charts_png)} charts", "▥")
        except Exception as exc:
            ss.charts_png = {}
            st.error(f"Chart generation failed: {exc}")
        stem = Path(ss.ds_name).stem
        ss.bundle = X.bundle_results(stem, ss.raw_bytes, ss.clean_df, ss.report, ss.charts_png)
        try:
            X.write_outputs(stem, ss.clean_df, ss.report, ss.charts_png)
            saved = "Files also saved to the project's output/ and data/cleaned/ folders."
        except OSError as exc:
            saved = f"Could not save to disk ({exc}); downloads still work."
        log_activity("Report exported", "⬇")
    st.success(f"All outputs are ready. {saved}")


def page_export():
    ss = st.session_state
    header("Export Center", "Download the cleaned data, reports, charts and a complete results archive.")
    if not need_data():
        return
    stem = Path(ss.ds_name).stem
    cl = is_clean()
    top = st.columns([1.3, 3])
    if top[0].button("⚡ Generate all outputs", type="primary", key="gen_all", disabled=not cl, width="stretch"):
        generate_everything()
    if not cl:
        top[1].info("Clean the dataset first - exports of cleaned results unlock afterwards.")
    items = [
        ("Cleaned CSV", "The cleaned dataset, including the dq_flags column that lists unresolved problems.", cl,
         lambda: X.df_to_csv_bytes(ss.clean_df), f"{stem}_cleaned.csv", "text/csv"),
        ("Original CSV", "The untouched file exactly as it was loaded.", True, lambda: ss.raw_bytes, f"{stem}.csv", "text/csv"),
        ("Data-quality report (JSON)", "Full before/after statistics, issues, operations and insights.", bool(ss.report_files),
         lambda: ss.report_files["json"], f"{stem}_quality_report.json", "application/json"),
        ("Summary report (CSV)", "A flat, spreadsheet-friendly summary of issues and operations.", bool(ss.report_files),
         lambda: ss.report_files["csv"], f"{stem}_summary.csv", "text/csv"),
        ("Charts (PNG, ZIP)", "Static PNG versions of the main charts.", bool(ss.charts_png),
         lambda: X.build_zip({n: d for n, d in ss.charts_png.items()}), f"{stem}_charts.zip", "application/zip"),
        ("Complete results (ZIP)", "Original + cleaned data, both reports and all charts in one archive.", bool(ss.bundle),
         lambda: ss.bundle, f"{stem}_results.zip", "application/zip"),
    ]
    cols = st.columns(2, gap="medium")
    for i, (title, desc, ready, data, fname, mime) in enumerate(items):
        with cols[i % 2], card(f"ex_{i}"):
            st.markdown(card_title(title) + f'<div style="color:#64748B;font-size:13.5px;margin-bottom:8px">{esc(desc)}</div>'
                        + (ui.badge("Ready", "green") if ready else ui.badge("Not generated yet", "gray")), unsafe_allow_html=True)
            st.download_button("Download", data=data() if ready else b"", file_name=fname, mime=mime, disabled=not ready,
                               key=f"dl_{i}", width="stretch")
    if ss.charts_png:
        with st.expander("Chart previews"):
            for n, d in ss.charts_png.items():
                st.image(d, caption=n, width=520)


def page_about():
    header("About Project", "Sahulat Data Intelligence - Smart Data Cleaning & Analytics Platform.")
    c1, c2 = st.columns(2, gap="medium")
    with c1, card("ab_1"):
        st.markdown(card_title("The problem", "report_problem"), unsafe_allow_html=True)
        st.write("Sahulat is a proposed Pakistani super app for booking, paying for and tracking everyday services. Its booking data arrives with duplicate "
                 "rows, mixed date formats, missing or absurd prices and inconsistent spellings. Reports built on that data mislead service managers.")
        st.markdown(card_title("The solution", "check_circle"), unsafe_allow_html=True)
        st.write("Upload a messy CSV → the platform detects every issue → you choose cleaning operations and preview them → apply → review an honest "
                 "before/after report → download clean data, reports and charts. Missing values are never invented.")
    with c2, card("ab_2"):
        st.markdown(card_title("Technology", "code"), unsafe_allow_html=True)
        st.write("Python 3 · Pandas · NumPy · Plotly (interactive charts) · Matplotlib (PNG exports) · Streamlit (dashboard). "
                 "Runs fully offline - no external APIs.")
        st.markdown(card_title("Honesty & limits", "gavel"), unsafe_allow_html=True)
        st.write("The data is **synthetic** and supplied for the competition. Dates are read day-first (DD/MM/YYYY). Orphan-ID checks need the bundled "
                 "reference tables. Flagged values need human follow-up. AI coding assistance (Claude) was used to build this project - see README.")
    with card("ab_3"):
        st.markdown(card_title("Cleaning operations", "build"), unsafe_allow_html=True)
        st.markdown(ui.table(["Operation", "What it does"], [[esc(o["name"]), esc((o["func"].__doc__ or "").strip())] for o in C.OPERATIONS]), unsafe_allow_html=True)


# ====================================================================== main
init_state()
with st.sidebar:
    st.markdown(ui.brand(), unsafe_allow_html=True)
    st.radio("Navigation", list(NAV), key="nav", label_visibility="collapsed")
    st.markdown(ui.sidebar_footer(), unsafe_allow_html=True)

PAGES = {"overview": page_overview, "explorer": page_explorer, "cleaning": page_cleaning, "analytics": page_analytics,
         "report": page_report, "export": page_export, "about": page_about}
try:
    PAGES[NAV[st.session_state.nav]]()
except Exception as exc:                              # last-resort guard: show it, don't white-screen
    st.error(f"Something unexpected happened: {exc}")
    with st.expander("Technical details"):
        st.code(traceback.format_exc())
