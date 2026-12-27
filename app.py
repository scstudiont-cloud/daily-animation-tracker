import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import os
import base64
import copy
import calendar
import urllib.request
from datetime import datetime, timezone, timedelta, date

# ==========================================
# TIMEZONE (GMT+7 / Asia/Ho_Chi_Minh)
# ==========================================
try:
    from zoneinfo import ZoneInfo
    VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
except Exception:
    VN_TZ = timezone(timedelta(hours=7))

def get_now_vn():
    """Returns current datetime locked to GMT+7 (Asia/Ho_Chi_Minh)."""
    return datetime.now(VN_TZ)

def get_today_str_vn():
    return get_now_vn().strftime("%d/%m")

def get_today_iso_vn():
    return get_now_vn().strftime("%Y-%m-%d")

# ==========================================
# PAGE CONFIG & CONSTANTS
# ==========================================
st.set_page_config(page_title="Animation & Life Tracker 2026", layout="wide", page_icon="🎯")

DATA_FILE = "tracker_data.json"
BG_FILE = "custom_bg.img"

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]
MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_DAYS = {m: calendar.monthrange(2026, i + 1)[1] for i, m in enumerate(MONTH_NAMES)}
WEEKDAY_MAP = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

TAG_OPTIONS = [
    "Main Work", "Core Skills", "Side Projects / Lab",
    "Input / Life", "Sports & Fitness", "Sleep & Daily Life"
]
PRODUCTIVE_TAGS = ["Main Work", "Core Skills", "Side Projects / Lab", "Input / Life", "Sports & Fitness"]
PILLAR_TAGS = ["Main Work", "Core Skills", "Side Projects / Lab", "Input / Life"]
PILLAR_WEIGHTS = {"Main Work": 0.45, "Core Skills": 0.30, "Side Projects / Lab": 0.15, "Input / Life": 0.10}

EXPENSE_CATEGORIES = [
    "Food and Utilities", "Clothes", "Rent",
    "Bill (Electric, Water)", "Leisure", "Other"
]

PRIORITY_OPTIONS = ["High Priority", "Medium Priority", "Optional"]
PRIORITY_WEIGHTS = {"High Priority": 4, "Medium Priority": 2, "Optional": 1}
DAY_TYPE_OPTIONS = ["Work Day", "Day Off", "Flexible Day"]
MIN_HOUR_GATE = {"Work Day": 6.5, "Flexible Day": 3.0, "Day Off": 0.0}
STREAK_THRESHOLD = 80

# ==========================================
# AUTO-SAVE & HELPERS
# ==========================================
def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def auto_save():
    if "data" in st.session_state:
        save_data(st.session_state.data)

def parse_bedtime(bt_str):
    try:
        parts = str(bt_str).strip().split(":")
        h = max(0, min(23, int(parts[0])))
        m = max(0, min(59, int(parts[1])))
        return h, m
    except Exception:
        return 23, 0

def parse_ddmm_key(d_str):
    """Returns (month, day) tuple for accurate date comparison."""
    try:
        d_num, m_num = map(int, str(d_str).split("/"))
        return (m_num, d_num)
    except Exception:
        return (0, 0)

def normalize_tag(tag):
    mapping = {
        "Skills & Knowledge": "Core Skills",
        "Skills": "Core Skills",
        "Expansion": "Side Projects / Lab",
        "World Knowledge": "Input / Life",
        "World": "Input / Life",
    }
    return mapping.get(tag, tag if tag in TAG_OPTIONS else "Main Work")

def normalize_month_key(key):
    if key in MONTH_NAMES:
        return key
    if key.startswith("Month "):
        try:
            idx = int(key.replace("Month ", "").strip()) - 1
            if 0 <= idx < 12:
                return MONTH_NAMES[idx]
        except Exception:
            pass
    return key

def get_base64_bg(file_bytes):
    return base64.b64encode(file_bytes).decode()

def apply_background(bg_base64=None, bg_url=None, opacity=0.84):
    bg_css = ""
    if bg_base64:
        bg_css = (
            f'background-image: linear-gradient(rgba(10, 11, 16, {opacity}), '
            f'rgba(10, 11, 16, {opacity})), url("data:image/png;base64,{bg_base64}");'
        )
    elif bg_url:
        bg_css = (
            f'background-image: linear-gradient(rgba(10, 11, 16, {opacity}), '
            f'rgba(10, 11, 16, {opacity})), url("{bg_url}");'
        )
    if bg_css:
        st.markdown(
            f"<style>.stApp {{ {bg_css} background-size: cover; "
            f"background-position: center; background-attachment: fixed; }}</style>",
            unsafe_allow_html=True
        )

# ==========================================
# ENHANCED GRAPHIC CSS
# ==========================================
st.markdown("""
<style>
    html, body, .stApp {
        background-color: #0a0b10 !important;
        overflow-x: hidden;
    }
    .block-container {
        max-width: 1400px !important;
        padding-top: 1.2rem !important;
        padding-bottom: 2.5rem !important;
    }

    /* Elevated Section Panels */
    .panel {
        background: #141720;
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 24px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .panel-alt {
        background: #161a26;
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 24px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }
    .panel-month {
        background: #12141c;
        border: 1px solid rgba(56, 189, 248, 0.35);
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 24px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.40);
    }
    .panel-accent {
        background: linear-gradient(135deg, #161c2e 0%, #141720 100%);
        border: 1.5px solid rgba(56, 189, 248, 0.55);
        border-radius: 16px;
        padding: 20px 24px;
        margin-bottom: 24px;
        box-shadow: 0 8px 28px rgba(14, 165, 233, 0.12);
    }
    .panel-overdue {
        background: linear-gradient(135deg, rgba(127, 29, 29, 0.38) 0%, #141720 100%);
        border: 1.5px solid rgba(239, 68, 68, 0.65);
        border-radius: 16px;
        padding: 18px 20px;
        margin-bottom: 22px;
        box-shadow: 0 8px 24px rgba(239, 68, 68, 0.16);
    }

    /* Pulsing Glow Animation for Primary Hero CTAs */
    @keyframes pulse-glow {
        0% {
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.28), 0 0 0 0 rgba(255, 75, 75, 0.55);
        }
        70% {
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.28), 0 0 0 14px rgba(255, 75, 75, 0);
        }
        100% {
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.28), 0 0 0 0 rgba(255, 75, 75, 0);
        }
    }

    /* Primary red action buttons: UPPERCASE, BOLD, letter-spacing 0.06em */
    div.element-container:has(.hero-cta-marker) + div.element-container .stButton > button,
    div.element-container:has(.hero-cta-marker) + div.element-container .stButton > button p {
        text-transform: uppercase !important;
        font-weight: 800 !important;
        letter-spacing: 0.06em !important;
    }
    div.element-container:has(.hero-cta-marker) + div.element-container .stButton > button {
        background: linear-gradient(135deg, #ff4b4b 0%, #ff7b00 100%) !important;
        color: #ffffff !important;
        border: 1px solid rgba(255, 255, 255, 0.28) !important;
        font-size: clamp(1.05rem, 1.8vw, 1.25rem) !important;
        padding: 14px 22px !important;
        min-height: 50px !important;
        border-radius: 12px !important;
        animation: pulse-glow 2s infinite !important;
        transition: transform 0.2s ease, filter 0.2s ease !important;
    }
    div.element-container:has(.hero-cta-marker) + div.element-container .stButton > button:hover {
        filter: brightness(1.12) !important;
        transform: translateY(-2px) !important;
    }

    /* Fluid Responsive Typography via clamp() */
    .page-title {
        font-size: clamp(1.8rem, 3.2vw, 2.8rem);
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #f8fafc;
        line-height: 1.15;
        margin: 0 0 10px 0;
    }
    .panel-title {
        font-size: clamp(1.1rem, 1.6vw, 1.45rem);
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #f1f5f9;
        border-left: 4px solid #38bdf8;
        padding-left: 12px;
        margin: 0 0 14px 0;
        line-height: 1.25;
    }
    .panel-title-amber { border-left-color: #f59e0b; }
    .panel-title-green { border-left-color: #10b981; }
    .panel-title-purple { border-left-color: #a855f7; }
    .panel-title-red { border-left-color: #ef4444; }

    .kpi-big {
        font-size: clamp(1.6rem, 2.8vw, 2.4rem);
        font-weight: 800;
        font-variant-numeric: tabular-nums;
        color: #f8fafc;
        line-height: 1.1;
        margin-top: 4px;
    }

    .goal-sticky {
        font-size: clamp(1.0rem, 1.5vw, 1.28rem);
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.03em;
        color: #f8fafc;
        line-height: 1.38;
        border-left: 4px solid #38bdf8;
        padding-left: 14px;
        margin-bottom: 12px;
    }

    /* Progress Bars */
    .modern-bar-bg {
        background-color: #1e293b; border-radius: 999px;
        height: 12px; width: 100%; overflow: hidden; margin: 5px 0 8px 0;
    }
    .modern-bar-fill { height: 100%; border-radius: 999px; transition: width 0.3s ease; }
    .pct-badge { font-weight: 800; font-size: clamp(0.9rem, 1.3vw, 1.1rem); font-variant-numeric: tabular-nums; }

    .card-line-bg {
        width: 100%; height: 5px; border-radius: 999px;
        background: rgba(255, 255, 255, 0.08);
        overflow: hidden; margin-top: 8px;
    }
    .card-line-bg-day {
        width: 100%; height: 6px; border-radius: 999px;
        background: rgba(255, 255, 255, 0.08);
        overflow: hidden; margin: 8px 0 14px 0;
    }
    .card-line-fill { height: 100%; border-radius: 999px; transition: width 0.3s ease; }

    /* Horizontal Grids (never stack on mobile) */
    .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 14px 0 16px 0; }
    .grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; margin: 10px 0 14px 0; }
    .stat-tile {
        background: rgba(10, 11, 16, 0.65);
        border: 1px solid rgba(255, 255, 255, 0.10);
        border-radius: 12px; padding: 12px 10px; text-align: center;
    }
    .stat-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: #94a3b8; font-weight: 600; }

    .compact-card {
        background: rgba(10, 11, 16, 0.55);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 12px; padding: 11px 14px 10px 14px; margin-bottom: 9px;
    }
    .compact-dim { opacity: 0.55; }
    .flex-between { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .flex-wrap { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 6px 0; }

    .status-badge { display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; white-space: nowrap; }
    .verdict-S { background: #14532d; color: #4ade80; border: 1px solid #22c55e; }
    .verdict-A { background: #1e3a8a; color: #60a5fa; border: 1px solid #3b82f6; }
    .verdict-B { background: #713f12; color: #facc15; border: 1px solid #eab308; }
    .verdict-C { background: #7c2d12; color: #fb923c; border: 1px solid #f97316; }
    .verdict-FAILED { background: #7f1d1d; color: #f87171; border: 1px solid #ef4444; }
    .type-work { background: rgba(56,189,248,0.18); color: #7dd3fc; border: 1px solid #38bdf8; }
    .type-flex { background: rgba(234,179,8,0.18); color: #fde047; border: 1px solid #eab308; }
    .type-off { background: rgba(148,163,184,0.18); color: #cbd5e1; border: 1px solid #64748b; }

    .overdue-pill {
        display: inline-block; padding: 4px 10px; border-radius: 999px;
        font-size: 12px; font-weight: 700; margin-bottom: 10px;
        background: rgba(239, 68, 68, 0.22); color: #fca5a5; border: 1px solid #ef4444;
    }

    .out-pill {
        display: inline-block; padding: 3px 9px; border-radius: 999px;
        font-size: 12px; font-weight: 600; white-space: normal;
        background: rgba(51, 65, 85, 0.78); color: #e2e8f0; border: 1px solid rgba(255,255,255,0.12);
    }
    .out-pill-done { background: rgba(22, 163, 74, 0.28); color: #86efac; border: 1px solid #22c55e; }
    .out-pill-sum { background: rgba(56, 189, 248, 0.20); color: #7dd3fc; border: 1px solid rgba(56,189,248,0.45); }

    .fire-banner {
        background: linear-gradient(90deg, rgba(234,88,12,0.28), rgba(220,38,38,0.28));
        border: 1px solid #f97316; border-radius: 10px; padding: 8px 12px;
        color: #fdba74; font-weight: 800; text-align: center; font-size: 13px; margin: 10px 0 12px 0;
    }

    .stButton > button {
        padding: 4px 10px !important;
        font-size: 13px !important;
        min-height: 32px !important;
        border-radius: 9px !important;
        font-weight: 600 !important;
    }

    /* Compact 3-button cluster at right edge in Monthly Output Commitments */
    div[data-testid="stHorizontalBlock"]:has(.output-row-marker) {
        align-items: center !important;
        flex-wrap: nowrap !important;
        gap: 6px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.tiny-btn-marker) {
        display: flex !important;
        align-items: center !important;
        justify-content: flex-end !important;
        flex-wrap: nowrap !important;
        gap: 4px !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.tiny-btn-marker) > div[data-testid="column"] {
        width: auto !important;
        flex: 0 0 auto !important;
        min-width: 0 !important;
    }
    div[data-testid="stHorizontalBlock"]:has(.tiny-btn-marker) .stButton > button {
        padding: 2px 6px !important;
        font-size: 11px !important;
        min-height: 26px !important;
        height: 26px !important;
        width: auto !important;
        line-height: 1 !important;
        white-space: nowrap !important;
    }

    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.65rem !important;
            padding-right: 0.65rem !important;
            padding-top: 0.85rem !important;
        }
        .panel, .panel-alt, .panel-month, .panel-accent, .panel-overdue {
            padding: 14px 14px !important;
            margin-bottom: 16px !important;
            border-radius: 13px !important;
        }
        .grid-3, .grid-2 { gap: 7px !important; }
        .stat-tile { padding: 8px 6px !important; }
    }
</style>
""", unsafe_allow_html=True)

