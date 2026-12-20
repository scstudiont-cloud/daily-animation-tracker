import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
import base64

# --- CẤU HÌNH TRANG ---
st.set_page_config(page_title="Animation & Life Tracker 2026", layout="wide", page_icon="🎯")

DATA_FILE = "tracker_data.json"
BG_FILE = "custom_bg.img"

TAG_OPTIONS = [
    "Cải thiện kĩ năng, hiểu biết",
    "Công việc chính",
    "Thể thao",
    "Giấc ngủ & Sinh hoạt khác"
]

PRIORITY_OPTIONS = ["Rất ưu tiên", "Ưu tiên vừa", "Có thể làm"]
PRIORITY_WEIGHTS = {"Rất ưu tiên": 4, "Ưu tiên vừa": 2, "Có thể làm": 1}

DAY_TYPE_OPTIONS = ["Ngày làm việc", "Ngày nghỉ", "Ngày linh hoạt"]

# --- HÀM ẢNH NỀN ---
def get_base64_bg(file_bytes):
    return base64.b64encode(file_bytes).decode()

def apply_background(bg_base64=None, bg_url=None, opacity=0.78):
    bg_css = ""
    if bg_base64:
        bg_css = f'background-image: linear-gradient(rgba(14, 17, 23, {opacity}), rgba(14, 17, 23, {opacity})), url("data:image/png;base64,{bg_base64}");'
    elif bg_url:
        bg_css = f'background-image: linear-gradient(rgba(14, 17, 23, {opacity}), rgba(14, 17, 23, {opacity})), url("{bg_url}");'

    if bg_css:
        st.markdown(f"""
        <style>
            .stApp {{
                {bg_css}
                background-size: cover;
                background-position: center;
                background-attachment: fixed;
            }}
        </style>
        """, unsafe_allow_html=True)

# --- CSS CHO THANH TIẾN ĐỘ & TIÊU ĐỀ ---
st.markdown("""
<style>
    .modern-bar-bg {
        background-color: #262730;
        border-radius: 999px;
        height: 15px;
        width: 100%;
        overflow: hidden;
        margin: 6px 0 12px 0;
    }
    .modern-bar-fill {
        height: 100%;
        border-radius: 999px;
        transition: width 0.4s ease;
    }
    .pct-badge {
        font-weight: 700;
        font-size: 0.95rem;
    }
    .goal-banner {
        background: rgba(30, 41, 59, 0.85);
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
</style>
""", unsafe_allow_html=True)

def render_modern_bar(label, pct):
    """0-50%: Đỏ | 50-89%: Vàng | 90-100%: Xanh lá."""
    if pct >= 90:
        color = "linear-gradient(90deg, #16a34a, #4ade80)"
    elif pct > 50:
        color = "linear-gradient(90deg, #ca8a04, #facc15)"
    else:
        color = "linear-gradient(90deg, #dc2626, #f87171)"
    st.markdown(f"""
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <span style="font-size:0.92rem; color:#e0e0e0;">{label}</span>
            <span class="pct-badge" style="color:#ffffff;">{pct}%</span>
        </div>
        <div class="modern-bar-bg">
            <div class="modern-bar-fill" style="width:{min(max(pct, 0), 100)}%; background:{color};"></div>
        </div>
    """, unsafe_allow_html=True)

# --- HÀM TÍNH TOÁN TRỌNG SỐ & GIỜ ---
def calc_day_efficiency(day):
    """
    Rất ưu tiên = 4, Ưu tiên vừa = 2, Có thể làm = 1.
    Tổng trọng số của tất cả task luôn chuẩn hóa về 100%.
    """
    items = day.get("task_items", [])
    if not items:
        return 0
    total_w = sum(PRIORITY_WEIGHTS.get(it.get("priority", "Có thể làm"), 1) for it in items)
    if total_w == 0:
        return 0
    done_w = sum(
        PRIORITY_WEIGHTS.get(it.get("priority", "Có thể làm"), 1)
        for it in items if it.get("done", False)
    )
    return round((done_w / total_w) * 100)

def calc_day_hours_by_tag(day):
    """Thống kê giờ của từng tag trong ngày; Giấc ngủ & Sinh hoạt khác = 24 - tổng các tag còn lại."""
    totals = {t: 0.0 for t in TAG_OPTIONS}
    for it in day.get("task_items", []):
        tag = it.get("tag", "Công việc chính")
        hrs = float(it.get("hours", 0.0))
        if tag in totals and tag != "Giấc ngủ & Sinh hoạt khác":
            totals[tag] += hrs
    used_other = totals["Cải thiện kĩ năng, hiểu biết"] + totals["Công việc chính"] + totals["Thể thao"]
    totals["Giấc ngủ & Sinh hoạt khác"] = round(max(24.0 - used_other, 0.0), 2)
    return totals

