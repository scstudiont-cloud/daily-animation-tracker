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

# --- HÀM ĐỌC / LƯU ẢNH NỀN ---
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

# --- CSS CHO THANH TIẾN ĐỘ HIỆN ĐẠI ---
st.markdown("""
<style>
    .modern-bar-bg {
        background-color: #262730;
        border-radius: 999px;
        height: 14px;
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
</style>
""", unsafe_allow_html=True)

def render_modern_bar(label, pct):
    if pct >= 80:
        color = "linear-gradient(90deg, #00c853, #69f0ae)"
    elif pct >= 50:
        color = "linear-gradient(90deg, #2979ff, #40c4ff)"
    elif pct >= 25:
        color = "linear-gradient(90deg, #ff9100, #ffd740)"
    else:
        color = "linear-gradient(90deg, #ff1744, #ff5252)"
    st.markdown(f"""
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <span style="font-size:0.92rem; color:#e0e0e0;">{label}</span>
            <span class="pct-badge" style="color:#ffffff;">{pct}%</span>
        </div>
        <div class="modern-bar-bg">
            <div class="modern-bar-fill" style="width:{pct}%; background:{color};"></div>
        </div>
    """, unsafe_allow_html=True)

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
                "date": "20/12", "day": "CN", "type": "Chuẩn bị",
                "work_time_range": "Nghỉ", "work_hours": 0.0,
                "high_priority": "Setup rig quen + gom ref vốn biểu cảm animation & appealing pose.",
                "med_priority": "Ghi 3 Entertainment idea nhanh, dọn workspace Maya.",
                "low_priority": "Chạy nhẹ / đi bộ + dắt cún, luyện hơi thả lỏng.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "21/12", "day": "T2", "type": "Làm việc",
                "work_time_range": "08:45-12:00 & 13:30-16:45", "work_hours": 6.5,
                "high_priority": "Appealing pose (chép 3 pose: big shapes, line of action, silhouette) + Công việc chính.",
                "med_priority": "Nhảy (45p: 1 tổ hợp weight shift) + Luyện hơi & cầu nối chest-mix.",
                "low_priority": "Ghi chú 1 Entertainment idea ngắn trước khi ngủ.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "22/12", "day": "T3", "type": "Làm việc",
                "work_time_range": "08:45-12:00 & 13:30-16:45", "work_hours": 6.5,
                "high_priority": "Cải thiện vốn biểu cảm animation (mổ xẻ file animator khác: head tilt, tay, mắt) + Công việc chính.",
                "med_priority": "Chạy bộ 5km + Hát 1-2 đoạn điệp khúc ngắn (giữ twang).",
                "low_priority": "Claude (30p): Bóc checklist note / tối ưu script Maya.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "23/12", "day": "T4", "type": "Làm việc",
                "work_time_range": "08:45-12:00 & 13:30-16:45", "work_hours": 6.5,
                "high_priority": "Cải thiện vốn biểu cảm animation (4 biểu cảm bất đối xứng trên Maya) + Công việc chính.",
                "med_priority": "Nhảy (45p: làm mượt tổ hợp T2) + Luyện mixbelt nốt cao.",
                "low_priority": "Lưu ảnh 4 biểu cảm vào thư viện ref riêng.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "24/12", "day": "T5", "type": "Đêm Noel",
                "work_time_range": "08:45-12:00 & 13:30-15:30", "work_hours": 5.5,
                "high_priority": "Appealing pose (C-curve, S-curve) + Công việc chính rút gọn.",
                "med_priority": "Đi bộ thư giãn sớm.",
                "low_priority": "Hát vui vẻ / nghỉ sớm đón Noel.",
                "sleep": "Linh hoạt",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False},
                "efficiency_note": ""
            },
            {
                "date": "25/12", "day": "T6", "type": "Nghỉ Noel",
                "work_time_range": "Nghỉ", "work_hours": 0.0,
                "high_priority": "NGHỈ NOEL TRỌN VẸN.",
                "med_priority": "Dắt cún dạo / nạp năng lượng.",
                "low_priority": "Nghỉ giọng (uống nước ấm).",
                "sleep": "Linh hoạt",
                "tasks": {"Nghỉ ngơi trọn vẹn": False},
                "efficiency_note": ""
            },
            {
                "date": "26/12", "day": "T7", "type": "Làm việc",
                "work_time_range": "09:00-12:00 & 13:30-16:30", "work_hours": 6.0,
                "high_priority": "Mổ xẻ file animator khác (Graph Editor & timing offset mặt/mắt) + Công việc chính.",
                "med_priority": "Nhảy (45p: quay clip kiểm tra groove) + Ôn hơi & hát trọn 1 bài.",
                "low_priority": "Phác thảo 2 Entertainment idea cho tuần sau.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            }
        ],
        "Tuần 2 (27/12 - 31/12/2026)": [
            {
                "date": "27/12", "day": "CN", "type": "Nghỉ / Ôn",
                "work_time_range": "Nghỉ", "work_hours": 0.0,
                "high_priority": "Chọn clip 3-4s giàu Entertainment idea cho tuần chốt năm.",
                "med_priority": "Đi bộ thư giãn + luyện nhẹ độ chắc của hơi.",
                "low_priority": "Sắp xếp lại thư mục ref biểu cảm.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "28/12", "day": "T2", "type": "Làm việc",
                "work_time_range": "08:45-12:00 & 13:30-16:45", "work_hours": 6.5,
                "high_priority": "Appealing pose (key pose cho blocking 3s, Rhythm & Straight vs Curve) + Công việc chính.",
                "med_priority": "Nhảy (45p: nâng tốc độ / tổ hợp mới) + Luyện mixbelt cao.",
                "low_priority": "Áp dụng A/B pose khi nhận note khó.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "29/12", "day": "T3", "type": "Làm việc",
                "work_time_range": "08:45-12:00 & 13:30-16:45", "work_hours": 6.5,
                "high_priority": "Cải thiện vốn biểu cảm & gesture nhanh + thêm breakdown blocking 3s + Công việc chính.",
                "med_priority": "Chạy bộ 5km + Hát ghép nhạc nền, thu âm nghe lại.",
                "low_priority": "Claude (30p): Brainstorm Entertainment idea & prompt design.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "30/12", "day": "T4", "type": "Làm việc",
                "work_time_range": "08:45-12:00 & 13:30-16:45", "work_hours": 6.5,
                "high_priority": "Đẩy facial bất đối xứng + Appealing pose & Entertainment idea vào blocking 3s + Công việc chính.",
                "med_priority": "Nhảy (45p: clean pose) + Sửa câu hụt hơi/chênh nốt từ T3.",
                "low_priority": "Claude (20p): Tổng hợp checklist năm mới.",
                "sleep": "23:00",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False, "Có thể làm": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "31/12", "day": "T5", "type": "Giao thừa",
                "work_time_range": "08:45-13:00", "work_hours": 4.5,
                "high_priority": "Playblast chốt tháng (so sánh với pose ngày 21/12) + hoàn tất việc cuối năm.",
                "med_priority": "Nghỉ lễ từ chiều.",
                "low_priority": "Thư giãn, đón Giao thừa.",
                "sleep": "Tự do",
                "tasks": {"Rất ưu tiên": False, "Ưu tiên vừa": False},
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
        if "months" not in loaded:
            loaded["months"] = DEFAULT_MONTHS
        if "week_summaries" not in loaded:
            loaded["week_summaries"] = DEFAULT_DATA["week_summaries"]
        if "bg_url" not in loaded:
            loaded["bg_url"] = ""
        if "bg_opacity" not in loaded:
            loaded["bg_opacity"] = 0.78
        # Đảm bảo mỗi ngày có đủ key mới
        for w_name, days in loaded.get("weeks", {}).items():
            for d in days:
                d.setdefault("work_time_range", "08:45-12:00 & 13:30-16:45")
                d.setdefault("high_priority", d.get("morning", ""))
                d.setdefault("med_priority", d.get("fitness", ""))
                d.setdefault("low_priority", d.get("claude", ""))
        return loaded
    return DEFAULT_DATA

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def calc_efficiency(tasks_dict):
    if not tasks_dict:
        return 0
    done = sum(1 for v in tasks_dict.values() if v)
    return round((done / len(tasks_dict)) * 100)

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
    show_work_hours = st.toggle("Hiện giờ làm việc mỗi ngày", value=True)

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
    bg_opacity = st.slider("Độ tối lớp phủ (dễ đọc chữ)", 0.3, 0.95, float(data.get("bg_opacity", 0.78)), 0.05)

    if uploaded_bg is not None:
        raw_bytes = uploaded_bg.read()
        with open(BG_FILE, "wb") as f:
            f.write(raw_bytes)
        st.success("Đã cập nhật ảnh nền!")
    if bg_url_input != data.get("bg_url", "") or bg_opacity != data.get("bg_opacity", 0.78):
        data["bg_url"] = bg_url_input
        data["bg_opacity"] = bg_opacity
        save_data(data)

    if os.path.exists(BG_FILE) and st.button("🗑️ Xóa ảnh nền đã tải"):
        os.remove(BG_FILE)
        st.rerun()

# Áp dụng ảnh nền
if os.path.exists(BG_FILE):
    with open(BG_FILE, "rb") as f:
        apply_background(bg_base64=get_base64_bg(f.read()), opacity=data.get("bg_opacity", 0.78))
elif data.get("bg_url"):
    apply_background(bg_url=data.get("bg_url"), opacity=data.get("bg_opacity", 0.78))

# --- HIỂN THỊ MỤC TIÊU THÁNG ---
if show_goal and st.session_state.view != "year":
    st.info(f"🎯 **Mục tiêu Tháng 12:** {data['monthly_goal']}")

# ==========================================
# 0. GIAO DIỆN NĂM 2026 (BIỂU ĐỒ CỘT)
# ==========================================
if st.session_state.view == "year":
    st.title("🗓️ 2026")
    st.caption("Tổng kết hiệu quả từng tháng và 4 trụ cột: Kĩ năng, Kiến thức thế giới, Mở rộng, Công việc chính.")

    all_dec_days = [d for days in data["weeks"].values() for d in days]
    dec_eff = round(sum(calc_efficiency(d["tasks"]) for d in all_dec_days) / len(all_dec_days)) if all_dec_days else 0
    data["months"]["Tháng 12"]["efficiency"] = dec_eff

    # Biểu đồ cột cho 12 tháng nằm ở trên cùng
    chart_df = pd.DataFrame([
        {"Tháng": m_name, "Hiệu quả (%)": m_info["efficiency"]}
        for m_name, m_info in data["months"].items()
    ])
    fig_year = px.bar(
        chart_df, x="Tháng", y="Hiệu quả (%)", text="Hiệu quả (%)",
        color="Hiệu quả (%)", color_continuous_scale="Tealgrn",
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
                        st.caption("*(% Tháng 12 tự động tính từ các ngày bạn tích chọn)*")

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
# 1. GIAO DIỆN THÁNG (CÁC TUẦN)
# ==========================================
elif st.session_state.view == "month":
    st.button("⬅️ Quay lại Bảng Năm 2026", on_click=lambda: setattr(st.session_state, "view", "year"))
    st.title("📅 Lịch trình Tháng 12/2026 (20/12 – 31/12)")

    with st.expander("✏️ Nhập khối lượng công việc / Cập nhật mục tiêu tháng"):
        new_goal = st.text_area("Mục tiêu tháng:", value=data["monthly_goal"])
        new_std_hours = st.number_input("Giờ làm việc tiêu chuẩn mỗi ngày:", min_value=0.0, max_value=14.0, value=float(data["standard_work_hours"]), step=0.5)
        if st.button("Lưu cập nhật"):
            data["monthly_goal"] = new_goal
            data["standard_work_hours"] = new_std_hours
            save_data(data)
            st.success("Đã lưu!")
            st.rerun()

    month_rows = []
    for w_name, days in data["weeks"].items():
        total_work = sum(d["work_hours"] for d in days)
        avg_eff = round(sum(calc_efficiency(d["tasks"]) for d in days) / len(days))
        row = {"Tuần": w_name, "Số ngày": len(days), "Hiệu quả TB": avg_eff}
        if show_work_hours:
            row["Tổng giờ làm"] = f"{total_work:.1f}h"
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
# 2. GIAO DIỆN TUẦN (BIỂU ĐỒ TRÒN + SỬA BẢNG)
# ==========================================
elif st.session_state.view == "week":
    w_name = st.session_state.selected_week
    days = data["weeks"][w_name]
    w_sum = data["week_summaries"].setdefault(w_name, {"overview": "", "achieved": "", "comment": ""})

    st.button("⬅️ Quay lại Bảng Tháng", on_click=lambda: setattr(st.session_state, "view", "month"))
    st.title(f"📆 {w_name}")

    # --- BIỂU ĐỒ TRÒN Ở TRÊN CÙNG CHO TUẦN ---
    total_tasks = sum(len(d["tasks"]) for d in days)
    done_tasks = sum(sum(1 for v in d["tasks"].values() if v) for d in days)
    remain_tasks = max(total_tasks - done_tasks, 0)
    week_eff = round((done_tasks / total_tasks) * 100) if total_tasks else 0

    col_pie, col_stat = st.columns([1.2, 1])
    with col_pie:
        pie_df = pd.DataFrame({
            "Trạng thái": ["Đã hoàn thành", "Chưa hoàn thành"],
            "Số lượng": [done_tasks, remain_tasks]
        })
        fig_pie = px.pie(
            pie_df, values="Số lượng", names="Trạng thái", hole=0.45,
            color="Trạng thái",
            color_discrete_map={"Đã hoàn thành": "#00c853", "Chưa hoàn thành": "#374151"},
            title=f"Tỷ lệ hoàn thành {w_name}"
        )
        fig_pie.update_layout(height=260, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_stat:
        st.markdown("#### Tổng quan tiến độ")
        render_modern_bar(f"Hiệu quả {w_name}", week_eff)
        st.metric("Công việc đã hoàn thành", f"{done_tasks} / {total_tasks} mục")
        if show_work_hours:
            st.metric("Tổng giờ làm việc tuần", f"{sum(d['work_hours'] for d in days):.1f} tiếng")

    # Tổng quan & comment tuần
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

    # --- BẢNG TUẦN CÓ THỂ CHỈNH SỬA TRỰC TIẾP ---
    st.subheader("✏️ Bảng Tuần (Chỉnh sửa trực tiếp vào từng ô rồi bấm Lưu)")
    week_rows = []
    for d in days:
        week_rows.append({
            "Ngày": f"{d['day']} {d['date']}",
            "Giờ làm việc": d.get("work_time_range", "08:45-12:00 & 13:30-16:45"),
            "Số giờ": float(d["work_hours"]),
            "Rất ưu tiên": d.get("high_priority", ""),
            "Ưu tiên vừa": d.get("med_priority", ""),
            "Có thể làm": d.get("low_priority", ""),
            "Giờ ngủ": d.get("sleep", "23:00"),
            "Hiệu quả": calc_efficiency(d["tasks"])
        })

    edited_df = st.data_editor(
        pd.DataFrame(week_rows),
        use_container_width=True,
        hide_index=True,
        disabled=["Ngày", "Hiệu quả"],
        column_config={
            "Hiệu quả": st.column_config.ProgressColumn("Hiệu quả", format="%d%%", min_value=0, max_value=100),
            "Số giờ": st.column_config.NumberColumn("Số giờ", min_value=0.0, max_value=16.0, step=0.5)
        },
        key=f"editor_{w_name}"
    )

    if st.button("💾 Lưu chỉnh sửa bảng tuần", type="primary"):
        for idx, row in edited_df.iterrows():
            days[idx]["work_time_range"] = str(row["Giờ làm việc"])
            days[idx]["work_hours"] = float(row["Số giờ"])
            days[idx]["high_priority"] = str(row["Rất ưu tiên"])
            days[idx]["med_priority"] = str(row["Ưu tiên vừa"])
            days[idx]["low_priority"] = str(row["Có thể làm"])
            days[idx]["sleep"] = str(row["Giờ ngủ"])
        save_data(data)
        st.success("Đã lưu toàn bộ chỉnh sửa bảng tuần!")
        st.rerun()

    st.subheader("Chọn ngày để tùy chỉnh giờ cụ thể & tick hoàn thành:")
    day_cols = st.columns(4)
    for i, d in enumerate(days):
        col = day_cols[i % 4]
        eff = calc_efficiency(d["tasks"])
        if col.button(f"{d['day']} {d['date']} ({eff}%)", key=f"btn_day_{i}", use_container_width=True):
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
    st.title(f"📝 Chi tiết ngày: {day['day']} {day['date']} ({day['type']})")

    # --- BIỂU ĐỒ Ở TRÊN CÙNG CHO NGÀY ---
    day_chart_df = pd.DataFrame([
        {"Hạng mục": k, "Trạng thái (%)": 100 if v else 0}
        for k, v in day["tasks"].items()
    ])
    fig_day = px.bar(
        day_chart_df, x="Hạng mục", y="Trạng thái (%)", color="Trạng thái (%)",
        color_continuous_scale=["#374151", "#00c853"], range_y=[0, 110],
        title=f"Biểu đồ hoàn thành ngày {day['day']} {day['date']}"
    )
    fig_day.update_layout(height=240, margin=dict(l=15, r=15, t=40, b=15), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", coloraxis_showscale=False)
    st.plotly_chart(fig_day, use_container_width=True)

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("✏️ Tùy chỉnh thời gian làm việc & nội dung trong ngày")
        t_col1, t_col2 = st.columns([2, 1])
        with t_col1:
            new_time_range = st.text_input("🕒 Khung giờ làm việc cụ thể:", value=day.get("work_time_range", "08:45-12:00 & 13:30-16:45"))
        with t_col2:
            new_work_h = st.number_input("Tổng số giờ làm:", min_value=0.0, max_value=16.0, value=float(day["work_hours"]), step=0.5)

        new_high = st.text_area("🔴 Rất ưu tiên (Cải thiện biểu cảm / Appealing pose / Work):", value=day.get("high_priority", ""), height=75)
        new_med = st.text_area("🟡 Ưu tiên vừa (Vận động / Thanh nhạc):", value=day.get("med_priority", ""), height=70)
        new_low = st.text_area("🟢 Có thể làm (Entertainment idea / Claude / Khác):", value=day.get("low_priority", ""), height=70)
        new_sleep = st.text_input("🌙 Mục tiêu đi ngủ:", value=day.get("sleep", "23:00"))
        new_note = st.text_area("Ghi chú hiệu quả / cảm nhận hôm nay:", value=day.get("efficiency_note", ""))

        if st.button("💾 Lưu toàn bộ nội dung ngày", type="primary"):
            day["work_time_range"] = new_time_range
            day["work_hours"] = new_work_h
            day["high_priority"] = new_high
            day["med_priority"] = new_med
            day["low_priority"] = new_low
            day["sleep"] = new_sleep
            day["efficiency_note"] = new_note
            save_data(data)
            st.success("Đã lưu thay đổi của ngày!")
            st.rerun()

    with col2:
        eff = calc_efficiency(day["tasks"])
        st.subheader("📊 Hiệu quả công việc")
        render_modern_bar("Mức độ hoàn thành hôm nay", eff)

        st.write("**Checklist hoàn thành:**")
        changed = False
        for task_name, status in day["tasks"].items():
            new_val = st.checkbox(task_name, value=status, key=f"chk_{day['date']}_{task_name}")
            if new_val != status:
                day["tasks"][task_name] = new_val
                changed = True
        if changed:
            save_data(data)
            st.rerun()