def get_modern_gradient(pct, force_red=False):
    if force_red or pct < 50:
        return "linear-gradient(90deg, #ef4444, #f87171)"
    elif pct < 85:
        return "linear-gradient(90deg, #f59e0b, #fbbf24)"
    else:
        return "linear-gradient(90deg, #10b981, #34d399)"

def render_card_line_html(pct, force_red=False, day_mode=False):
    w = min(max(pct, 0), 100)
    grad = get_modern_gradient(pct, force_red=force_red)
    cls = "card-line-bg-day" if day_mode else "card-line-bg"
    return f'<div class="{cls}"><div class="card-line-fill" style="width:{w}%; background:{grad};"></div></div>'

def render_modern_bar(label, pct, compact=False, force_red=False, extra_badge=""):
    color = get_modern_gradient(pct, force_red=force_red)
    height = "8px" if compact else "12px"
    width = min(max(pct, 0), 100)
    lbl = f'<span style="font-size:0.9rem; color:#e2e8f0; font-weight:700;">{label}</span>' if label else ""
    html = (
        f'<div class="flex-between">{lbl}<span class="pct-badge">{pct}% {extra_badge}</span></div>'
        f'<div class="modern-bar-bg" style="height:{height};">'
        f'<div class="modern-bar-fill" style="width:{width}%; background:{color};"></div></div>'
    )
    st.markdown(html, unsafe_allow_html=True)

def render_output_pills_full_html(trackers):
    if not trackers:
        return ""
    done_c = sum(1 for tr in trackers if float(tr.get("current", 0)) >= max(float(tr.get("target", 1)), 0.01))
    pills = [f'<span class="out-pill out-pill-sum">🎯 {done_c}/{len(trackers)} done</span>']
    for tr in trackers:
        cur_v = float(tr.get("current", 0))
        tgt_v = max(float(tr.get("target", 1)), 0.01)
        unit = tr.get("unit", "unit")
        pct = min(round((cur_v / tgt_v) * 100), 100)
        name = str(tr.get("name", "")).strip()
        cls = "out-pill out-pill-done" if pct >= 100 else "out-pill"
        pills.append(f'<span class="{cls}">{name}: {cur_v:g}/{tgt_v:g} {unit} ({pct}%)</span>')
    return f'<div class="flex-wrap">{"".join(pills)}</div>'

def get_weekly_verdict(pct):
    if pct >= 90:
        return '<span class="status-badge verdict-S">S</span>'
    elif pct >= 80:
        return '<span class="status-badge verdict-A">A</span>'
    elif pct >= 70:
        return '<span class="status-badge verdict-B">B</span>'
    elif pct >= 50:
        return '<span class="status-badge verdict-C">C</span>'
    else:
        return '<span class="status-badge verdict-FAILED">FAILED</span>'

def get_day_type_badge(dt):
    if dt == "Day Off":
        return '<span class="status-badge type-off">Off</span>'
    elif dt == "Flexible Day":
        return '<span class="status-badge type-flex">Flex</span>'
    return '<span class="status-badge type-work">Work</span>'

def hero_cta_button(label, key=None, use_container_width=True):
    """Renders a pulsing gradient inner-shadow CTA button without affecting other buttons."""
    st.markdown('<span class="hero-cta-marker" style="display:none;"></span>', unsafe_allow_html=True)
    return st.button(label, key=key, use_container_width=use_container_width)

# ==========================================
# CORE CALCULATIONS
# ==========================================
def evaluate_day(day):
    items = day.get("task_items", [])
    dtype = day.get("day_type", "Work Day")
    target_h = MIN_HOUR_GATE.get(dtype, 6.5)
    if not items:
        return {
            "pct": 0, "raw_pct": 0, "failed_high": False, "gate_locked": False,
            "done_tasks": 0, "total_tasks": 0, "logged_work_hours": 0.0,
            "work_left_hours": 0.0, "target_hours": target_h
        }

    total_w = sum(PRIORITY_WEIGHTS.get(it.get("priority", "Optional"), 1) for it in items)
    done_w = sum(PRIORITY_WEIGHTS.get(it.get("priority", "Optional"), 1) for it in items if it.get("done", False))
    raw_pct = round((done_w / total_w) * 100) if total_w > 0 else 0
    done_tasks = sum(1 for it in items if it.get("done", False))
    has_inc_high = any(it.get("priority") == "High Priority" and not it.get("done", False) for it in items)
    logged_prod = round(sum(
        float(it.get("hours", 0.0)) for it in items
        if normalize_tag(it.get("tag", "Main Work")) != "Sleep & Daily Life"
    ), 2)
    work_left = round(sum(
        float(it.get("hours", 0.0)) for it in items
        if not it.get("done", False) and normalize_tag(it.get("tag", "Main Work")) != "Sleep & Daily Life"
    ), 2)
    gate_locked = (dtype != "Day Off") and (logged_prod < target_h)
    final_pct = min(raw_pct, 70) if gate_locked else raw_pct
    return {
        "pct": final_pct, "raw_pct": raw_pct,
        "failed_high": has_inc_high and (dtype != "Day Off"),
        "gate_locked": gate_locked, "done_tasks": done_tasks,
        "total_tasks": len(items), "logged_work_hours": logged_prod,
        "work_left_hours": work_left, "target_hours": target_h
    }

def calc_day_hours_by_tag(day):
    totals = {t: 0.0 for t in TAG_OPTIONS}
    for it in day.get("task_items", []):
        tag = normalize_tag(it.get("tag", "Main Work"))
        if tag in totals and tag != "Sleep & Daily Life":
            totals[tag] += float(it.get("hours", 0.0))
    totals["Sleep & Daily Life"] = round(max(24.0 - sum(totals[t] for t in PRODUCTIVE_TAGS), 0.0), 2)
    return totals

def calc_month_pillar_actuals(data):
    totals = {p: 0.0 for p in PILLAR_TAGS}
    for days in data.get("weeks", {}).values():
        for d in days:
            for it in d.get("task_items", []):
                if it.get("done", False):
                    t = normalize_tag(it.get("tag", "Main Work"))
                    if t in totals:
                        totals[t] += float(it.get("hours", 0.0))
    return {p: round(v, 2) for p, v in totals.items()}

def calc_weighted_month_score(actuals, m_info):
    key_map = {
        "Main Work": "work_target",
        "Core Skills": "skills_target",
        "Side Projects / Lab": "exp_target",
        "Input / Life": "world_target"
    }
    pcts = {}
    w_sum = 0.0
    for p in PILLAR_TAGS:
        tgt = float(m_info.get(key_map[p], 1.0)) or 1.0
        pct = min(round((actuals.get(p, 0.0) / tgt) * 100), 100)
        pcts[p] = pct
        w_sum += pct * PILLAR_WEIGHTS[p]
    return round(w_sum), pcts, min(pcts, key=pcts.get)

def calc_week_efficiency(days):
    tw, ws = 0.0, 0.0
    for d in days:
        if d.get("day_type") == "Day Off":
            continue
        w = 0.5 if d.get("day_type") == "Flexible Day" else 1.0
        tw += w
        ws += evaluate_day(d)["pct"] * w
    return round(ws / tw) if tw > 0 else 100

def calc_week_tag_stats(days, include_sleep=True):
    totals = {t: 0.0 for t in TAG_OPTIONS}
    for d in days:
        dt = calc_day_hours_by_tag(d)
        for t in TAG_OPTIONS:
            totals[t] += dt[t]
    if not include_sleep:
        f = {t: totals[t] for t in PRODUCTIVE_TAGS}
        g = sum(f.values()) or 1.0
        return f, {t: round((f[t] / g) * 100, 1) for t in PRODUCTIVE_TAGS}
    g = sum(totals.values()) or 1.0
    return totals, {t: round((totals[t] / g) * 100, 1) for t in TAG_OPTIONS}

def calc_day_finance(day):
    txs = day.get("transactions", [])
    inc = sum(float(t.get("amount", 0.0)) for t in txs if t.get("type") == "Income")
    exp = sum(float(t.get("amount", 0.0)) for t in txs if t.get("type") == "Expense")
    return inc, exp, inc - exp

def calc_month_expense_by_category(data):
    totals = {c: 0.0 for c in EXPENSE_CATEGORIES}
    for days in data.get("weeks", {}).values():
        for d in days:
            for t in d.get("transactions", []):
                if t.get("type") == "Expense":
                    cat = t.get("category", "Other")
                    totals[cat if cat in totals else "Other"] += float(t.get("amount", 0.0))
    return totals

def get_all_days_sorted(data):
    res = []
    for w_name, days in data["weeks"].items():
        for idx, d in enumerate(days):
            res.append((w_name, idx, d))
    return res

def find_today_entry(data, today_str):
    all_days = get_all_days_sorted(data)
    for w_name, idx, d in all_days:
        if d["date"] == today_str:
            return w_name, idx, d
    return all_days[-1] if all_days else (None, 0, None)

