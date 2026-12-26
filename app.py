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
from datetime import datetime, date

# --- PAGE CONFIG ---
st.set_page_config(page_title="Animation & Life Tracker 2026", layout="wide", page_icon="🎯")

DATA_FILE = "tracker_data.json"
BG_FILE = "custom_bg.img"

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]
MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_DAYS = {m: calendar.monthrange(2026, i + 1)[1] for i, m in enumerate(MONTH_NAMES)}

TAG_OPTIONS = [
    "Main Work",
    "Core Skills",
    "Side Projects / Lab",
    "Input / Life",
    "Sports & Fitness",
    "Sleep & Daily Life"
]

PRODUCTIVE_TAGS = ["Main Work", "Core Skills", "Side Projects / Lab", "Input / Life", "Sports & Fitness"]
PILLAR_TAGS = ["Main Work", "Core Skills", "Side Projects / Lab", "Input / Life"]
PILLAR_WEIGHTS = {
    "Main Work": 0.45,
    "Core Skills": 0.30,
    "Side Projects / Lab": 0.15,
    "Input / Life": 0.10
}

EXPENSE_CATEGORIES = [
    "Food and Utilities",
    "Clothes",
    "Rent",
    "Bill (Electric, Water)",
    "Leisure",
    "Other"
]

PRIORITY_OPTIONS = ["High Priority", "Medium Priority", "Optional"]
PRIORITY_WEIGHTS = {"High Priority": 4, "Medium Priority": 2, "Optional": 1}
DAY_TYPE_OPTIONS = ["Work Day", "Day Off", "Flexible Day"]

MIN_HOUR_GATE = {"Work Day": 6.5, "Flexible Day": 3.0, "Day Off": 0.0}
DEFAULT_TARGETS = {
    "Main Work": 6.5,
    "Core Skills": 1.5,
    "Side Projects / Lab": 0.5,
    "Input / Life": 0.5,
    "Sports & Fitness": 0.75
}
STREAK_THRESHOLD = 80

# --- TAG & MONTH MIGRATION HELPERS ---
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

# --- BACKGROUND HELPERS ---
def get_base64_bg(file_bytes):
    return base64.b64encode(file_bytes).decode()

def apply_background(bg_base64=None, bg_url=None, opacity=0.82):
    bg_css = ""
    if bg_base64:
        bg_css = f'background-image: linear-gradient(rgba(14, 17, 23, {opacity}), rgba(14, 17, 23, {opacity})), url("data:image/png;base64,{bg_base64}");'
    elif bg_url:
        bg_css = f'background-image: linear-gradient(rgba(14, 17, 23, {opacity}), rgba(14, 17, 23, {opacity})), url("{bg_url}");'

    if bg_css:
        st.markdown(
            f"<style>.stApp {{ {bg_css} background-size: cover; background-position: center; background-attachment: fixed; }}</style>",
            unsafe_allow_html=True
        )

# --- CUSTOM CSS (DARK MODE + HIGH CONTRAST CARDS + MOBILE RESPONSIVE) ---
st.markdown("""
<style>
    .modern-bar-bg {
        background-color: #1e293b;
        border-radius: 999px;
        height: 12px;
        width: 100%;
        overflow: hidden;
        margin: 4px 0 8px 0;
    }
    .modern-bar-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 0.4s ease;
    }
    .pct-badge { font-weight: 700; font-size: 0.88rem; }
    .goal-banner {
        background: rgba(15, 23, 42, 0.92);
        border-left: 6px solid #38bdf8;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 14px;
        font-size: 1.05rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        color: #f8fafc;
        line-height: 1.4;
    }
    .week-row-header {
        font-weight: 700;
        font-size: 0.8rem;
        color: #94a3b8;
        text-transform: uppercase;
        border-bottom: 1px solid #334155;
        padding-bottom: 6px;
        margin-bottom: 8px;
    }
    .status-badge {
        display: inline-block;
        padding: 3px 9px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        text-align: center;
        white-space: nowrap;
    }
    .verdict-S { background: #14532d; color: #4ade80; border: 1px solid #22c55e; }
    .verdict-A { background: #1e3a8a; color: #60a5fa; border: 1px solid #3b82f6; }
    .verdict-B { background: #713f12; color: #facc15; border: 1px solid #eab308; }
    .verdict-C { background: #7c2d12; color: #fb923c; border: 1px solid #f97316; }
    .verdict-FAILED { background: #7f1d1d; color: #f87171; border: 1px solid #ef4444; }
    .status-bad { background: rgba(220, 38, 38, 0.25); color: #fca5a5; border: 1px solid #dc2626; }
    .rest-row-box {
        background: rgba(148, 163, 184, 0.10);
        border: 1px solid rgba(148, 163, 184, 0.30);
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    .normal-row-box {
        background: rgba(18, 18, 22, 0.82);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 10px;
    }
    .today-row-box {
        background: rgba(14, 116, 144, 0.24);
        border: 2px solid #38bdf8;
        box-shadow: 0 0 12px rgba(56, 189, 248, 0.25);
        border-radius: 12px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    /* High-contrast Month Cards (Hero + Compact) */
    .hero-month-card {
        background: rgba(18, 18, 22, 0.90);
        border: 1.5px solid rgba(56, 189, 248, 0.55);
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.35), 0 0 18px rgba(56, 189, 248, 0.12);
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 14px;
    }
    .compact-month-card {
        background: rgba(18, 18, 22, 0.85);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
        transition: opacity 0.2s ease, border-color 0.2s ease;
    }
    .compact-month-dim {
        opacity: 0.55;
    }
    /* Output Commitment Pills (Year View) */
    .pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 5px;
        align-items: center;
        margin: 6px 0 8px 0;
    }
    .out-pill {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 600;
        white-space: nowrap;
        background: rgba(51, 65, 85, 0.75);
        color: #e2e8f0;
        border: 1px solid rgba(255, 255, 255, 0.12);
    }
    .out-pill-done {
        background: rgba(22, 163, 74, 0.28);
        color: #86efac;
        border: 1px solid #22c55e;
    }
    .out-pill-summary {
        background: rgba(56, 189, 248, 0.18);
        color: #7dd3fc;
        border: 1px solid rgba(56, 189, 248, 0.45);
    }
    /* Compact Output Card (Month View, ~65-80px height) */
    .compact-out-card {
        background: rgba(18, 18, 22, 0.88);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 10px;
        padding: 8px 12px;
        margin-bottom: 4px;
    }
    .compact-out-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 8px;
        font-size: 0.88rem;
        margin-bottom: 5px;
    }
    .compact-out-bar-bg {
        background: #1e293b;
        border-radius: 999px;
        height: 6px;
        width: 100%;
        overflow: hidden;
        margin-bottom: 4px;
    }
    .compact-out-bar-fill {
        height: 100%;
        border-radius: 999px;
    }
    .compact-out-pace {
        font-size: 11px;
        line-height: 1.25;
        color: #cbd5e1;
    }
    .wrapped-text { white-space: pre-wrap; word-wrap: break-word; font-size: 0.86rem; line-height: 1.4; }
    .fire-banner {
        background: linear-gradient(90deg, rgba(234,88,12,0.28), rgba(220,38,38,0.28));
        border: 1px solid #f97316;
        border-radius: 10px;
        padding: 8px 12px;
        color: #fdba74;
        font-weight: 800;
        text-align: center;
        margin-top: 6px;
        font-size: 0.88rem;
    }
    /* MOBILE / PORTRAIT RESPONSIVE */
    @media (max-width: 768px) {
        .block-container {
            padding-left: 0.7rem !important;
            padding-right: 0.7rem !important;
            padding-top: 1.2rem !important;
        }
        h1 { font-size: 1.45rem !important; }
        h2 { font-size: 1.2rem !important; }
        h3 { font-size: 1.05rem !important; }
        .stButton > button {
            padding: 0.32rem 0.55rem !important;
            font-size: 0.82rem !important;
            min-height: 2.1rem !important;
        }
        .hero-month-card, .compact-month-card {
            padding: 12px 12px !important;
            margin-bottom: 8px !important;
        }
        .compact-out-card {
            padding: 7px 10px !important;
        }
        .goal-banner {
            font-size: 0.88rem !important;
            padding: 10px 12px !important;
        }
    }
</style>
""", unsafe_allow_html=True)

def get_bar_color(pct, force_red=False):
    if force_red:
        return "linear-gradient(90deg, #b91c1c, #ef4444)"
    if pct >= 90:
        return "linear-gradient(90deg, #16a34a, #4ade80)"
    elif pct >= 50:
        return "linear-gradient(90deg, #ca8a04, #facc15)"
    else:
        return "linear-gradient(90deg, #dc2626, #f87171)"