def calc_day_total_work_hours(day):
    """Tổng giờ làm của ngày = cộng dồn giờ từ tất cả các task."""
    return round(sum(float(it.get("hours", 0.0)) for it in day.get("task_items", [])), 2)

def calc_week_efficiency(days):
    """
    - Ngày nghỉ: không tính vào % tuần.
    - Ngày linh hoạt: trọng số 0.5 (1/2 ngày thường).
    - Ngày làm việc: trọng số 1.0.
    Tổng % tuần luôn chuẩn hóa về 100%.
    """
    total_w = 0.0
    weighted_sum = 0.0
    for d in days:
        dtype = d.get("day_type", "Ngày làm việc")
        if dtype == "Ngày nghỉ":
            continue
        w = 0.5 if dtype == "Ngày linh hoạt" else 1.0
        total_w += w
        weighted_sum += calc_day_efficiency(d) * w
    if total_w == 0:
        return 100
    return round(weighted_sum / total_w)

# --- DỮ LIỆU MẶC ĐỊNH ---
DEFAULT_MONTHS = {
    f"Tháng {m}": {
        "efficiency": 0,
        "skills": "",
        "world_knowledge": "",
        "expansion": "",
        "main_work": ""
    } for m in range(1, 13)
}

DEFAULT_MONTHS["Tháng 12"] = {
    "efficiency": 0,
    "skills": "Cải thiện vốn biểu cảm animation, Appealing pose, mổ xẻ file animator khác. Thanh nhạc: appoggio, twang, mixbelt cao.",
    "world_knowledge": "Duy trì đọc & cập nhật kiến thức thế giới.",
    "expansion": "Entertainment idea, ứng dụng Claude vào pipeline Maya/Python; giữ nhịp nhảy.",
    "main_work": "Ổn định 6-7 tiếng/ngày, áp dụng Thumbnail 3p & A/B pose khi nhận note."
}

def make_task(name, priority, tag, hours=0.0, done=False):
    return {"name": name, "priority": priority, "tag": tag, "hours": float(hours), "done": done}