def get_overdue_days_tasks(data, ref_date_str):
    """Returns list of (day_dict, [(task_idx, task_dict), ...]) for days strictly BEFORE ref_date_str."""
    ref_key = parse_ddmm_key(ref_date_str)
    overdue = []
    for _, _, d in get_all_days_sorted(data):
        if d.get("day_type") == "Day Off":
            continue
        if parse_ddmm_key(d.get("date", "")) < ref_key:
            undone = [
                (t_idx, it) for t_idx, it in enumerate(d.get("task_items", []))
                if not it.get("done", False)
            ]
            if undone:
                overdue.append((d, undone))
    return overdue

def get_or_create_day_entry(data, target_dt: date):
    d_str = target_dt.strftime("%d/%m")
    for w_name, days in data["weeks"].items():
        for d in days:
            if d["date"] == d_str:
                return d
    monday = target_dt - timedelta(days=target_dt.weekday())
    sunday = monday + timedelta(days=6)
    w_key = f"Week ({monday.strftime('%b %d')} - {sunday.strftime('%b %d, %Y')})"
    data["weeks"].setdefault(w_key, [])
    new_day = {
        "date": d_str, "day": WEEKDAY_MAP[target_dt.weekday()], "day_type": "Work Day",
        "overview": "", "comment": "", "reflection": "", "transactions": [], "task_items": []
    }
    data["weeks"][w_key].append(new_day)
    data["weeks"][w_key].sort(key=lambda x: parse_ddmm_key(x["date"]))
    return new_day

def render_clone_schedule_expander(data, default_source_date_str=None, key_prefix="clone"):
    all_days = get_all_days_sorted(data)
    if not all_days:
        return
    src_options = [f"{d['day']} {d['date']}" for _, _, d in all_days]
    default_idx = 0
    if default_source_date_str:
        for i, (_, _, d) in enumerate(all_days):
            if d["date"] == default_source_date_str:
                default_idx = i
                break

    with st.expander("🔁 Lặp lại / Nhân bản lịch ngày (Clone & Recurring Schedule)", expanded=False):
        sel_src_label = st.selectbox("Ngày nguồn (Source Date):", src_options, index=default_idx, key=f"{key_prefix}_src")
        src_day = all_days[src_options.index(sel_src_label)][2]

        c1, c2, c3 = st.columns(3)
        copy_tasks = c1.checkbox("Tasks Checklist", value=True, key=f"{key_prefix}_ct")
        reset_done = c1.checkbox("Reset Done = False", value=True, key=f"{key_prefix}_rd")
        copy_dtype = c2.checkbox("Day Type", value=True, key=f"{key_prefix}_cd")
        copy_notes = c3.checkbox("Overview / Comment", value=True, key=f"{key_prefix}_cn")

        mode = st.radio(
            "Chế độ áp dụng:",
            ["Sao chép sang 1 ngày cụ thể", "Lặp lại cho nhiều ngày (Batch Repeat)"],
            horizontal=True, key=f"{key_prefix}_mode"
        )
        overwrite_mode = st.selectbox(
            "Chế độ ghi đè:",
            ["Ghi đè toàn bộ", "Chỉ nối thêm task mới", "Chỉ điền vào ngày đang trống"],
            key=f"{key_prefix}_ovm"
        )

        nv = get_now_vn().date()
        target_dates = []
        if mode == "Sao chép sang 1 ngày cụ thể":
            target_dates = [st.date_input("Target Date:", value=nv + timedelta(days=1), key=f"{key_prefix}_td")]
        else:
            d1, d2 = st.columns(2)
            from_dt = d1.date_input("From Date:", value=nv + timedelta(days=1), key=f"{key_prefix}_fd")
            to_dt = d2.date_input("To Date:", value=nv + timedelta(days=7), key=f"{key_prefix}_tod")
            chosen_wds = st.multiselect(
                "Chọn các thứ trong tuần:", WEEKDAY_MAP,
                default=["Mon", "Tue", "Wed", "Thu", "Fri"], key=f"{key_prefix}_wds"
            )
            if from_dt <= to_dt and chosen_wds:
                cur = from_dt
                while cur <= to_dt:
                    if WEEKDAY_MAP[cur.weekday()] in chosen_wds:
                        target_dates.append(cur)
                    cur += timedelta(days=1)

        if st.button("🚀 Thực hiện nhân bản lịch", key=f"{key_prefix}_run", type="primary", use_container_width=True):
            if not target_dates:
                st.warning("Vui lòng chọn ít nhất 1 ngày đích hợp lệ.")
            else:
                updated_count = 0
                src_tasks = src_day.get("task_items", [])
                for t_dt in target_dates:
                    tgt = get_or_create_day_entry(data, t_dt)
                    if tgt is src_day:
                        continue
                    if overwrite_mode == "Chỉ điền vào ngày đang trống" and len(tgt.get("task_items", [])) > 0:
                        continue
                    if copy_dtype:
                        tgt["day_type"] = src_day.get("day_type", "Work Day")
                    if copy_notes:
                        if overwrite_mode == "Ghi đè toàn bộ" or not tgt.get("overview"):
                            tgt["overview"] = src_day.get("overview", "")
                        if overwrite_mode == "Ghi đè toàn bộ" or not tgt.get("comment"):
                            tgt["comment"] = src_day.get("comment", "")
                    if copy_tasks:
                        cloned_tasks = []
                        for it in src_tasks:
                            ct = copy.deepcopy(it)
                            if reset_done:
                                ct["done"] = False
                            cloned_tasks.append(ct)
                        if overwrite_mode == "Chỉ nối thêm task mới":
                            existing_names = {x.get("name", "").strip().lower() for x in tgt.get("task_items", [])}
                            for ct in cloned_tasks:
                                if ct.get("name", "").strip().lower() not in existing_names:
                                    tgt.setdefault("task_items", []).append(ct)
                        else:
                            tgt["task_items"] = cloned_tasks
                    updated_count += 1
                auto_save()
                st.success(f"✅ Đã lặp lại lịch cho {updated_count} ngày!")
                st.rerun()

def get_month_daily_expenses(data, month_name):
    n = MONTH_DAYS.get(month_name, 30)
    m = {i: 0.0 for i in range(1, n + 1)}
    if month_name == "December":
        for _, _, d in get_all_days_sorted(data):
            try:
                dn = int(d["date"].split("/")[0])
                if 1 <= dn <= n:
                    m[dn] += calc_day_finance(d)[1]
            except Exception:
                pass
    return m

def calc_streak_stats(data):
    today_key = parse_ddmm_key(get_today_str_vn())
    all_days = get_all_days_sorted(data)
    streaks, run = [], 0
    for _, _, d in all_days:
        if d.get("day_type") == "Day Off":
            continue
        if parse_ddmm_key(d.get("date", "")) > today_key:
            continue
        ev = evaluate_day(d)
        if ev["pct"] >= STREAK_THRESHOLD and not ev["failed_high"]:
            run += 1
        else:
            if run > 0:
                streaks.append(run)
                run = 0
    if run > 0:
        streaks.append(run)
    cur = 0
    for _, _, d in reversed(all_days):
        if d.get("day_type") == "Day Off":
            continue
        if parse_ddmm_key(d.get("date", "")) > today_key:
            continue
        ev = evaluate_day(d)
        if ev["pct"] >= STREAK_THRESHOLD and not ev["failed_high"]:
            cur += 1
        else:
            break
    return {"current": cur, "longest": max(streaks) if streaks else 0, "shortest": min(streaks) if streaks else 0}

# ==========================================
# RFC 5545 DYNAMIC .ICS GENERATOR (08:00 AM)
# ==========================================
def ics_escape(text):
    s = str(text)
    s = s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    s = s.replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\n")
    return s

def _build_vevent_for_day(day, year=2026):
    try:
        d_num, m_num = map(int, day["date"].split("/"))
    except Exception:
        nv = get_now_vn()
        d_num, m_num = nv.day, nv.month
    ymd = f"{year:04d}{m_num:02d}{d_num:02d}"
    dtstamp = get_now_vn().astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    ev = evaluate_day(day)
    items = day.get("task_items", [])
    sleep_h = round(max(0.0, 24.0 - ev["logged_work_hours"]), 1)

    summary = f"📋 Kế hoạch {day['date']}: {ev['total_tasks']} tasks ({ev['logged_work_hours']:.1f}h)"
    desc_lines = [
        f"Day Type: {day.get('day_type', 'Work Day')}",
        f"Tiến độ: {ev['done_tasks']}/{ev['total_tasks']} tasks ({ev['pct']}%)",
        f"Tổng giờ làm: {ev['logged_work_hours']:.1f}h | Giờ ngủ & sinh hoạt: {sleep_h:.1f}h",
        "---",
        "DANH SÁCH CÔNG VIỆC:"
    ]
    for it in items:
        mark = "[x]" if it.get("done", False) else "[ ]"
        prio = str(it.get("priority", "Optional")).replace(" Priority", "")
        hrs = float(it.get("hours", 0.0))
        desc_lines.append(f"{mark} {it.get('name', '')} ({prio}, {hrs:.2f}h)")
    if day.get("comment"):
        desc_lines.append(f"Ghi chú: {day.get('comment')}")

    return [
        "BEGIN:VEVENT",
        f"UID:{ymd}-0800-daily@lifetracker2026",
        f"DTSTAMP:{dtstamp}",
        f"DTSTART;TZID=Asia/Ho_Chi_Minh:{ymd}T080000",
        f"DTEND;TZID=Asia/Ho_Chi_Minh:{ymd}T081500",
        f"SUMMARY:{ics_escape(summary)}",
        f"DESCRIPTION:{ics_escape(chr(10).join(desc_lines))}",
        "BEGIN:VALARM",
        "TRIGGER:PT0M",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{ics_escape(summary)}",
        "END:VALARM",
        "END:VEVENT"
    ]

def generate_ics_for_days(days_list, year=2026):
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Duyhan//LifeTracker2026//VN",
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        "BEGIN:VTIMEZONE", "TZID:Asia/Ho_Chi_Minh",
        "BEGIN:STANDARD", "DTSTART:19700101T000000", "TZOFFSETFROM:+0700", "TZOFFSETTO:+0700", "TZNAME:+07",
        "END:STANDARD", "END:VTIMEZONE",
    ]
    for d in days_list:
        lines.extend(_build_vevent_for_day(d, year=year))
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"

def send_push_alert(data, message):
    topic = str(data.get("ntfy_topic", "")).strip()
    webhook = str(data.get("telegram_webhook", "")).strip()
    sent = []
    if topic:
        url = f"https://ntfy.sh/{topic}" if not topic.startswith("http") else topic
        req = urllib.request.Request(url, data=message.encode("utf-8"), method="POST")
        req.add_header("Title", "Life Tracker 2026 Alert")
        with urllib.request.urlopen(req, timeout=8):
            sent.append("ntfy.sh")
    if webhook:
        payload = json.dumps({"text": message}).encode("utf-8")
        req = urllib.request.Request(webhook, data=payload, method="POST")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=8):
            sent.append("Webhook")
    return sent