def render_modern_bar(label, pct, compact=False, force_red=False, extra_badge=""):
    color = get_bar_color(pct, force_red=force_red)
    height = "9px" if compact else "12px"
    width = min(max(pct, 0), 100)
    label_html = f'<span style="font-size:0.84rem; color:#e2e8f0;">{label}</span>' if label else ""
    html = (
        f'<div style="display:flex; justify-content:space-between; align-items:center; gap:6px;">'
        f'{label_html}'
        f'<span class="pct-badge" style="color:#ffffff;">{pct}% {extra_badge}</span>'
        f'</div>'
        f'<div class="modern-bar-bg" style="height:{height};">'
        f'<div class="modern-bar-fill" style="width:{width}%; background:{color};"></div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

def render_output_pills_html(trackers):
    """Single-line compact HTML badge/pill summary for Year View."""
    if not trackers:
        return ""
    done_count = sum(1 for tr in trackers if float(tr.get("current", 0)) >= max(float(tr.get("target", 1)), 0.01))
    pills = [f'<span class="out-pill out-pill-summary">🎯 {done_count}/{len(trackers)} xong</span>']
    for tr in trackers:
        cur_v = float(tr.get("current", 0))
        tgt_v = max(float(tr.get("target", 1)), 0.01)
        pct = min(round((cur_v / tgt_v) * 100), 100)
        short_name = str(tr.get("name", "")).strip()
        if len(short_name) > 12:
            short_name = short_name[:11] + "…"
        cls = "out-pill out-pill-done" if pct >= 100 else "out-pill"
        pills.append(f'<span class="{cls}">{short_name}: {pct}%</span>')
    return f'<div class="pill-row">{"".join(pills)}</div>'

def get_weekly_verdict(pct):
    if pct >= 90:
        return '<span class="status-badge verdict-S">S • Elite</span>'
    elif pct >= 80:
        return '<span class="status-badge verdict-A">A • Strong</span>'
    elif pct >= 70:
        return '<span class="status-badge verdict-B">B • Solid</span>'
    elif pct >= 50:
        return '<span class="status-badge verdict-C">C • Lagging</span>'
    else:
        return '<span class="status-badge verdict-FAILED">FAILED</span>'

# --- STRICT EVALUATION, AUTO ROLL-UP & STREAK ---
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
    done_w = sum(
        PRIORITY_WEIGHTS.get(it.get("priority", "Optional"), 1)
        for it in items if it.get("done", False)
    )
    raw_pct = round((done_w / total_w) * 100) if total_w > 0 else 0

    done_tasks = sum(1 for it in items if it.get("done", False))
    total_tasks = len(items)

    has_incomplete_high = any(
        it.get("priority") == "High Priority" and not it.get("done", False)
        for it in items
    )

    logged_productive = round(sum(
        float(it.get("hours", 0.0))
        for it in items if normalize_tag(it.get("tag", "Main Work")) != "Sleep & Daily Life"
    ), 2)

    work_left_hours = round(sum(
        float(it.get("hours", 0.0))
        for it in items
        if not it.get("done", False) and normalize_tag(it.get("tag", "Main Work")) != "Sleep & Daily Life"
    ), 2)

    gate_locked = (dtype != "Day Off") and (logged_productive < target_h)
    final_pct = min(raw_pct, 70) if gate_locked else raw_pct

    return {
        "pct": final_pct,
        "raw_pct": raw_pct,
        "failed_high": has_incomplete_high and (dtype != "Day Off"),
        "gate_locked": gate_locked,
        "done_tasks": done_tasks,
        "total_tasks": total_tasks,
        "logged_work_hours": logged_productive,
        "work_left_hours": work_left_hours,
        "target_hours": target_h
    }

def calc_day_hours_by_tag(day):
    totals = {t: 0.0 for t in TAG_OPTIONS}
    for it in day.get("task_items", []):
        tag = normalize_tag(it.get("tag", "Main Work"))
        hrs = float(it.get("hours", 0.0))
        if tag in totals and tag != "Sleep & Daily Life":
            totals[tag] += hrs
    used_other = sum(totals[t] for t in PRODUCTIVE_TAGS)
    totals["Sleep & Daily Life"] = round(max(24.0 - used_other, 0.0), 2)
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
    weighted_sum = 0.0
    for p in PILLAR_TAGS:
        target = float(m_info.get(key_map[p], 1.0)) or 1.0
        pct = min(round((actuals.get(p, 0.0) / target) * 100), 100)
        pcts[p] = pct
        weighted_sum += pct * PILLAR_WEIGHTS[p]
    weakest = min(pcts, key=pcts.get)
    return round(weighted_sum), pcts, weakest

def calc_week_efficiency(days):
    total_w = 0.0
    weighted_sum = 0.0
    for d in days:
        dtype = d.get("day_type", "Work Day")
        if dtype == "Day Off":
            continue
        w = 0.5 if dtype == "Flexible Day" else 1.0
        total_w += w
        weighted_sum += evaluate_day(d)["pct"] * w
    return round(weighted_sum / total_w) if total_w > 0 else 100

def calc_week_tag_stats(days, include_sleep=True):
    totals = {t: 0.0 for t in TAG_OPTIONS}
    for d in days:
        d_tags = calc_day_hours_by_tag(d)
        for t in TAG_OPTIONS:
            totals[t] += d_tags[t]
    if not include_sleep:
        filtered = {t: totals[t] for t in PRODUCTIVE_TAGS}
        grand = sum(filtered.values()) or 1.0
        return filtered, {t: round((filtered[t] / grand) * 100, 1) for t in PRODUCTIVE_TAGS}
    grand = sum(totals.values()) or 1.0
    return totals, {t: round((totals[t] / grand) * 100, 1) for t in TAG_OPTIONS}

def calc_day_finance(day):
    txs = day.get("transactions", [])
    income = sum(float(t.get("amount", 0.0)) for t in txs if t.get("type") == "Income")
    expense = sum(float(t.get("amount", 0.0)) for t in txs if t.get("type") == "Expense")
    return income, expense, income - expense

def calc_month_expense_by_category(data):
    totals = {c: 0.0 for c in EXPENSE_CATEGORIES}
    for days in data.get("weeks", {}).values():
        for d in days:
            for t in d.get("transactions", []):
                if t.get("type") == "Expense":
                    cat = t.get("category", "Other")
                    if cat not in totals:
                        cat = "Other"
                    totals[cat] += float(t.get("amount", 0.0))
    return totals

def get_all_days_sorted(data):
    all_days = []
    for w_name, days in data["weeks"].items():
        for idx, d in enumerate(days):
            all_days.append((w_name, idx, d))
    return all_days

def get_month_daily_expenses(data, month_name):
    num_days = MONTH_DAYS.get(month_name, 30)
    daily_map = {d_num: 0.0 for d_num in range(1, num_days + 1)}
    if month_name == "December":
        for _, _, d in get_all_days_sorted(data):
            try:
                day_num = int(d["date"].split("/")[0])
                if 1 <= day_num <= num_days:
                    _, exp, _ = calc_day_finance(d)
                    daily_map[day_num] += exp
            except Exception:
                pass
    return daily_map

def render_mini_expense_map(daily_map, daily_limit, month_name):
    days_list = list(daily_map.keys())
    vals = [daily_map[d] for d in days_list]
    total_exp = sum(vals)
    over_days = sum(1 for v in vals if v > daily_limit and v > 0)

    z_vals = []
    hover_texts = []
    for d_num, v in zip(days_list, vals):
        if v <= 0:
            z_vals.append(0)
        elif v <= daily_limit:
            z_vals.append(1)
        else:
            z_vals.append(2)
        hover_texts.append(f"{month_name} {d_num}: {v:,.0f} ₫")

    st.markdown(
        f"<div style='font-size:0.78rem; color:#e2e8f0; margin-top:6px; margin-bottom:2px;'>"
        f"💰 <b>Expense Map:</b> {total_exp:,.0f} ₫ &nbsp;|&nbsp; 🔴 <b>Vượt mức:</b> {over_days} ngày</div>",
        unsafe_allow_html=True
    )

    fig = go.Figure(data=go.Heatmap(
        z=[z_vals], x=days_list, y=[""],
        text=[hover_texts], hoverinfo="text",
        zmin=0, zmax=2,
        colorscale=[[0.0, "#262730"], [0.5, "#2ecc71"], [1.0, "#ff4b4b"]],
        showscale=False, xgap=2, ygap=2
    ))
    fig.update_layout(
        template="plotly_dark", height=56,
        margin=dict(l=2, r=2, t=2, b=14),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(visible=False),
        xaxis=dict(showticklabels=False, showgrid=False, zeroline=False)
    )
    st.plotly_chart(fig, use_container_width=True, key=f"mini_exp_{month_name}")

def calc_streak_stats(data):
    today_str = datetime.now().strftime("%d/%m")
    all_days = get_all_days_sorted(data)

    streaks = []
    run = 0
    for _, _, d in all_days:
        if d.get("day_type") == "Day Off":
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

    current = 0
    for _, _, d in reversed(all_days):
        if d.get("day_type") == "Day Off":
            continue
        ev = evaluate_day(d)
        if d["date"] > today_str and ev["pct"] == 0:
            continue
        if ev["pct"] >= STREAK_THRESHOLD and not ev["failed_high"]:
            current += 1
        else:
            break

    return {
        "current": current,
        "longest": max(streaks) if streaks else 0,
        "shortest": min(streaks) if streaks else 0
    }

# --- HTML/JS COMPONENTS ---
def render_live_urgency_clock(work_left_hours, bedtime_hour=23, bedtime_min=0):
    html_code = f"""
    <div id="urgency-box" style="
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        padding: 14px 16px; border-radius: 12px; color: #f8fafc;
        border: 2px solid #475569; background: #0f172a; transition: all 0.3s ease;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <div>
          <div style="font-size:11px; text-transform:uppercase; letter-spacing:1px; opacity:0.85;">
            ⏳ Until Bedtime ({bedtime_hour:02d}:{bedtime_min:02d})
          </div>
          <div id="countdown" style="font-size:28px; font-weight:800; font-variant-numeric:tabular-nums;">--:--:--</div>
        </div>
        <div style="text-align:center;">
          <div style="font-size:11px; text-transform:uppercase; letter-spacing:1px; opacity:0.85;">Work Left (Unchecked)</div>
          <div style="font-size:24px; font-weight:800;">{work_left_hours:.2f}h</div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:11px; text-transform:uppercase; letter-spacing:1px; opacity:0.85;">Pressure</div>
          <div id="pressure-text" style="font-size:22px; font-weight:800;">--%</div>
          <div id="buffer-text" style="font-size:11px; opacity:0.9;">Calculating...</div>
        </div>
      </div>
    </div>
    <script>
      const workLeft = {work_left_hours:.4f};
      const bedH = {bedtime_hour};
      const bedM = {bedtime_min};

      function updateClock() {{
        const now = new Date();
        const bed = new Date();
        bed.setHours(bedH, bedM, 0, 0);
        let diffSec = Math.floor((bed - now) / 1000);
        const box = document.getElementById('urgency-box');
        const cd = document.getElementById('countdown');
        const pt = document.getElementById('pressure-text');
        const bt = document.getElementById('buffer-text');

        if (diffSec <= 0) {{
          cd.textContent = "00:00:00";
          if (workLeft > 0) {{
            box.style.background = "#450a0a";
            box.style.borderColor = "#ef4444";
            pt.textContent = "OVERDUE!";
            bt.textContent = "Past bedtime with " + workLeft.toFixed(2) + "h left!";
          }} else {{
            box.style.background = "#052e16";
            box.style.borderColor = "#22c55e";
            pt.textContent = "DONE";
            bt.textContent = "All tasks checked!";
          }}
          return;
        }}

        const hrs = Math.floor(diffSec / 3600);
        const mins = Math.floor((diffSec % 3600) / 60);
        const secs = diffSec % 60;
        cd.textContent = String(hrs).padStart(2,'0') + ":" + String(mins).padStart(2,'0') + ":" + String(secs).padStart(2,'0');

        const remHours = diffSec / 3600;
        const ratio = (workLeft <= 0) ? 0 : (workLeft / remHours) * 100;
        pt.textContent = ratio.toFixed(0) + "%";
        const buffer = remHours - workLeft;

        if (workLeft <= 0) {{
          box.style.background = "#052e16";
          box.style.borderColor = "#22c55e";
          bt.textContent = "Completed!";
        }} else if (ratio >= 100) {{
          box.style.background = "#450a0a";
          box.style.borderColor = "#ef4444";
          bt.textContent = "RED: -" + Math.abs(buffer).toFixed(1) + "h deficit!";
        }} else if (ratio >= 70) {{
          box.style.background = "#431407";
          box.style.borderColor = "#f97316";
          bt.textContent = "URGENT: " + buffer.toFixed(1) + "h buffer";
        }} else {{
          box.style.background = "#1e293b";
          box.style.borderColor = "#eab308";
          bt.textContent = "Buffer: " + buffer.toFixed(1) + "h";
        }}
      }}
      updateClock();
      setInterval(updateClock, 1000);
    </script>
    """
    components.html(html_code, height=104)

def render_sidebar_pomodoro():
    pomo_html = """
    <div style="
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        background:#0f172a; border:1px solid #334155; border-radius:10px;
        padding:12px; color:#f8fafc; text-align:center;">
      <div style="font-size:11px; letter-spacing:1px; color:#94a3b8; text-transform:uppercase;">🍅 Focus Timer</div>
      <div id="pomo-display" style="font-size:30px; font-weight:800; margin:6px 0; font-variant-numeric:tabular-nums;">25:00</div>
      <div style="display:flex; justify-content:center; gap:5px; margin-bottom:8px;">
        <button onclick="setTimer(25)" style="flex:1; background:#1e293b; color:#e2e8f0; border:1px solid #475569; border-radius:6px; padding:4px; cursor:pointer; font-size:11px;">25m</button>
        <button onclick="setTimer(50)" style="flex:1; background:#1e293b; color:#e2e8f0; border:1px solid #475569; border-radius:6px; padding:4px; cursor:pointer; font-size:11px;">50m</button>
        <button onclick="setTimer(5)" style="flex:1; background:#1e293b; color:#e2e8f0; border:1px solid #475569; border-radius:6px; padding:4px; cursor:pointer; font-size:11px;">5m</button>
      </div>
      <div style="display:flex; justify-content:center; gap:5px;">
        <button onclick="startFocusFullscreen()" style="flex:1; background:#16a34a; color:#fff; border:none; border-radius:6px; padding:7px; cursor:pointer; font-weight:700; font-size:12px;">▶ Start Focus</button>
        <button onclick="resetTimer()" style="background:#dc2626; color:#fff; border:none; border-radius:6px; padding:7px 10px; cursor:pointer; font-weight:700; font-size:12px;">Reset</button>
      </div>
      <div id="pomo-status" style="font-size:11px; color:#38bdf8; margin-top:6px; min-height:14px;"></div>
    </div>
    <script>
      let defaultSec = 25 * 60;
      let remaining = defaultSec;
      let timerId = null;
      let isPaused = false;
      let ringInterval = null;
      let audioCtx = null;

      function fmtTime(sec) {
        const m = Math.floor(sec / 60);
        const s = sec % 60;
        return String(m).padStart(2,'0') + ":" + String(s).padStart(2,'0');
      }
      function updateSidebar() {
        const el = document.getElementById('pomo-display');
        if (el) el.textContent = fmtTime(remaining);
      }
      function setTimer(mins) {
        stopAll();
        defaultSec = mins * 60;
        remaining = defaultSec;
        document.getElementById('pomo-status').textContent = mins + "m mode selected";
        updateSidebar();
      }
      function getParentDoc() {
        try { return window.parent.document; } catch(e) { return document; }
      }
      function playRingOnce() {
        try {
          if (!audioCtx) {
            const Ctx = window.AudioContext || window.webkitAudioContext;
            audioCtx = new Ctx();
          }
          if (audioCtx.state === 'suspended') audioCtx.resume();
          const now = audioCtx.currentTime;
          [0, 0.25].forEach(offset => {
            const osc = audioCtx.createOscillator();
            const gain = audioCtx.createGain();
            osc.type = 'triangle';
            osc.frequency.setValueAtTime(1040, now + offset);
            osc.frequency.exponentialRampToValueAtTime(1320, now + offset + 0.08);
            gain.gain.setValueAtTime(0.001, now + offset);
            gain.gain.exponentialRampToValueAtTime(0.35, now + offset + 0.02);
            gain.gain.exponentialRampToValueAtTime(0.001, now + offset + 0.22);
            osc.connect(gain);
            gain.connect(audioCtx.destination);
            osc.start(now + offset);
            osc.stop(now + offset + 0.23);
          });
        } catch(e) {}
      }
      function startRinging() {
        playRingOnce();
        if (!ringInterval) ringInterval = setInterval(playRingOnce, 1200);
        try {
          if ("Notification" in window && Notification.permission === "granted") {
            new Notification("⏰ RING RING! HẾT GIỜ FOCUS!", { body: "Pomodoro finished!" });
          }
        } catch(e) {}
      }
      function stopRinging() {
        if (ringInterval) { clearInterval(ringInterval); ringInterval = null; }
      }
      function ensureOverlay() {
        const pDoc = getParentDoc();
        let ov = pDoc.getElementById('pomo-fullscreen-overlay');
        if (!ov) {
          const styleEl = pDoc.getElementById('pomo-ov-style') || pDoc.createElement('style');
          styleEl.id = 'pomo-ov-style';
          styleEl.textContent = `
            @keyframes pomoFlash { 0%, 100% { background: #450a0a; } 50% { background: #9a3412; } }
            .pomo-ringing { animation: pomoFlash 0.9s infinite ease-in-out !important; }
          `;
          pDoc.head.appendChild(styleEl);

          ov = pDoc.createElement('div');
          ov.id = 'pomo-fullscreen-overlay';
          ov.style.cssText = `
            position: fixed; inset: 0; z-index: 999999;
            background: #020617; color: #f8fafc;
            display: flex; flex-direction: column; align-items: center; justify-content: center;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            transition: background 0.3s ease;
          `;
          ov.innerHTML = `
            <div id="ov-title" style="font-size:20px; letter-spacing:3px; text-transform:uppercase; color:#94a3b8; margin-bottom:14px;">🎯 DEEP FOCUS MODE</div>
            <div id="ov-clock" style="font-size:min(20vw, 150px); font-weight:800; font-variant-numeric:tabular-nums; line-height:1;">25:00</div>
            <div style="width:min(80vw, 520px); height:10px; background:#1e293b; border-radius:999px; overflow:hidden; margin:28px 0;">
              <div id="ov-bar" style="height:100%; width:100%; background:linear-gradient(90deg, #38bdf8, #22c55e); transition:width 0.5s linear;"></div>
            </div>
            <div style="display:flex; gap:16px; margin-top:10px;">
              <button id="ov-pause-btn" style="background:#ca8a04; color:#fff; border:none; border-radius:10px; padding:12px 28px; font-size:16px; font-weight:700; cursor:pointer;">Pause</button>
              <button id="ov-exit-btn" style="background:#334155; color:#fff; border:none; border-radius:10px; padding:12px 28px; font-size:16px; font-weight:700; cursor:pointer;">Thoát / Stop</button>
            </div>
          `;
          pDoc.body.appendChild(ov);
        }
        return ov;
      }
      function updateOverlay() {
        const pDoc = getParentDoc();
        const clk = pDoc.getElementById('ov-clock');
        const bar = pDoc.getElementById('ov-bar');
        if (clk) clk.textContent = fmtTime(remaining);
        if (bar) bar.style.width = (defaultSec > 0 ? (remaining / defaultSec) * 100 : 0) + "%";
      }
      function closeOverlay() {
        stopRinging();
        const pDoc = getParentDoc();
        const ov = pDoc.getElementById('pomo-fullscreen-overlay');
        if (ov) ov.remove();
        try { if (pDoc.fullscreenElement) pDoc.exitFullscreen(); } catch(e) {}
      }
      function stopAll() {
        if (timerId) { clearInterval(timerId); timerId = null; }
        stopRinging();
        isPaused = false;
      }
      function resetTimer() {
        stopAll();
        closeOverlay();
        remaining = defaultSec;
        document.getElementById('pomo-status').textContent = "";
        updateSidebar();
      }
      function startFocusFullscreen() {
        try { if ("Notification" in window && Notification.permission === "default") Notification.requestPermission(); } catch(e) {}
        try {
          const Ctx = window.AudioContext || window.webkitAudioContext;
          if (!audioCtx) audioCtx = new Ctx();
          if (audioCtx.state === 'suspended') audioCtx.resume();
        } catch(e) {}

        stopAll();
        const ov = ensureOverlay();
        const pDoc = getParentDoc();
        ov.classList.remove('pomo-ringing');
        ov.style.background = '#020617';
        pDoc.getElementById('ov-title').textContent = "🎯 DEEP FOCUS MODE";
        const pauseBtn = pDoc.getElementById('ov-pause-btn');
        const exitBtn = pDoc.getElementById('ov-exit-btn');
        pauseBtn.style.display = 'inline-block';
        pauseBtn.textContent = 'Pause';
        exitBtn.textContent = 'Thoát / Stop';

        pauseBtn.onclick = () => {
          isPaused = !isPaused;
          pauseBtn.textContent = isPaused ? 'Resume' : 'Pause';
          pDoc.getElementById('ov-title').textContent = isPaused ? "⏸ PAUSED" : "🎯 DEEP FOCUS MODE";
        };
        exitBtn.onclick = () => {
          stopAll();
          closeOverlay();
          document.getElementById('pomo-status').textContent = "Stopped";
        };

        try { if (ov.requestFullscreen) ov.requestFullscreen(); } catch(e) {}

        document.getElementById('pomo-status').textContent = "Focusing (Fullscreen)...";
        updateOverlay();
        updateSidebar();

        timerId = setInterval(() => {
          if (isPaused) return;
          if (remaining > 0) {
            remaining--;
            updateSidebar();
            updateOverlay();
          } else {
            clearInterval(timerId);
            timerId = null;
            ov.classList.add('pomo-ringing');
            pDoc.getElementById('ov-title').textContent = "⏰ RING RING! HẾT GIỜ FOCUS!";
            pauseBtn.style.display = 'none';
            exitBtn.textContent = "Tắt chuông & Quay lại";
            exitBtn.style.background = "#16a34a";
            document.getElementById('pomo-status').textContent = "⏰ RING RING!";
            startRinging();
          }
        }, 1000);
      }
      updateSidebar();
    </script>
    """
    components.html(pomo_html, height=160)

def render_heatmap(data, title="Activity & Discipline Heatmap (2026)"):
    all_days = get_all_days_sorted(data)
    if not all_days:
        return
    dates = [f"{d['day']} {d['date']}" for _, _, d in all_days]
    scores = [(-1 if d.get("day_type") == "Day Off" else evaluate_day(d)["pct"]) for _, _, d in all_days]
    texts = [
        f"{d['day']} {d['date']}: {'Day Off' if d.get('day_type')=='Day Off' else str(evaluate_day(d)['pct']) + '%'}"
        for _, _, d in all_days
    ]
    fig = go.Figure(data=go.Heatmap(
        z=[scores], x=dates, y=["2026"],
        text=[texts], hoverinfo="text",
        zmin=-1, zmax=100,
        colorscale=[[0.0, "#1e293b"], [0.01, "#991b1b"], [0.50, "#eab308"], [0.90, "#15803d"], [1.0, "#22c55e"]],
        showscale=False, xgap=4, ygap=4
    ))
    fig.update_layout(
        template="plotly_dark", title=title, height=138,
        margin=dict(l=12, r=12, t=36, b=24),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(visible=False),
        xaxis=dict(tickfont=dict(color="#cbd5e1", size=10))
    )
    st.plotly_chart(fig, use_container_width=True)

# --- DEFAULT DATA ---
def make_task(name, priority, tag, hours=0.0, done=False):
    return {"name": name, "priority": priority, "tag": normalize_tag(tag), "hours": float(hours), "done": done}

DEFAULT_MONTHS = {
    m: {
        "efficiency": 0,
        "skills": "", "skills_target": 30.0,
        "world_knowledge": "", "world_target": 10.0,
        "expansion": "", "exp_target": 10.0,
        "main_work": "", "work_target": 100.0,
        "income": 0.0,
        "expense": 0.0,
        "trackers": []
    } for m in MONTH_NAMES
}

DEFAULT_MONTHS["December"].update({
    "skills": "Animation expressions, appealing poses, study animator files, high mixbelt.",
    "skills_target": 30.0,
    "world_knowledge": "Reading, input & life balance.",
    "world_target": 8.0,
    "expansion": "Side projects, Claude for Maya/Python pipeline, dance.",
    "exp_target": 12.0,
    "main_work": "Maintain 6.5h/day with 3-min thumbnails & A/B poses.",
    "work_target": 65.0,
    "trackers": [
        {"name": "Sách", "unit": "trang", "current": 0, "target": 200, "step": 15},
        {"name": "Chạy", "unit": "km", "current": 0, "target": 40, "step": 5},
        {"name": "Pose Study", "unit": "bài", "current": 0, "target": 25, "step": 1},
        {"name": "Tiếng Pháp", "unit": "bài", "current": 0, "target": 15, "step": 1}
    ]
})

DEFAULT_DATA = {
    "monthly_goal": "Improve animation facial expressions, appealing poses & entertainment ideas. Sleep 7.5 hours (23:00 - 06:30), keep up dance/running & vocal training (mixbelt).",
    "standard_work_hours": 6.5,
    "daily_expense_limit": 200000,
    "fixed_budget": 10000000,
    "bg_url": "",
    "bg_opacity": 0.82,
    "months": DEFAULT_MONTHS,
    "week_summaries": {
        "Week 1 (Dec 20 - Dec 26, 2026)": {
            "overview": "Break the ice: Practice animation facial expressions, basic appealing poses, and note entertainment ideas.",
            "achieved": "", "comment": ""
        },
        "Week 2 (Dec 27 - Dec 31, 2026)": {
            "overview": "Year-end push: Appealing poses in motion (3s blocking) with deeper facial acting.",
            "achieved": "", "comment": ""
        }
    },
    "weeks": {
        "Week 1 (Dec 20 - Dec 26, 2026)": [
            {
                "date": "20/12", "day": "Sun", "day_type": "Flexible Day",
                "high_priority": "Setup familiar rig + gather facial expression & appealing pose references.",
                "med_priority": "Jot down 3 quick entertainment ideas.",
                "low_priority": "Light jog / walk + walk the dog.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Setup rig & gather expression refs", "High Priority", "Core Skills", 1.0),
                    make_task("Write 3 quick entertainment ideas", "Medium Priority", "Side Projects / Lab", 0.5),
                    make_task("Light jog / walk + walk the dog", "Optional", "Sports & Fitness", 0.75),
                    make_task("Gentle breathwork", "Optional", "Core Skills", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "21/12", "day": "Mon", "day_type": "Work Day",
                "high_priority": "Appealing poses (copy 3 poses) + Main work.",
                "med_priority": "Dance + Breath support.",
                "low_priority": "1 entertainment idea.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Copy 3 appealing poses in Maya", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Dance 8-16 count combo", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("Breath support & chest-mix bridge", "Medium Priority", "Core Skills", 0.75),
                    make_task("Write 1 short entertainment idea", "Optional", "Side Projects / Lab", 0.25)
                ],
                "efficiency_note": ""
            },
            {
                "date": "22/12", "day": "Tue", "day_type": "Work Day",
                "high_priority": "Dissect animator's file + Main work.",
                "med_priority": "5km run + Vocals.",
                "low_priority": "Claude (30m).",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Dissect another animator's file", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("5km run", "Medium Priority", "Sports & Fitness", 0.5),
                    make_task("Sing short choruses (twang)", "Medium Priority", "Core Skills", 0.75),
                    make_task("Learn Claude for pipeline tasks", "Optional", "Side Projects / Lab", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "23/12", "day": "Wed", "day_type": "Work Day",
                "high_priority": "4 asymmetric expressions in Maya + Main work.",
                "med_priority": "Dance + High mixbelt.",
                "low_priority": "Save screenshots to ref library.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Create 4 asymmetric expressions", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Dance (polish Mon combo)", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("High mixbelt vocal practice", "Medium Priority", "Core Skills", 0.75),
                    make_task("Save screenshots to ref library", "Optional", "Input / Life", 0.25)
                ],
                "efficiency_note": ""
            },
            {
                "date": "24/12", "day": "Thu", "day_type": "Flexible Day",
                "high_priority": "Appealing poses + Shortened main work.",
                "med_priority": "Early relaxing walk.",
                "low_priority": "Sing for fun.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Appealing poses (C-curve, S-curve)", "High Priority", "Core Skills", 1.5),
                    make_task("Main work (shortened)", "High Priority", "Main Work", 5.5),
                    make_task("Relaxing walk", "Medium Priority", "Sports & Fitness", 0.5),
                    make_task("Casual singing for Christmas Eve", "Optional", "Input / Life", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "25/12", "day": "Fri", "day_type": "Day Off",
                "high_priority": "FULL CHRISTMAS DAY OFF.",
                "med_priority": "Walk the dog / recharge.",
                "low_priority": "Vocal rest.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Full rest for Christmas", "High Priority", "Sleep & Daily Life", 0.0)
                ],
                "efficiency_note": ""
            },
            {
                "date": "26/12", "day": "Sat", "day_type": "Work Day",
                "high_priority": "Graph Editor study + Main work.",
                "med_priority": "Dance + Breath review.",
                "low_priority": "Sketch 2 entertainment ideas.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Dissect Graph Editor", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.0),
                    make_task("Dance & film clip", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("Breath review & 1 full song", "Medium Priority", "Core Skills", 0.75),
                    make_task("Sketch 2 entertainment ideas", "Optional", "Side Projects / Lab", 0.5)
                ],
                "efficiency_note": ""
            }
        ],
        "Week 2 (Dec 27 - Dec 31, 2026)": [
            {
                "date": "27/12", "day": "Sun", "day_type": "Flexible Day",
                "high_priority": "Pick 3-4s clip rich in entertainment ideas.",
                "med_priority": "Walk + light breathwork.",
                "low_priority": "Organize ref folder.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Pick 3-4s clip", "High Priority", "Core Skills", 1.0),
                    make_task("Relaxing walk", "Medium Priority", "Sports & Fitness", 0.5),
                    make_task("Light breathwork", "Medium Priority", "Core Skills", 0.5),
                    make_task("Organize ref folder", "Optional", "Input / Life", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "28/12", "day": "Mon", "day_type": "Work Day",
                "high_priority": "Key poses for 3s blocking + Main work.",
                "med_priority": "Dance + High mixbelt.",
                "low_priority": "A/B poses on tricky note.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Key poses for 3s blocking", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Dance new combo", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("High mixbelt practice", "Medium Priority", "Core Skills", 0.75),
                    make_task("Try A/B poses", "Optional", "Main Work", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "29/12", "day": "Tue", "day_type": "Work Day",
                "high_priority": "Breakdowns for 3s blocking + Main work.",
                "med_priority": "5km run + Vocals.",
                "low_priority": "Claude brainstorm.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Breakdowns for 3s blocking", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("5km run", "Medium Priority", "Sports & Fitness", 0.5),
                    make_task("Sing & review recording", "Medium Priority", "Core Skills", 0.75),
                    make_task("Claude brainstorm", "Optional", "Side Projects / Lab", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "30/12", "day": "Wed", "day_type": "Work Day",
                "high_priority": "Asymmetric facial acting + Main work.",
                "med_priority": "Dance + Fix flat notes.",
                "low_priority": "Claude checklist.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Asymmetric facial acting", "High Priority", "Core Skills", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Dance clean poses", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("Fix flat notes/breath", "Medium Priority", "Core Skills", 0.75),
                    make_task("Claude New Year checklist", "Optional", "Side Projects / Lab", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "31/12", "day": "Thu", "day_type": "Flexible Day",
                "high_priority": "Year-end playblast + wrap up.",
                "med_priority": "Holiday off from afternoon.",
                "low_priority": "Relax for New Year's Eve.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Year-end playblast comparison", "High Priority", "Core Skills", 1.0),
                    make_task("Wrap up year-end main work", "High Priority", "Main Work", 4.5),
                    make_task("Relax for New Year's Eve", "Optional", "Sleep & Daily Life", 0.0)
                ],
                "efficiency_note": ""
            }
        ]
    }
}

