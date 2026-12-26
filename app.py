import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import os
import base64
import copy
from datetime import datetime, date

# --- PAGE CONFIG ---
st.set_page_config(page_title="Animation & Life Tracker 2026", layout="wide", page_icon="🎯")

DATA_FILE = "tracker_data.json"
BG_FILE = "custom_bg.img"

TAG_OPTIONS = [
    "Skills & Knowledge",
    "Main Work",
    "Sports & Fitness",
    "Sleep & Daily Life"
]

PRODUCTIVE_TAGS = ["Skills & Knowledge", "Main Work", "Sports & Fitness"]
PRIORITY_OPTIONS = ["High Priority", "Medium Priority", "Optional"]
PRIORITY_WEIGHTS = {"High Priority": 4, "Medium Priority": 2, "Optional": 1}
DAY_TYPE_OPTIONS = ["Work Day", "Day Off", "Flexible Day"]

# Strict Minimum Hour Gate thresholds per Day Type
MIN_HOUR_GATE = {"Work Day": 6.5, "Flexible Day": 3.0, "Day Off": 0.0}
DEFAULT_TARGETS = {"Main Work": 6.5, "Skills & Knowledge": 1.5, "Sports & Fitness": 0.75}
STREAK_THRESHOLD = 80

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

# --- CUSTOM CSS (DARK MODE) ---
st.markdown("""
<style>
    .modern-bar-bg {
        background-color: #1e293b;
        border-radius: 999px;
        height: 14px;
        width: 100%;
        overflow: hidden;
        margin: 4px 0 8px 0;
    }
    .modern-bar-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 0.4s ease;
    }
    .pct-badge { font-weight: 700; font-size: 0.9rem; }
    .goal-banner {
        background: rgba(15, 23, 42, 0.92);
        border-left: 6px solid #38bdf8;
        border-radius: 10px;
        padding: 14px 20px;
        margin-bottom: 16px;
        font-size: 1.15rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: #f8fafc;
        line-height: 1.4;
    }
    .week-row-header {
        font-weight: 700;
        font-size: 0.82rem;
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
    .status-bad { background: rgba(220, 38, 38, 0.25); color: #fca5a5; border: 1px solid #dc2626; }
    .status-ok { background: rgba(202, 138, 4, 0.25); color: #fde047; border: 1px solid #eab308; }
    .status-good { background: rgba(22, 163, 74, 0.25); color: #86efac; border: 1px solid #22c55e; }
    .verdict-S { background: #14532d; color: #4ade80; border: 1px solid #22c55e; }
    .verdict-A { background: #1e3a8a; color: #60a5fa; border: 1px solid #3b82f6; }
    .verdict-B { background: #713f12; color: #facc15; border: 1px solid #eab308; }
    .verdict-C { background: #7c2d12; color: #fb923c; border: 1px solid #f97316; }
    .verdict-FAILED { background: #7f1d1d; color: #f87171; border: 1px solid #ef4444; }
    .rest-row-box {
        background: rgba(148, 163, 184, 0.10);
        border: 1px solid rgba(148, 163, 184, 0.30);
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    .normal-row-box {
        background: rgba(30, 41, 59, 0.45);
        border: 1px solid rgba(51, 65, 85, 0.65);
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    .today-row-box {
        background: rgba(14, 116, 144, 0.22);
        border: 2px solid #38bdf8;
        box-shadow: 0 0 12px rgba(56, 189, 248, 0.25);
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    .wrapped-text { white-space: pre-wrap; word-wrap: break-word; font-size: 0.88rem; line-height: 1.4; }
    .kpi-card {
        background: rgba(15, 23, 42, 0.78);
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 12px 14px;
        margin-bottom: 10px;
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
    height = "11px" if compact else "14px"
    width = min(max(pct, 0), 100)
    label_html = f'<span style="font-size:0.86rem; color:#e2e8f0;">{label}</span>' if label else ""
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

# --- STRICT EVALUATION, STREAK & HOUR CALCULATIONS ---
def evaluate_day(day):
    """
    Returns dict with:
      pct (capped at 70 if below minimum hour gate),
      raw_pct, failed_high (bool), gate_locked (bool),
      done_tasks, total_tasks, logged_work_hours, target_hours
    """
    items = day.get("task_items", [])
    dtype = day.get("day_type", "Work Day")
    target_h = MIN_HOUR_GATE.get(dtype, 6.5)

    if not items:
        return {
            "pct": 0, "raw_pct": 0, "failed_high": False, "gate_locked": False,
            "done_tasks": 0, "total_tasks": 0, "logged_work_hours": 0.0, "target_hours": target_h
        }

    total_w = sum(PRIORITY_WEIGHTS.get(it.get("priority", "Optional"), 1) for it in items)
    done_w = sum(
        PRIORITY_WEIGHTS.get(it.get("priority", "Optional"), 1)
        for it in items if it.get("done", False)
    )
    raw_pct = round((done_w / total_w) * 100) if total_w > 0 else 0

    done_tasks = sum(1 for it in items if it.get("done", False))
    total_tasks = len(items)

    # Check if any High Priority task is incomplete
    has_incomplete_high = any(
        it.get("priority") == "High Priority" and not it.get("done", False)
        for it in items
    )

    # Logged productive hours (exclude Sleep & Daily Life)
    logged_productive = round(sum(
        float(it.get("hours", 0.0))
        for it in items if it.get("tag", "Main Work") != "Sleep & Daily Life"
    ), 2)

    # Minimum Hour Gate: if Work/Flexible Day doesn't hit minimum hours, lock ceiling at 70%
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
        "target_hours": target_h
    }

def calc_day_hours_by_tag(day):
    totals = {t: 0.0 for t in TAG_OPTIONS}
    for it in day.get("task_items", []):
        tag = it.get("tag", "Main Work")
        hrs = float(it.get("hours", 0.0))
        if tag in totals and tag != "Sleep & Daily Life":
            totals[tag] += hrs
    used_other = sum(totals[t] for t in PRODUCTIVE_TAGS)
    totals["Sleep & Daily Life"] = round(max(24.0 - used_other, 0.0), 2)
    return totals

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

def get_all_days_sorted(data):
    all_days = []
    for w_name, days in data["weeks"].items():
        for idx, d in enumerate(days):
            all_days.append((w_name, idx, d))
    return all_days

def calc_streak(data):
    """Counts consecutive non-Day-Off days up to today meeting STREAK_THRESHOLD & not failed."""
    today_str = datetime.now().strftime("%d/%m")
    all_days = get_all_days_sorted(data)
    streak = 0
    for _, _, d in reversed(all_days):
        if d.get("day_type") == "Day Off":
            continue
        ev = evaluate_day(d)
        # Stop counting from future days with 0 logged activity
        if d["date"] > today_str and ev["pct"] == 0:
            continue
        if ev["pct"] >= STREAK_THRESHOLD and not ev["failed_high"]:
            streak += 1
        else:
            break
    return streak

# --- HTML/JS COMPONENTS: LIVE URGENCY CLOCK & SIDEBAR POMODORO ---
def render_live_urgency_clock(work_left_hours, bedtime_hour=23, bedtime_min=0):
    html_code = f"""
    <div id="urgency-box" style="
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        padding: 16px 20px; border-radius: 12px; color: #f8fafc;
        border: 2px solid #475569; background: #0f172a; transition: all 0.3s ease;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;">
        <div>
          <div style="font-size:12px; text-transform:uppercase; letter-spacing:1px; opacity:0.85;">
            ⏳ Time Left Until Bedtime ({bedtime_hour:02d}:{bedtime_min:02d})
          </div>
          <div id="countdown" style="font-size:32px; font-weight:800; font-variant-numeric:tabular-nums;">--:--:--</div>
        </div>
        <div style="text-align:center;">
          <div style="font-size:12px; text-transform:uppercase; letter-spacing:1px; opacity:0.85;">Work Left Today</div>
          <div style="font-size:26px; font-weight:800;">{work_left_hours:.2f}h</div>
        </div>
        <div style="text-align:right;">
          <div style="font-size:12px; text-transform:uppercase; letter-spacing:1px; opacity:0.85;">Pressure Ratio</div>
          <div id="pressure-text" style="font-size:24px; font-weight:800;">--%</div>
          <div id="buffer-text" style="font-size:12px; opacity:0.9;">Calculating...</div>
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
            bt.textContent = "Past bedtime with " + workLeft.toFixed(2) + "h unfinished!";
          }} else {{
            box.style.background = "#052e16";
            box.style.borderColor = "#22c55e";
            pt.textContent = "DONE";
            bt.textContent = "Target met. Go to sleep!";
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
          bt.textContent = "Daily target completed!";
        }} else if (ratio >= 100) {{
          box.style.background = "#450a0a";
          box.style.borderColor = "#ef4444";
          bt.textContent = "RED ALERT: Deficit of " + Math.abs(buffer).toFixed(1) + "h!";
        }} else if (ratio >= 70) {{
          box.style.background = "#431407";
          box.style.borderColor = "#f97316";
          bt.textContent = "URGENT: Only " + buffer.toFixed(1) + "h buffer left!";
        }} else {{
          box.style.background = "#1e293b";
          box.style.borderColor = "#eab308";
          bt.textContent = "Buffer remaining: " + buffer.toFixed(1) + "h";
        }}
      }}
      updateClock();
      setInterval(updateClock, 1000);
    </script>
    """
    components.html(html_code, height=110)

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
        <button onclick="startTimer()" style="flex:1; background:#16a34a; color:#fff; border:none; border-radius:6px; padding:6px; cursor:pointer; font-weight:700; font-size:12px;">Start</button>
        <button onclick="pauseTimer()" style="flex:1; background:#ca8a04; color:#fff; border:none; border-radius:6px; padding:6px; cursor:pointer; font-weight:700; font-size:12px;">Pause</button>
        <button onclick="resetTimer()" style="flex:1; background:#dc2626; color:#fff; border:none; border-radius:6px; padding:6px; cursor:pointer; font-weight:700; font-size:12px;">Reset</button>
      </div>
      <div id="pomo-status" style="font-size:11px; color:#38bdf8; margin-top:6px; min-height:14px;"></div>
    </div>
    <script>
      let defaultSec = 25 * 60;
      let remaining = defaultSec;
      let timerId = null;

      function updateDisplay() {
        const m = Math.floor(remaining / 60);
        const s = remaining % 60;
        document.getElementById('pomo-display').textContent =
          String(m).padStart(2,'0') + ":" + String(s).padStart(2,'0');
      }
      function setTimer(mins) {
        pauseTimer();
        defaultSec = mins * 60;
        remaining = defaultSec;
        document.getElementById('pomo-status').textContent = mins + "m mode selected";
        updateDisplay();
      }
      function startTimer() {
        if (timerId !== null) return;
        document.getElementById('pomo-status').textContent = "Focusing...";
        timerId = setInterval(() => {
          if (remaining > 0) {
            remaining--;
            updateDisplay();
          } else {
            pauseTimer();
            document.getElementById('pomo-status').textContent = "⏰ TIME IS UP!";
            alert("🍅 Pomodoro finished! Log +0.5h or take a break.");
          }
        }, 1000);
      }
      function pauseTimer() {
        if (timerId !== null) {
          clearInterval(timerId);
          timerId = null;
          document.getElementById('pomo-status').textContent = "Paused";
        }
      }
      function resetTimer() {
        pauseTimer();
        remaining = defaultSec;
        document.getElementById('pomo-status').textContent = "";
        updateDisplay();
      }
      updateDisplay();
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
        colorscale=[
            [0.0, "#1e293b"],   # Day Off
            [0.01, "#991b1b"],  # <50% Red
            [0.50, "#eab308"],  # 50-89% Yellow
            [0.90, "#15803d"],  # >=90% Dark Green
            [1.0, "#22c55e"]
        ],
        showscale=False, xgap=4, ygap=4
    ))
    fig.update_layout(
        title=title, height=145,
        margin=dict(l=15, r=15, t=38, b=28),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(visible=False),
        xaxis=dict(tickfont=dict(color="#cbd5e1", size=11))
    )
    st.plotly_chart(fig, use_container_width=True)

# --- DEFAULT DATA ---
def make_task(name, priority, tag, hours=0.0, done=False):
    return {"name": name, "priority": priority, "tag": tag, "hours": float(hours), "done": done}

DEFAULT_MONTHS = {
    f"Month {m}": {
        "efficiency": 0,
        "skills": "", "skills_target": 40.0, "skills_actual": 0.0,
        "world_knowledge": "", "world_target": 15.0, "world_actual": 0.0,
        "expansion": "", "exp_target": 15.0, "exp_actual": 0.0,
        "main_work": "", "work_target": 140.0, "work_actual": 0.0,
    } for m in range(1, 13)
}

DEFAULT_MONTHS["Month 12"].update({
    "skills": "Animation expressions, appealing poses, study animator files, high mixbelt.",
    "skills_target": 30.0,
    "world_knowledge": "World geography & culture reading.",
    "world_target": 8.0,
    "expansion": "Entertainment ideas, Claude for Maya/Python pipeline, dance.",
    "exp_target": 12.0,
    "main_work": "Maintain 6.5h/day with 3-min thumbnails & A/B poses.",
    "work_target": 65.0,
})

DEFAULT_DATA = {
    "monthly_goal": "Improve animation facial expressions, appealing poses & entertainment ideas. Sleep 7.5 hours (23:00 - 06:30), keep up dance/running & vocal training (mixbelt).",
    "standard_work_hours": 6.5,
    "daily_expense_limit": 200000,
    "bg_url": "",
    "bg_opacity": 0.82,
    "months": DEFAULT_MONTHS,
    "week_summaries": {
        "Week 1 (Dec 20 - Dec 26, 2026)": {
            "overview": "Break the ice: Practice animation facial expressions, basic appealing poses (curves, silhouette, asymmetry), and start noting entertainment ideas.",
            "achieved": "", "comment": ""
        },
        "Week 2 (Dec 27 - Dec 31, 2026)": {
            "overview": "Year-end push: Appealing poses in motion (3s blocking), combining entertainment ideas with deeper facial acting.",
            "achieved": "", "comment": ""
        }
    },
    "weeks": {
        "Week 1 (Dec 20 - Dec 26, 2026)": [
            {
                "date": "20/12", "day": "Sun", "day_type": "Flexible Day",
                "high_priority": "Setup familiar rig + gather facial expression & appealing pose references.",
                "med_priority": "Jot down 3 quick entertainment ideas, clean up Maya workspace.",
                "low_priority": "Light jog / walk + walk the dog, gentle breathwork.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Setup rig & gather expression refs", "High Priority", "Skills & Knowledge", 1.0),
                    make_task("Write 3 quick entertainment ideas", "Medium Priority", "Skills & Knowledge", 0.5),
                    make_task("Light jog / walk + walk the dog", "Optional", "Sports & Fitness", 0.75),
                    make_task("Gentle breathwork", "Optional", "Skills & Knowledge", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "21/12", "day": "Mon", "day_type": "Work Day",
                "high_priority": "Appealing poses (copy 3 poses: big shapes, line of action, silhouette) + Main work.",
                "med_priority": "Dance (45m: 8-16 count combo, weight shift) + Breath support & chest-mix bridge.",
                "low_priority": "Write 1 short entertainment idea before bed.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Copy 3 appealing poses in Maya", "High Priority", "Skills & Knowledge", 1.5),
                    make_task("Main work (morning & afternoon)", "High Priority", "Main Work", 6.5),
                    make_task("Dance 8-16 count combo", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("Breath support & chest-mix bridge", "Medium Priority", "Skills & Knowledge", 0.75),
                    make_task("Write 1 short entertainment idea", "Optional", "Skills & Knowledge", 0.25)
                ],
                "efficiency_note": ""
            },
            {
                "date": "22/12", "day": "Tue", "day_type": "Work Day",
                "high_priority": "Facial expression study (dissect another animator's file: head tilt, hands, eyes) + Main work.",
                "med_priority": "5km run + Sing 1-2 short choruses (bright twang).",
                "low_priority": "Claude (30m): Break down notes checklist / optimize Maya script.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Dissect another animator's file (face & hands)", "High Priority", "Skills & Knowledge", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("5km run", "Medium Priority", "Sports & Fitness", 0.5),
                    make_task("Sing short choruses (twang)", "Medium Priority", "Skills & Knowledge", 0.75),
                    make_task("Learn Claude for pipeline tasks", "Optional", "Skills & Knowledge", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "23/12", "day": "Wed", "day_type": "Work Day",
                "high_priority": "Facial expression study (4 asymmetric expressions in Maya) + Main work.",
                "med_priority": "Dance (45m: polish Mon combo) + High mixbelt practice.",
                "low_priority": "Save 4 expression screenshots to ref library.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Create 4 asymmetric expressions in Maya", "High Priority", "Skills & Knowledge", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Dance (polish Mon combo)", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("High mixbelt vocal practice", "Medium Priority", "Skills & Knowledge", 0.75),
                    make_task("Save screenshots to ref library", "Optional", "Skills & Knowledge", 0.25)
                ],
                "efficiency_note": ""
            },
            {
                "date": "24/12", "day": "Thu", "day_type": "Flexible Day",
                "high_priority": "Appealing poses (C-curve, S-curve) + Shortened main work.",
                "med_priority": "Early relaxing walk.",
                "low_priority": "Sing for fun / finish early for Christmas Eve.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Appealing poses (C-curve, S-curve)", "High Priority", "Skills & Knowledge", 1.5),
                    make_task("Main work (shortened)", "High Priority", "Main Work", 5.5),
                    make_task("Relaxing walk", "Medium Priority", "Sports & Fitness", 0.5),
                    make_task("Casual singing for Christmas Eve", "Optional", "Skills & Knowledge", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "25/12", "day": "Fri", "day_type": "Day Off",
                "high_priority": "FULL CHRISTMAS DAY OFF.",
                "med_priority": "Walk the dog / recharge.",
                "low_priority": "Vocal rest (warm water).",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Full rest for Christmas", "High Priority", "Sleep & Daily Life", 0.0)
                ],
                "efficiency_note": ""
            },
            {
                "date": "26/12", "day": "Sat", "day_type": "Work Day",
                "high_priority": "Dissect another animator's file (Graph Editor & timing offset face/eyes) + Main work.",
                "med_priority": "Dance (45m: film clip to check groove) + Breath review & 1 full song.",
                "low_priority": "Sketch 2 entertainment ideas for next week.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Dissect Graph Editor of another animator's file", "High Priority", "Skills & Knowledge", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.0),
                    make_task("Dance & film clip to check groove", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("Breath review & sing 1 full song", "Medium Priority", "Skills & Knowledge", 0.75),
                    make_task("Sketch 2 entertainment ideas", "Optional", "Skills & Knowledge", 0.5)
                ],
                "efficiency_note": ""
            }
        ],
        "Week 2 (Dec 27 - Dec 31, 2026)": [
            {
                "date": "27/12", "day": "Sun", "day_type": "Flexible Day",
                "high_priority": "Pick a 3-4s clip rich in entertainment ideas for the final week.",
                "med_priority": "Relaxing walk + light breath support practice.",
                "low_priority": "Organize expression ref folder.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Pick 3-4s clip for entertainment ideas", "High Priority", "Skills & Knowledge", 1.0),
                    make_task("Relaxing walk", "Medium Priority", "Sports & Fitness", 0.5),
                    make_task("Light breath support practice", "Medium Priority", "Skills & Knowledge", 0.5),
                    make_task("Organize expression ref folder", "Optional", "Skills & Knowledge", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "28/12", "day": "Mon", "day_type": "Work Day",
                "high_priority": "Appealing poses (key poses for 3s blocking, Rhythm & Straight vs Curve) + Main work.",
                "med_priority": "Dance (45m: speed up / new combo) + High mixbelt practice.",
                "low_priority": "Try A/B poses on a tricky note.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Key poses for 3s blocking (appealing poses)", "High Priority", "Skills & Knowledge", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Dance new combo", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("High mixbelt vocal practice", "Medium Priority", "Skills & Knowledge", 0.75),
                    make_task("Try A/B poses on 1 tricky note", "Optional", "Main Work", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "29/12", "day": "Tue", "day_type": "Work Day",
                "high_priority": "Facial expression & quick gesture + breakdowns for 3s blocking + Main work.",
                "med_priority": "5km run + Sing with backing track & record to review.",
                "low_priority": "Claude (30m): Brainstorm entertainment ideas & design prompts.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Breakdowns for 3s blocking + gestures", "High Priority", "Skills & Knowledge", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("5km run", "Medium Priority", "Sports & Fitness", 0.5),
                    make_task("Sing with backing track & review recording", "Medium Priority", "Skills & Knowledge", 0.75),
                    make_task("Claude brainstorm entertainment ideas", "Optional", "Skills & Knowledge", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "30/12", "day": "Wed", "day_type": "Work Day",
                "high_priority": "Push asymmetric facial acting + appealing pose & entertainment idea in 3s blocking + Main work.",
                "med_priority": "Dance (45m: clean poses) + Fix flat notes/breath from Tue recording.",
                "low_priority": "Claude (20m): Compile New Year checklist.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Asymmetric facial acting for 3s blocking", "High Priority", "Skills & Knowledge", 1.5),
                    make_task("Main work", "High Priority", "Main Work", 6.5),
                    make_task("Dance clean poses", "Medium Priority", "Sports & Fitness", 0.75),
                    make_task("Fix flat notes/breath from Tue", "Medium Priority", "Skills & Knowledge", 0.75),
                    make_task("Claude compile New Year checklist", "Optional", "Skills & Knowledge", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "31/12", "day": "Thu", "day_type": "Flexible Day",
                "high_priority": "Year-end playblast (compare with Dec 21 pose) + wrap up remaining tasks.",
                "med_priority": "Holiday off from afternoon.",
                "low_priority": "Relax & celebrate New Year's Eve.",
                "comment": "", "reflection": "", "transactions": [],
                "task_items": [
                    make_task("Year-end playblast comparison", "High Priority", "Skills & Knowledge", 1.0),
                    make_task("Wrap up year-end main work", "High Priority", "Main Work", 4.5),
                    make_task("Relax for New Year's Eve", "Optional", "Sleep & Daily Life", 0.0)
                ],
                "efficiency_note": ""
            }
        ]
    }
}

# --- LOAD / SAVE DATA (BACKWARD COMPATIBLE) ---
def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def ensure_schema(loaded):
    """Safely migrates older saved JSON files without losing data."""
    loaded.setdefault("monthly_goal", DEFAULT_DATA["monthly_goal"])
    loaded.setdefault("standard_work_hours", 6.5)
    loaded.setdefault("daily_expense_limit", 200000)
    loaded.setdefault("bg_url", "")
    loaded.setdefault("bg_opacity", 0.82)
    loaded.setdefault("months", copy.deepcopy(DEFAULT_MONTHS))
    loaded.setdefault("week_summaries", copy.deepcopy(DEFAULT_DATA["week_summaries"]))
    for m_name, m_info in loaded["months"].items():
        m_info.setdefault("skills_target", 30.0)
        m_info.setdefault("skills_actual", 0.0)
        m_info.setdefault("world_target", 10.0)
        m_info.setdefault("world_actual", 0.0)
        m_info.setdefault("exp_target", 10.0)
        m_info.setdefault("exp_actual", 0.0)
        m_info.setdefault("work_target", 100.0)
        m_info.setdefault("work_actual", 0.0)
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
            d.setdefault("task_items", [])
    return loaded

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if "months" not in loaded or "Month 12" not in loaded["months"] or "weeks" not in loaded:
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

data = st.session_state.data
today_str = datetime.now().strftime("%d/%m")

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

    # 4. POMODORO FOCUS TIMER
    st.divider()
    render_sidebar_pomodoro()
    if st.button("➕ Log +0.5h (1 Pomodoro) to Today", use_container_width=True):
        logged = False
        for w_name, days in data["weeks"].items():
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
            # Fallback: log to currently selected day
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

    # 6. BACKUP & RESTORE JSON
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
                    st.error("Invalid backup JSON structure (missing 'months' or 'weeks').")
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
# 0. YEAR 2026 COMMAND CENTER
# ==========================================
if st.session_state.view == "year":
    streak = calc_streak(data)
    head_c1, head_c2 = st.columns([3, 1])
    with head_c1:
        st.title("🗓️ 2026 Command Center")
        st.caption("Quantitative tracking across 4 pillars: Skills, World Knowledge, Expansion, Main Work.")
    with head_c2:
        st.metric("🔥 Current Streak", f"{streak} day{'s' if streak != 1 else ''}", help=f"Consecutive days ≥ {STREAK_THRESHOLD}% with no failed High Priority tasks.")

    render_heatmap(data, "GitHub-Style Discipline Heatmap (Dec 2026)")

    all_dec_weeks = list(data["weeks"].values())
    dec_eff = round(sum(calc_week_efficiency(w) for w in all_dec_weeks) / len(all_dec_weeks)) if all_dec_weeks else 0
    if "Month 12" in data["months"]:
        data["months"]["Month 12"]["efficiency"] = dec_eff
        dec_tags, _ = calc_week_tag_stats([d for w in all_dec_weeks for d in w], include_sleep=False)
        data["months"]["Month 12"]["skills_actual"] = round(dec_tags["Skills & Knowledge"], 1)
        data["months"]["Month 12"]["work_actual"] = round(dec_tags["Main Work"], 1)

    chart_df = pd.DataFrame([
        {"Month": m_name, "Efficiency (%)": m_info["efficiency"]}
        for m_name, m_info in data["months"].items()
    ])
    fig_year = px.bar(
        chart_df, x="Month", y="Efficiency (%)", text="Efficiency (%)",
        color="Efficiency (%)", color_continuous_scale=["#dc2626", "#eab308", "#16a34a"],
        range_y=[0, 105], title="Monthly Efficiency — 2026"
    )
    fig_year.update_traces(texttemplate='%{text}%', textposition='outside')
    fig_year.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_year, use_container_width=True)

    year_avg = round(sum(m["efficiency"] for m in data["months"].values()) / len(data["months"]))
    render_modern_bar("2026 Yearly Average Efficiency", year_avg)
    st.divider()

    month_names = list(data["months"].keys())
    for row_idx in range(0, len(month_names), 3):
        cols = st.columns(3)
        for col_idx in range(3):
            if row_idx + col_idx >= len(month_names):
                break
            m_name = month_names[row_idx + col_idx]
            m_info = data["months"][m_name]
            with cols[col_idx]:
                st.markdown(f"### {m_name}")
                render_modern_bar("Monthly Efficiency", m_info["efficiency"])

                # Mini quantitative KPI summary
                st.markdown(
                    f"<div class='kpi-card' style='font-size:0.83rem;'>"
                    f"🎨 Skills: <b>{m_info.get('skills_actual',0):.1f} / {m_info.get('skills_target',30):.0f}h</b> &nbsp;|&nbsp; "
                    f"🌍 World: <b>{m_info.get('world_actual',0):.1f} / {m_info.get('world_target',10):.0f}h</b><br>"
                    f"🚀 Exp: <b>{m_info.get('exp_actual',0):.1f} / {m_info.get('exp_target',10):.0f}h</b> &nbsp;|&nbsp; "
                    f"💼 Work: <b>{m_info.get('work_actual',0):.1f} / {m_info.get('work_target',100):.0f}h</b>"
                    f"</div>", unsafe_allow_html=True
                )

                with st.expander(f"✏️ Edit KPIs & Notes — {m_name}", expanded=(m_name == "Month 12")):
                    if m_name != "Month 12":
                        new_eff = st.slider("Self-rated efficiency (%):", 0, 100, int(m_info["efficiency"]), key=f"eff_{m_name}")
                    else:
                        new_eff = dec_eff
                        st.caption("*(December % auto-calculated from tracked weeks)*")

                    c1, c2 = st.columns(2)
                    sk_a = c1.number_input("Skills Actual (h)", value=float(m_info.get("skills_actual", 0.0)), step=0.5, key=f"ska_{m_name}")
                    sk_t = c2.number_input("Skills Target (h)", value=float(m_info.get("skills_target", 30.0)), step=1.0, key=f"skt_{m_name}")
                    wk_a = c1.number_input("World Actual (h)", value=float(m_info.get("world_actual", 0.0)), step=0.5, key=f"wka_{m_name}")
                    wk_t = c2.number_input("World Target (h)", value=float(m_info.get("world_target", 10.0)), step=1.0, key=f"wkt_{m_name}")
                    ex_a = c1.number_input("Expansion Actual (h)", value=float(m_info.get("exp_actual", 0.0)), step=0.5, key=f"exa_{m_name}")
                    ex_t = c2.number_input("Expansion Target (h)", value=float(m_info.get("exp_target", 10.0)), step=1.0, key=f"ext_{m_name}")
                    mw_a = c1.number_input("Work Actual (h)", value=float(m_info.get("work_actual", 0.0)), step=0.5, key=f"mwa_{m_name}")
                    mw_t = c2.number_input("Work Target (h)", value=float(m_info.get("work_target", 100.0)), step=1.0, key=f"mwt_{m_name}")

                    new_skills = st.text_area("Notes:", value=m_info.get("skills", ""), key=f"sk_{m_name}", height=55)

                    if st.button(f"💾 Save {m_name}", key=f"save_{m_name}", use_container_width=True):
                        m_info.update({
                            "efficiency": new_eff,
                            "skills_actual": sk_a, "skills_target": sk_t,
                            "world_actual": wk_a, "world_target": wk_t,
                            "exp_actual": ex_a, "exp_target": ex_t,
                            "work_actual": mw_a, "work_target": mw_t,
                            "skills": new_skills
                        })
                        save_data(data)
                        st.success(f"Saved {m_name}!")
                        st.rerun()

                if m_name == "Month 12":
                    if st.button("👉 Open December Command Center", key="open_dec", use_container_width=True, type="primary"):
                        st.session_state.view = "month"
                        st.rerun()

# ==========================================
# 1. MONTH VIEW (HEATMAP, TIME ELAPSED, VERDICT, FINANCE)
# ==========================================
elif st.session_state.view == "month":
    st.button("⬅️ Back to Year 2026", on_click=lambda: setattr(st.session_state, "view", "year"))

    streak = calc_streak(data)
    mc1, mc2 = st.columns([3, 1])
    with mc1:
        st.title("📅 December 2026 (Dec 20 – Dec 31)")
    with mc2:
        st.metric("🔥 Streak", f"{streak} day{'s' if streak != 1 else ''}")

    render_heatmap(data, "December Discipline Heatmap")

    # Monthly Efficiency + Time Elapsed Bar
    all_dec_weeks = list(data["weeks"].values())
    dec_eff = round(sum(calc_week_efficiency(w) for w in all_dec_weeks) / len(all_dec_weeks)) if all_dec_weeks else 0
    now = datetime.now()
    days_in_month = 31
    time_elapsed_pct = round((now.day / days_in_month) * 100) if now.month == 12 else 100
    is_behind = dec_eff < time_elapsed_pct

    render_modern_bar("Monthly Efficiency (December)", dec_eff, force_red=is_behind)
    render_modern_bar(f"Time Elapsed (Day {now.day}/{days_in_month})", time_elapsed_pct, force_red=is_behind)
    if is_behind:
        st.error(f"🚨 BEHIND PACE! Monthly efficiency ({dec_eff}%) is below time elapsed ({time_elapsed_pct}%). Gap: -{time_elapsed_pct - dec_eff}%.")

    with st.expander("✏️ Edit Monthly Goal"):
        new_goal = st.text_area("Monthly Goal:", value=data["monthly_goal"])
        if st.button("Save Goal"):
            data["monthly_goal"] = new_goal
            save_data(data)
            st.success("Saved!")
            st.rerun()

    # Weekly Comparison Table with Productive Hours & Verdict
    st.subheader("📊 Weekly Performance & Verdict")
    h_cols = st.columns([1.8, 1.3, 1.1, 1.0, 1.1, 1.1, 0.9, 1.7])
    headers = [
        "Week", "Efficiency", "Verdict", "Productive Hrs",
        "Skills", "Main Work", "Sports", "Comment"
    ]
    for c, h in zip(h_cols, headers):
        c.markdown(f'<div class="week-row-header">{h}</div>', unsafe_allow_html=True)

    for w_name, days in data["weeks"].items():
        w_eff = calc_week_efficiency(days)
        w_totals, w_pcts = calc_week_tag_stats(days, include_sleep=False)
        prod_hrs = round(sum(w_totals.values()), 1)
        w_sum = data["week_summaries"].setdefault(w_name, {"overview": "", "achieved": "", "comment": ""})

        st.markdown('<div class="normal-row-box">', unsafe_allow_html=True)
        cols = st.columns([1.8, 1.3, 1.1, 1.0, 1.1, 1.1, 0.9, 1.7])

        if cols[0].button(f"👉 {w_name}", key=f"m_open_{w_name}", use_container_width=True):
            st.session_state.selected_week = w_name
            st.session_state.view = "week"
            st.rerun()

        with cols[1]:
            render_modern_bar("", w_eff, compact=True)

        cols[2].markdown(get_weekly_verdict(w_eff), unsafe_allow_html=True)
        cols[3].markdown(f"<div class='wrapped-text'><b>{prod_hrs}h</b></div>", unsafe_allow_html=True)
        cols[4].markdown(f"<div class='wrapped-text'><b>{w_totals['Skills & Knowledge']:.1f}h</b><br>({w_pcts['Skills & Knowledge']}%)</div>", unsafe_allow_html=True)
        cols[5].markdown(f"<div class='wrapped-text'><b>{w_totals['Main Work']:.1f}h</b><br>({w_pcts['Main Work']}%)</div>", unsafe_allow_html=True)
        cols[6].markdown(f"<div class='wrapped-text'><b>{w_totals['Sports & Fitness']:.1f}h</b><br>({w_pcts['Sports & Fitness']}%)</div>", unsafe_allow_html=True)

        new_w_cmt = cols[7].text_area("Comment", value=w_sum.get("comment", ""), key=f"m_cmt_{w_name}", height=60, label_visibility="collapsed", placeholder="Week comment...")
        if new_w_cmt != w_sum.get("comment", ""):
            w_sum["comment"] = new_w_cmt
            save_data(data)

        st.markdown('</div>', unsafe_allow_html=True)

    # --- 5. MONTHLY INCOME & EXPENSES ---
    st.divider()
    st.subheader("💰 Monthly Income & Expenses Tracker")
    all_days = get_all_days_sorted(data)

    fin_c1, fin_c2, fin_c3, fin_c4 = st.columns([1.2, 1.2, 1.2, 1.3])
    total_inc = sum(calc_day_finance(d)[0] for _, _, d in all_days)
    total_exp = sum(calc_day_finance(d)[1] for _, _, d in all_days)
    net_sav = total_inc - total_exp

    fin_c1.metric("Total Income", f"{total_inc:,.0f} VND")
    fin_c2.metric("Total Expenses", f"{total_exp:,.0f} VND")
    fin_c3.metric("Net Savings", f"{net_sav:,.0f} VND")
    new_limit = fin_c4.number_input(
        "Daily Expense Limit (VND)", min_value=0, step=10000,
        value=int(data.get("daily_expense_limit", 200000))
    )
    if new_limit != int(data.get("daily_expense_limit", 200000)):
        data["daily_expense_limit"] = new_limit
        save_data(data)
        st.rerun()

    exp_dates, exp_vals, exp_colors, exp_hovers = [], [], [], []
    days_over = 0
    total_over = 0.0
    for _, _, d in all_days:
        _, d_exp, _ = calc_day_finance(d)
        over = max(0.0, d_exp - new_limit)
        if over > 0:
            days_over += 1
            total_over += over
            exp_colors.append("#ff1744")
        else:
            exp_colors.append("#22c55e")
        exp_dates.append(f"{d['day']} {d['date']}")
        exp_vals.append(d_exp)
        exp_hovers.append(f"Spent: {d_exp:,.0f} VND<br>Over limit: {over:,.0f} VND")

    if total_over > 0:
        st.error(f"🚨 OVER BUDGET ALERT: {days_over} day(s) exceeded limit | Total Over Budget: {total_over:,.0f} VND")

    fig_exp = go.Figure(data=[
        go.Bar(
            x=exp_dates, y=exp_vals,
            marker_color=exp_colors,
            hovertext=exp_hovers, hoverinfo="x+text",
            name="Daily Expenses"
        )
    ])
    fig_exp.add_hline(
        y=new_limit, line_dash="dash", line_color="#facc15",
        annotation_text=f"Daily Limit: {new_limit:,.0f} VND",
        annotation_position="top right", annotation_font_color="#facc15"
    )
    fig_exp.update_layout(
        title="Daily Expenses vs. Daily Limit (VND)",
        height=320, margin=dict(l=20, r=20, t=45, b=25),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(gridcolor="#334155"), xaxis=dict(tickfont=dict(color="#cbd5e1"))
    )
    st.plotly_chart(fig_exp, use_container_width=True)

# ==========================================
# 2. WEEK VIEW
# ==========================================
elif st.session_state.view == "week":
    w_name = st.session_state.selected_week
    if w_name not in data["weeks"]:
        w_name = list(data["weeks"].keys())[0]
        st.session_state.selected_week = w_name
    days = data["weeks"][w_name]
    w_sum = data["week_summaries"].setdefault(w_name, {"overview": "", "achieved": "", "comment": ""})

    st.button("⬅️ Back to Month View", on_click=lambda: setattr(st.session_state, "view", "month"))
    st.title(f"📆 {w_name}")

    include_sleep = st.toggle("Include 'Sleep & Daily Life' in Weekly Pie Chart", value=False)
    w_totals, _ = calc_week_tag_stats(days, include_sleep=include_sleep)
    week_eff = calc_week_efficiency(days)
    prod_hrs_total = round(sum(calc_week_tag_stats(days, include_sleep=False)[0].values()), 1)

    col_pie, col_stat = st.columns([1.3, 1])
    with col_pie:
        pie_df = pd.DataFrame([{"Category": k, "Hours": round(v, 2)} for k, v in w_totals.items()])
        fig_pie = px.pie(
            pie_df, values="Hours", names="Category", hole=0.45,
            color="Category",
            color_discrete_map={
                "Skills & Knowledge": "#38bdf8",
                "Main Work": "#f59e0b",
                "Sports & Fitness": "#22c55e",
                "Sleep & Daily Life": "#6366f1"
            },
            title="Weekly Productive Time Distribution" if not include_sleep else "Weekly 24h Distribution"
        )
        fig_pie.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_stat:
        st.markdown("#### Progress Overview")
        render_modern_bar(f"{w_name} Efficiency", week_eff)
        st.markdown(get_weekly_verdict(week_eff), unsafe_allow_html=True)
        st.caption("• **Work Day:** weight 1.0 | **Flexible Day:** weight 0.5 | **Day Off:** excluded.")
        if show_work_hours:
            st.metric("Total Productive Hours", f"{prod_hrs_total} hrs")

    with st.expander("📋 Week Overview, Achievements & Comment", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            new_overview = st.text_area("🎯 Weekly Focus:", value=w_sum["overview"], height=90, key=f"ov_{w_name}")
        with c2:
            new_achieved = st.text_area("🏆 Achievements:", value=w_sum["achieved"], height=90, key=f"ach_{w_name}")
        new_comment = st.text_area("💬 Comment / Notes:", value=w_sum["comment"], height=70, key=f"cmt_{w_name}")
        if st.button("💾 Save Week Summary"):
            w_sum.update({"overview": new_overview, "achieved": new_achieved, "comment": new_comment})
            save_data(data)
            st.success("Saved!")
            st.rerun()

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
        new_dt = cols[1].selectbox(
            "Day Type", DAY_TYPE_OPTIONS,
            index=DAY_TYPE_OPTIONS.index(cur_dt) if cur_dt in DAY_TYPE_OPTIONS else 0,
            key=f"w_dt_{w_name}_{i}", label_visibility="collapsed"
        )
        if new_dt != cur_dt:
            d["day_type"] = new_dt
            changed_any = True

        new_hp = cols[2].text_area("High Priority", value=d.get("high_priority", ""), key=f"w_hp_{w_name}_{i}", height=74, label_visibility="collapsed")
        new_mp = cols[3].text_area("Medium", value=d.get("med_priority", ""), key=f"w_mp_{w_name}_{i}", height=74, label_visibility="collapsed")
        new_lp = cols[4].text_area("Optional", value=d.get("low_priority", ""), key=f"w_lp_{w_name}_{i}", height=74, label_visibility="collapsed")
        new_cmt = cols[5].text_area("Comments", value=d.get("comment", ""), key=f"w_cmt_{w_name}_{i}", height=74, label_visibility="collapsed", placeholder="Daily comment...")

        if new_hp != d.get("high_priority", "") or new_mp != d.get("med_priority", "") or new_lp != d.get("low_priority", "") or new_cmt != d.get("comment", ""):
            d.update({"high_priority": new_hp, "med_priority": new_mp, "low_priority": new_lp, "comment": new_cmt})
            changed_any = True

        with cols[6]:
            st.markdown(
                f"<div class='wrapped-text'><b>{ev['logged_work_hours']:.1f}h / {ev['target_hours']:.1f}h</b><br>"
                f"<span style='color:#94a3b8;font-size:0.8rem;'>{ev['done_tasks']}/{ev['total_tasks']} done</span></div>",
                unsafe_allow_html=True
            )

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
# 3. DAY DETAIL VIEW (LIVE CLOCK -> TASKS -> CHART -> FINANCE)
# ==========================================
elif st.session_state.view == "day":
    w_name = st.session_state.selected_week
    if w_name not in data["weeks"]:
        w_name = list(data["weeks"].keys())[0]
        st.session_state.selected_week = w_name
    days = data["weeks"][w_name]
    if st.session_state.selected_day_idx >= len(days):
        st.session_state.selected_day_idx = 0
    day = days[st.session_state.selected_day_idx]

    st.button(f"⬅️ Back to {w_name}", on_click=lambda: setattr(st.session_state, "view", "week"))
    st.title(f"📝 Day Details: {day['day']} {day['date']}")

    ev = evaluate_day(day)
    work_left = max(0.0, ev["target_hours"] - ev["logged_work_hours"])

    # 3. LIVE URGENCY COUNTDOWN CLOCK
    render_live_urgency_clock(work_left, bedtime_hour=23, bedtime_min=0)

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
            st.metric("Productive Hours (Actual / Target)", f"{ev['logged_work_hours']:.2f}h / {ev['target_hours']:.1f}h")
    with dt_col3:
        st.metric("Tasks Completed", f"{ev['done_tasks']} / {ev['total_tasks']}")

    # Strict Penalty / Gate Display
    badge_html = '<span class="status-badge status-bad">FAILED (High Priority)</span>' if ev["failed_high"] else ""
    render_modern_bar("Daily Efficiency (High ×4 | Medium ×2 | Optional ×1)", ev["pct"], extra_badge=badge_html)
    if ev["gate_locked"]:
        st.warning(f"🔒 **Minimum Hour Gate Active:** Logged {ev['logged_work_hours']:.2f}h < {ev['target_hours']:.1f}h minimum. Efficiency is capped at **70%** (raw score: {ev['raw_pct']}%).")

    # Mandatory Self-Reflection when failed or below threshold
    if ev["failed_high"] or (ev["pct"] < 70 and day.get("day_type") != "Day Off"):
        st.markdown("#### ⚠️ Mandatory Self-Reflection")
        refl = st.text_area(
            "Why did today fall short / fail? Be honest and specific:",
            value=day.get("reflection", ""), key=f"refl_{day['date']}", height=70
        )
        if refl != day.get("reflection", ""):
            day["reflection"] = refl
            save_data(data)

    # 3. VISUAL PRIORITY: TASK CHECKLIST & SAVE BUTTON ABOVE CHART
    st.subheader("✅ Specific Task Checklist")
    task_df = pd.DataFrame(day.get("task_items", []))
    if task_df.empty:
        task_df = pd.DataFrame([make_task("New task", "High Priority", "Main Work", 1.0)])

    edited_tasks = st.data_editor(
        task_df,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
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
                "tag": str(row["tag"]) if str(row["tag"]) in TAG_OPTIONS else "Main Work",
                "hours": float(row["hours"]) if pd.notna(row["hours"]) else 0.0
            })
        day["task_items"] = cleaned
        save_data(data)
        st.success("Tasks, hours, and strict efficiency updated!")
        st.rerun()

    # 3. PRODUCTIVE HOURS CHART (SLEEP SEPARATED) WITH TARGET LINES
    st.divider()
    show_sleep_col = st.toggle("Show 'Sleep & Daily Life' column in chart", value=False)
    day_tag_totals = calc_day_hours_by_tag(day)
    chart_cats = TAG_OPTIONS if show_sleep_col else PRODUCTIVE_TAGS
    chart_vals = [day_tag_totals[k] for k in chart_cats]
    color_map = {
        "Skills & Knowledge": "#38bdf8",
        "Main Work": "#f59e0b",
        "Sports & Fitness": "#22c55e",
        "Sleep & Daily Life": "#6366f1"
    }

    fig_day = go.Figure()
    fig_day.add_trace(go.Bar(
        x=chart_cats, y=chart_vals,
        marker_color=[color_map[k] for k in chart_cats],
        text=[f"{v:.2f}h" for v in chart_vals], textposition="outside",
        name="Actual Hours"
    ))
    # Target horizontal markers for each productive category
    for cat in PRODUCTIVE_TAGS:
        if cat in chart_cats:
            t_val = DEFAULT_TARGETS[cat]
            fig_day.add_trace(go.Scatter(
                x=[cat], y=[t_val], mode="markers+text",
                marker=dict(symbol="line-ew", size=45, line=dict(width=3, color="#facc15")),
                text=[f"Target {t_val}h"], textposition="top center",
                textfont=dict(color="#facc15", size=11),
                showlegend=False, hoverinfo="text", hovertext=f"{cat} Target: {t_val}h"
            ))

    fig_day.update_layout(
        title=f"Productive Hours vs. Target — {day['day']} {day['date']} (Sleep & Daily Life: {day_tag_totals['Sleep & Daily Life']:.1f}h)",
        height=290, margin=dict(l=15, r=15, t=45, b=20),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(gridcolor="#334155")
    )
    st.plotly_chart(fig_day, use_container_width=True)

    # 5. DAILY INCOME & EXPENSES
    with st.expander("💰 Daily Income & Expenses", expanded=False):
        d_inc, d_exp, d_net = calc_day_finance(day)
        fc1, fc2, fc3 = st.columns(3)
        fc1.metric("Total Income", f"{d_inc:,.0f} VND")
        fc2.metric("Total Expenses", f"{d_exp:,.0f} VND")
        fc3.metric("Net Balance", f"{d_net:,.0f} VND")

        tx_df = pd.DataFrame(day.get("transactions", []))
        if tx_df.empty:
            tx_df = pd.DataFrame([{"type": "Expense", "category": "Food", "description": "", "amount": 0.0}])

        edited_tx = st.data_editor(
            tx_df, use_container_width=True, hide_index=True, num_rows="dynamic",
            column_config={
                "type": st.column_config.SelectboxColumn("Type", options=["Income", "Expense"], required=True),
                "category": st.column_config.TextColumn("Category"),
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
                cat = str(row["category"]).strip() if pd.notna(row["category"]) else ""
                if amt == 0 and not desc and not cat:
                    continue
                cleaned_tx.append({
                    "type": str(row["type"]) if str(row["type"]) in ["Income", "Expense"] else "Expense",
                    "category": cat, "description": desc, "amount": amt
                })
            day["transactions"] = cleaned_tx
            save_data(data)
            st.success("Transactions saved!")
            st.rerun()

    # Daily Direction & Notes (moved below chart)
    with st.expander("📌 Daily Direction & Comments (High / Medium / Optional)", expanded=False):
        new_high = st.text_area("🔴 High Priority:", value=day.get("high_priority", ""), height=60)
        new_med = st.text_area("🟡 Medium Priority:", value=day.get("med_priority", ""), height=60)
        new_low = st.text_area("🟢 Optional:", value=day.get("low_priority", ""), height=60)
        new_cmt = st.text_area("💬 Daily Comment:", value=day.get("comment", ""), height=60)
        new_note = st.text_area("Reflection / Notes:", value=day.get("efficiency_note", ""), height=60)
        if st.button("💾 Save Daily Notes"):
            day.update({
                "high_priority": new_high, "med_priority": new_med,
                "low_priority": new_low, "comment": new_cmt, "efficiency_note": new_note
            })
            save_data(data)
            st.success("Saved!")
            st.rerun()