# ==========================================
# HTML/JS WIDGETS & HEATMAP (FUTURE = NEUTRAL GRAY)
# ==========================================
def render_live_urgency_clock(work_left_hours, ev_pct, selected_date_str, bedtime_str="23:00"):
    bed_h, bed_m = parse_bedtime(bedtime_str)
    nv = get_now_vn()
    try:
        d_num, m_num = map(int, selected_date_str.split("/"))
    except Exception:
        d_num, m_num = nv.day, nv.month
    deadline_utc_ms = int((datetime(nv.year, m_num, d_num, bed_h, bed_m, 0, tzinfo=VN_TZ)).timestamp() * 1000)
    pct_color = "#34d399" if ev_pct >= 85 else ("#fbbf24" if ev_pct >= 50 else "#f87171")

    html_code = f"""
    <div id="urgency-box" style="
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        padding: 14px 16px; border-radius: 12px; color: #f8fafc;
        border: 1px solid rgba(255,255,255,0.12); background: rgba(10,11,16,0.65);">
      <div style="display:grid; grid-template-columns: 1.2fr 0.9fr 0.9fr; gap:8px; align-items:center; text-align:center;">
        <div>
          <div style="font-size:11px; opacity:0.8; text-transform:uppercase;">⏳ To {bed_h:02d}:{bed_m:02d} ({selected_date_str})</div>
          <div id="countdown" style="font-size:clamp(1.3rem,2.4vw,1.9rem); font-weight:800; font-variant-numeric:tabular-nums;">--:--:--</div>
        </div>
        <div>
          <div style="font-size:11px; opacity:0.8; text-transform:uppercase;">Work Left</div>
          <div style="font-size:clamp(1.3rem,2.4vw,1.9rem); font-weight:800;">{work_left_hours:.1f}h</div>
        </div>
        <div>
          <div style="font-size:11px; opacity:0.8; text-transform:uppercase;">Efficiency</div>
          <div style="font-size:clamp(1.3rem,2.4vw,1.9rem); font-weight:800; color:{pct_color};">{ev_pct}%</div>
        </div>
      </div>
      <div style="margin-top:8px; padding-top:8px; border-top:1px solid rgba(255,255,255,0.10); display:flex; justify-content:space-between; align-items:center;">
        <span id="pressure-label" style="font-size:12px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em;">PRESSURE ALERT</span>
        <span id="pressure-big" style="font-size:clamp(1.6rem,2.8vw,2.4rem); font-weight:900; line-height:1; font-variant-numeric:tabular-nums; background:linear-gradient(90deg,#fb923c,#ef4444); -webkit-background-clip:text; -webkit-text-fill-color:transparent;">--%</span>
      </div>
    </div>
    <script>
      const workLeft = {work_left_hours:.4f};
      const deadlineMs = {deadline_utc_ms};
      function tick() {{
        const diff = Math.floor((deadlineMs - Date.now()) / 1000);
        const box = document.getElementById('urgency-box');
        const cd = document.getElementById('countdown');
        const pl = document.getElementById('pressure-label');
        const pb = document.getElementById('pressure-big');
        if (diff <= 0) {{
          cd.textContent = "00:00:00";
          box.style.background = workLeft > 0 ? "#450a0a" : "#052e16";
          box.style.borderColor = workLeft > 0 ? "#ef4444" : "#22c55e";
          pl.textContent = workLeft > 0 ? "OVERDUE!" : "DONE — SLEEP!";
          pb.textContent = workLeft > 0 ? "100%+" : "0%";
          return;
        }}
        const h = Math.floor(diff/3600), m = Math.floor((diff%3600)/60), s = diff%60;
        cd.textContent = String(h).padStart(2,'0')+":"+String(m).padStart(2,'0')+":"+String(s).padStart(2,'0');
        const remH = diff/3600;
        const ratio = workLeft <= 0 ? 0 : (workLeft/remH)*100;
        pb.textContent = ratio.toFixed(0) + "%";
        if (workLeft <= 0) {{
          box.style.background="#052e16"; box.style.borderColor="#22c55e";
          pl.textContent="ALL TASKS DONE";
          pb.style.background="linear-gradient(90deg,#10b981,#34d399)"; pb.style.webkitBackgroundClip="text";
        }} else if (ratio >= 100) {{
          box.style.background="#450a0a"; box.style.borderColor="#ef4444";
          pl.textContent="🚨 RED ALERT — DEFICIT";
          pb.style.background="linear-gradient(90deg,#ef4444,#ff6b6b)"; pb.style.webkitBackgroundClip="text";
        }} else if (ratio >= 70) {{
          box.style.background="#431407"; box.style.borderColor="#f97316";
          pl.textContent="⚠️ URGENT PRESSURE";
          pb.style.background="linear-gradient(90deg,#f97316,#ef4444)"; pb.style.webkitBackgroundClip="text";
        }} else {{
          box.style.background="rgba(10,11,16,0.65)"; box.style.borderColor="#eab308";
          pl.textContent="BUFFER: " + (remH-workLeft).toFixed(1) + "h";
          pb.style.background="linear-gradient(90deg,#fbbf24,#f97316)"; pb.style.webkitBackgroundClip="text";
        }}
      }}
      tick(); setInterval(tick, 1000);
    </script>
    """
    components.html(html_code, height=126)

def render_heatmap(data):
    """Enhanced Heatmap: future days are neutral gray (#2d313d), past/today use red-yellow-green."""
    all_days = get_all_days_sorted(data)
    if not all_days:
        return
    today_key = parse_ddmm_key(get_today_str_vn())
    dates = [d["date"] for _, _, d in all_days]
    scores = []
    texts = []
    for _, _, d in all_days:
        ev = evaluate_day(d)
        cell_key = parse_ddmm_key(d.get("date", ""))

        # Future days -> neutral gray (#2d313d), no false red penalty
        if cell_key > today_key:
            scores.append(-2)
            plan_txt = (
                f"<br>Dự kiến: {ev['total_tasks']} tasks ({ev['logged_work_hours']:.1f}h)"
                if ev["total_tasks"] > 0 else ""
            )
            texts.append(f"<b>{d['day']} {d['date']}</b><br>Chưa đến ngày thực hiện{plan_txt}")
            continue

        if d.get("day_type") == "Day Off":
            scores.append(-1)
            texts.append(f"<b>{d['day']} {d['date']}</b> • Day Off")
            continue

        scores.append(ev["pct"])
        if ev["total_tasks"] == 0:
            texts.append(f"<b>{d['day']} {d['date']}</b><br>Chưa có kế hoạch")
        elif ev["done_tasks"] >= ev["total_tasks"]:
            texts.append(
                f"<b>{d['day']} {d['date']}</b> — {ev['done_tasks']}/{ev['total_tasks']} tasks ({ev['pct']}%)"
                f"<br>✅ Hoàn thành 100%"
            )
        else:
            undone = [it.get("name", "Task") for it in d.get("task_items", []) if not it.get("done", False)]
            max_show = 5
            lines = [f"<b>{d['day']} {d['date']}</b> — {ev['done_tasks']}/{ev['total_tasks']} tasks ({ev['pct']}%)"]
            lines.append("<i>Chưa xong:</i>")
            for u in undone[:max_show]:
                lines.append(f"• {u}")
            if len(undone) > max_show:
                lines.append(f"...và {len(undone) - max_show} việc khác")
            texts.append("<br>".join(lines))

    fig = go.Figure(data=go.Heatmap(
        z=[scores], x=dates, y=[""], text=[texts], hoverinfo="text",
        zmin=-2, zmax=100,
        colorscale=[
            [0.000, "#2d313d"],  # -2: Future day (neutral gray)
            [0.009, "#2d313d"],
            [0.010, "#1e293b"],  # -1: Day Off
            [0.019, "#1e293b"],
            [0.020, "#991b1b"],  # 0%: Red alert
            [0.510, "#eab308"],  # 50%: Yellow
            [0.900, "#15803d"],  # 90%: Dark green
            [1.000, "#22c55e"],  # 100%: Bright green
        ],
        showscale=False, xgap=4, ygap=4
    ))
    fig.update_layout(
        template="plotly_dark", height=98,
        margin=dict(l=4, r=4, t=8, b=22),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(visible=False), xaxis=dict(tickfont=dict(color="#cbd5e1", size=10))
    )
    st.plotly_chart(fig, use_container_width=True)

