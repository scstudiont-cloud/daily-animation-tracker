import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
import base64
import copy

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

PRIORITY_OPTIONS = ["High Priority", "Medium Priority", "Optional"]
PRIORITY_WEIGHTS = {"High Priority": 4, "Medium Priority": 2, "Optional": 1}

DAY_TYPE_OPTIONS = ["Work Day", "Day Off", "Flexible Day"]

# --- BACKGROUND HELPERS ---
def get_base64_bg(file_bytes):
    return base64.b64encode(file_bytes).decode()

def apply_background(bg_base64=None, bg_url=None, opacity=0.78):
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

# --- CUSTOM CSS ---
st.markdown("""
<style>
    .modern-bar-bg {
        background-color: #262730;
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
    .pct-badge {
        font-weight: 700;
        font-size: 0.9rem;
    }
    .goal-banner {
        background: rgba(30, 41, 59, 0.88);
        border-left: 6px solid #38bdf8;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 18px;
        font-size: 1.25rem;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        color: #f8fafc;
        line-height: 1.45;
    }
    .week-row-header {
        font-weight: 700;
        font-size: 0.88rem;
        color: #94a3b8;
        text-transform: uppercase;
        border-bottom: 1px solid #334155;
        padding-bottom: 6px;
        margin-bottom: 8px;
    }
    .status-badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
        text-align: center;
        white-space: normal;
    }
    .status-bad { background: rgba(220, 38, 38, 0.25); color: #fca5a5; border: 1px solid #dc2626; }
    .status-ok { background: rgba(202, 138, 4, 0.25); color: #fde047; border: 1px solid #eab308; }
    .status-good { background: rgba(22, 163, 74, 0.25); color: #86efac; border: 1px solid #22c55e; }
    .rest-row-box {
        background: rgba(148, 163, 184, 0.14);
        border: 1px solid rgba(148, 163, 184, 0.35);
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    .normal-row-box {
        background: rgba(30, 41, 59, 0.45);
        border: 1px solid rgba(51, 65, 85, 0.6);
        border-radius: 10px;
        padding: 10px 12px;
        margin-bottom: 8px;
    }
    .wrapped-text {
        white-space: pre-wrap;
        word-wrap: break-word;
        font-size: 0.9rem;
        line-height: 1.4;
    }
</style>
""", unsafe_allow_html=True)

def get_bar_color(pct):
    """0-50%: Red | 51-89%: Yellow | 90-100%: Green."""
    if pct >= 90:
        return "linear-gradient(90deg, #16a34a, #4ade80)"
    elif pct > 50:
        return "linear-gradient(90deg, #ca8a04, #facc15)"
    else:
        return "linear-gradient(90deg, #dc2626, #f87171)"