DEFAULT_DATA = {
    "monthly_goal": "Cải thiện vốn biểu cảm animation, Appealing pose & Entertainment idea. Ngủ đủ 7.5 tiếng (23:00 - 06:30), giữ nhịp Nhảy/Chạy & Thanh nhạc (mixbelt).",
    "standard_work_hours": 6.5,
    "bg_url": "",
    "bg_opacity": 0.78,
    "months": DEFAULT_MONTHS,
    "week_summaries": {
        "Tuần 1 (20/12 - 26/12/2026)": {
            "overview": "Cải thiện vốn biểu cảm animation, Appealing pose cơ bản (đường cong, silhouette, bất đối xứng) và bắt đầu ghi chú Entertainment idea.",
            "achieved": "",
            "comment": ""
        },
        "Tuần 2 (27/12 - 31/12/2026)": {
            "overview": "Đẩy mạnh Appealing pose trong chuyển động (blocking 3s), kết hợp Entertainment idea và biểu cảm khuôn mặt có chiều sâu.",
            "achieved": "",
            "comment": ""
        }
    },
    "weeks": {
        "Tuần 1 (20/12 - 26/12/2026)": [
            {
                "date": "20/12", "day": "CN", "day_type": "Ngày linh hoạt",
                "high_priority": "Setup rig quen + gom ref vốn biểu cảm animation & appealing pose.",
                "med_priority": "Ghi 3 Entertainment idea nhanh, dọn workspace Maya.",
                "low_priority": "Chạy nhẹ / đi bộ + dắt cún, luyện hơi thả lỏng.",
                "task_items": [
                    make_task("Setup rig & gom ref biểu cảm", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.0),
                    make_task("Ghi 3 Entertainment idea nhanh", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.5),
                    make_task("Chạy nhẹ / đi bộ + dắt cún", "Có thể làm", "Thể thao", 0.75),
                    make_task("Luyện hơi thả lỏng", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "21/12", "day": "T2", "day_type": "Ngày làm việc",
                "high_priority": "Appealing pose (chép 3 pose: big shapes, line of action, silhouette) + Công việc chính.",
                "med_priority": "Nhảy (45p: 1 tổ hợp weight shift) + Luyện hơi & cầu nối chest-mix.",
                "low_priority": "Ghi chú 1 Entertainment idea ngắn trước khi ngủ.",
                "task_items": [
                    make_task("Chép 3 Appealing pose trên Maya", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                    make_task("Công việc chính (ca sáng & chiều)", "Rất ưu tiên", "Công việc chính", 6.5),
                    make_task("Nhảy 1 tổ hợp 8-16 nhịp", "Ưu tiên vừa", "Thể thao", 0.75),
                    make_task("Luyện hơi & cầu nối chest-mix", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.75),
                    make_task("Ghi 1 Entertainment idea ngắn", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.25)
                ],
                "efficiency_note": ""
            },
            {
                "date": "22/12", "day": "T3", "day_type": "Ngày làm việc",
                "high_priority": "Cải thiện vốn biểu cảm animation (mổ xẻ file animator khác: head tilt, tay, mắt) + Công việc chính.",
                "med_priority": "Chạy bộ 5km + Hát 1-2 đoạn điệp khúc ngắn (giữ twang).",
                "low_priority": "Claude (30p): Bóc checklist note / tối ưu script Maya.",
                "task_items": [
                    make_task("Mổ xẻ file animator khác (mặt & tay)", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                    make_task("Công việc chính", "Rất ưu tiên", "Công việc chính", 6.5),
                    make_task("Chạy bộ 5km", "Ưu tiên vừa", "Thể thao", 0.5),
                    make_task("Hát điệp khúc ngắn (twang)", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.75),
                    make_task("Học Claude hỗ trợ pipeline", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "23/12", "day": "T4", "day_type": "Ngày làm việc",
                "high_priority": "Cải thiện vốn biểu cảm animation (4 biểu cảm bất đối xứng trên Maya) + Công việc chính.",
                "med_priority": "Nhảy (45p: làm mượt tổ hợp T2) + Luyện mixbelt nốt cao.",
                "low_priority": "Lưu ảnh 4 biểu cảm vào thư viện ref riêng.",
                "task_items": [
                    make_task("Làm 4 biểu cảm bất đối xứng trên Maya", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                    make_task("Công việc chính", "Rất ưu tiên", "Công việc chính", 6.5),
                    make_task("Nhảy (làm mượt tổ hợp T2)", "Ưu tiên vừa", "Thể thao", 0.75),
                    make_task("Luyện mixbelt nốt cao", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.75),
                    make_task("Lưu screenshot thư viện ref", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.25)
                ],
                "efficiency_note": ""
            },
            {
                "date": "24/12", "day": "T5", "day_type": "Ngày linh hoạt",
                "high_priority": "Appealing pose (C-curve, S-curve) + Công việc chính rút gọn.",
                "med_priority": "Đi bộ thư giãn sớm.",
                "low_priority": "Hát vui vẻ / nghỉ sớm đón Noel.",
                "task_items": [
                    make_task("Appealing pose (C-curve, S-curve)", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                    make_task("Công việc chính rút gọn", "Rất ưu tiên", "Công việc chính", 5.5),
                    make_task("Đi bộ thư giãn", "Ưu tiên vừa", "Thể thao", 0.5),
                    make_task("Hát thư giãn đón Noel", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "25/12", "day": "T6", "day_type": "Ngày nghỉ",
                "high_priority": "NGHỈ NOEL TRỌN VẸN.",
                "med_priority": "Dắt cún dạo / nạp năng lượng.",
                "low_priority": "Nghỉ giọng (uống nước ấm).",
                "task_items": [
                    make_task("Nghỉ ngơi trọn vẹn dịp Noel", "Rất ưu tiên", "Giấc ngủ & Sinh hoạt khác", 0.0)
                ],
                "efficiency_note": ""
            },
            {
                "date": "26/12", "day": "T7", "day_type": "Ngày làm việc",
                "high_priority": "Mổ xẻ file animator khác (Graph Editor & timing offset mặt/mắt) + Công việc chính.",
                "med_priority": "Nhảy (45p: quay clip kiểm tra groove) + Ôn hơi & hát trọn 1 bài.",
                "low_priority": "Phác thảo 2 Entertainment idea cho tuần sau.",
                "task_items": [
                    make_task("Mổ xẻ Graph Editor file animator khác", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                    make_task("Công việc chính", "Rất ưu tiên", "Công việc chính", 6.0),
                    make_task("Nhảy & quay clip kiểm tra groove", "Ưu tiên vừa", "Thể thao", 0.75),
                    make_task("Ôn hơi & hát trọn 1 bài", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.75),
                    make_task("Phác thảo 2 Entertainment idea", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.5)
                ],
                "efficiency_note": ""
            }
        ],
        "Tuần 2 (27/12 - 31/12/2026)": [
            {
                "date": "27/12", "day": "CN", "day_type": "Ngày linh hoạt",
                "high_priority": "Chọn clip 3-4s giàu Entertainment idea cho tuần chốt năm.",
                "med_priority": "Đi bộ thư giãn + luyện nhẹ độ chắc của hơi.",
                "low_priority": "Sắp xếp lại thư mục ref biểu cảm.",
                "task_items": [
                    make_task("Chọn clip 3-4s giàu Entertainment idea", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.0),
                    make_task("Đi bộ thư giãn", "Ưu tiên vừa", "Thể thao", 0.5),
                    make_task("Luyện hơi nhẹ", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.5),
                    make_task("Sắp xếp thư mục ref biểu cảm", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "28/12", "day": "T2", "day_type": "Ngày làm việc",
                "high_priority": "Appealing pose (key pose cho blocking 3s, Rhythm & Straight vs Curve) + Công việc chính.",
                "med_priority": "Nhảy (45p: nâng tốc độ / tổ hợp mới) + Luyện mixbelt cao.",
                "low_priority": "Áp dụng A/B pose khi nhận note khó.",
                "task_items": [
                    make_task("Key pose blocking 3s (Appealing pose)", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                    make_task("Công việc chính", "Rất ưu tiên", "Công việc chính", 6.5),
                    make_task("Nhảy tổ hợp mới", "Ưu tiên vừa", "Thể thao", 0.75),
                    make_task("Luyện mixbelt cao", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.75),
                    make_task("Thử A/B pose cho 1 note khó", "Có thể làm", "Công việc chính", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "29/12", "day": "T3", "day_type": "Ngày làm việc",
                "high_priority": "Cải thiện vốn biểu cảm & gesture nhanh + thêm breakdown blocking 3s + Công việc chính.",
                "med_priority": "Chạy bộ 5km + Hát ghép nhạc nền, thu âm nghe lại.",
                "low_priority": "Claude (30p): Brainstorm Entertainment idea & prompt design.",
                "task_items": [
                    make_task("Breakdown blocking 3s + gesture", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                    make_task("Công việc chính", "Rất ưu tiên", "Công việc chính", 6.5),
                    make_task("Chạy bộ 5km", "Ưu tiên vừa", "Thể thao", 0.5),
                    make_task("Hát ghép nhạc nền & thu âm nghe lại", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.75),
                    make_task("Claude brainstorm Entertainment idea", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "30/12", "day": "T4", "day_type": "Ngày làm việc",
                "high_priority": "Đẩy facial bất đối xứng + Appealing pose & Entertainment idea vào blocking 3s + Công việc chính.",
                "med_priority": "Nhảy (45p: clean pose) + Sửa câu hụt hơi/chênh nốt từ T3.",
                "low_priority": "Claude (20p): Tổng hợp checklist năm mới.",
                "task_items": [
                    make_task("Facial bất đối xứng cho blocking 3s", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                    make_task("Công việc chính", "Rất ưu tiên", "Công việc chính", 6.5),
                    make_task("Nhảy luyện clean pose", "Ưu tiên vừa", "Thể thao", 0.75),
                    make_task("Sửa câu hụt hơi/chênh nốt", "Ưu tiên vừa", "Cải thiện kĩ năng, hiểu biết", 0.75),
                    make_task("Claude tổng hợp checklist năm mới", "Có thể làm", "Cải thiện kĩ năng, hiểu biết", 0.5)
                ],
                "efficiency_note": ""
            },
            {
                "date": "31/12", "day": "T5", "day_type": "Ngày linh hoạt",
                "high_priority": "Playblast chốt tháng (so sánh với pose ngày 21/12) + hoàn tất việc cuối năm.",
                "med_priority": "Nghỉ lễ từ chiều.",
                "low_priority": "Thư giãn, đón Giao thừa.",
                "task_items": [
                    make_task("Playblast chốt tháng 12", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.0),
                    make_task("Hoàn tất công việc cuối năm", "Rất ưu tiên", "Công việc chính", 4.5),
                    make_task("Thư giãn đón Giao thừa", "Có thể làm", "Giấc ngủ & Sinh hoạt khác", 0.0)
                ],
                "efficiency_note": ""
            }
        ]
    }
}

# --- HÀM ĐỌC / LƯU & ĐỒNG BỘ ---
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        loaded.setdefault("months", DEFAULT_MONTHS)
        loaded.setdefault("week_summaries", DEFAULT_DATA["week_summaries"])
        loaded.setdefault("bg_url", "")
        loaded.setdefault("bg_opacity", 0.78)
        for w_name, days in loaded.get("weeks", {}).items():
            for d in days:
                d.setdefault("day_type", "Ngày làm việc")
                d.setdefault("high_priority", "")
                d.setdefault("med_priority", "")
                d.setdefault("low_priority", "")
                if "task_items" not in d:
                    d["task_items"] = [
                        make_task("Hoàn thành đầu việc chính", "Rất ưu tiên", "Công việc chính", float(d.get("work_hours", 6.5))),
                        make_task("Cải thiện kĩ năng (Animation / Thanh nhạc)", "Rất ưu tiên", "Cải thiện kĩ năng, hiểu biết", 1.5),
                        make_task("Thể thao / Vận động", "Ưu tiên vừa", "Thể thao", 0.75)
                    ]
        return loaded
    return DEFAULT_DATA

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

if "data" not in st.session_state:
    st.session_state.data = load_data()
if "view" not in st.session_state:
    st.session_state.view = "year"
if "selected_week" not in st.session_state:
    st.session_state.selected_week = list(st.session_state.data["weeks"].keys())[0]
if "selected_day_idx" not in st.session_state:
    st.session_state.selected_day_idx = 0

data = st.session_state.data

# --- SIDEBAR: ĐIỀU KHIỂN & ẢNH NỀN ---
with st.sidebar:
    st.title("⚙️ Điều khiển")
    show_goal = st.toggle("Hiện mục tiêu tháng", value=True)
    show_work_hours = st.toggle("Hiện giờ làm việc", value=True)

    st.divider()
    st.subheader("🧭 Chuyển nhanh góc nhìn")
    if st.button("🗓️ Bảng Năm 2026", use_container_width=True):
        st.session_state.view = "year"
        st.rerun()
    if st.button("📅 Bảng Tháng 12 (Tuần)", use_container_width=True):
        st.session_state.view = "month"
        st.rerun()
    if st.button("📆 Bảng Tuần", use_container_width=True):
        st.session_state.view = "week"
        st.rerun()
    if st.button("📝 Chi tiết Ngày", use_container_width=True):
        st.session_state.view = "day"
        st.rerun()

    st.divider()
    st.subheader("🖼️ Ảnh nền trang làm việc")
    uploaded_bg = st.file_uploader("Tải ảnh nền (PNG/JPG)", type=["png", "jpg", "jpeg"])
    bg_url_input = st.text_input("Hoặc dán link ảnh nền:", value=data.get("bg_url", ""))
    bg_opacity = st.slider("Độ tối lớp phủ", 0.3, 0.95, float(data.get("bg_opacity", 0.78)), 0.05)

    if uploaded_bg is not None:
        with open(BG_FILE, "wb") as f:
            f.write(uploaded_bg.read())
        st.success("Đã cập nhật ảnh nền!")
    if bg_url_input != data.get("bg_url", "") or bg_opacity != data.get("bg_opacity", 0.78):
        data["bg_url"] = bg_url_input
        data["bg_opacity"] = bg_opacity
        save_data(data)

    if os.path.exists(BG_FILE) and st.button("🗑️ Xóa ảnh nền đã tải"):
        os.remove(BG_FILE)
        st.rerun()

if os.path.exists(BG_FILE):
    with open(BG_FILE, "rb") as f:
        apply_background(bg_base64=get_base64_bg(f.read()), opacity=data.get("bg_opacity", 0.78))
elif data.get("bg_url"):
    apply_background(bg_url=data.get("bg_url"), opacity=data.get("bg_opacity", 0.78))

# --- BANNER MỤC TIÊU THÁNG (TO, IN HOA, IN ĐẬM) ---
if show_goal and st.session_state.view != "year":
    st.markdown(f'<div class="goal-banner">🎯 MỤC TIÊU THÁNG: {data["monthly_goal"].upper()}</div>', unsafe_allow_html=True)

# ==========================================
# 0. GIAO DIỆN NĂM 2026
# ==========================================
if st.session_state.view == "year":
    st.title("🗓️ 2026")
    st.caption("Tổng kết hiệu quả từng tháng và 4 trụ cột: Kĩ năng, Kiến thức thế giới, Mở rộng, Công việc chính.")

    all_dec_weeks = list(data["weeks"].values())
    dec_eff = round(sum(calc_week_efficiency(w) for w in all_dec_weeks) / len(all_dec_weeks)) if all_dec_weeks else 0
    data["months"]["Tháng 12"]["efficiency"] = dec_eff

    chart_df = pd.DataFrame([
        {"Tháng": m_name, "Hiệu quả (%)": m_info["efficiency"]}
        for m_name, m_info in data["months"].items()
    ])
    fig_year = px.bar(
        chart_df, x="Tháng", y="Hiệu quả (%)", text="Hiệu quả (%)",
        color="Hiệu quả (%)", color_continuous_scale=["#dc2626", "#facc15", "#16a34a"],
        range_y=[0, 105], title="Biểu đồ hiệu quả từng tháng năm 2026"
    )
    fig_year.update_traces(texttemplate='%{text}%', textposition='outside')
    fig_year.update_layout(height=320, margin=dict(l=20, r=20, t=40, b=20), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_year, use_container_width=True)

    year_avg = round(sum(m["efficiency"] for m in data["months"].values()) / 12)
    render_modern_bar("Trung bình hiệu quả cả năm 2026", year_avg)

    st.divider()

    month_names = list(data["months"].keys())
    for row_idx in range(0, 12, 3):
        cols = st.columns(3)
        for col_idx in range(3):
            m_name = month_names[row_idx + col_idx]
            m_info = data["months"][m_name]
            with cols[col_idx]:
                st.markdown(f"### {m_name}")
                render_modern_bar("Hiệu quả tháng", m_info["efficiency"])

                with st.expander(f"✏️ Xem / Điền thông tin {m_name}", expanded=(m_name == "Tháng 12")):
                    if m_name != "Tháng 12":
                        new_eff = st.slider("Tự đánh giá % hiệu quả:", 0, 100, int(m_info["efficiency"]), key=f"eff_{m_name}")
                    else:
                        new_eff = dec_eff
                        st.caption("*(% Tháng 12 tự động tính từ các tuần thực tế)*")

                    new_skills = st.text_area("🎨 Kĩ năng (thanh nhạc, hội họa):", value=m_info["skills"], key=f"sk_{m_name}", height=70)
                    new_world = st.text_area("🌍 Kiến thức thế giới:", value=m_info["world_knowledge"], key=f"wk_{m_name}", height=70)
                    new_exp = st.text_area("🚀 Mở rộng:", value=m_info["expansion"], key=f"ex_{m_name}", height=70)
                    new_work = st.text_area("💼 Công việc chính:", value=m_info["main_work"], key=f"mw_{m_name}", height=70)

                    if st.button(f"💾 Lưu {m_name}", key=f"save_{m_name}", use_container_width=True):
                        m_info["efficiency"] = new_eff
                        m_info["skills"] = new_skills
                        m_info["world_knowledge"] = new_world
                        m_info["expansion"] = new_exp
                        m_info["main_work"] = new_work
                        save_data(data)
                        st.success(f"Đã lưu {m_name}!")
                        st.rerun()

                if m_name == "Tháng 12":
                    if st.button("👉 Mở lịch chi tiết Tháng 12", key="open_dec", use_container_width=True, type="primary"):
                        st.session_state.view = "month"
                        st.rerun()

# ==========================================
# 1. GIAO DIỆN THÁNG
# ==========================================
elif st.session_state.view == "month":
    st.button("⬅️ Quay lại Bảng Năm 2026", on_click=lambda: setattr(st.session_state, "view", "year"))
    st.title("📅 Lịch trình Tháng 12/2026 (20/12 – 31/12)")

    with st.expander("✏️ Cập nhật mục tiêu tháng"):
        new_goal = st.text_area("Mục tiêu tháng:", value=data["monthly_goal"])
        if st.button("Lưu cập nhật"):
            data["monthly_goal"] = new_goal
            save_data(data)
            st.success("Đã lưu!")
            st.rerun()

    month_rows = []
    for w_name, days in data["weeks"].items():
        total_work = sum(calc_day_total_work_hours(d) for d in days)
        avg_eff = calc_week_efficiency(days)
        row = {"Tuần": w_name, "Số ngày": len(days), "Hiệu quả TB": avg_eff}
        if show_work_hours:
            row["Tổng giờ các task"] = f"{total_work:.1f}h"
        month_rows.append(row)

    st.dataframe(
        pd.DataFrame(month_rows),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Hiệu quả TB": st.column_config.ProgressColumn("Hiệu quả TB", format="%d%%", min_value=0, max_value=100)
        }
    )

    st.subheader("Chọn một tuần để xem chi tiết:")
    cols = st.columns(len(data["weeks"]))
    for idx, w_name in enumerate(data["weeks"].keys()):
        if cols[idx].button(f"👉 Mở {w_name}", use_container_width=True):
            st.session_state.selected_week = w_name
            st.session_state.view = "week"
            st.rerun()

# ==========================================
# 2. GIAO DIỆN TUẦN
# ==========================================
elif st.session_state.view == "week":
    w_name = st.session_state.selected_week
    days = data["weeks"][w_name]
    w_sum = data["week_summaries"].setdefault(w_name, {"overview": "", "achieved": "", "comment": ""})

    st.button("⬅️ Quay lại Bảng Tháng", on_click=lambda: setattr(st.session_state, "view", "month"))
    st.title(f"📆 {w_name}")

    # --- BIỂU ĐỒ TRÒN PHÂN BỔ GIỜ CẢ TUẦN THEO 4 TAG ---
    week_tag_totals = {t: 0.0 for t in TAG_OPTIONS}
    for d in days:
        d_tags = calc_day_hours_by_tag(d)
        for t in TAG_OPTIONS:
            week_tag_totals[t] += d_tags[t]

    week_eff = calc_week_efficiency(days)
    total_week_task_hours = round(sum(calc_day_total_work_hours(d) for d in days), 1)

    col_pie, col_stat = st.columns([1.3, 1])
    with col_pie:
        pie_df = pd.DataFrame([
            {"Tiêu chí": k, "Số giờ": round(v, 2)}
            for k, v in week_tag_totals.items()
        ])
        fig_pie = px.pie(
            pie_df, values="Số giờ", names="Tiêu chí", hole=0.45,
            color="Tiêu chí",
            color_discrete_map={
                "Cải thiện kĩ năng, hiểu biết": "#38bdf8",
                "Công việc chính": "#f59e0b",
                "Thể thao": "#22c55e",
                "Giấc ngủ & Sinh hoạt khác": "#6366f1"
            },
            title=f"Phân bổ thời gian cả tuần (giờ)"
        )
        fig_pie.update_layout(height=280, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_stat:
        st.markdown("#### Tổng quan tiến độ")
        render_modern_bar(f"Hiệu quả {w_name} (tính theo loại ngày)", week_eff)
        st.caption("• **Ngày làm việc:** trọng số 1.0  |  **Ngày linh hoạt:** trọng số 0.5  |  **Ngày nghỉ:** không tính vào % tuần.")
        if show_work_hours:
            st.metric("Tổng giờ từ tất cả task trong tuần", f"{total_week_task_hours} tiếng")

    with st.expander("📋 Tổng quan công việc tuần, kết quả đạt được & Comment", expanded=False):
        c1, c2 = st.columns(2)
        with c1:
            new_overview = st.text_area("🎯 Nội dung công việc tuần:", value=w_sum["overview"], height=90, key=f"ov_{w_name}")
        with c2:
            new_achieved = st.text_area("🏆 Đạt được gì:", value=w_sum["achieved"], height=90, key=f"ach_{w_name}")
        new_comment = st.text_area("💬 Comment / Ghi chú thêm:", value=w_sum["comment"], height=70, key=f"cmt_{w_name}")

        if st.button("💾 Lưu tổng quan & comment tuần"):
            w_sum["overview"] = new_overview
            w_sum["achieved"] = new_achieved
            w_sum["comment"] = new_comment
            save_data(data)
            st.success("Đã lưu tổng quan tuần!")
            st.rerun()

    # --- BẢNG TUẦN (ĐÃ BỎ CỘT GIỜ LÀM VIỆC, THAY GIỜ NGỦ BẰNG LOẠI NGÀY) ---
    st.subheader("✏️ Bảng Tuần (Chỉnh sửa trực tiếp rồi bấm Lưu)")
    week_rows = []
    for d in days:
        week_rows.append({
            "Ngày": f"{d['day']} {d['date']}",
            "Loại ngày": d.get("day_type", "Ngày làm việc"),
            "Rất ưu tiên": d.get("high_priority", ""),
            "Ưu tiên vừa": d.get("med_priority", ""),
            "Có thể làm": d.get("low_priority", ""),
            "Hiệu quả": calc_day_efficiency(d)
        })

    edited_df = st.data_editor(
        pd.DataFrame(week_rows),
        use_container_width=True,
        hide_index=True,
        disabled=["Ngày", "Hiệu quả"],
        column_config={
            "Loại ngày": st.column_config.SelectboxColumn(
                "Loại ngày",
                options=DAY_TYPE_OPTIONS,
                required=True
            ),
            "Hiệu quả": st.column_config.ProgressColumn("Hiệu quả", format="%d%%", min_value=0, max_value=100)
        },
        key=f"editor_{w_name}"
    )

    if st.button("💾 Lưu chỉnh sửa bảng tuần", type="primary"):
        for idx, row in edited_df.iterrows():
            days[idx]["day_type"] = str(row["Loại ngày"])
            days[idx]["high_priority"] = str(row["Rất ưu tiên"])
            days[idx]["med_priority"] = str(row["Ưu tiên vừa"])
            days[idx]["low_priority"] = str(row["Có thể làm"])
        save_data(data)
        st.success("Đã lưu toàn bộ chỉnh sửa bảng tuần!")
        st.rerun()

    st.subheader("Chọn ngày để tích đầu việc cụ thể & xem biểu đồ giờ:")
    day_cols = st.columns(4)
    for i, d in enumerate(days):
        col = day_cols[i % 4]
        eff = calc_day_efficiency(d)
        dt = d.get("day_type", "Ngày làm việc")
        label = f"{d['day']} {d['date']} ({eff}%)" if dt != "Ngày nghỉ" else f"{d['day']} {d['date']} (Nghỉ)"
        if col.button(label, key=f"btn_day_{i}", use_container_width=True):
            st.session_state.selected_day_idx = i
            st.session_state.view = "day"
            st.rerun()

# ==========================================
# 3. GIAO DIỆN CHI TIẾT NGÀY
# ==========================================
elif st.session_state.view == "day":
    w_name = st.session_state.selected_week
    day = data["weeks"][w_name][st.session_state.selected_day_idx]

    st.button(f"⬅️ Quay lại {w_name}", on_click=lambda: setattr(st.session_state, "view", "week"))
    st.title(f"📝 Chi tiết ngày: {day['day']} {day['date']}")

    # Chọn loại ngày ngay trên đầu
    dt_col1, dt_col2 = st.columns([1.2, 2])
    with dt_col1:
        cur_dt = day.get("day_type", "Ngày làm việc")
        new_dt = st.selectbox("Loại ngày:", DAY_TYPE_OPTIONS, index=DAY_TYPE_OPTIONS.index(cur_dt) if cur_dt in DAY_TYPE_OPTIONS else 0)
        if new_dt != cur_dt:
            day["day_type"] = new_dt
            save_data(data)
            st.rerun()
    with dt_col2:
        day_total_hrs = calc_day_total_work_hours(day)
        day_eff = calc_day_efficiency(day)
        if show_work_hours:
            st.metric("Tổng giờ từ các task cộng lại", f"{day_total_hrs:.2f} tiếng")

    # --- BIỂU ĐỒ CỘT GIỜ SỬ DỤNG TRONG NGÀY THEO 4 TAG ---
    day_tag_totals = calc_day_hours_by_tag(day)
    bar_df = pd.DataFrame([
        {"Tiêu chí": k, "Số giờ": v}
        for k, v in day_tag_totals.items()
    ])
    fig_day = px.bar(
        bar_df, x="Tiêu chí", y="Số giờ", text="Số giờ", color="Tiêu chí",
        color_discrete_map={
            "Cải thiện kĩ năng, hiểu biết": "#38bdf8",
            "Công việc chính": "#f59e0b",
            "Thể thao": "#22c55e",
            "Giấc ngủ & Sinh hoạt khác": "#6366f1"
        },
        range_y=[0, 24],
        title=f"Phân bổ 24 giờ trong ngày {day['day']} {day['date']}"
    )
    fig_day.update_traces(texttemplate='%{text:.1f}h', textposition='outside')
    fig_day.update_layout(height=270, margin=dict(l=15, r=15, t=40, b=15), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=False)
    st.plotly_chart(fig_day, use_container_width=True)

    # Thanh % hiệu quả của ngày
    render_modern_bar("Hiệu quả ngày (Rất ưu tiên ×4 | Ưu tiên vừa ×2 | Có thể làm ×1)", day_eff)

    # --- KHUNG CO RÚT CHO 3 MỤC ĐỊNH HƯỚNG NGÀY ---
    with st.expander("📌 Định hướng ngày (Rất ưu tiên / Ưu tiên vừa / Có thể làm) — bấm để mở/thu gọn", expanded=False):
        new_high = st.text_area("🔴 Rất ưu tiên:", value=day.get("high_priority", ""), height=65)
        new_med = st.text_area("🟡 Ưu tiên vừa:", value=day.get("med_priority", ""), height=65)
        new_low = st.text_area("🟢 Có thể làm:", value=day.get("low_priority", ""), height=65)
        new_note = st.text_area("💬 Ghi chú hiệu quả / cảm nhận hôm nay:", value=day.get("efficiency_note", ""), height=65)
        if st.button("💾 Lưu định hướng & ghi chú ngày"):
            day["high_priority"] = new_high
            day["med_priority"] = new_med
            day["low_priority"] = new_low
            day["efficiency_note"] = new_note
            save_data(data)
            st.success("Đã lưu!")
            st.rerun()

    # --- BẢNG CHECKLIST ĐẦU VIỆC CỤ THỂ (TỰ ĐỘNG TÍNH GIỜ & %) ---
    st.subheader("✅ Danh sách đầu việc cụ thể")
    task_df = pd.DataFrame(day.get("task_items", []))
    if task_df.empty:
        task_df = pd.DataFrame([make_task("Đầu việc mới", "Rất ưu tiên", "Công việc chính", 1.0)])

    edited_tasks = st.data_editor(
        task_df,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        column_config={
            "done": st.column_config.CheckboxColumn("Xong", default=False),
            "name": st.column_config.TextColumn("Đầu việc cụ thể", required=True),
            "priority": st.column_config.SelectboxColumn("Mức ưu tiên", options=PRIORITY_OPTIONS, required=True),
            "tag": st.column_config.SelectboxColumn("Tag", options=TAG_OPTIONS, required=True),
            "hours": st.column_config.NumberColumn("Giờ làm", min_value=0.0, max_value=24.0, step=0.25, format="%.2f")
        },
        key=f"tasks_editor_{day['date']}"
    )

    if st.button("💾 Lưu & Tính lại giờ / % hiệu quả ngày", type="primary"):
        cleaned = []
        for _, row in edited_tasks.iterrows():
            name = str(row["name"]).strip()
            if not name:
                continue
            cleaned.append({
                "done": bool(row["done"]) if pd.notna(row["done"]) else False,
                "name": name,
                "priority": str(row["priority"]) if str(row["priority"]) in PRIORITY_OPTIONS else "Có thể làm",
                "tag": str(row["tag"]) if str(row["tag"]) in TAG_OPTIONS else "Công việc chính",
                "hours": float(row["hours"]) if pd.notna(row["hours"]) else 0.0
            })
        day["task_items"] = cleaned
        save_data(data)
        st.success("Đã cập nhật danh sách đầu việc, tổng giờ và % hiệu quả!")
        st.rerun()