def render_mini_expense_map(daily_map, daily_limit, month_name):
    days_list = list(daily_map.keys())
    vals = [daily_map[d] for d in days_list]
    total_exp = sum(vals)
    over_days = sum(1 for v in vals if v > daily_limit and v > 0)
    z_vals = [0 if v <= 0 else (1 if v <= daily_limit else 2) for v in vals]
    texts = [f"{month_name} {d}: {v:,.0f} ₫" for d, v in zip(days_list, vals)]
    st.markdown(
        f"<div style='font-size:12px; color:#e2e8f0; margin-top:8px;'>"
        f"💰 <b>Expense Map:</b> {total_exp:,.0f} ₫ | 🔴 <b>Vượt:</b> {over_days}d</div>",
        unsafe_allow_html=True
    )
    fig = go.Figure(data=go.Heatmap(
        z=[z_vals], x=days_list, y=[""], text=[texts], hoverinfo="text",
        zmin=0, zmax=2, colorscale=[[0.0, "#262730"], [0.5, "#2ecc71"], [1.0, "#ff4b4b"]],
        showscale=False, xgap=2, ygap=2
    ))
    fig.update_layout(
        template="plotly_dark", height=48,
        margin=dict(l=2, r=2, t=2, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(visible=False), xaxis=dict(showticklabels=False)
    )
    st.plotly_chart(fig, use_container_width=True, key=f"mini_exp_{month_name}")

def render_sidebar_pomodoro():
    pomo_html = """
    <div style="font-family:-apple-system,sans-serif; background:#0f172a; border:1px solid #334155; border-radius:10px; padding:10px; color:#f8fafc; text-align:center;">
      <div style="font-size:10px; color:#94a3b8; text-transform:uppercase;">🍅 Focus Timer</div>
      <div id="pomo-display" style="font-size:26px; font-weight:800; margin:4px 0; font-variant-numeric:tabular-nums;">25:00</div>
      <div style="display:flex; gap:4px; margin-bottom:6px;">
        <button onclick="setTimer(25)" style="flex:1; background:#1e293b; color:#e2e8f0; border:1px solid #475569; border-radius:6px; padding:3px; font-size:11px;">25m</button>
        <button onclick="setTimer(50)" style="flex:1; background:#1e293b; color:#e2e8f0; border:1px solid #475569; border-radius:6px; padding:3px; font-size:11px;">50m</button>
        <button onclick="setTimer(5)" style="flex:1; background:#1e293b; color:#e2e8f0; border:1px solid #475569; border-radius:6px; padding:3px; font-size:11px;">5m</button>
      </div>
      <div style="display:flex; gap:4px;">
        <button onclick="startFocusFullscreen()" style="flex:1; background:#16a34a; color:#fff; border:none; border-radius:6px; padding:6px; font-weight:700; font-size:11px;">▶ Start</button>
        <button onclick="resetTimer()" style="background:#dc2626; color:#fff; border:none; border-radius:6px; padding:6px 10px; font-weight:700; font-size:11px;">Reset</button>
      </div>
      <div id="pomo-status" style="font-size:10px; color:#38bdf8; margin-top:4px; min-height:12px;"></div>
    </div>
    <script>
      let defaultSec=1500, remaining=1500, timerId=null, isPaused=false, ringInt=null, audioCtx=null;
      const fmt = s => String(Math.floor(s/60)).padStart(2,'0')+":"+String(s%60).padStart(2,'0');
      const pDoc = () => { try { return window.parent.document; } catch(e){ return document; } };
      function setTimer(m){ stopAll(); defaultSec=m*60; remaining=defaultSec; document.getElementById('pomo-display').textContent=fmt(remaining); document.getElementById('pomo-status').textContent=m+"m mode"; }
      function playRing(){ try { if(!audioCtx){const C=window.AudioContext||window.webkitAudioContext; audioCtx=new C();} if(audioCtx.state==='suspended') audioCtx.resume(); const n=audioCtx.currentTime; [0,0.25].forEach(o=>{const osc=audioCtx.createOscillator(),g=audioCtx.createGain(); osc.type='triangle'; osc.frequency.setValueAtTime(1040,n+o); g.gain.setValueAtTime(0.001,n+o); g.gain.exponentialRampToValueAtTime(0.35,n+o+0.02); g.gain.exponentialRampToValueAtTime(0.001,n+o+0.22); osc.connect(g); g.connect(audioCtx.destination); osc.start(n+o); osc.stop(n+o+0.23);}); }catch(e){} }
      function stopAll(){ if(timerId){clearInterval(timerId);timerId=null;} if(ringInt){clearInterval(ringInt);ringInt=null;} isPaused=false; }
      function closeOv(){ stopAll(); const ov=pDoc().getElementById('pomo-ov'); if(ov) ov.remove(); try{if(pDoc().fullscreenElement) pDoc().exitFullscreen();}catch(e){} }
      function resetTimer(){ closeOv(); remaining=defaultSec; document.getElementById('pomo-display').textContent=fmt(remaining); document.getElementById('pomo-status').textContent=""; }
      function startFocusFullscreen(){
        try{if("Notification" in window && Notification.permission==="default") Notification.requestPermission();}catch(e){}
        stopAll(); const d=pDoc();
        const st=d.getElementById('pomo-st')||d.createElement('style'); st.id='pomo-st'; st.textContent="@keyframes pf{0%,100%{background:#450a0a}50%{background:#9a3412}}.pr{animation:pf .9s infinite!important}"; d.head.appendChild(st);
        let ov=d.getElementById('pomo-ov'); if(!ov){ ov=d.createElement('div'); ov.id='pomo-ov'; ov.style.cssText="position:fixed;inset:0;z-index:999999;background:#020617;color:#f8fafc;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:-apple-system,sans-serif;"; d.body.appendChild(ov); }
        ov.classList.remove('pr');
        ov.innerHTML=`<div id="ot" style="font-size:18px;letter-spacing:2px;color:#94a3b8;margin-bottom:12px;">🎯 DEEP FOCUS</div><div id="oc" style="font-size:min(22vw,140px);font-weight:800;font-variant-numeric:tabular-nums;">${fmt(remaining)}</div><div style="width:80vw;max-width:460px;height:8px;background:#1e293b;border-radius:999px;overflow:hidden;margin:22px 0;"><div id="ob" style="height:100%;width:100%;background:#38bdf8;"></div></div><div style="display:flex;gap:12px;"><button id="op" style="background:#ca8a04;color:#fff;border:none;border-radius:8px;padding:10px 22px;font-weight:700;">Pause</button><button id="ox" style="background:#334155;color:#fff;border:none;border-radius:8px;padding:10px 22px;font-weight:700;">Thoát / Stop</button></div>`;
        d.getElementById('op').onclick=()=>{isPaused=!isPaused; d.getElementById('op').textContent=isPaused?'Resume':'Pause';};
        d.getElementById('ox').onclick=()=>{closeOv(); document.getElementById('pomo-status').textContent="Stopped";};
        try{if(ov.requestFullscreen) ov.requestFullscreen();}catch(e){}
        timerId=setInterval(()=>{
          if(isPaused) return;
          if(remaining>0){ remaining--; document.getElementById('pomo-display').textContent=fmt(remaining); const oc=d.getElementById('oc'),ob=d.getElementById('ob'); if(oc) oc.textContent=fmt(remaining); if(ob) ob.style.width=(remaining/defaultSec*100)+"%"; }
          else { clearInterval(timerId); timerId=null; ov.classList.add('pr'); d.getElementById('ot').textContent="⏰ RING RING! HẾT GIỜ FOCUS!"; d.getElementById('op').style.display='none'; d.getElementById('ox').textContent="Tắt chuông & Quay lại"; d.getElementById('ox').style.background="#16a34a"; playRing(); ringInt=setInterval(playRing,1200); }
        },1000);
      }
    </script>
    """
    components.html(pomo_html, height=144)

# ==========================================
# DEFAULT DATA & SCHEMA MIGRATION
# ==========================================
def make_task(name, priority, tag, hours=0.0, done=False):
    return {"name": name, "priority": priority, "tag": normalize_tag(tag), "hours": float(hours), "done": done}

DEFAULT_MONTHS = {
    m: {
        "efficiency": 0, "goal": "", "skills": "", "skills_target": 30.0,
        "world_knowledge": "", "world_target": 10.0, "expansion": "",
        "exp_target": 10.0, "main_work": "", "work_target": 100.0,
        "income": 0.0, "expense": 0.0, "trackers": []
    }
    for m in MONTH_NAMES
}
DEFAULT_MONTHS["December"].update({
    "goal": "Improve animation facial expressions, appealing poses & entertainment ideas. Sleep 7.5h.",
    "skills_target": 30.0, "world_target": 8.0, "exp_target": 12.0, "work_target": 65.0,
    "trackers": [
        {"name": "Sách", "unit": "trang", "current": 0, "target": 200, "step": 15},
        {"name": "Chạy", "unit": "km", "current": 0, "target": 40, "step": 5},
        {"name": "Pose Study", "unit": "bài", "current": 0, "target": 25, "step": 1},
        {"name": "Tiếng Pháp", "unit": "bài", "current": 0, "target": 15, "step": 1}
    ]
})

DEFAULT_DATA = {
    "monthly_goal": "Improve animation facial expressions, appealing poses & entertainment ideas. Sleep 7.5h.",
    "bedtime": "23:00",
    "standard_work_hours": 6.5, "daily_expense_limit": 200000, "fixed_budget": 10000000,
    "ntfy_topic": "", "telegram_webhook": "",
    "bg_url": "", "bg_opacity": 0.84, "months": DEFAULT_MONTHS,
    "week_summaries": {
        "Week 1 (Dec 20 - Dec 26, 2026)": {"overview": "", "achieved": "", "comment": ""},
        "Week 2 (Dec 27 - Dec 31, 2026)": {"overview": "", "achieved": "", "comment": ""}
    },
    "weeks": {
        "Week 1 (Dec 20 - Dec 26, 2026)": [
            {
                "date": "20/12", "day": "Sun", "day_type": "Flexible Day",
                "overview": "Setup rig + gather expression refs.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Setup rig & gather refs", "High Priority", "Core Skills", 1.0),
                    make_task("Light jog", "Optional", "Sports & Fitness", 0.75)
                ]
            },
            {
                "date": "21/12", "day": "Mon", "day_type": "Work Day",
                "overview": "Copy 3 appealing poses + Main work.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Copy 3 appealing poses", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Dance combo", "Medium Priority", "Sports & Fitness", 0.75)
                ]
            },
            {
                "date": "22/12", "day": "Tue", "day_type": "Work Day",
                "overview": "Dissect animator file + Main work.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Dissect animator file", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("5km run", "Medium Priority", "Sports & Fitness", 0.5)
                ]
            },
            {
                "date": "23/12", "day": "Wed", "day_type": "Work Day",
                "overview": "4 asymmetric expressions + Main work.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("4 asymmetric expressions", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Mixbelt practice", "Medium Priority", "Core Skills", 0.75)
                ]
            },
            {
                "date": "24/12", "day": "Thu", "day_type": "Flexible Day",
                "overview": "C-curve/S-curve poses + Work.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Appealing poses", "High Priority", "Core Skills", 1.5),
                    make_task("Main work (shortened)", "High Priority", "Main Work", 5.5)
                ]
            },
            {
                "date": "25/12", "day": "Fri", "day_type": "Day Off",
                "overview": "Christmas Day Off.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [make_task("Christmas rest", "High Priority", "Sleep & Daily Life", 0.0)]
            },
            {
                "date": "26/12", "day": "Sat", "day_type": "Work Day",
                "overview": "Graph Editor study + Main work.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Graph Editor study", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.0),
                    make_task("Dance & film clip", "Medium Priority", "Sports & Fitness", 0.75)
                ]
            },
        ],
        "Week 2 (Dec 27 - Dec 31, 2026)": [
            {
                "date": "27/12", "day": "Sun", "day_type": "Flexible Day",
                "overview": "Pick 3-4s clip + walk + breathwork.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Pick 3-4s clip", "High Priority", "Core Skills", 1.0),
                    make_task("Walk", "Medium Priority", "Sports & Fitness", 0.5)
                ]
            },
            {
                "date": "28/12", "day": "Mon", "day_type": "Work Day",
                "overview": "Key poses 3s blocking + Work.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Key poses 3s blocking", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5)
                ]
            },
            {
                "date": "29/12", "day": "Tue", "day_type": "Work Day",
                "overview": "Breakdowns + Work.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Breakdowns 3s blocking", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5)
                ]
            },
            {
                "date": "30/12", "day": "Wed", "day_type": "Work Day",
                "overview": "Asymmetric facial acting + Work.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Asymmetric facial acting", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5)
                ]
            },
            {
                "date": "31/12", "day": "Thu", "day_type": "Flexible Day",
                "overview": "Year-end playblast.", "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Year-end playblast", "High Priority", "Core Skills", 1.0),
                    make_task("Wrap up work", "High Priority", "Main Work", 4.5)
                ]
            },
        ]
    }
}

def ensure_schema(loaded):
    loaded.setdefault("monthly_goal", DEFAULT_DATA["monthly_goal"])
    loaded.setdefault("bedtime", "23:00")
    loaded.setdefault("standard_work_hours", 6.5)
    loaded.setdefault("daily_expense_limit", 200000)
    loaded.setdefault("fixed_budget", 10000000)
    loaded.setdefault("ntfy_topic", "")
    loaded.setdefault("telegram_webhook", "")
    loaded.setdefault("bg_url", "")
    loaded.setdefault("bg_opacity", 0.84)
    loaded.setdefault("week_summaries", copy.deepcopy(DEFAULT_DATA["week_summaries"]))
    raw_m = loaded.get("months", {})
    mig_m = {m: copy.deepcopy(DEFAULT_MONTHS[m]) for m in MONTH_NAMES}
    for ok, ov in raw_m.items():
        nk = normalize_month_key(ok)
        if nk in mig_m and isinstance(ov, dict):
            mig_m[nk].update(ov)
    loaded["months"] = mig_m
    for _, days in loaded.get("weeks", {}).items():
        for d in days:
            d.setdefault("day_type", "Work Day")
            d.setdefault("overview", d.get("high_priority", ""))
            d.setdefault("comment", "")
            d.setdefault("reflection", "")
            d.setdefault("transactions", [])
            for it in d.get("task_items", []):
                it["tag"] = normalize_tag(it.get("tag", "Main Work"))
    return loaded

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if "months" in loaded and "weeks" in loaded:
                return ensure_schema(loaded)
        except Exception:
            pass
    return copy.deepcopy(DEFAULT_DATA)

if "data" not in st.session_state:
    st.session_state.data = load_data()
if "view" not in st.session_state:
    st.session_state.view = "home"
if "selected_week" not in st.session_state or st.session_state.selected_week not in st.session_state.data["weeks"]:
    st.session_state.selected_week = list(st.session_state.data["weeks"].keys())[0]
if "selected_day_idx" not in st.session_state:
    st.session_state.selected_day_idx = 0
if "editing_tracker_idx" not in st.session_state:
    st.session_state.editing_tracker_idx = None

data = ensure_schema(st.session_state.data)
st.session_state.data = data