# --- LOAD / SAVE DATA ---
def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def ensure_schema(loaded):
    loaded.setdefault("monthly_goal", DEFAULT_DATA["monthly_goal"])
    loaded.setdefault("standard_work_hours", 6.5)
    loaded.setdefault("daily_expense_limit", 200000)
    loaded.setdefault("fixed_budget", 10000000)
    loaded.setdefault("bg_url", "")
    loaded.setdefault("bg_opacity", 0.82)
    loaded.setdefault("week_summaries", copy.deepcopy(DEFAULT_DATA["week_summaries"]))

    raw_months = loaded.get("months", {})
    migrated_months = {m_name: copy.deepcopy(DEFAULT_MONTHS[m_name]) for m_name in MONTH_NAMES}
    for old_k, old_v in raw_months.items():
        new_k = normalize_month_key(old_k)
        if new_k in migrated_months and isinstance(old_v, dict):
            migrated_months[new_k].update(old_v)
    for m_name, m_info in migrated_months.items():
        m_info.setdefault("skills_target", 30.0)
        m_info.setdefault("world_target", 10.0)
        m_info.setdefault("exp_target", 10.0)
        m_info.setdefault("work_target", 100.0)
        m_info.setdefault("income", 0.0)
        m_info.setdefault("expense", 0.0)
        m_info.setdefault("trackers", [])
    loaded["months"] = migrated_months

    for _, days in loaded.get("weeks", {}).items():
        for d in days:
            d.setdefault("day_type", "Work Day")
            d.setdefault("high_priority", "")
            d.setdefault("med_priority", "")
            d.setdefault("low_priority", "")
            d.setdefault("comment", "")
            d.setdefault("reflection", "")
            d.setdefault("efficiency_note", "")
            d.setdefault("transactions", [])
            for it in d.get("task_items", []):
                it["tag"] = normalize_tag(it.get("tag", "Main Work"))
    return loaded

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if "months" not in loaded or "weeks" not in loaded:
                fresh = copy.deepcopy(DEFAULT_DATA)
                save_data(fresh)
                return fresh
            return ensure_schema(loaded)
        except Exception:
            pass
    return copy.deepcopy(DEFAULT_DATA)

