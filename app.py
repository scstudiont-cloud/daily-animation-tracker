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