now_vn = get_now_vn()
today_str = get_today_str_vn()
streak_info = calc_streak_stats(data)
tw, ti, td_today = find_today_entry(data, today_str)
ev_today = evaluate_day(td_today) if td_today else {"work_left_hours": 0.0, "pct": 0}
bedtime_val = data.get("bedtime", "23:00")

overdue_list = get_overdue_days_tasks(data, today_str)
total_overdue_count = sum(len(u) for _, u in overdue_list)

# ==========================================
# SIDEBAR
# ==========================================
with st.sidebar:
    st.title("⚙️ Controls")
    st.caption(f"🕒 GMT+7: {now_vn.strftime('%d/%m/%Y %H:%M')}")
    show_pressure = st.toggle("Show Pressure Alert", value=True)
    show_week_comments = st.toggle("Show Comments in Week View", value=True)

    def _upd_bedtime():
        data["bedtime"] = st.session_state._bedtime_in
        auto_save()
    st.text_input("🌙 Bedtime (HH:MM, GMT+7)", value=bedtime_val, key="_bedtime_in", on_change=_upd_bedtime)

    st.divider()
    if st.button("🏠 Home", use_container_width=True):
        st.session_state.view = "home"
        st.rerun()
    if st.button("📅 December (Month)", use_container_width=True):
        st.session_state.view = "month"
        st.rerun()
    if st.button("📆 Week View", use_container_width=True):
        st.session_state.view = "week"
        st.rerun()
    if st.button("📝 Day Details", use_container_width=True):
        st.session_state.view = "day"
        st.rerun()

    st.divider()
    render_sidebar_pomodoro()
    if st.button("➕ Log +0.5h to Today", use_container_width=True):
        if td_today is not None:
            td_today.setdefault("task_items", []).append(
                make_task("Pomodoro Focus", "High Priority", "Main Work", 0.5, done=True)
            )
            save_data(data)
            st.rerun()

    st.divider()
    with st.expander("🔔 Push Alerts (ntfy / Webhook)", expanded=False):
        def _upd_ntfy():
            data["ntfy_topic"] = st.session_state._ntfy_in
            auto_save()
        def _upd_wh():
            data["telegram_webhook"] = st.session_state._wh_in
            auto_save()
        st.text_input("ntfy.sh topic", value=data.get("ntfy_topic", ""), key="_ntfy_in", on_change=_upd_ntfy)
        st.text_input("Telegram / Webhook URL", value=data.get("telegram_webhook", ""), key="_wh_in", on_change=_upd_wh)
        if st.button("📨 Send Alert Now", use_container_width=True):
            msg = f"Today {today_str} (GMT+7): {ev_today['pct']}% done | {ev_today['work_left_hours']:.1f}h work left!"
            try:
                res = send_push_alert(data, msg)
                st.success(f"Sent via {', '.join(res)}" if res else "Configure ntfy topic or webhook first.")
            except Exception as e:
                st.error(f"Alert error: {e}")

    st.divider()
    st.subheader("💾 Backup & Restore")
    st.download_button(
        "⬇️ Export JSON",
        data=json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
        file_name=f"life_tracker_backup_{get_today_iso_vn()}.json",
        mime="application/json",
        use_container_width=True
    )
    rf = st.file_uploader("⬆️ Import JSON", type=["json"], key="restore_json")
    if rf is not None and st.button("Confirm Restore", use_container_width=True, type="primary"):
        try:
            imp = json.loads(rf.read().decode("utf-8"))
            if not isinstance(imp, dict) or "months" not in imp or "weeks" not in imp:
                st.error("Invalid JSON structure.")
            else:
                st.session_state.data = ensure_schema(imp)
                save_data(st.session_state.data)
                st.success("Restored!")
                st.rerun()
        except Exception as e:
            st.error(f"Error: {e}")

    st.divider()
    if st.button("🔄 Reset Default Data", use_container_width=True):
        if os.path.exists(DATA_FILE):
            os.remove(DATA_FILE)
        st.session_state.data = copy.deepcopy(DEFAULT_DATA)
        save_data(st.session_state.data)
        st.session_state.view = "home"
        st.rerun()

if os.path.exists(BG_FILE):
    with open(BG_FILE, "rb") as f:
        apply_background(bg_base64=get_base64_bg(f.read()), opacity=data.get("bg_opacity", 0.84))
elif data.get("bg_url"):
    apply_background(bg_url=data.get("bg_url"), opacity=data.get("bg_opacity", 0.84))

# ==========================================
# PANEL 1: GLOBAL GOAL + PRESSURE ALERT
# ==========================================
dec_goal_text = data["months"]["December"].get("goal") or data.get("monthly_goal", "")
st.markdown(f'<div class="panel-accent"><div class="goal-sticky">🎯 DECEMBER GOAL: {dec_goal_text}</div>', unsafe_allow_html=True)
if show_pressure and st.session_state.view in ("home", "month", "week"):
    render_live_urgency_clock(ev_today["work_left_hours"], ev_today["pct"], today_str, bedtime_str=bedtime_val)