if "data" not in st.session_state:
    st.session_state.data = load_data()
if "view" not in st.session_state:
    st.session_state.view = "year"
if "selected_week" not in st.session_state or st.session_state.selected_week not in st.session_state.data["weeks"]:
    st.session_state.selected_week = list(st.session_state.data["weeks"].keys())[0]
if "selected_day_idx" not in st.session_state:
    st.session_state.selected_day_idx = 0
if "editing_tracker_idx" not in st.session_state:
    st.session_state.editing_tracker_idx = None

data = ensure_schema(st.session_state.data)
st.session_state.data = data
today_str = datetime.now().strftime("%d/%m")
streak_info = calc_streak_stats(data)

# --- SIDEBAR ---
with st.sidebar:
    st.title("⚙️ Controls")
    show_goal = st.toggle("Show monthly goal", value=True)
    show_work_hours = st.toggle("Show work hours", value=True)

    st.divider()
    st.subheader("🧭 Navigation")
    if st.button("🗓️ Year 2026", use_container_width=True):
        st.session_state.view = "year"
        st.rerun()
    if st.button("📅 December (Month)", use_container_width=True):
        st.session_state.view = "month"
        st.rerun()
    if st.button("📆 Week View", use_container_width=True):
        st.session_state.view = "week"
        st.rerun()
    if st.button("📝 Day View", use_container_width=True):
        st.session_state.view = "day"
        st.rerun()

    st.divider()
    render_sidebar_pomodoro()
    if st.button("➕ Log +0.5h (1 Pomodoro) to Today", use_container_width=True):
        logged = False
        for _, days in data["weeks"].items():
            for d in days:
                if d["date"] == today_str:
                    d.setdefault("task_items", []).append(
                        make_task("Pomodoro Deep Focus", "High Priority", "Main Work", 0.5, done=True)
                    )
                    logged = True
                    break
            if logged:
                break
        if logged:
            save_data(data)
            st.success(f"Logged +0.5h to Today ({today_str})!")
            st.rerun()
        else:
            cur_day = data["weeks"][st.session_state.selected_week][st.session_state.selected_day_idx]
            cur_day.setdefault("task_items", []).append(
                make_task("Pomodoro Deep Focus", "High Priority", "Main Work", 0.5, done=True)
            )
            save_data(data)
            st.success(f"Logged +0.5h to {cur_day['date']}!")
            st.rerun()

    st.divider()
    st.subheader("🖼️ Background")
    uploaded_bg = st.file_uploader("Upload PNG/JPG", type=["png", "jpg", "jpeg"])
    bg_url_input = st.text_input("Or paste URL:", value=data.get("bg_url", ""))
    bg_opacity = st.slider("Overlay darkness", 0.3, 0.95, float(data.get("bg_opacity", 0.82)), 0.05)

    if uploaded_bg is not None:
        with open(BG_FILE, "wb") as f:
            f.write(uploaded_bg.read())
        st.success("Background updated!")
    if bg_url_input != data.get("bg_url", "") or bg_opacity != data.get("bg_opacity", 0.82):
        data["bg_url"] = bg_url_input
        data["bg_opacity"] = bg_opacity
        save_data(data)

    if os.path.exists(BG_FILE) and st.button("🗑️ Remove background"):
        os.remove(BG_FILE)
        st.rerun()

    st.divider()
    st.subheader("💾 Backup & Restore")
    backup_str = json.dumps(data, ensure_ascii=False, indent=2)
    st.download_button(
        label="⬇️ Export Backup JSON",
        data=backup_str.encode("utf-8"),
        file_name=f"life_tracker_backup_{date.today().isoformat()}.json",
        mime="application/json",
        use_container_width=True
    )
    restore_file = st.file_uploader("⬆️ Import Backup JSON", type=["json"], key="restore_json")
    if restore_file is not None:
        if st.button("Confirm Restore Data", use_container_width=True, type="primary"):
            try:
                imported = json.loads(restore_file.read().decode("utf-8"))
                if not isinstance(imported, dict) or "months" not in imported or "weeks" not in imported:
                    st.error("Invalid backup JSON structure.")
                else:
                    restored = ensure_schema(imported)
                    st.session_state.data = restored
                    st.session_state.selected_week = list(restored["weeks"].keys())[0]
                    st.session_state.selected_day_idx = 0
                    save_data(restored)
                    st.success("Backup restored successfully!")
                    st.rerun()
            except Exception as e:
                st.error(f"Restore failed: {e}")

    st.divider()
    if st.button("🔄 Reset to Default Data", use_container_width=True):
        if os.path.exists(DATA_FILE):
            os.remove(DATA_FILE)
        fresh = copy.deepcopy(DEFAULT_DATA)
        st.session_state.data = fresh
        st.session_state.selected_week = list(fresh["weeks"].keys())[0]
        st.session_state.selected_day_idx = 0
        st.session_state.view = "year"
        save_data(fresh)
        st.rerun()

