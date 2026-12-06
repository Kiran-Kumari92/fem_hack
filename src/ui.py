"""UI helpers: custom CSS + small HTML components (cards, KPI tiles, badges). No data logic here."""
import html as _html

NAVY, GREEN, LIGHT_GREEN = "#142B43", "#218B50", "#EAF5EE"


def h(markup):
    """Collapse HTML to one line so Markdown never treats indented tags as a code block."""
    return "".join(line.strip() for line in markup.splitlines())


def esc(x):
    return _html.escape(str(x))


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', 'Segoe UI', Roboto, sans-serif; color:#1E293B; }
.stApp { background: radial-gradient(1200px 380px at 55% -120px, #DDF1E5 0%, rgba(245,247,250,0) 70%), #F5F7FA; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { display:none !important; }
header[data-testid="stHeader"] { background: transparent; height: 2.2rem; }
.block-container { padding: 1.1rem 2rem 2.5rem 2rem; max-width: 1500px; }
h1,h2,h3,h4 { color:#142B43; letter-spacing:-0.01em; }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] { background: linear-gradient(185deg,#0B3F30 0%,#0A2F27 55%,#09241F 100%); border-right:0; min-width:262px !important; max-width:262px !important; }
section[data-testid="stSidebar"] > div { padding-top: .6rem; }
section[data-testid="stSidebar"] * { color:#DCEBE3; }
.brand { display:flex; flex-direction:column; align-items:center; gap:2px; padding: 14px 0 20px 0; }
.brand .logo { width:50px; height:50px; border-radius:15px; background:linear-gradient(135deg,#2FBF71,#1A8A4D); display:flex; align-items:center; justify-content:center; box-shadow:0 6px 18px rgba(47,191,113,.35); font-weight:800; font-size:28px; color:#fff !important; }
.brand .name { font-size:28px; font-weight:800; color:#fff !important; letter-spacing:-.02em; line-height:1.1; margin-top:6px; }
.brand .sub { font-size:12px; color:#9FC4B2 !important; }
section[data-testid="stSidebar"] div[role="radiogroup"] { gap:6px; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] { padding:11px 14px; border-radius:12px; width:100%; cursor:pointer; transition: background .15s; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"]:hover { background: rgba(255,255,255,.08); }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child { display:none; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"] p { font-size:14.5px; font-weight:500; color:#E6F2EC !important; }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] { background: linear-gradient(90deg,#26A860,#1E8F51); box-shadow:0 6px 16px rgba(33,139,80,.35); }
section[data-testid="stSidebar"] label[data-testid="stRadioOption"][data-selected="true"] p { color:#fff !important; font-weight:700; }
.side-foot { margin-top:34px; text-align:center; opacity:.95; }
.side-foot .tag { font-size:15px; font-weight:600; color:#fff !important; line-height:1.35; }

/* ---------- header ---------- */
.page-head { display:flex; justify-content:space-between; align-items:center; gap:16px; margin: 2px 0 18px 0; }
.page-head h1 { font-size:30px; font-weight:800; margin:0; line-height:1.15; color:#142B43; }
.page-head h1 .g { color:#218B50 !important; }
.page-head h1 { padding:0 !important; }
.page-head h1 a, .page-head h1 [data-testid="stHeaderActionElements"] { display:none !important; }
.page-head p { margin:6px 0 0 0; font-size:15px; color:#475569; }
.head-right { display:flex; align-items:center; gap:12px; }
.pill { display:flex; align-items:center; gap:10px; background:#fff; border:1px solid #DDEBE3; border-radius:16px; padding:9px 18px; box-shadow:0 4px 14px rgba(20,43,67,.06); }
.pill .dot { width:10px; height:10px; border-radius:50%; background:#22C55E; box-shadow:0 0 0 4px rgba(34,197,94,.18); }
.pill.off .dot { background:#F59E0B; box-shadow:0 0 0 4px rgba(245,158,11,.2); }
.pill b { display:block; font-size:13px; color:#142B43; line-height:1.2; }
.pill small { color:#64748B; font-size:12px; }
.avatar { width:42px; height:42px; border-radius:50%; background:#142B43; display:flex; align-items:center; justify-content:center; color:#fff; font-weight:700; }

/* ---------- cards ---------- */
div[class*="st-key-card"] { background:#fff; border:1px solid #E6ECF2 !important; border-radius:18px !important; box-shadow:0 6px 22px rgba(20,43,67,.06); padding:6px 10px !important; }
.card-title { display:flex; align-items:center; gap:8px; font-size:17px; font-weight:700; color:#142B43; margin:4px 0 6px 0; }
.card-title .ic { font-family:'Material Symbols Rounded','Material Icons'; font-size:20px; color:#218B50; }
.kpi { background:#fff; border:1px solid #E6ECF2; border-radius:18px; padding:16px 16px 12px 16px; box-shadow:0 6px 22px rgba(20,43,67,.06); height:118px; }
.kpi .top { display:flex; align-items:center; gap:12px; }
.kpi .ico { width:40px; height:40px; border-radius:12px; display:flex; align-items:center; justify-content:center; }
.kpi .ico svg { width:21px; height:21px; }
.kpi .val { font-size:26px; font-weight:800; color:#142B43; line-height:1; letter-spacing:-.02em; }
.kpi .lab { font-size:13px; color:#475569; margin-top:3px; font-weight:500; }
.kpi .sub { margin-top:9px; font-size:11.5px; font-weight:600; }
.sub.good { color:#16A34A; } .sub.warn { color:#D97706; } .sub.mute { color:#64748B; } .sub.bad { color:#DC2626; }
.c-blue{background:#E4EEFB;color:#2F6DB5} .c-green{background:#DDF3E6;color:#218B50} .c-purple{background:#ECE8FA;color:#6D5BC4}
.c-red{background:#FDE7E3;color:#D64545} .c-teal{background:#DDF3EF;color:#0F9D8A} .c-orange{background:#FDEEDC;color:#D9822B}
.tip { display:flex; gap:10px; align-items:center; background:#EAF5EE; color:#14532D; border-radius:12px; padding:10px 14px; font-size:13.5px; margin-top:8px; }
.check { display:flex; gap:10px; align-items:center; padding:5px 0; font-size:14px; color:#1E293B; }
.check .ok { width:20px; height:20px; border-radius:50%; background:#22A55B; color:#fff; font-size:12px; display:flex; align-items:center; justify-content:center; flex:none; }
.check .no { background:#CBD5E1; } .check b { margin-left:auto; color:#142B43; }
.act { display:flex; gap:12px; align-items:center; padding:9px 0; border-bottom:1px solid #F1F5F9; }
.act:last-child { border-bottom:0; }
.act .ai { width:34px; height:34px; border-radius:50%; background:#EAF5EE; color:#218B50; display:flex; align-items:center; justify-content:center; flex:none; font-size:15px; }
.act .tx { font-size:13.5px; font-weight:600; color:#1E293B; } .act .tm { font-size:11.5px; color:#64748B; }
.insight { display:flex; gap:10px; align-items:flex-start; background:#F3FAF6; border-radius:12px; padding:9px 13px; font-size:13px; color:#1E293B; margin:2px 0 6px 0; }
.badge { display:inline-block; padding:3px 11px; border-radius:999px; font-size:12px; font-weight:600; }
.b-green{background:#DDF3E6;color:#166534} .b-orange{background:#FDEEDC;color:#9A5B10} .b-red{background:#FDE7E3;color:#A32B2B} .b-blue{background:#E4EEFB;color:#1F4E8C} .b-gray{background:#EEF2F6;color:#475569}
.tbl { width:100%; border-collapse:collapse; font-size:13.5px; }
.tbl th { text-align:left; color:#64748B; font-weight:600; font-size:12px; padding:9px 10px; border-bottom:1px solid #E6ECF2; text-transform:uppercase; letter-spacing:.04em; }
.tbl td { padding:11px 10px; border-bottom:1px solid #F1F5F9; color:#1E293B; } .tbl td.num { font-variant-numeric: tabular-nums; font-weight:600; }
.empty { text-align:center; padding:34px 10px 14px 10px; }
.empty .big { width:78px; height:78px; margin:0 auto 14px auto; border-radius:24px; background:#EAF5EE; display:flex; align-items:center; justify-content:center; font-size:38px; }
.empty h2 { margin:0 0 6px 0; font-size:24px; } .empty p { color:#64748B; max-width:560px; margin:0 auto; }
.steps { display:flex; gap:12px; flex-wrap:wrap; margin-top:18px; justify-content:center; }
.steps div { background:#F5F7FA; border-radius:12px; padding:10px 14px; font-size:13px; color:#334155; }
.steps b { color:#218B50; }
.mini { margin-bottom:10px; background:#fff; border:1px solid #E6ECF2; border-radius:14px; padding:12px 14px; }
.mini .n { font-size:22px; font-weight:800; color:#142B43; } .mini .l { font-size:12.5px; color:#64748B; }
/* ---------- widgets ---------- */
.stButton > button, .stDownloadButton > button { border-radius:12px; font-weight:600; border:1px solid #D5E3DB; padding:.55rem 1.1rem; }
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] { background:linear-gradient(90deg,#26A860,#1E8F51); border:0; color:#fff; box-shadow:0 6px 16px rgba(33,139,80,.3); }
.stDownloadButton > button:disabled, .stButton > button:disabled { opacity:.45; }
div[data-testid="stFileUploader"] section { border-radius:14px; border:1.5px dashed #9CCBB0; background:#F7FCF9; }
div[data-testid="stTabs"] button[aria-selected="true"] { color:#218B50; font-weight:700; }
[data-testid="stDataFrame"] { border-radius:12px; overflow:hidden; border:1px solid #E6ECF2; }
@media (max-width: 900px) { .block-container { padding: 1rem; } .page-head { flex-direction:column; align-items:flex-start; } .kpi { height:auto; } }
</style>
"""

ICONS = {   # small inline SVGs (no external dependency)
    "db": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6"><path d="M5 12.5l4.5 4.5L19 7"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 00-2-2H6a2 2 0 00-2 2v8a2 2 0 002 2h2"/></svg>',
    "warn": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 3l10 18H2L12 3z"/><path d="M12 10v5M12 18v.5"/></svg>',
    "wand": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 20L16 8M14 6l4 4M18 3v3M16.5 4.5h3M6 5v2M5 6h2M20 14v2M19 15h2"/></svg>',
    "flag": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 21V4M5 4h11l-2 4 2 4H5"/></svg>',
}


def kpi(icon, colour, value, label, sub, tone="mute"):
    return h(f'<div class="kpi"><div class="top"><div class="ico c-{colour}">{ICONS[icon]}</div>'
             f'<div><div class="val">{value}</div><div class="lab">{esc(label)}</div></div></div>'
             f'<div class="sub {tone}">{sub}</div></div>')


def page_header(title_html, subtitle, dataset_name=None, status="No dataset"):
    on = dataset_name is not None
    pill = (f'<div class="pill {"" if on else "off"}"><span class="dot"></span><div><b>{esc(status)}</b>'
            f'<small>{esc(dataset_name) if on else "Upload a CSV to begin"}</small></div></div>')
    return h(f'<div class="page-head"><div><h1>{title_html}</h1><p>{esc(subtitle)}</p></div>'
             f'<div class="head-right">{pill}<div class="avatar">SD</div></div></div>')


def brand():
    return h('<div class="brand"><div class="logo">S</div><div class="name">Sahulat</div>'
             '<div class="sub">Data Intelligence</div></div>')


def sidebar_footer():
    tower = ('<svg width="120" height="110" viewBox="0 0 120 110" fill="none"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1">'
             '<stop offset="0" stop-color="#4BE08C"/><stop offset="1" stop-color="#0B3F30"/></linearGradient></defs>'
             '<path d="M60 4l3 14h-6l3-14zM55 18h10l2 26h-14l2-26zM50 44h20l3 30H47l3-30zM42 74h36l5 30H37l5-30z" fill="url(#g)" opacity=".9"/>'
             '<path d="M10 104h100" stroke="#4BE08C" stroke-width="2" opacity=".5"/></svg>')
    return h(f'<div class="side-foot">{tower}<div class="tag">Smarter Data.<br>A Better Sahulat.</div></div>')


def card_title(text, icon=None):
    ic = f'<span class="ic">{icon}</span>' if icon else ""
    return f'<div class="card-title">{ic}{esc(text)}</div>'


def insight(text):
    return f'<div class="insight"><span>💡</span><span>{esc(text)}</span></div>'


def badge(text, tone="gray"):
    return f'<span class="badge b-{tone}">{esc(text)}</span>'


def table(headers, rows, num_cols=()):
    """rows: list of lists; cells may contain trusted HTML (badges)."""
    th = "".join(f"<th>{esc(x)}</th>" for x in headers)
    body = "".join("<tr>" + "".join(f'<td class="{"num" if i in num_cols else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in rows)
    return h(f'<table class="tbl"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>')