st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# 1. HOME VIEW
# ==========================================
if st.session_state.view == "home":
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title panel-title-green">HEATMAP & STREAKS</div>', unsafe_allow_html=True)
    if total_overdue_count > 0:
        st.markdown(
            f'<div class="overdue-pill">⏳ {total_overdue_count} việc tồn từ các ngày trước</div>',
            unsafe_allow_html=True
        )
    render_heatmap(data)
    st.markdown(
        f'<div class="grid-3">'
        f'<div class="stat-tile"><div class="stat-label">🔥 Current Streak</div><div class="kpi-big">{streak_info["current"]}d</div></div>'
        f'<div class="stat-tile"><div class="stat-label">🏆 Longest Streak</div><div class="kpi-big">{streak_info["longest"]}d</div></div>'
        f'<div class="stat-tile"><div class="stat-label">📉 Shortest Streak</div><div class="kpi-big">{streak_info["shortest"]}d</div></div>'
        f'</div>',
        unsafe_allow_html=True
    )
    if streak_info["current"] > 10 or streak_info["longest"] > 10:
        st.markdown(
            '<div class="fire-banner">🔥🔥 YOU\'RE ON FIRE!! Streak > 10 days! 🔥🔥</div>',
            unsafe_allow_html=True
        )
    if td_today is not None:
        if hero_cta_button(f"🚀 GO TO TODAY ({td_today['day']} {td_today['date']} • {ev_today['pct']}%)", key="cta_go_today"):
            st.session_state.selected_week = tw
            st.session_state.selected_day_idx = ti
            st.session_state.view = "day"
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    # PANEL 3: CURRENT MONTH (DECEMBER 2026)
    dec_actuals = calc_month_pillar_actuals(data)
    dec_info = data["months"]["December"]
    dec_ws, dec_p_pcts, dec_weak = calc_weighted_month_score(dec_actuals, dec_info)
    dec_info["efficiency"] = dec_ws
    all_dec_days = get_all_days_sorted(data)
    dec_info["income"] = sum(calc_day_finance(d)[0] for _, _, d in all_dec_days)
    dec_info["expense"] = sum(calc_day_finance(d)[1] for _, _, d in all_dec_days)
    daily_limit = int(data.get("daily_expense_limit", 200000))

    st.markdown('<div class="panel-month">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">⭐ December 2026</div>', unsafe_allow_html=True)
    def _upd_dec_goal():
        dec_info["goal"] = st.session_state._dec_goal_home
        data["monthly_goal"] = st.session_state._dec_goal_home
        auto_save()
    st.text_input("Monthly Main Goal (auto-saved):", value=dec_info.get("goal", ""), key="_dec_goal_home", on_change=_upd_dec_goal)
    render_modern_bar("Weighted Month Score", dec_ws)
    st.caption(f"⚠️ Pulled down by: `{dec_weak}` ({dec_p_pcts[dec_weak]}%)")
    st.markdown(render_output_pills_full_html(dec_info.get("trackers", [])), unsafe_allow_html=True)
    render_mini_expense_map(get_month_daily_expenses(data, "December"), daily_limit, "December")
    if hero_cta_button("📅 OPEN DECEMBER", key="cta_open_dec"):
        st.session_state.view = "month"
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    # PANEL 4: WHOLE YEAR OVERVIEW
    st.markdown('<div class="panel-alt">', unsafe_allow_html=True)
    with st.expander("📅 Xem tổng quan cả năm (Year View)", expanded=False):
        w_list, mw_l, sk_l, ex_l, in_l, inc_l, exp_l = [], [], [], [], [], [], []
        for mn in MONTH_NAMES:
            mi = data["months"][mn]
            is_d = (mn == "December")
            ws, pp, _ = calc_weighted_month_score(dec_actuals if is_d else {p: 0.0 for p in PILLAR_TAGS}, mi)
            w_list.append(ws if is_d else mi.get("efficiency", 0))
            mw_l.append(pp["Main Work"] if is_d else 0)
            sk_l.append(pp["Core Skills"] if is_d else 0)
            ex_l.append(pp["Side Projects / Lab"] if is_d else 0)
            in_l.append(pp["Input / Life"] if is_d else 0)
            inc_l.append(float(mi.get("income", 0.0)))
            exp_l.append(float(mi.get("expense", 0.0)))

        fig_y = go.Figure()
        for nm, vs, col in [
            ("Weighted", w_list, "#ff4b4b"),
            ("Work", mw_l, "#3b82f6"),
            ("Skills", sk_l, "#22c55e"),
            ("Side/Lab", ex_l, "#f59e0b"),
            ("Input", in_l, "#a855f7"),
        ]:
            fig_y.add_trace(go.Bar(
                name=nm, x=MONTH_ABBR, y=vs, marker_color=col,
                customdata=MONTH_NAMES,
                hovertemplate="%{customdata} — " + nm + ": %{y}%<extra></extra>"
            ))
        fig_y.add_hline(y=80, line_dash="dash", line_color="#2ecc71", annotation_text="80%")
        fig_y.update_layout(
            template="plotly_dark", barmode="group", title="Yearly Performance (%)",
            height=280, margin=dict(l=8, r=8, t=38, b=18),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=1.18)
        )
        st.plotly_chart(fig_y, use_container_width=True)

        fig_fy = go.Figure()
        fig_fy.add_trace(go.Bar(
            name="Income", x=MONTH_ABBR, y=inc_l, marker_color="#2ecc71",
            customdata=MONTH_NAMES, hovertemplate="%{customdata}: %{y:,.0f} ₫<extra></extra>"
        ))
        fig_fy.add_trace(go.Bar(
            name="Expense", x=MONTH_ABBR, y=exp_l, marker_color="#ff4b4b",
            customdata=MONTH_NAMES, hovertemplate="%{customdata}: %{y:,.0f} ₫<extra></extra>"
        ))
        fig_fy.update_layout(
            template="plotly_dark", barmode="group", title="Yearly Income vs Expenses",
            height=250, margin=dict(l=8, r=8, t=38, b=18),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=1.18)
        )
        st.plotly_chart(fig_fy, use_container_width=True)

        for mn in MONTH_NAMES:
            mi = data["months"][mn]
            ms = int(mi.get("efficiency", 0))
            me_total = sum(get_month_daily_expenses(data, mn).values())
            dim = " compact-dim" if (ms == 0 and me_total == 0 and not mi.get("trackers")) else ""
            st.markdown(
                f'<div class="compact-card{dim}">'
                f'<div class="flex-between"><b>{mn}</b><span>{ms}% • {me_total:,.0f} ₫</span></div>'
                f'{render_output_pills_full_html(mi.get("trackers", []))}'
                f'{render_card_line_html(ms)}</div>',
                unsafe_allow_html=True
            )
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# 2. MONTH VIEW
# ==========================================
elif st.session_state.view == "month":
    if hero_cta_button("⬅️ OPEN HOME / DECEMBER", key="cta_back_home"):
        st.session_state.view = "home"
        st.rerun()
    st.markdown('<div class="page-title">📅 December 2026</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title">📊 WEEKLY & VERDICT</div>', unsafe_allow_html=True)
    for w_name, days in data["weeks"].items():
        w_eff = calc_week_efficiency(days)
        w_totals, _ = calc_week_tag_stats(days, include_sleep=False)
        prod_hrs = round(sum(w_totals.values()), 1)
        st.markdown(
            f'<div class="compact-card">'
            f'<div class="flex-between"><span style="font-weight:700; font-size:0.95rem;">{w_name}</span>{get_weekly_verdict(w_eff)}</div>'
            f'<div class="flex-between" style="font-size:12px; color:#cbd5e1; margin-top:4px;">'
            f'<span>⏱️ Productive: <b>{prod_hrs}h</b></span><span>Efficiency: <b>{w_eff}%</b></span></div>'
            f'{render_card_line_html(w_eff)}</div>',
            unsafe_allow_html=True
        )
        if st.button(f"Open {w_name}", key=f"m_open_{w_name}", use_container_width=True):
            st.session_state.selected_week = w_name
            st.session_state.view = "week"
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel-alt">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title panel-title-amber">💰 EXPENSES</div>', unsafe_allow_html=True)
    all_days = get_all_days_sorted(data)
    total_exp = sum(calc_day_finance(d)[1] for _, _, d in all_days)
    fixed_b = int(data.get("fixed_budget", 10000000))
    daily_l = int(data.get("daily_expense_limit", 200000))
    rem_b = fixed_b - total_exp

    st.markdown(
        f'<div class="grid-2">'
        f'<div class="stat-tile"><div class="stat-label">Fix Budget</div><div class="kpi-big">{fixed_b:,.0f}</div></div>'
        f'<div class="stat-tile"><div class="stat-label">Daily Limit</div><div class="kpi-big">{daily_l:,.0f}</div></div>'
        f'<div class="stat-tile"><div class="stat-label">Total Expenses</div><div class="kpi-big" style="color:#fca5a5;">{total_exp:,.0f}</div></div>'
        f'<div class="stat-tile"><div class="stat-label">Remaining</div><div class="kpi-big" style="color:{"#4ade80" if rem_b>=0 else "#f87171"};">{rem_b:,.0f}</div></div>'
        f'</div>',
        unsafe_allow_html=True
    )

    with st.expander("⚙️ Adjust Budget & Daily Limit (Auto-Save)", expanded=False):
        def _upd_fb():
            data["fixed_budget"] = st.session_state._fb_in
            auto_save()
        def _upd_dl():
            data["daily_expense_limit"] = st.session_state._dl_in
            auto_save()
        c1, c2 = st.columns(2)
        c1.number_input("Fix Budget (VND)", min_value=0, step=500000, value=fixed_b, key="_fb_in", on_change=_upd_fb)
        c2.number_input("Daily Limit (VND)", min_value=0, step=10000, value=daily_l, key="_dl_in", on_change=_upd_dl)

    exp_dates, exp_vals, exp_colors, exp_hovers = [], [], [], []
    days_over, total_over = 0, 0.0
    for _, _, d in all_days:
        _, d_exp, _ = calc_day_finance(d)
        over = max(0.0, d_exp - daily_l)
        if over > 0:
            days_over += 1
            total_over += over
            exp_colors.append("#ff4b4b")
        else:
            exp_colors.append("#2ecc71")
        exp_dates.append(d["date"])
        exp_vals.append(d_exp)
        exp_hovers.append(f"{d['day']} {d['date']}: {d_exp:,.0f} ₫ (Over: {over:,.0f} ₫)")

    if total_over > 0:
        st.error(f"🚨 Over limit: {days_over} day(s) | +{total_over:,.0f} ₫")

    fig_line = go.Figure()
    fig_line.add_trace(go.Scatter(
        x=exp_dates, y=exp_vals, mode="lines+markers",
        line=dict(color="#38bdf8", width=2),
        marker=dict(color=exp_colors, size=9, line=dict(width=1, color="#0f172a")),
        hovertext=exp_hovers, hoverinfo="text", name="Expenses"
    ))
    fig_line.add_hline(
        y=daily_l, line_dash="dash", line_color="#facc15",
        annotation_text=f"Limit {daily_l:,.0f}", annotation_font_color="#facc15"
    )
    fig_line.update_layout(
        template="plotly_dark", title="Daily Expenses Trend (VND)",
        height=260, margin=dict(l=8, r=8, t=38, b=18),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(gridcolor="#334155")
    )
    st.plotly_chart(fig_line, use_container_width=True)

    cat_totals = calc_month_expense_by_category(data)
    fig_cat = go.Figure(data=[go.Bar(
        x=list(cat_totals.keys()), y=list(cat_totals.values()),
        marker_color=["#38bdf8", "#a855f7", "#f59e0b", "#ef4444", "#22c55e", "#64748b"]
    )])
    fig_cat.update_layout(
        template="plotly_dark", title="Expenses by Category",
        height=240, margin=dict(l=8, r=8, t=38, b=18),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(gridcolor="#334155")
    )
    st.plotly_chart(fig_cat, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title panel-title-purple">🎯 OUTPUT COMMITMENTS</div>', unsafe_allow_html=True)
    days_in_month = calendar.monthrange(now_vn.year, now_vn.month)[1]
    time_elapsed_pct = round((now_vn.day / days_in_month) * 100) if now_vn.month == 12 else 100
    days_left = max(1, days_in_month - now_vn.day) if now_vn.month == 12 else 1
    trackers = data["months"]["December"].setdefault("trackers", [])

    for idx, tr in enumerate(trackers):
        cur_v = float(tr.get("current", 0))
        tgt_v = max(float(tr.get("target", 1)), 0.01)
        step_v = float(tr.get("step", 1))
        unit = tr.get("unit", "unit")
        pct = min(round((cur_v / tgt_v) * 100), 100)
        if pct >= 100:
            phtml = '<span style="color:#4ade80;">🏆 Xong</span>'
        elif pct < time_elapsed_pct:
            per_d = max(0.0, tgt_v - cur_v) / days_left
            phtml = f'<span style="color:#fca5a5;">🔴 Cần {per_d:.1f} {unit}/ngày</span>'
        else:
            phtml = '<span style="color:#7dd3fc;">🟢 Đúng nhịp</span>'

        info_col, btn_col = st.columns([3.2, 1.3], vertical_alignment="center")
        with info_col:
            st.markdown('<span class="output-row-marker" style="display:none;"></span>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="compact-card" style="margin-bottom:4px;">'
                f'<div class="flex-between" style="font-size:0.88rem;">'
                f'<b>{tr["name"]}</b><span>{cur_v:g}/{tgt_v:g} {unit} (<b>{pct}%</b>)</span></div>'
                f'<div style="font-size:11px; margin-top:2px;">{phtml}</div>'
                f'{render_card_line_html(pct, force_red=(pct < time_elapsed_pct and pct < 100))}</div>',
                unsafe_allow_html=True
            )
        with btn_col:
            b1, b2, b3 = st.columns([1.4, 0.7, 0.7])
            with b1:
                st.markdown('<span class="tiny-btn-marker" style="display:none;"></span>', unsafe_allow_html=True)
                if st.button(f"+{step_v:g}", key=f"ti_{idx}"):
                    tr["current"] = round(cur_v + step_v, 2)
                    auto_save()
                    st.rerun()
            with b2:
                if st.button("✏️", key=f"te_{idx}"):
                    st.session_state.editing_tracker_idx = (
                        None if st.session_state.editing_tracker_idx == idx else idx
                    )
                    st.rerun()
            with b3:
                if st.button("🗑️", key=f"td_{idx}"):
                    trackers.pop(idx)
                    st.session_state.editing_tracker_idx = None
                    auto_save()
                    st.rerun()

        if st.session_state.editing_tracker_idx == idx:
            def _save_tr(i=idx):
                trackers[i]["name"] = st.session_state[f"_en_{i}"].strip() or trackers[i]["name"]
                trackers[i]["unit"] = st.session_state[f"_eu_{i}"].strip() or "unit"
                trackers[i]["current"] = float(st.session_state[f"_ec_{i}"])
                trackers[i]["target"] = float(st.session_state[f"_et_{i}"])
                trackers[i]["step"] = float(st.session_state[f"_es_{i}"])
                auto_save()
            st.text_input("Name", value=tr["name"], key=f"_en_{idx}", on_change=_save_tr)
            st.text_input("Unit", value=unit, key=f"_eu_{idx}", on_change=_save_tr)
            ec1, ec2, ec3 = st.columns(3)
            ec1.number_input("Current", value=cur_v, min_value=0.0, step=1.0, key=f"_ec_{idx}", on_change=_save_tr)
            ec2.number_input("Target", value=tgt_v, min_value=1.0, step=1.0, key=f"_et_{idx}", on_change=_save_tr)
            ec3.number_input("Step", value=step_v, min_value=0.5, step=0.5, key=f"_es_{idx}", on_change=_save_tr)

    with st.expander("➕ Thêm mục tiêu tháng mới", expanded=False):
        with st.form("add_tr_form", clear_on_submit=True):
            tn = st.text_input("Tên mục tiêu")
            tu = st.text_input("Đơn vị", value="trang")
            c1, c2, c3 = st.columns(3)
            tc = c1.number_input("Đã làm", min_value=0.0, value=0.0, step=1.0)
            tt = c2.number_input("Mục tiêu", min_value=1.0, value=100.0, step=1.0)
            ts = c3.number_input("Bước cộng", min_value=0.5, value=10.0, step=0.5)
            if st.form_submit_button("Add", type="primary") and tn.strip():
                trackers.append({
                    "name": tn.strip(),
                    "unit": tu.strip() or "unit",
                    "current": float(tc),
                    "target": float(tt),
                    "step": float(ts)
                })
                auto_save()
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# 3. WEEK VIEW
# ==========================================
elif st.session_state.view == "week":
    w_name = st.session_state.selected_week
    days = data["weeks"][w_name]
    st.button("⬅️ December", on_click=lambda: setattr(st.session_state, "view", "month"))

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown(f'<div class="page-title">📆 {w_name}</div>', unsafe_allow_html=True)
    w_eff = calc_week_efficiency(days)
    prod_h = round(sum(calc_week_tag_stats(days, include_sleep=False)[0].values()), 1)
    st.markdown(
        f'<div class="grid-3">'
        f'<div class="stat-tile"><div class="stat-label">Efficiency</div><div class="kpi-big">{w_eff}%</div></div>'
        f'<div class="stat-tile"><div class="stat-label">Verdict</div><div class="kpi-big">{get_weekly_verdict(w_eff)}</div></div>'
        f'<div class="stat-tile"><div class="stat-label">Prod Hrs</div><div class="kpi-big">{prod_h}h</div></div>'
        f'</div>',
        unsafe_allow_html=True
    )
    st.download_button(
        "📅 Xuất lịch cả tuần (.ics — báo 8h sáng mỗi ngày)",
        data=generate_ics_for_days(days, year=now_vn.year).encode("utf-8"),
        file_name=f"weekly_schedule_{w_name[:6].replace(' ','_')}.ics",
        mime="text/calendar", use_container_width=True
    )
    st.caption("Tải file xong, mở calendar.google.com → Cài đặt → Nhập & Xuất để đưa thẳng vào lịch chính của bạn.")
    render_clone_schedule_expander(data, default_source_date_str=today_str, key_prefix="week_clone")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel-alt">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title">📋 DAILY SCHEDULE</div>', unsafe_allow_html=True)
    for i, d in enumerate(days):
        ev = evaluate_day(d)
        is_today = (d["date"] == today_str)
        dt = d.get("day_type", "Work Day")
        border = "border:1.5px solid #38bdf8;" if is_today else ""
        fail_txt = ' <span style="color:#f87171;font-size:11px;">FAILED</span>' if ev["failed_high"] else ""
        st.markdown(
            f'<div class="compact-card" style="{border}">'
            f'<div class="flex-between">'
            f'<div><b>{"⭐ TODAY " if is_today else ""}{d["day"]} {d["date"]}</b> &nbsp;{get_day_type_badge(dt)}</div>'
            f'<div style="font-size:13px;"><b>{ev["done_tasks"]}/{ev["total_tasks"]} tasks</b> • <b>{ev["logged_work_hours"]:.1f}h</b> • <b>{ev["pct"]}%</b>{fail_txt}</div>'
            f'</div>'
            f'{render_card_line_html(ev["pct"], force_red=ev["failed_high"])}</div>',
            unsafe_allow_html=True
        )
        def _upd_ov(idx=i):
            days[idx]["overview"] = st.session_state[f"_wk_ov_{w_name}_{idx}"]
            auto_save()
        st.text_input(
            "Overview", value=d.get("overview", ""), key=f"_wk_ov_{w_name}_{i}",
            label_visibility="collapsed", placeholder="Daily plan / overview...", on_change=_upd_ov
        )

        if show_week_comments:
            def _upd_wcmt(idx=i):
                days[idx]["comment"] = st.session_state[f"_wk_cmt_{w_name}_{idx}"]
                auto_save()
            st.text_input(
                "Comment", value=d.get("comment", ""), key=f"_wk_cmt_{w_name}_{i}",
                label_visibility="collapsed", placeholder="💬 Comment / note...", on_change=_upd_wcmt
            )

        if st.button(f"Open {d['day']} {d['date']}", key=f"wk_d_{i}", use_container_width=True):
            st.session_state.selected_day_idx = i
            st.session_state.view = "day"
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    with st.expander("📊 Weekly Time Distribution Chart", expanded=False):
        inc_slp = st.toggle("Include Sleep & Daily Life", value=False)
        wt, _ = calc_week_tag_stats(days, include_sleep=inc_slp)
        fig_p = px.pie(
            pd.DataFrame([{"Category": k, "Hours": round(v, 2)} for k, v in wt.items()]),
            values="Hours", names="Category", hole=0.45
        )
        fig_p.update_layout(
            template="plotly_dark", height=260,
            margin=dict(l=4, r=4, t=20, b=4),
            paper_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_p, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# 4. DAY DETAILS
# ==========================================
elif st.session_state.view == "day":
    w_name = st.session_state.selected_week
    days = data["weeks"][w_name]
    if st.session_state.selected_day_idx >= len(days):
        st.session_state.selected_day_idx = 0
    day = days[st.session_state.selected_day_idx]

    st.button(f"⬅️ {w_name}", on_click=lambda: setattr(st.session_state, "view", "week"))

    # OVERDUE TASK CATCH-UP (Strictly hidden when no overdue tasks exist)
    day_overdue = get_overdue_days_tasks(data, today_str)
    if day_overdue:
        st.markdown('<div class="panel-overdue">', unsafe_allow_html=True)
        st.markdown('<div class="panel-title panel-title-red">⏳ VIỆC TỒN CẦN GIẢI QUYẾT</div>', unsafe_allow_html=True)
        for o_day, undone_items in day_overdue:
            od_label = f"{o_day['day']} {o_day['date']}"
            od_ev = evaluate_day(o_day)
            hc1, hc2 = st.columns([3, 1.5])
            hc1.markdown(f"**{od_label}** — `{od_ev['done_tasks']}/{od_ev['total_tasks']} tasks ({od_ev['pct']}%)`")
            if hc2.button("✅ Đánh dấu xong tất cả", key=f"od_all_{o_day['date']}", use_container_width=True):
                for _, task_obj in undone_items:
                    task_obj["done"] = True
                auto_save()
                st.rerun()

            for t_idx, task_obj in undone_items:
                tc1, tc2 = st.columns([4, 1])
                prio_short = str(task_obj.get("priority", "Optional")).replace(" Priority", "")
                hrs = float(task_obj.get("hours", 0.0))
                tc1.markdown(f"• **{task_obj.get('name', '')}** — `{prio_short}` • `{hrs:.2f}h`")
                if tc2.button("✅ Đã xong", key=f"od_{o_day['date']}_{t_idx}", use_container_width=True):
                    task_obj["done"] = True
                    auto_save()
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    ev = evaluate_day(day)
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    render_live_urgency_clock(ev["work_left_hours"], ev["pct"], day["date"], bedtime_str=bedtime_val)
    st.markdown(f'<div class="page-title">📝 {day["day"]} {day["date"]}</div>', unsafe_allow_html=True)
    st.markdown(render_card_line_html(ev["pct"], force_red=ev["failed_high"], day_mode=True), unsafe_allow_html=True)

    cur_dt = day.get("day_type", "Work Day")
    def _upd_dt():
        day["day_type"] = st.session_state[f"_dt_{day['date']}"]
        auto_save()
    st.selectbox(
        "Day Type:", DAY_TYPE_OPTIONS,
        index=DAY_TYPE_OPTIONS.index(cur_dt) if cur_dt in DAY_TYPE_OPTIONS else 0,
        key=f"_dt_{day['date']}", on_change=_upd_dt
    )

    if ev["gate_locked"]:
        st.warning(f"🔒 Hour Gate: {ev['logged_work_hours']:.1f}h < {ev['target_hours']:.1f}h (capped 70%).")

    render_clone_schedule_expander(data, default_source_date_str=day["date"], key_prefix=f"day_clone_{day['date']}")
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel-alt">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title panel-title-green">✅ SPECIFIC TASK CHECKLIST</div>', unsafe_allow_html=True)
    st.download_button(
        f"📅 Xuất lịch {day['date']} (.ics — báo 8h sáng)",
        data=generate_ics_for_days([day], year=now_vn.year).encode("utf-8"),
        file_name=f"schedule_{day['date'].replace('/','-')}.ics",
        mime="text/calendar", use_container_width=True
    )
    st.caption("Tải file xong, mở calendar.google.com → Cài đặt → Nhập & Xuất để đưa thẳng vào lịch chính của bạn.")

    task_df = pd.DataFrame(day.get("task_items", []))
    if task_df.empty:
        task_df = pd.DataFrame([make_task("New task", "High Priority", "Main Work", 1.0)])
    edited = st.data_editor(
        task_df, use_container_width=True, hide_index=True, num_rows="dynamic",
        column_config={
            "done": st.column_config.CheckboxColumn("Done", default=False),
            "name": st.column_config.TextColumn("Task", required=True),
            "priority": st.column_config.SelectboxColumn("Priority", options=PRIORITY_OPTIONS, required=True),
            "tag": st.column_config.SelectboxColumn("Tag", options=TAG_OPTIONS, required=True),
            "hours": st.column_config.NumberColumn("Hrs", min_value=0.0, max_value=24.0, step=0.25, format="%.2f")
        }, key=f"te_{day['date']}"
    )
    cleaned_tasks = []
    for _, r in edited.iterrows():
        nm = str(r["name"]).strip()
        if not nm:
            continue
        cleaned_tasks.append({
            "done": bool(r["done"]) if pd.notna(r["done"]) else False,
            "name": nm,
            "priority": str(r["priority"]) if str(r["priority"]) in PRIORITY_OPTIONS else "Optional",
            "tag": normalize_tag(str(r["tag"])),
            "hours": float(r["hours"]) if pd.notna(r["hours"]) else 0.0
        })
    if cleaned_tasks != day.get("task_items", []):
        day["task_items"] = cleaned_tasks
        auto_save()
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    with st.expander("💰 Daily Income & Expenses", expanded=False):
        d_inc, d_exp, d_net = calc_day_finance(day)
        st.markdown(
            f'<div class="grid-3">'
            f'<div class="stat-tile"><div class="stat-label">Income</div><div class="kpi-big">{d_inc:,.0f}</div></div>'
            f'<div class="stat-tile"><div class="stat-label">Expense</div><div class="kpi-big">{d_exp:,.0f}</div></div>'
            f'<div class="stat-tile"><div class="stat-label">Net</div><div class="kpi-big">{d_net:,.0f}</div></div>'
            f'</div>', unsafe_allow_html=True
        )
        tx_df = pd.DataFrame(day.get("transactions", []))
        if tx_df.empty:
            tx_df = pd.DataFrame([{"type": "Expense", "category": "Food and Utilities", "description": "", "amount": 0.0}])
        etx = st.data_editor(
            tx_df, use_container_width=True, hide_index=True, num_rows="dynamic",
            column_config={
                "type": st.column_config.SelectboxColumn("Type", options=["Income", "Expense"], required=True),
                "category": st.column_config.SelectboxColumn("Category", options=EXPENSE_CATEGORIES, required=True),
                "description": st.column_config.TextColumn("Note"),
                "amount": st.column_config.NumberColumn("VND", min_value=0.0, step=1000.0, format="%.0f")
            }, key=f"tx_{day['date']}"
        )
        c_tx = []
        for _, r in etx.iterrows():
            amt = float(r["amount"]) if pd.notna(r["amount"]) else 0.0
            desc = str(r["description"]).strip() if pd.notna(r["description"]) else ""
            if amt == 0 and not desc:
                continue
            tx_type = str(r["type"]) if str(r["type"]) in ["Income", "Expense"] else "Expense"
            tx_cat = str(r["category"]) if str(r["category"]) in EXPENSE_CATEGORIES else "Other"
            c_tx.append({
                "type": tx_type,
                "category": tx_cat,
                "description": desc,
                "amount": amt
            })
        if c_tx != day.get("transactions", []):
            day["transactions"] = c_tx
            auto_save()
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel-alt">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title panel-title-amber">📊 PRODUCTIVE HOURS CHART</div>', unsafe_allow_html=True)
    dt_totals = calc_day_hours_by_tag(day)
    vals = [dt_totals[k] for k in PRODUCTIVE_TAGS]
    fig_d = go.Figure(data=[go.Bar(
        x=PRODUCTIVE_TAGS, y=vals,
        text=[f"{v:.1f}h" for v in vals], textposition="outside"
    )])
    fig_d.update_layout(
        template="plotly_dark", height=250,
        margin=dict(l=8, r=8, t=20, b=16),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(gridcolor="#334155")
    )
    st.plotly_chart(fig_d, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="panel">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title panel-title-red">⚠️ MANDATORY SELF REFLECTION</div>', unsafe_allow_html=True)
    def _upd_refl():
        day["reflection"] = st.session_state[f"_rf_{day['date']}"]
        auto_save()
    st.text_area(
        "Why did today succeed or fall short?",
        value=day.get("reflection", ""), key=f"_rf_{day['date']}",
        height=80, on_change=_upd_refl
    )
    st.markdown('</div>', unsafe_allow_html=True)
