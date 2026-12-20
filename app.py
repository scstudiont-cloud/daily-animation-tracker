import streamlit as st
import pandas as pd
import json
import os

# --- CẤU HÌNH TRANG ---
st.set_page_config(page_title="Animation & Life Tracker 2026", layout="wide", page_icon="🎯")

# CSS tùy chỉnh cho thanh tiến độ & card hiện đại hơn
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
    .month-card {
        background-color: #1e212b;
        border: 1px solid #303645;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
    .pct-badge {
        font-weight: 700;
        font-size: 0.95rem;
    }
</style>
""", unsafe_allow_html=True)

DATA_FILE = "tracker_data.json"

def render_modern_bar(label, pct):
    """Vẽ vạch phần trăm hiện đại với màu sắc theo mức độ hoàn thành."""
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
        "skills": "",        # Kĩ năng (thanh nhạc, hội họa)
        "world_knowledge": "", # Kiến thức thế giới
        "expansion": "",     # Mở rộng
        "main_work": ""      # Công việc chính
    } for m in range(1, 13)
}

DEFAULT_MONTHS["Tháng 12"] = {
    "efficiency": 0,
    "skills": "Hồi phục vẽ (shape, tay, biểu cảm bất đối xứng), chép pose Maya & mổ xẻ file animator khác. Thanh nhạc: appoggio, twang, mixbelt cao.",
    "world_knowledge": "Duy trì đọc & cập nhật kiến thức thế giới.",
    "expansion": "Học ứng dụng Claude vào pipeline Maya/Python & checklist làm việc; giữ nhịp nhảy.",
    "main_work": "Ổn định 6-7 tiếng/ngày, áp dụng Thumbnail 3p & A/B pose khi nhận note."
}

DEFAULT_DATA = {
    "monthly_goal": "Phục hồi tay nghề Animation (chép pose, biểu cảm bất đối xứng, mổ xẻ file animator khác), ổn định giấc ngủ 7.5 tiếng (23:00 - 06:30), giữ nhịp Nhảy/Chạy & Thanh nhạc (mixbelt).",
    "standard_work_hours": 6.5,
    "months": DEFAULT_MONTHS,
    "week_summaries": {
        "Tuần 1 (20/12 - 26/12/2026)": {
            "overview": "Phá băng: Luyện Silhouette, bàn tay, biểu cảm cơ bản (bất đối xứng), và mổ xẻ 2 file animator khác.",
            "achieved": "",
            "comment": ""
        },
        "Tuần 2 (27/12 - 31/12/2026)": {
            "overview": "Chốt năm: Luyện Rhythm, Straight vs Curve, blocking 3 giây kết hợp facial appeal và playblast so sánh tiến bộ.",
            "achieved": "",
            "comment": ""
        }
    },
    "weeks": {
        "Tuần 1 (20/12 - 26/12/2026)": [
            {
                "date": "20/12", "day": "CN", "type": "Chuẩn bị", "work_hours": 0.0,
                "morning": "Setup rig quen + gom 20-30 ảnh ref. Chép 3 pose ra giấy (Line of Action).",
                "work": "Nghỉ ngơi nhẹ, dọn workspace Maya.",
                "fitness": "Chạy bộ nhẹ / đi bộ dài + dắt cún",
                "vocal": "Luyện hơi (lip trill, appoggio), thả lỏng cổ họng",
                "claude": "",
                "sleep": "23:00",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False, "Thanh nhạc": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "21/12", "day": "T2", "type": "Làm việc", "work_hours": 6.5,
                "morning": "Vẽ (45p): Big shapes, vai-hông. Maya (45p): Chép 3 pose (15p/pose, check silhouette).",
                "work": "08:45-12:00 & 13:30-16:45 (Thumbnail 3p trước khi sửa note).",
                "fitness": "Nhảy (45p): 1 tổ hợp 8-16 nhịp (weight shift)",
                "vocal": "Luyện hơi + cầu nối chest-mix",
                "claude": "",
                "sleep": "23:00",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False, "Thanh nhạc": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "22/12", "day": "T3", "type": "Làm việc", "work_hours": 6.5,
                "morning": "Vẽ (45p): Bàn tay. Maya (45p): Mổ xẻ file animator khác (soi head tilt + tay + mắt).",
                "work": "08:45-12:00 & 13:30-16:45.",
                "fitness": "Chạy bộ 5km + dắt cún",
                "vocal": "Hát 1-2 đoạn điệp khúc ngắn (giữ twang)",
                "claude": "30p: Bóc checklist note / tối ưu script Maya",
                "sleep": "23:00",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False, "Thanh nhạc": False, "Claude": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "23/12", "day": "T4", "type": "Làm việc", "work_hours": 6.5,
                "morning": "Vẽ (45p): Biểu cảm cơ bản. Maya (45p): Facial bất đối xứng (4 biểu cảm cơ bản).",
                "work": "08:45-12:00 & 13:30-16:45.",
                "fitness": "Nhảy (45p): Lặp lại tổ hợp T2, làm mượt chuyển động",
                "vocal": "Luyện mixbelt nốt cao âm lượng vừa",
                "claude": "",
                "sleep": "23:00",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False, "Thanh nhạc": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "24/12", "day": "T5", "type": "Đêm Noel", "work_hours": 5.5,
                "morning": "Vẽ (45p): C-curve & S-curve. Maya (45p): Chép 3 pose toàn thân.",
                "work": "Rút gọn: 08:45-12:00 & 13:30-15:30.",
                "fitness": "Đi bộ thư giãn sớm",
                "vocal": "Nghỉ sớm / Hát vui vẻ",
                "claude": "",
                "sleep": "Linh hoạt",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False},
                "efficiency_note": ""
            },
            {
                "date": "25/12", "day": "T6", "type": "Nghỉ Noel", "work_hours": 0.0,
                "morning": "NGHỈ NOEL TRỌN VẸN",
                "work": "NGHỈ",
                "fitness": "Dắt cún dạo / đi chơi",
                "vocal": "Nghỉ giọng (uống nước ấm)",
                "claude": "",
                "sleep": "Linh hoạt",
                "tasks": {"Nghỉ ngơi trọn vẹn": False},
                "efficiency_note": ""
            },
            {
                "date": "26/12", "day": "T7", "type": "Làm việc", "work_hours": 6.0,
                "morning": "Vẽ (45p): Biểu cảm + tay. Maya (45p): Mổ xẻ file khác (Graph Editor & timing offset).",
                "work": "09:00-12:00 & 13:30-16:30.",
                "fitness": "Nhảy (45p): Quay clip kiểm tra groove",
                "vocal": "Ôn hơi + hát trọn 1 bài tự tin nhất",
                "claude": "",
                "sleep": "23:00",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False, "Thanh nhạc": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            }
        ],
        "Tuần 2 (27/12 - 31/12/2026)": [
            {
                "date": "27/12", "day": "CN", "type": "Nghỉ / Ôn", "work_hours": 0.0,
                "morning": "Ôn nhẹ (45p): Chọn clip 3-4s cho tuần sau chép key pose.",
                "work": "NGHỈ",
                "fitness": "Đi bộ thư giãn + dắt cún",
                "vocal": "Luyện nhẹ độ dày & chắc của hơi",
                "claude": "",
                "sleep": "23:00",
                "tasks": {"Chọn ref": False, "Vận động": False, "Thanh nhạc": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "28/12", "day": "T2", "type": "Làm việc", "work_hours": 6.5,
                "morning": "Vẽ (45p): Rhythm & Straight vs Curve. Maya (45p): Chép key pose blocking 3s.",
                "work": "08:45-12:00 & 13:30-16:45 (A/B pose khi kẹt note).",
                "fitness": "Nhảy (45p): Tổ hợp mới / nâng tốc độ",
                "vocal": "Luyện mixbelt cao + ngắt hơi gọn",
                "claude": "",
                "sleep": "23:00",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False, "Thanh nhạc": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "29/12", "day": "T3", "type": "Làm việc", "work_hours": 6.5,
                "morning": "Vẽ (45p): Gesture nhanh (1-2p/pose). Maya (45p): Thêm breakdown blocking 3s.",
                "work": "08:45-12:00 & 13:30-16:45.",
                "fitness": "Chạy bộ 5km + dắt cún",
                "vocal": "Hát ghép nhạc nền, thu âm nghe lại",
                "claude": "30p: Tạo template/prompt hỗ trợ design",
                "sleep": "23:00",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False, "Thanh nhạc": False, "Claude": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "30/12", "day": "T4", "type": "Làm việc", "work_hours": 6.5,
                "morning": "Vẽ (45p): Chuyển tiếp biểu cảm (A->B). Maya (45p): Facial bất đối xứng & appeal blocking 3s.",
                "work": "08:45-12:00 & 13:30-16:45.",
                "fitness": "Nhảy (45p): Kiểm soát clean pose",
                "vocal": "Sửa đúng câu hụt hơi/chênh nốt từ T3",
                "claude": "20p: Tổng hợp checklist năm mới",
                "sleep": "23:00",
                "tasks": {"Vẽ & Maya": False, "Công việc": False, "Vận động": False, "Thanh nhạc": False, "Claude": False, "Ngủ 23:00": False},
                "efficiency_note": ""
            },
            {
                "date": "31/12", "day": "T5", "type": "Giao thừa", "work_hours": 4.5,
                "morning": "Chốt tháng (60p): Playblast blocking 3s, so sánh với pose ngày 21/12.",
                "work": "Rút gọn: 08:45-13:00 (xong việc cuối năm).",
                "fitness": "Nghỉ lễ từ chiều",
                "vocal": "Tự do / nghỉ giọng",
                "claude": "",
                "sleep": "Tự do",
                "tasks": {"Chốt Playblast": False, "Công việc": False},
                "efficiency_note": ""
            }
        ]
    }
}

# --- HÀM ĐỌC / LƯU & ĐỒNG BỘ DỮ LIỆU ---
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        # Tự động bổ sung các key mới nếu đọc file json cũ
        if "months" not in loaded:
            loaded["months"] = DEFAULT_MONTHS
        if "week_summaries" not in loaded:
            loaded["week_summaries"] = DEFAULT_DATA["week_summaries"]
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
    st.session_state.view = "year"  # year | month | week | day
if "selected_week" not in st.session_state:
    st.session_state.selected_week = list(st.session_state.data["weeks"].keys())[0]
if "selected_day_idx" not in st.session_state:
    st.session_state.selected_day_idx = 0

data = st.session_state.data

# --- SIDEBAR: TÙY CHỌN HIỂN THỊ & ĐIỀU HƯỚNG ---
with st.sidebar:
    st.title("⚙️ Điều khiển")
    show_goal = st.toggle("Hiện mục tiêu tháng", value=True)
    show_work_hours = st.toggle("Hiện giờ làm việc mỗi ngày", value=True)

    st.divider()
    st.subheader("🧭 Chuyển nhanh góc nhìn")
    if st.button("🗓️ Bảng Năm (12 tháng)", use_container_width=True):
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
    st.caption("Mọi chỉnh sửa được lưu vào `tracker_data.json`.")

# --- HIỂN THỊ MỤC TIÊU THÁNG ---
if show_goal and st.session_state.view != "year":
    st.info(f"🎯 **Mục tiêu Tháng 12:** {data['monthly_goal']}")

# ==========================================
# 0. GIAO DIỆN NĂM (12 THÁNG)
# ==========================================
if st.session_state.view == "year":
    st.title("🗓️ Bảng Tổng Kết Năm (12 Tháng)")
    st.caption("Theo dõi phần trăm hiệu quả từng tháng và quản lý 4 trụ cột: Kĩ năng, Kiến thức thế giới, Mở rộng, Công việc chính.")

    # Tự động tính % hiệu quả Tháng 12 từ các tuần thực tế
    all_dec_days = [d for days in data["weeks"].values() for d in days]
    dec_eff = round(sum(calc_efficiency(d["tasks"]) for d in all_dec_days) / len(all_dec_days)) if all_dec_days else 0
    data["months"]["Tháng 12"]["efficiency"] = dec_eff

    # Thanh tổng hiệu quả cả năm
    year_avg = round(sum(m["efficiency"] for m in data["months"].values()) / 12)
    render_modern_bar("Trung bình hiệu quả cả năm (12 tháng)", year_avg)

    st.divider()

    # Hiển thị lưới 12 tháng (3 cột x 4 hàng)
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
                        new_eff = st.slider(
                            "Tự đánh giá % hiệu quả:", 0, 100, int(m_info["efficiency"]),
                            key=f"eff_{m_name}"
                        )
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
    st.button("⬅️ Quay lại Bảng Năm", on_click=lambda: setattr(st.session_state, "view", "year"))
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
        row = {
            "Tuần": w_name,
            "Số ngày": len(days),
            "Hiệu quả TB": avg_eff
        }
        if show_work_hours:
            row["Tổng giờ làm"] = f"{total_work:.1f}h"
        month_rows.append(row)

    st.dataframe(
        pd.DataFrame(month_rows),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Hiệu quả TB": st.column_config.ProgressColumn(
                "Hiệu quả TB", format="%d%%", min_value=0, max_value=100
            )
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
# 2. GIAO DIỆN TUẦN (CÓ TỔNG QUAN & COMMENT)
# ==========================================
elif st.session_state.view == "week":
    w_name = st.session_state.selected_week
    days = data["weeks"][w_name]
    w_sum = data["week_summaries"].setdefault(w_name, {"overview": "", "achieved": "", "comment": ""})

    st.button("⬅️ Quay lại Bảng Tháng", on_click=lambda: setattr(st.session_state, "view", "month"))
    st.title(f"📆 {w_name}")

    # Thanh hiệu quả trung bình của tuần
    week_eff = round(sum(calc_efficiency(d["tasks"]) for d in days) / len(days)) if days else 0
    render_modern_bar(f"Tiến độ tổng thể {w_name}", week_eff)

    # Khung tổng quan tuần + đạt được gì + comment
    with st.expander("📋 Tổng quan công việc tuần, kết quả đạt được & Comment", expanded=True):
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

    week_rows = []
    for d in days:
        eff = calc_efficiency(d["tasks"])
        row = {
            "Ngày": f"{d['day']} {d['date']}",
            "Loại": d["type"],
            "Luyện sáng (Vẽ + Maya)": d["morning"],
            "Vận động": d["fitness"],
            "Thanh nhạc": d["vocal"],
            "Giờ ngủ": d["sleep"],
            "Hiệu quả": eff
        }
        if show_work_hours:
            row["Giờ làm"] = f"{d['work_hours']}h"
        week_rows.append(row)

    st.dataframe(
        pd.DataFrame(week_rows),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Hiệu quả": st.column_config.ProgressColumn(
                "Hiệu quả", format="%d%%", min_value=0, max_value=100
            )
        }
    )

    st.subheader("Chọn ngày để tự điền nội dung & tick hoàn thành:")
    day_cols = st.columns(4)
    for i, d in enumerate(days):
        col = day_cols[i % 4]
        eff = calc_efficiency(d["tasks"])
        if col.button(f"{d['day']} {d['date']} ({eff}%)", key=f"btn_day_{i}", use_container_width=True):
            st.session_state.selected_day_idx = i
            st.session_state.view = "day"
            st.rerun()

# ==========================================
# 3. GIAO DIỆN CHI TIẾT NGÀY (TỰ ĐIỀN THÔNG TIN)
# ==========================================
elif st.session_state.view == "day":
    w_name = st.session_state.selected_week
    day = data["weeks"][w_name][st.session_state.selected_day_idx]

    st.button(f"⬅️ Quay lại {w_name}", on_click=lambda: setattr(st.session_state, "view", "week"))
    st.title(f"📝 Chi tiết ngày: {day['day']} {day['date']} ({day['type']})")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("✏️ Tự điền / Chỉnh sửa thông tin làm gì trong ngày")
        new_morning = st.text_area("🌅 07:00 – 08:30 | Vẽ & Maya Study:", value=day["morning"], height=70)
        new_work_desc = st.text_area("💼 Công việc chính:", value=day["work"], height=70)
        new_work_h = st.number_input("Số giờ làm việc thực tế:", min_value=0.0, max_value=14.0, value=float(day["work_hours"]), step=0.5)
        new_fitness = st.text_input("🏃 17:00 – 17:45 | Vận động:", value=day["fitness"])
        new_vocal = st.text_input("🎤 19:15 – 20:00 | Thanh nhạc:", value=day["vocal"])
        new_claude = st.text_input("🤖 20:15 – 20:45 | Claude (nếu có):", value=day.get("claude", ""))
        new_sleep = st.text_input("🌙 Mục tiêu đi ngủ:", value=day["sleep"])
        new_note = st.text_area("Ghi chú hiệu quả / cảm nhận hôm nay:", value=day.get("efficiency_note", ""))

        if st.button("💾 Lưu toàn bộ nội dung ngày", type="primary"):
            day["morning"] = new_morning
            day["work"] = new_work_desc
            day["work_hours"] = new_work_h
            day["fitness"] = new_fitness
            day["vocal"] = new_vocal
            day["claude"] = new_claude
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