def render_modern_bar(label, pct, compact=False):
    color = get_bar_color(pct)
    height = "11px" if compact else "14px"
    width = min(max(pct, 0), 100)
    label_html = f'<span style="font-size:0.88rem; color:#e0e0e0;">{label}</span>' if label else ""
    html = (
        f'<div style="display:flex; justify-content:space-between; align-items:center;">'
        f'{label_html}'
        f'<span class="pct-badge" style="color:#ffffff;">{pct}%</span>'
        f'</div>'
        f'<div class="modern-bar-bg" style="height:{height};">'
        f'<div class="modern-bar-fill" style="width:{width}%; background:{color};"></div>'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

def get_week_status_badge(pct):
    """0-50%: Incomplete | 51-80%: Decent | >80-100%: Excellent."""
    if pct > 80:
        return '<span class="status-badge status-good">Excellent</span>'
    elif pct > 50:
        return '<span class="status-badge status-ok">Decent</span>'
    else:
        return '<span class="status-badge status-bad">Incomplete</span>'

# --- WEIGHT & HOUR CALCULATIONS ---
def calc_day_efficiency(day):
    items = day.get("task_items", [])
    if not items:
        return 0
    total_w = sum(PRIORITY_WEIGHTS.get(it.get("priority", "Optional"), 1) for it in items)
    if total_w == 0:
        return 0
    done_w = sum(
        PRIORITY_WEIGHTS.get(it.get("priority", "Optional"), 1)
        for it in items if it.get("done", False)
    )
    return round((done_w / total_w) * 100)

def calc_day_hours_by_tag(day):
    totals = {t: 0.0 for t in TAG_OPTIONS}
    for it in day.get("task_items", []):
        tag = it.get("tag", "Main Work")
        hrs = float(it.get("hours", 0.0))
        if tag in totals and tag != "Sleep & Daily Life":
            totals[tag] += hrs
    used_other = totals["Skills & Knowledge"] + totals["Main Work"] + totals["Sports & Fitness"]
    totals["Sleep & Daily Life"] = round(max(24.0 - used_other, 0.0), 2)
    return totals

def calc_day_total_work_hours(day):
    return round(sum(float(it.get("hours", 0.0)) for it in day.get("task_items", [])), 2)

def calc_week_efficiency(days):
    total_w = 0.0
    weighted_sum = 0.0
    for d in days:
        dtype = d.get("day_type", "Work Day")
        if dtype == "Day Off":
            continue
        w = 0.5 if dtype == "Flexible Day" else 1.0
        total_w += w
        weighted_sum += calc_day_efficiency(d) * w
    if total_w == 0:
        return 100
    return round(weighted_sum / total_w)

def calc_week_tag_stats(days):
    totals = {t: 0.0 for t in TAG_OPTIONS}
    for d in days:
        d_tags = calc_day_hours_by_tag(d)
        for t in TAG_OPTIONS:
            totals[t] += d_tags[t]
    grand_total = sum(totals.values()) or 1.0
    pcts = {t: round((totals[t] / grand_total) * 100, 1) for t in TAG_OPTIONS}
    return totals, pcts

# --- DEFAULT DATA ---
DEFAULT_MONTHS = {
    f"Month {m}": {
        "efficiency": 0,
        "skills": "",
        "world_knowledge": "",
        "expansion": "",
        "main_work": ""
    } for m in range(1, 13)
}

DEFAULT_MONTHS["Month 12"] = {
    "efficiency": 0,
    "skills": "Improve animation facial expressions, appealing poses, study other animators' files. Vocals: appoggio, twang, high mixbelt.",
    "world_knowledge": "Keep reading and updating world knowledge.",
    "expansion": "Entertainment ideas, apply Claude to Maya/Python pipeline; keep dancing.",
    "main_work": "Maintain 6-7 hours/day, apply 3-min thumbnails & A/B poses when addressing notes."
}

def make_task(name, priority, tag, hours=0.0, done=False):
    return {"name": name, "priority": priority, "tag": tag, "hours": float(hours), "done": done}

DEFAULT_DATA = {
    "monthly_goal": "Improve animation facial expressions, appealing poses & entertainment ideas. Sleep 7.5 hours (23:00 - 06:30), keep up dance/running & vocal training (mixbelt).",
    "standard_work_hours": 6.5,
    "bg_url": "",
    "bg_opacity": 0.78,
    "months": DEFAULT_MONTHS,
    "week_summaries": {
        "Week 1 (Dec 20 - Dec 26, 2026)": {
            "overview": "Break the ice: Practice animation facial expressions, basic appealing poses (curves, silhouette, asymmetry), and start noting entertainment ideas.",
            "achieved": "",
            "comment": ""
        },
        "Week 2 (Dec 27 - Dec 31, 2026)": {
            "overview": "Year-end push: Appealing poses in motion (3s blocking), combining entertainment ideas with deeper facial acting.",
            "achieved": "",
            "comment": ""
        }
    },
    "weeks": {
        "Week 1 (Dec 20 - Dec 26, 2026)": [
            {
                "date": "20/12", "day": "Sun", "day_type": "Flexible Day",
                "high_priority": "Setup familiar rig + gather facial expression & appealing pose references.",
                "med_priority": "Jot down 3 quick entertainment ideas, clean up Maya workspace.",
                "low_priority": "Light jog / walk + walk the dog, gentle breathwork.",
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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
                "comment": "",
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

# --- LOAD / SAVE DATA (WITH AUTO-FIX FOR OLD VIETNAMESE KEYS) ---
def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            # If old Vietnamese schema is detected, reset cleanly to English schema
            if "months" not in loaded or "Month 12" not in loaded["months"] or "weeks" not in loaded or not loaded["weeks"]:
                fresh = copy.deepcopy(DEFAULT_DATA)
                save_data(fresh)
                return fresh
            if "Week 1 (Dec 20 - Dec 26, 2026)" not in loaded["weeks"]:
                fresh = copy.deepcopy(DEFAULT_DATA)
                save_data(fresh)
                return fresh
            loaded.setdefault("week_summaries", copy.deepcopy(DEFAULT_DATA["week_summaries"]))
            loaded.setdefault("bg_url", "")
            loaded.setdefault("bg_opacity", 0.78)
            for _, days in loaded.get("weeks", {}).items():
                for d in days:
                    d.setdefault("day_type", "Work Day")
                    d.setdefault("high_priority", "")
                    d.setdefault("med_priority", "")
                    d.setdefault("low_priority", "")
                    d.setdefault("comment", "")
                    if "task_items" not in d:
                        d["task_items"] = [
                            make_task("Main work", "High Priority", "Main Work", float(d.get("work_hours", 6.5))),
                            make_task("Skill improvement (Animation / Vocals)", "High Priority", "Skills & Knowledge", 1.5),
                            make_task("Sports / Exercise", "Medium Priority", "Sports & Fitness", 0.75)
                        ]
            return loaded
        except Exception:
            fresh = copy.deepcopy(DEFAULT_DATA)
            save_data(fresh)
            return fresh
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

# --- SIDEBAR ---
with st.sidebar:
    st.title("⚙️ Controls")
    show_goal = st.toggle("Show monthly goal", value=True)
    show_work_hours = st.toggle("Show work hours", value=True)

    st.divider()
    st.subheader("🧭 Quick Navigation")
    if st.button("🗓️ Year 2026", use_container_width=True):
        st.session_state.view = "year"
        st.rerun()
    if st.button("📅 December (Weeks)", use_container_width=True):
        st.session_state.view = "month"
        st.rerun()
    if st.button("📆 Week View", use_container_width=True):
        st.session_state.view = "week"
        st.rerun()
    if st.button("📝 Day View", use_container_width=True):
        st.session_state.view = "day"
        st.rerun()

    st.divider()
    st.subheader("🖼️ Page Background")
    uploaded_bg = st.file_uploader("Upload background image (PNG/JPG)", type=["png", "jpg", "jpeg"])
    bg_url_input = st.text_input("Or paste image URL:", value=data.get("bg_url", ""))
    bg_opacity = st.slider("Overlay darkness", 0.3, 0.95, float(data.get("bg_opacity", 0.78)), 0.05)

    if uploaded_bg is not None:
        with open(BG_FILE, "wb") as f:
            f.write(uploaded_bg.read())
        st.success("Background updated!")
    if bg_url_input != data.get("bg_url", "") or bg_opacity != data.get("bg_opacity", 0.78):
        data["bg_url"] = bg_url_input
        data["bg_opacity"] = bg_opacity
        save_data(data)

    if os.path.exists(BG_FILE) and st.button("🗑️ Remove uploaded background"):
        os.remove(BG_FILE)
        st.rerun()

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
        apply_background(bg_base64=get_base64_bg(f.read()), opacity=data.get("bg_opacity", 0.78))
elif data.get("bg_url"):
    apply_background(bg_url=data.get("bg_url"), opacity=data.get("bg_opacity", 0.78))

if show_goal and st.session_state.view != "year":
    st.markdown(f'<div class="goal-banner">🎯 MONTHLY GOAL: {data["monthly_goal"].upper()}</div>', unsafe_allow_html=True)

# ==========================================
# 0. YEAR 2026 VIEW
# ==========================================
if st.session_state.view == "year":
    st.title("🗓️ 2026")
    st.caption("Monthly efficiency summary and 4 core pillars: Skills, World Knowledge, Expansion, Main Work.")

    all_dec_weeks = list(data["weeks"].values())
    dec_eff = round(sum(calc_week_efficiency(w) for w in all_dec_weeks) / len(all_dec_weeks)) if all_dec_weeks else 0
    if "Month 12" in data["months"]:
        data["months"]["Month 12"]["efficiency"] = dec_eff

    chart_df = pd.DataFrame([
        {"Month": m_name, "Efficiency (%)": m_info["efficiency"]}
        for m_name, m_info in data["months"].items()
    ])
    fig_year = px.bar(
        chart_df, x="Month", y="Efficiency (%)", text="Efficiency (%)",
        color="Efficiency (%)", color_continuous_scale=["#dc2626", "#facc15", "#16a34a"],
        range_y=[0, 105], title="Monthly Efficiency Chart — 2026"
    )
    fig_year.update_traces(texttemplate='%{text}%', textposition='outside')
    fig_year.update_layout(height=320, margin=dict(l=20, r=20, t=40, b=20), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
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

                with st.expander(f"✏️ View / Edit {m_name}", expanded=(m_name == "Month 12")):
                    if m_name != "Month 12":
                        new_eff = st.slider("Self-rated efficiency (%):", 0, 100, int(m_info["efficiency"]), key=f"eff_{m_name}")
                    else:
                        new_eff = dec_eff
                        st.caption("*(December % is automatically calculated from tracked weeks)*")

                    new_skills = st.text_area("🎨 Skills (vocals, drawing):", value=m_info["skills"], key=f"sk_{m_name}", height=70)
                    new_world = st.text_area("🌍 World Knowledge:", value=m_info["world_knowledge"], key=f"wk_{m_name}", height=70)
                    new_exp = st.text_area("🚀 Expansion:", value=m_info["expansion"], key=f"ex_{m_name}", height=70)
                    new_work = st.text_area("💼 Main Work:", value=m_info["main_work"], key=f"mw_{m_name}", height=70)

                    if st.button(f"💾 Save {m_name}", key=f"save_{m_name}", use_container_width=True):
                        m_info["efficiency"] = new_eff
                        m_info["skills"] = new_skills
                        m_info["world_knowledge"] = new_world
                        m_info["expansion"] = new_exp
                        m_info["main_work"] = new_work
                        save_data(data)
                        st.success(f"Saved {m_name}!")
                        st.rerun()

                if m_name == "Month 12":
                    if st.button("👉 Open December Schedule", key="open_dec", use_container_width=True, type="primary"):
                        st.session_state.view = "month"
                        st.rerun()

# ==========================================
# 1. MONTH VIEW
# ==========================================
elif st.session_state.view == "month":
    st.button("⬅️ Back to Year 2026", on_click=lambda: setattr(st.session_state, "view", "year"))
    st.title("📅 December 2026 (Dec 20 – Dec 31)")

    with st.expander("✏️ Edit Monthly Goal"):
        new_goal = st.text_area("Monthly Goal:", value=data["monthly_goal"])
        if st.button("Save Goal"):
            data["monthly_goal"] = new_goal
            save_data(data)
            st.success("Saved!")
            st.rerun()

    h_cols = st.columns([1.8, 1.3, 1.2, 1.2, 1.2, 1.0, 1.3, 1.8])
    headers = [
        "Week", "Avg Efficiency", "Status",
        "Skills & Knowledge", "Main Work", "Sports & Fitness",
        "Sleep & Daily Life", "Week Comment"
    ]
    for c, h in zip(h_cols, headers):
        c.markdown(f'<div class="week-row-header">{h}</div>', unsafe_allow_html=True)

    for w_name, days in data["weeks"].items():
        w_eff = calc_week_efficiency(days)
        w_totals, w_pcts = calc_week_tag_stats(days)
        w_sum = data["week_summaries"].setdefault(w_name, {"overview": "", "achieved": "", "comment": ""})

        with st.container():
            st.markdown('<div class="normal-row-box">', unsafe_allow_html=True)
            cols = st.columns([1.8, 1.3, 1.2, 1.2, 1.2, 1.0, 1.3, 1.8])

            if cols[0].button(f"👉 {w_name}", key=f"m_open_{w_name}", use_container_width=True):
                st.session_state.selected_week = w_name
                st.session_state.view = "week"
                st.rerun()

            with cols[1]:
                render_modern_bar("", w_eff, compact=True)

            cols[2].markdown(get_week_status_badge(w_eff), unsafe_allow_html=True)

            cols[3].markdown(f"<div class='wrapped-text'><b>{w_totals['Skills & Knowledge']:.1f}h</b><br>({w_pcts['Skills & Knowledge']}%)</div>", unsafe_allow_html=True)
            cols[4].markdown(f"<div class='wrapped-text'><b>{w_totals['Main Work']:.1f}h</b><br>({w_pcts['Main Work']}%)</div>", unsafe_allow_html=True)
            cols[5].markdown(f"<div class='wrapped-text'><b>{w_totals['Sports & Fitness']:.1f}h</b><br>({w_pcts['Sports & Fitness']}%)</div>", unsafe_allow_html=True)
            cols[6].markdown(f"<div class='wrapped-text'><b>{w_totals['Sleep & Daily Life']:.1f}h</b><br>({w_pcts['Sleep & Daily Life']}%)</div>", unsafe_allow_html=True)

            new_w_cmt = cols[7].text_area("Comment", value=w_sum.get("comment", ""), key=f"m_cmt_{w_name}", height=68, label_visibility="collapsed", placeholder="Week comment...")
            if new_w_cmt != w_sum.get("comment", ""):
                w_sum["comment"] = new_w_cmt
                save_data(data)

            st.markdown('</div>', unsafe_allow_html=True)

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

    w_totals, _ = calc_week_tag_stats(days)
    week_eff = calc_week_efficiency(days)
    total_week_task_hours = round(sum(calc_day_total_work_hours(d) for d in days), 1)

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
            title="Weekly Time Distribution (hours)"
        )
        fig_pie.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_stat:
        st.markdown("#### Progress Overview")
        render_modern_bar(f"{w_name} Efficiency", week_eff)
        st.markdown(get_week_status_badge(week_eff), unsafe_allow_html=True)
        st.caption("• **Work Day:** weight 1.0 | **Flexible Day:** weight 0.5 | **Day Off:** excluded from weekly %.")
        if show_work_hours:
            st.metric("Total hours from all tasks", f"{total_week_task_hours} hrs")

    with st.expander("📋 Week Overview, Achievements & Comment", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            new_overview = st.text_area("🎯 Weekly Focus:", value=w_sum["overview"], height=90, key=f"ov_{w_name}")
        with c2:
            new_achieved = st.text_area("🏆 Achievements:", value=w_sum["achieved"], height=90, key=f"ach_{w_name}")
        new_comment = st.text_area("💬 Comment / Notes:", value=w_sum["comment"], height=70, key=f"cmt_{w_name}")
        if st.button("💾 Save Week Summary & Comment"):
            w_sum["overview"] = new_overview
            w_sum["achieved"] = new_achieved
            w_sum["comment"] = new_comment
            save_data(data)
            st.success("Week summary saved!")
            st.rerun()

    st.subheader("✏️ Weekly Table (Click any Day button to open details; long text wraps automatically)")

    w_headers = st.columns([1.0, 1.3, 1.9, 1.6, 1.5, 1.6, 1.2])
    for c, h in zip(w_headers, ["Day", "Day Type", "High Priority", "Medium Priority", "Optional", "Comments", "Efficiency"]):
        c.markdown(f'<div class="week-row-header">{h}</div>', unsafe_allow_html=True)

    changed_any = False
    for i, d in enumerate(days):
        is_rest = (d.get("day_type", "Work Day") == "Day Off")
        box_cls = "rest-row-box" if is_rest else "normal-row-box"
        eff = calc_day_efficiency(d)

        st.markdown(f'<div class="{box_cls}">', unsafe_allow_html=True)
        cols = st.columns([1.0, 1.3, 1.9, 1.6, 1.5, 1.6, 1.2])

        if cols[0].button(f"{d['day']}\n{d['date']}", key=f"w_day_btn_{w_name}_{i}", use_container_width=True):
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

        new_hp = cols[2].text_area("High Priority", value=d.get("high_priority", ""), key=f"w_hp_{w_name}_{i}", height=78, label_visibility="collapsed")
        new_mp = cols[3].text_area("Medium Priority", value=d.get("med_priority", ""), key=f"w_mp_{w_name}_{i}", height=78, label_visibility="collapsed")
        new_lp = cols[4].text_area("Optional", value=d.get("low_priority", ""), key=f"w_lp_{w_name}_{i}", height=78, label_visibility="collapsed")
        new_cmt = cols[5].text_area("Comments", value=d.get("comment", ""), key=f"w_cmt_{w_name}_{i}", height=78, label_visibility="collapsed", placeholder="Daily comment...")

        if new_hp != d.get("high_priority", "") or new_mp != d.get("med_priority", "") or new_lp != d.get("low_priority", "") or new_cmt != d.get("comment", ""):
            d["high_priority"] = new_hp
            d["med_priority"] = new_mp
            d["low_priority"] = new_lp
            d["comment"] = new_cmt
            changed_any = True

        with cols[6]:
            if is_rest:
                st.markdown('<span class="status-badge" style="background:#334155;color:#cbd5e1;">Day Off</span>', unsafe_allow_html=True)
                st.caption(f"Tasks: {eff}%")
            else:
                render_modern_bar("", eff, compact=True)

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
    if w_name not in data["weeks"]:
        w_name = list(data["weeks"].keys())[0]
        st.session_state.selected_week = w_name
    days = data["weeks"][w_name]
    if st.session_state.selected_day_idx >= len(days):
        st.session_state.selected_day_idx = 0
    day = days[st.session_state.selected_day_idx]

    st.button(f"⬅️ Back to {w_name}", on_click=lambda: setattr(st.session_state, "view", "week"))
    st.title(f"📝 Day Details: {day['day']} {day['date']}")

    dt_col1, dt_col2 = st.columns([1.2, 2])
    with dt_col1:
        cur_dt = day.get("day_type", "Work Day")
        new_dt = st.selectbox("Day Type:", DAY_TYPE_OPTIONS, index=DAY_TYPE_OPTIONS.index(cur_dt) if cur_dt in DAY_TYPE_OPTIONS else 0)
        if new_dt != cur_dt:
            day["day_type"] = new_dt
            save_data(data)
            st.rerun()
    with dt_col2:
        day_total_hrs = calc_day_total_work_hours(day)
        day_eff = calc_day_efficiency(day)
        if show_work_hours:
            st.metric("Total hours from all tasks", f"{day_total_hrs:.2f} hrs")

    day_tag_totals = calc_day_hours_by_tag(day)
    bar_df = pd.DataFrame([{"Category": k, "Hours": v} for k, v in day_tag_totals.items()])
    fig_day = px.bar(
        bar_df, x="Category", y="Hours", text="Hours", color="Category",
        color_discrete_map={
            "Skills & Knowledge": "#38bdf8",
            "Main Work": "#f59e0b",
            "Sports & Fitness": "#22c55e",
            "Sleep & Daily Life": "#6366f1"
        },
        range_y=[0, 24],
        title=f"24-Hour Distribution — {day['day']} {day['date']}"
    )
    fig_day.update_traces(texttemplate='%{text:.1f}h', textposition='outside')
    fig_day.update_layout(height=270, margin=dict(l=15, r=15, t=40, b=15), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
    st.plotly_chart(fig_day, use_container_width=True)

    render_modern_bar("Daily Efficiency (High ×4 | Medium ×2 | Optional ×1)", day_eff)

    with st.expander("📌 Daily Direction & Comments (High / Medium / Optional) — click to expand/collapse", expanded=False):
        new_high = st.text_area("🔴 High Priority:", value=day.get("high_priority", ""), height=65)
        new_med = st.text_area("🟡 Medium Priority:", value=day.get("med_priority", ""), height=65)
        new_low = st.text_area("🟢 Optional:", value=day.get("low_priority", ""), height=65)
        new_cmt = st.text_area("💬 Daily Comment:", value=day.get("comment", ""), height=65)
        new_note = st.text_area("Reflection / Notes:", value=day.get("efficiency_note", ""), height=65)
        if st.button("💾 Save Daily Notes"):
            day["high_priority"] = new_high
            day["med_priority"] = new_med
            day["low_priority"] = new_low
            day["comment"] = new_cmt
            day["efficiency_note"] = new_note
            save_data(data)
            st.success("Saved!")
            st.rerun()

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
        st.success("Updated tasks, total hours, and daily efficiency!")
        st.rerun()