if os.path.exists(BG_FILE):
    with open(BG_FILE, "rb") as f:
        apply_background(bg_base64=get_base64_bg(f.read()), opacity=data.get("bg_opacity", 0.82))
elif data.get("bg_url"):
    apply_background(bg_url=data.get("bg_url"), opacity=data.get("bg_opacity", 0.82))

if show_goal and st.session_state.view != "year":
    st.markdown(f'<div class="goal-banner">🎯 MONTHLY GOAL: {data["monthly_goal"].upper()}</div>', unsafe_allow_html=True)

# ==========================================
# 0. YEAR 2026 COMMAND CENTER (HERO CARD + Q1-Q4 COMPACT CARDS)
# ==========================================
if st.session_state.view == "year":
    st.title("🗓️ 2026 Command Center")

    sc1, sc2, sc3 = st.columns(3)
    sc1.metric("🔥 Current Streak", f"{streak_info['current']} day{'s' if streak_info['current'] != 1 else ''}")
    sc2.metric("🏆 Longest Streak", f"{streak_info['longest']} day{'s' if streak_info['longest'] != 1 else ''}")
    sc3.metric("📉 Shortest Streak", f"{streak_info['shortest']} day{'s' if streak_info['shortest'] != 1 else ''}")
    if streak_info["current"] > 10 or streak_info["longest"] > 10:
        st.markdown('<div class="fire-banner">🔥🔥🔥 YOU\'RE ON FIRE!! Over 10 consecutive disciplined days! 🔥🔥🔥</div>', unsafe_allow_html=True)

    # Auto roll-up December actuals & finance
    dec_actuals = calc_month_pillar_actuals(data)
    dec_info = data["months"]["December"]
    dec_weighted_pct, dec_pillar_pcts, dec_weakest = calc_weighted_month_score(dec_actuals, dec_info)
    dec_info["efficiency"] = dec_weighted_pct
    all_dec_days = get_all_days_sorted(data)
    dec_info["income"] = sum(calc_day_finance(d)[0] for _, _, d in all_dec_days)
    dec_info["expense"] = sum(calc_day_finance(d)[1] for _, _, d in all_dec_days)

    daily_limit = int(data.get("daily_expense_limit", 200000))
    key_map = {
        "Main Work": "work_target",
        "Core Skills": "skills_target",
        "Side Projects / Lab": "exp_target",
        "Input / Life": "world_target"
    }

    # --- 1. HERO CARD FOR CURRENT MONTH (DECEMBER) ---
    current_month = "December"
    st.markdown('<div class="hero-month-card">', unsafe_allow_html=True)
    hc_top1, hc_top2 = st.columns([2.2, 1])
    with hc_top1:
        st.markdown(f"## ⭐ {current_month} 2026 <span style='font-size:0.8rem; color:#38bdf8;'>(CURRENT MONTH)</span>", unsafe_allow_html=True)
        render_modern_bar("Weighted Month Score", dec_weighted_pct)
        st.caption(f"⚠️ **Đang bị kéo tụt bởi:** `{dec_weakest}` ({dec_pillar_pcts[dec_weakest]}%)")
        st.markdown(render_output_pills_html(dec_info.get("trackers", [])), unsafe_allow_html=True)
    with hc_top2:
        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        if st.button("🚀 Open December Command Center", key="open_dec_hero", use_container_width=True, type="primary"):
            st.session_state.view = "month"
            st.rerun()

    hp_cols = st.columns(4)
    for i, p in enumerate(PILLAR_TAGS):
        act = dec_actuals[p]
        tgt = float(dec_info.get(key_map[p], 10.0))
        gap = max(0.0, round(tgt - act, 1))
        pct_val = min(int((act / tgt) * 100), 100) if tgt > 0 else 0
        with hp_cols[i]:
            st.caption(f"**{p}:** {act:.1f}/{tgt:.0f}h (Gap {gap:.1f}h)")
            st.progress(pct_val / 100)

    dec_exp_map = get_month_daily_expenses(data, current_month)
    render_mini_expense_map(dec_exp_map, daily_limit, current_month)

    with st.expander(f"✏️ View / Edit {current_month}", expanded=False):
        st.caption("*(Actual hours auto roll-up from Done tasks in Day Details)*")
        c1, c2 = st.columns(2)
        mw_t = c1.number_input("Main Work Target (h)", value=float(dec_info.get("work_target", 65.0)), step=1.0, key="mwt_hero")
        sk_t = c2.number_input("Core Skills Target (h)", value=float(dec_info.get("skills_target", 30.0)), step=1.0, key="skt_hero")
        ex_t = c1.number_input("Side Projects Target (h)", value=float(dec_info.get("exp_target", 12.0)), step=1.0, key="ext_hero")
        wk_t = c2.number_input("Input / Life Target (h)", value=float(dec_info.get("world_target", 8.0)), step=1.0, key="wkt_hero")
        new_notes = st.text_area("Notes:", value=dec_info.get("skills", ""), key="nt_hero", height=55)
        if st.button(f"💾 Save {current_month}", key="save_hero", use_container_width=True):
            dec_info.update({"work_target": mw_t, "skills_target": sk_t, "exp_target": ex_t, "world_target": wk_t, "skills": new_notes})
            save_data(data)
            st.success(f"Saved {current_month}!")
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

    # --- YEARLY MULTI-BAR PERFORMANCE CHART ---
    w_scores_list, mw_list, sk_list, ex_list, in_list = [], [], [], [], []
    inc_list, exp_list = [], []
    for m_name in MONTH_NAMES:
        m_info = data["months"][m_name]
        is_dec = (m_name == "December")
        actuals = dec_actuals if is_dec else {p: 0.0 for p in PILLAR_TAGS}
        ws, p_pcts, _ = calc_weighted_month_score(actuals, m_info)
        w_scores_list.append(ws if is_dec else m_info.get("efficiency", 0))
        mw_list.append(p_pcts["Main Work"] if is_dec else 0)
        sk_list.append(p_pcts["Core Skills"] if is_dec else 0)
        ex_list.append(p_pcts["Side Projects / Lab"] if is_dec else 0)
        in_list.append(p_pcts["Input / Life"] if is_dec else 0)
        inc_list.append(float(m_info.get("income", 0.0)))
        exp_list.append(float(m_info.get("expense", 0.0)))

    fig_multi = go.Figure()
    for name, vals, color in [
        ("Weighted Score (%)", w_scores_list, "#ff4b4b"),
        ("Main Work (%)", mw_list, "#3b82f6"),
        ("Core Skills (%)", sk_list, "#22c55e"),
        ("Side Projects / Lab (%)", ex_list, "#f59e0b"),
        ("Input / Life (%)", in_list, "#a855f7"),
    ]:
        fig_multi.add_trace(go.Bar(
            name=name, x=MONTH_ABBR, y=vals, marker_color=color,
            customdata=MONTH_NAMES,
            hovertemplate="%{customdata} — " + name + ": %{y}%<extra></extra>"
        ))
    fig_multi.add_hline(y=80, line_dash="dash", line_color="#2ecc71", annotation_text="Target: 80%", annotation_position="top right", annotation_font_color="#2ecc71")
    fig_multi.update_layout(
        template="plotly_dark", barmode="group",
        title="Yearly Multi-Bar Performance Chart (2026)",
        yaxis=dict(range=[0, 105], title="Efficiency (%)", gridcolor="#334155"),
        height=310, margin=dict(l=16, r=16, t=42, b=18),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_multi, use_container_width=True)

    fig_fin_year = go.Figure()
    fig_fin_year.add_trace(go.Bar(name="Income (VND)", x=MONTH_ABBR, y=inc_list, marker_color="#2ecc71", customdata=MONTH_NAMES, hovertemplate="%{customdata} — Income: %{y:,.0f} ₫<extra></extra>"))
    fig_fin_year.add_trace(go.Bar(name="Expenses (VND)", x=MONTH_ABBR, y=exp_list, marker_color="#ff4b4b", customdata=MONTH_NAMES, hovertemplate="%{customdata} — Expenses: %{y:,.0f} ₫<extra></extra>"))
    fig_fin_year.update_layout(
        template="plotly_dark", barmode="group",
        title="Yearly Income vs. Expenses (2026)",
        yaxis=dict(title="Amount (VND)", gridcolor="#334155"),
        height=260, margin=dict(l=16, r=16, t=42, b=18),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_fin_year, use_container_width=True)

    # --- 2. OTHER 11 MONTHS: COMPACT CARDS IN Q1-Q4 TABS ---
    st.subheader("📆 All Other Months (Compact View)")
    q_tabs = st.tabs(["Q1 (Jan–Mar)", "Q2 (Apr–Jun)", "Q3 (Jul–Sep)", "Q4 (Oct–Nov)"])
    quarters = [
        ["January", "February", "March"],
        ["April", "May", "June"],
        ["July", "August", "September"],
        ["October", "November"]
    ]

    for tab, q_months in zip(q_tabs, quarters):
        with tab:
            cols = st.columns(len(q_months))
            for idx, m_name in enumerate(q_months):
                m_info = data["months"][m_name]
                m_score = int(m_info.get("efficiency", 0))
                m_exp_map = get_month_daily_expenses(data, m_name)
                m_exp_total = sum(m_exp_map.values())
                m_over_days = sum(1 for v in m_exp_map.values() if v > daily_limit and v > 0)
                dim_cls = " compact-month-dim" if (m_score == 0 and m_exp_total == 0) else ""

                with cols[idx]:
                    st.markdown(f'<div class="compact-month-card{dim_cls}">', unsafe_allow_html=True)
                    st.markdown(f"**{m_name}**")
                    render_modern_bar("", m_score, compact=True)
                    st.markdown(render_output_pills_html(m_info.get("trackers", [])), unsafe_allow_html=True)
                    st.markdown(
                        f"<div style='font-size:0.78rem; color:#cbd5e1; margin-bottom:6px;'>"
                        f"💰 {m_exp_total:,.0f} ₫ &nbsp;|&nbsp; 🔴 {m_over_days} ngày vượt</div>",
                        unsafe_allow_html=True
                    )
                    with st.expander(f"✏️ View / Edit {m_name}", expanded=False):
                        new_eff = st.slider("Score (%):", 0, 100, m_score, key=f"eff_{m_name}")
                        for p in PILLAR_TAGS:
                            tgt = float(m_info.get(key_map[p], 10.0))
                            st.caption(f"{p}: 0.0 / {tgt:.0f}h")
                            st.progress(0)
                        render_mini_expense_map(m_exp_map, daily_limit, m_name)
                        c1, c2 = st.columns(2)
                        mw_t = c1.number_input("Main Work (h)", value=float(m_info.get("work_target", 100.0)), step=1.0, key=f"mwt_{m_name}")
                        sk_t = c2.number_input("Core Skills (h)", value=float(m_info.get("skills_target", 30.0)), step=1.0, key=f"skt_{m_name}")
                        ex_t = c1.number_input("Side/Lab (h)", value=float(m_info.get("exp_target", 10.0)), step=1.0, key=f"ext_{m_name}")
                        wk_t = c2.number_input("Input/Life (h)", value=float(m_info.get("world_target", 10.0)), step=1.0, key=f"wkt_{m_name}")
                        if st.button(f"💾 Save {m_name}", key=f"save_{m_name}", use_container_width=True):
                            m_info.update({"efficiency": new_eff, "work_target": mw_t, "skills_target": sk_t, "exp_target": ex_t, "world_target": wk_t})
                            save_data(data)
                            st.success(f"Saved {m_name}!")
                            st.rerun()
                    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# 1. MONTH VIEW (COMPACT OUTPUT CARDS FOR MOBILE)
# ==========================================
elif st.session_state.view == "month":
    st.button("⬅️ Back to Year 2026", on_click=lambda: setattr(st.session_state, "view", "year"))

    mc1, mc2, mc3, mc4 = st.columns([2.4, 1, 1, 1])
    with mc1:
        st.title("📅 December 2026")
    mc2.metric("🔥 Streak", f"{streak_info['current']}d")
    mc3.metric("🏆 Longest", f"{streak_info['longest']}d")
    mc4.metric("📉 Shortest", f"{streak_info['shortest']}d")
    if streak_info["current"] > 10 or streak_info["longest"] > 10:
        st.markdown('<div class="fire-banner">🔥🔥 YOU\'RE ON FIRE!! Streak > 10 days! 🔥🔥</div>', unsafe_allow_html=True)

    render_heatmap(data, "December Discipline Heatmap")

    now = datetime.now()
    days_in_month = calendar.monthrange(now.year, now.month)[1]
    time_elapsed_pct = round((now.day / days_in_month) * 100) if now.month == 12 else 100
    days_left = max(1, days_in_month - now.day) if now.month == 12 else 1

    all_dec_weeks = list(data["weeks"].values())
    dec_eff = round(sum(calc_week_efficiency(w) for w in all_dec_weeks) / len(all_dec_weeks)) if all_dec_weeks else 0
    is_behind = dec_eff < time_elapsed_pct

    render_modern_bar("Monthly Efficiency (December)", dec_eff, force_red=is_behind)
    render_modern_bar(f"Time Elapsed (Day {now.day}/{days_in_month})", time_elapsed_pct, force_red=is_behind)
    if is_behind:
        st.error(f"🚨 BEHIND PACE! ({dec_eff}% vs {time_elapsed_pct}% elapsed)")

    # --- COMPACT MONTHLY OUTPUT COMMITMENTS (MOBILE FRIENDLY) ---
    st.divider()
    st.subheader("🎯 Monthly Output Commitments")
    dec_m = data["months"]["December"]
    trackers = dec_m.setdefault("trackers", [])

    if trackers:
        for idx, tr in enumerate(trackers):
            cur_v = float(tr.get("current", 0))
            tgt_v = max(float(tr.get("target", 1)), 0.01)
            step_v = float(tr.get("step", 1))
            unit = tr.get("unit", "unit")
            pct = min(round((cur_v / tgt_v) * 100), 100)

            if pct >= 100:
                bar_color = "#22c55e"
                pace_html = '<span style="color:#4ade80;">🏆 Xong mục tiêu!</span>'
            elif pct < time_elapsed_pct:
                rem = max(0.0, tgt_v - cur_v)
                per_day = rem / days_left
                bar_color = "#ef4444"
                pace_html = f'<span style="color:#fca5a5;">🔴 Cần {per_day:.1f} {unit}/ngày ({days_left}d left)</span>'
            else:
                bar_color = "#38bdf8"
                pace_html = f'<span style="color:#7dd3fc;">🟢 Đúng nhịp ({pct}% vs {time_elapsed_pct}%)</span>'

            card_html = (
                f'<div class="compact-out-card">'
                f'<div class="compact-out-top">'
                f'<b>{tr["name"]}</b>'
                f'<span style="color:#e2e8f0; white-space:nowrap;">{cur_v:g}/{tgt_v:g} {unit} (<b>{pct}%</b>)</span>'
                f'</div>'
                f'<div class="compact-out-bar-bg">'
                f'<div class="compact-out-bar-fill" style="width:{pct}%; background:{bar_color};"></div>'
                f'</div>'
                f'<div class="compact-out-pace">{pace_html}</div>'
                f'</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

            bc1, bc2, bc3 = st.columns([3, 1, 1])
            if bc1.button(f"+{step_v:g} {unit}", key=f"tr_inc_{idx}", use_container_width=True):
                tr["current"] = round(cur_v + step_v, 2)
                save_data(data)
                st.rerun()
            if bc2.button("✏️", key=f"tr_edit_{idx}", use_container_width=True):
                st.session_state.editing_tracker_idx = None if st.session_state.editing_tracker_idx == idx else idx
                st.rerun()
            if bc3.button("🗑️", key=f"tr_del_{idx}", use_container_width=True):
                trackers.pop(idx)
                if st.session_state.editing_tracker_idx == idx:
                    st.session_state.editing_tracker_idx = None
                save_data(data)
                st.rerun()

            if st.session_state.editing_tracker_idx == idx:
                with st.form(f"edit_tracker_form_{idx}"):
                    ec1, ec2 = st.columns(2)
                    e_name = ec1.text_input("Name", value=tr.get("name", ""))
                    e_unit = ec2.text_input("Unit", value=unit)
                    ec3, ec4, ec5 = st.columns(3)
                    e_cur = ec3.number_input("Current", min_value=0.0, value=cur_v, step=1.0)
                    e_tgt = ec4.number_input("Target", min_value=1.0, value=tgt_v, step=1.0)
                    e_step = ec5.number_input("Step", min_value=0.5, value=step_v, step=0.5)
                    sc, cc = st.columns(2)
                    if sc.form_submit_button("💾 Save", type="primary"):
                        trackers[idx] = {
                            "name": e_name.strip() or tr["name"],
                            "unit": e_unit.strip() or "unit",
                            "current": float(e_cur),
                            "target": float(e_tgt),
                            "step": float(e_step)
                        }
                        st.session_state.editing_tracker_idx = None
                        save_data(data)
                        st.rerun()
                    if cc.form_submit_button("Cancel"):
                        st.session_state.editing_tracker_idx = None
                        st.rerun()
    else:
        st.caption("No output commitments yet.")

    with st.expander("➕ Thêm mục tiêu tháng mới", expanded=False):
        with st.form("add_tracker_form", clear_on_submit=True):
            fc1, fc2 = st.columns(2)
            t_name = fc1.text_input("Tên mục tiêu", placeholder="e.g., Sách")
            t_unit = fc2.text_input("Đơn vị", value="trang")
            fc3, fc4, fc5 = st.columns(3)
            t_cur = fc3.number_input("Đã làm", min_value=0.0, value=0.0, step=1.0)
            t_tgt = fc4.number_input("Mục tiêu", min_value=1.0, value=100.0, step=1.0)
            t_step = fc5.number_input("Bước cộng", min_value=0.5, value=10.0, step=0.5)
            if st.form_submit_button("Add Commitment", type="primary") and t_name.strip():
                trackers.append({"name": t_name.strip(), "unit": t_unit.strip() or "unit", "current": float(t_cur), "target": float(t_tgt), "step": float(t_step)})
                save_data(data)
                st.rerun()

    # Weekly Comparison Table
    st.divider()
    st.subheader("📊 Weekly Performance & Verdict")
    for w_name, days in data["weeks"].items():
        w_eff = calc_week_efficiency(days)
        w_totals, w_pcts = calc_week_tag_stats(days, include_sleep=False)
        prod_hrs = round(sum(w_totals.values()), 1)
        w_sum = data["week_summaries"].setdefault(w_name, {"overview": "", "achieved": "", "comment": ""})

        st.markdown('<div class="normal-row-box">', unsafe_allow_html=True)
        cols = st.columns([1.8, 1.3, 1.1, 1.0, 1.1, 1.1, 1.0, 1.6])
        if cols[0].button(f"👉 {w_name}", key=f"m_open_{w_name}", use_container_width=True):
            st.session_state.selected_week = w_name
            st.session_state.view = "week"
            st.rerun()
        with cols[1]:
            render_modern_bar("", w_eff, compact=True)
        cols[2].markdown(get_weekly_verdict(w_eff), unsafe_allow_html=True)
        cols[3].markdown(f"<div class='wrapped-text'><b>{prod_hrs}h</b></div>", unsafe_allow_html=True)
        cols[4].markdown(f"<div class='wrapped-text'><b>{w_totals['Main Work']:.1f}h</b><br>({w_pcts['Main Work']}%)</div>", unsafe_allow_html=True)
        cols[5].markdown(f"<div class='wrapped-text'><b>{w_totals['Core Skills']:.1f}h</b><br>({w_pcts['Core Skills']}%)</div>", unsafe_allow_html=True)
        cols[6].markdown(f"<div class='wrapped-text'><b>{w_totals['Side Projects / Lab']:.1f}h</b><br>({w_pcts['Side Projects / Lab']}%)</div>", unsafe_allow_html=True)
        new_w_cmt = cols[7].text_area("Comment", value=w_sum.get("comment", ""), key=f"m_cmt_{w_name}", height=56, label_visibility="collapsed", placeholder="Week comment...")
        if new_w_cmt != w_sum.get("comment", ""):
            w_sum["comment"] = new_w_cmt
            save_data(data)
        st.markdown('</div>', unsafe_allow_html=True)

    # Monthly Income & Expenses
    st.divider()
    st.subheader("💰 Monthly Income, Expenses & Fixed Budget")
    all_days = get_all_days_sorted(data)
    total_inc = sum(calc_day_finance(d)[0] for _, _, d in all_days)
    total_exp = sum(calc_day_finance(d)[1] for _, _, d in all_days)

    b_c1, b_c2, b_c3, b_c4 = st.columns(4)
    new_fixed = b_c1.number_input("Fixed Budget (VND)", min_value=0, step=500000, value=int(data.get("fixed_budget", 10000000)))
    new_limit = b_c2.number_input("Daily Expense Limit (VND)", min_value=0, step=10000, value=int(data.get("daily_expense_limit", 200000)))
    remaining_budget = new_fixed - total_exp
    b_c3.metric("Total Expenses", f"{total_exp:,.0f} VND")
    b_c4.metric("Remaining Budget", f"{remaining_budget:,.0f} VND", delta=f"Income: +{total_inc:,.0f}" if total_inc else None)

    if new_fixed != int(data.get("fixed_budget", 10000000)) or new_limit != int(data.get("daily_expense_limit", 200000)):
        data["fixed_budget"] = new_fixed
        data["daily_expense_limit"] = new_limit
        save_data(data)
        st.rerun()

    exp_dates, exp_vals, exp_colors, exp_hovers = [], [], [], []
    days_over, total_over = 0, 0.0
    for _, _, d in all_days:
        _, d_exp, _ = calc_day_finance(d)
        over = max(0.0, d_exp - new_limit)
        if over > 0:
            days_over += 1
            total_over += over
            exp_colors.append("#ff4b4b")
        else:
            exp_colors.append("#2ecc71")
        exp_dates.append(f"{d['day']} {d['date']}")
        exp_vals.append(d_exp)
        exp_hovers.append(f"Spent: {d_exp:,.0f} VND<br>Over limit: {over:,.0f} VND")

    if total_over > 0:
        st.error(f"🚨 OVER BUDGET ALERT: {days_over} day(s) exceeded limit | Total Over Budget: {total_over:,.0f} VND")

    ch_c1, ch_c2 = st.columns(2)
    with ch_c1:
        fig_exp = go.Figure(data=[go.Bar(x=exp_dates, y=exp_vals, marker_color=exp_colors, hovertext=exp_hovers, hoverinfo="x+text")])
        fig_exp.add_hline(y=new_limit, line_dash="dash", line_color="#facc15", annotation_text=f"Limit: {new_limit:,.0f}", annotation_font_color="#facc15")
        fig_exp.update_layout(template="plotly_dark", title="Daily Expenses vs. Limit (VND)", height=290, margin=dict(l=12, r=12, t=40, b=18), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", yaxis=dict(gridcolor="#334155"))
        st.plotly_chart(fig_exp, use_container_width=True)

    with ch_c2:
        cat_totals = calc_month_expense_by_category(data)
        cat_df = pd.DataFrame([{"Category": k, "Amount": v} for k, v in cat_totals.items()])
        fig_cat = go.Figure(data=[go.Bar(
            x=cat_df["Category"], y=cat_df["Amount"],
            text=[f"{v:,.0f}" for v in cat_df["Amount"]], textposition="outside",
            marker_color=["#38bdf8", "#a855f7", "#f59e0b", "#ef4444", "#22c55e", "#64748b"]
        )])
        fig_cat.update_layout(template="plotly_dark", title=f"Expenses by Category (Total: {total_exp:,.0f} VND)", height=290, margin=dict(l=12, r=12, t=40, b=18), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", yaxis=dict(gridcolor="#334155"))
        st.plotly_chart(fig_cat, use_container_width=True)

# ==========================================
# 2. WEEK VIEW
# ==========================================
elif st.session_state.view == "week":
    w_name = st.session_state.selected_week
    days = data["weeks"][w_name]

    st.button("⬅️ Back to December", on_click=lambda: setattr(st.session_state, "view", "month"))
    st.title(f"📆 {w_name}")

    include_sleep = st.toggle("Include 'Sleep & Daily Life' in Weekly Pie Chart", value=False)
    w_totals, _ = calc_week_tag_stats(days, include_sleep=include_sleep)
    week_eff = calc_week_efficiency(days)
    prod_hrs_total = round(sum(calc_week_tag_stats(days, include_sleep=False)[0].values()), 1)

    col_pie, col_stat = st.columns([1.3, 1])
    with col_pie:
        pie_df = pd.DataFrame([{"Category": k, "Hours": round(v, 2)} for k, v in w_totals.items()])
        fig_pie = px.pie(pie_df, values="Hours", names="Category", hole=0.45, color="Category", title="Weekly Productive Time Distribution" if not include_sleep else "Weekly 24h Distribution")
        fig_pie.update_layout(template="plotly_dark", height=270, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_stat:
        st.markdown("#### Progress Overview")
        render_modern_bar(f"{w_name} Efficiency", week_eff)
        st.markdown(get_weekly_verdict(week_eff), unsafe_allow_html=True)
        if show_work_hours:
            st.metric("Total Productive Hours", f"{prod_hrs_total} hrs")

    st.subheader("✏️ Weekly Table")
    w_headers = st.columns([1.0, 1.25, 1.8, 1.45, 1.35, 1.4, 1.25, 1.25])
    for c, h in zip(w_headers, ["Day", "Day Type", "High Priority", "Medium", "Optional", "Comments", "Hours / Tasks", "Efficiency"]):
        c.markdown(f'<div class="week-row-header">{h}</div>', unsafe_allow_html=True)

    changed_any = False
    for i, d in enumerate(days):
        is_rest = (d.get("day_type", "Work Day") == "Day Off")
        is_today = (d["date"] == today_str)
        box_cls = "today-row-box" if is_today else ("rest-row-box" if is_rest else "normal-row-box")
        ev = evaluate_day(d)

        st.markdown(f'<div class="{box_cls}">', unsafe_allow_html=True)
        cols = st.columns([1.0, 1.25, 1.8, 1.45, 1.35, 1.4, 1.25, 1.25])

        day_label = f"⭐ TODAY\n{d['day']} {d['date']}" if is_today else f"{d['day']}\n{d['date']}"
        if cols[0].button(day_label, key=f"w_day_btn_{w_name}_{i}", use_container_width=True):
            st.session_state.selected_day_idx = i
            st.session_state.view = "day"
            st.rerun()

        cur_dt = d.get("day_type", "Work Day")
        new_dt = cols[1].selectbox("Day Type", DAY_TYPE_OPTIONS, index=DAY_TYPE_OPTIONS.index(cur_dt) if cur_dt in DAY_TYPE_OPTIONS else 0, key=f"w_dt_{w_name}_{i}", label_visibility="collapsed")
        if new_dt != cur_dt:
            d["day_type"] = new_dt
            changed_any = True

        new_hp = cols[2].text_area("High Priority", value=d.get("high_priority", ""), key=f"w_hp_{w_name}_{i}", height=70, label_visibility="collapsed")
        new_mp = cols[3].text_area("Medium", value=d.get("med_priority", ""), key=f"w_mp_{w_name}_{i}", height=70, label_visibility="collapsed")
        new_lp = cols[4].text_area("Optional", value=d.get("low_priority", ""), key=f"w_lp_{w_name}_{i}", height=70, label_visibility="collapsed")
        new_cmt = cols[5].text_area("Comments", value=d.get("comment", ""), key=f"w_cmt_{w_name}_{i}", height=70, label_visibility="collapsed")

        if new_hp != d.get("high_priority", "") or new_mp != d.get("med_priority", "") or new_lp != d.get("low_priority", "") or new_cmt != d.get("comment", ""):
            d.update({"high_priority": new_hp, "med_priority": new_mp, "low_priority": new_lp, "comment": new_cmt})
            changed_any = True

        with cols[6]:
            st.markdown(f"<div class='wrapped-text'><b>{ev['logged_work_hours']:.1f}h / {ev['target_hours']:.1f}h</b><br><span style='color:#94a3b8;font-size:0.8rem;'>{ev['done_tasks']}/{ev['total_tasks']} done</span></div>", unsafe_allow_html=True)

        with cols[7]:
            if is_rest:
                st.markdown('<span class="status-badge" style="background:#334155;color:#cbd5e1;">Day Off</span>', unsafe_allow_html=True)
            else:
                badge = '<span style="color:#f87171;font-size:0.75rem;">FAILED</span>' if ev["failed_high"] else ""
                render_modern_bar("", ev["pct"], compact=True, extra_badge=badge)
                if ev["gate_locked"]:
                    st.caption("🔒 Capped 70%")
        st.markdown('</div>', unsafe_allow_html=True)

    if changed_any:
        save_data(data)
    if st.button("💾 Save & Refresh Weekly Table", type="primary"):
        save_data(data)
        st.success("Weekly table updated!")
        st.rerun()

# ==========================================
# 3. DAY DETAIL VIEW
# ==========================================
elif st.session_state.view == "day":
    w_name = st.session_state.selected_week
    days = data["weeks"][w_name]
    if st.session_state.selected_day_idx >= len(days):
        st.session_state.selected_day_idx = 0
    day = days[st.session_state.selected_day_idx]

    st.button(f"⬅️ Back to {w_name}", on_click=lambda: setattr(st.session_state, "view", "week"))
    st.title(f"📝 Day Details: {day['day']} {day['date']}")

    ev = evaluate_day(day)
    render_live_urgency_clock(ev["work_left_hours"], bedtime_hour=23, bedtime_min=0)

    dt_col1, dt_col2, dt_col3 = st.columns([1.2, 1.4, 1.4])
    with dt_col1:
        cur_dt = day.get("day_type", "Work Day")
        new_dt = st.selectbox("Day Type:", DAY_TYPE_OPTIONS, index=DAY_TYPE_OPTIONS.index(cur_dt) if cur_dt in DAY_TYPE_OPTIONS else 0)
        if new_dt != cur_dt:
            day["day_type"] = new_dt
            save_data(data)
            st.rerun()
    with dt_col2:
        if show_work_hours:
            st.metric("Unchecked Hours Left", f"{ev['work_left_hours']:.2f}h", delta=f"Total logged: {ev['logged_work_hours']:.2f}h")
    with dt_col3:
        st.metric("Tasks Completed", f"{ev['done_tasks']} / {ev['total_tasks']}")

    badge_html = '<span class="status-badge status-bad">FAILED (High Priority)</span>' if ev["failed_high"] else ""
    render_modern_bar("Daily Efficiency (High ×4 | Medium ×2 | Optional ×1)", ev["pct"], extra_badge=badge_html)
    if ev["gate_locked"]:
        st.warning(f"🔒 **Minimum Hour Gate Active:** {ev['logged_work_hours']:.2f}h < {ev['target_hours']:.1f}h minimum. Capped at **70%**.")

    if ev["failed_high"] or (ev["pct"] < 70 and day.get("day_type") != "Day Off"):
        refl = st.text_area("⚠️ Mandatory Self-Reflection — Why did today fall short?", value=day.get("reflection", ""), key=f"refl_{day['date']}", height=70)
        if refl != day.get("reflection", ""):
            day["reflection"] = refl
            save_data(data)

    st.subheader("✅ Specific Task Checklist")
    task_df = pd.DataFrame(day.get("task_items", []))
    if task_df.empty:
        task_df = pd.DataFrame([make_task("New task", "High Priority", "Main Work", 1.0)])

    edited_tasks = st.data_editor(
        task_df, use_container_width=True, hide_index=True, num_rows="dynamic",
        column_config={
            "done": st.column_config.CheckboxColumn("Done", default=False),
            "name": st.column_config.TextColumn("Task Name", required=True),
            "priority": st.column_config.SelectboxColumn("Priority", options=PRIORITY_OPTIONS, required=True),
            "tag": st.column_config.SelectboxColumn("Tag", options=TAG_OPTIONS, required=True),
            "hours": st.column_config.NumberColumn("Hours", min_value=0.0, max_value=24.0, step=0.25, format="%.2f")
        },
        key=f"tasks_editor_{day['date']}"
    )

    if st.button("💾 Save & Recalculate Hours / Efficiency", type="primary"):
        cleaned = []
        for _, row in edited_tasks.iterrows():
            name = str(row["name"]).strip()
            if not name:
                continue
            cleaned.append({
                "done": bool(row["done"]) if pd.notna(row["done"]) else False,
                "name": name,
                "priority": str(row["priority"]) if str(row["priority"]) in PRIORITY_OPTIONS else "Optional",
                "tag": normalize_tag(str(row["tag"])),
                "hours": float(row["hours"]) if pd.notna(row["hours"]) else 0.0
            })
        day["task_items"] = cleaned
        save_data(data)
        st.success("Tasks, Work Left & Auto Roll-up updated!")
        st.rerun()

    st.divider()
    show_sleep_col = st.toggle("Show 'Sleep & Daily Life' column", value=False)
    day_tag_totals = calc_day_hours_by_tag(day)
    chart_cats = TAG_OPTIONS if show_sleep_col else PRODUCTIVE_TAGS
    chart_vals = [day_tag_totals[k] for k in chart_cats]

    fig_day = go.Figure(data=[go.Bar(x=chart_cats, y=chart_vals, text=[f"{v:.2f}h" for v in chart_vals], textposition="outside")])
    for cat in PRODUCTIVE_TAGS:
        if cat in chart_cats and cat in DEFAULT_TARGETS:
            t_val = DEFAULT_TARGETS[cat]
            fig_day.add_trace(go.Scatter(
                x=[cat], y=[t_val], mode="markers+text",
                marker=dict(symbol="line-ew", size=40, line=dict(width=3, color="#facc15")),
                text=[f"Target {t_val}h"], textposition="top center", textfont=dict(color="#facc15", size=11),
                showlegend=False
            ))
    fig_day.update_layout(
        template="plotly_dark",
        title=f"Productive Hours vs. Target — {day['day']} {day['date']} (Sleep & Daily Life: {day_tag_totals['Sleep & Daily Life']:.1f}h)",
        height=280, margin=dict(l=12, r=12, t=42, b=18),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", yaxis=dict(gridcolor="#334155")
    )
    st.plotly_chart(fig_day, use_container_width=True)

    with st.expander("💰 Daily Income & Expenses", expanded=False):
        d_inc, d_exp, d_net = calc_day_finance(day)
        fc1, fc2, fc3 = st.columns(3)
        fc1.metric("Total Income", f"{d_inc:,.0f} VND")
        fc2.metric("Total Expenses", f"{d_exp:,.0f} VND")
        fc3.metric("Net Balance", f"{d_net:,.0f} VND")

        tx_df = pd.DataFrame(day.get("transactions", []))
        if tx_df.empty:
            tx_df = pd.DataFrame([{"type": "Expense", "category": "Food and Utilities", "description": "", "amount": 0.0}])

        edited_tx = st.data_editor(
            tx_df, use_container_width=True, hide_index=True, num_rows="dynamic",
            column_config={
                "type": st.column_config.SelectboxColumn("Type", options=["Income", "Expense"], required=True),
                "category": st.column_config.SelectboxColumn("Category", options=EXPENSE_CATEGORIES, required=True),
                "description": st.column_config.TextColumn("Description"),
                "amount": st.column_config.NumberColumn("Amount (VND)", min_value=0.0, step=1000.0, format="%.0f")
            },
            key=f"tx_editor_{day['date']}"
        )
        if st.button("💾 Save Daily Transactions"):
            cleaned_tx = []
            for _, row in edited_tx.iterrows():
                amt = float(row["amount"]) if pd.notna(row["amount"]) else 0.0
                desc = str(row["description"]).strip() if pd.notna(row["description"]) else ""
                cat = str(row["category"]) if str(row["category"]) in EXPENSE_CATEGORIES else "Other"
                if amt == 0 and not desc:
                    continue
                cleaned_tx.append({
                    "type": str(row["type"]) if str(row["type"]) in ["Income", "Expense"] else "Expense",
                    "category": cat, "description": desc, "amount": amt
                })
            day["transactions"] = cleaned_tx
            save_data(data)
            st.success("Transactions saved!")
            st.rerun()

    with st.expander("📌 Daily Direction & Comments", expanded=False):
        new_high = st.text_area("🔴 High Priority:", value=day.get("high_priority", ""), height=60)
        new_med = st.text_area("🟡 Medium Priority:", value=day.get("med_priority", ""), height=60)
        new_low = st.text_area("🟢 Optional:", value=day.get("low_priority", ""), height=60)
        new_cmt = st.text_area("💬 Daily Comment:", value=day.get("comment", ""), height=60)
        new_note = st.text_area("Notes:", value=day.get("efficiency_note", ""), height=60)
        if st.button("💾 Save Daily Notes"):
            day.update({"high_priority": new_high, "med_priority": new_med, "low_priority": new_low, "comment": new_cmt, "efficiency_note": new_note})
            save_data(data)
            st.success("Saved!")
            st.rerun()
