import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime

# --- CẤU HÌNH TRANG ---
st.set_page_config(page_title="Animation & Habit Tracker", layout="wide", page_icon="🎯")

DATA_FILE = "tracker_data.json"

# --- DỮ LIỆU MẶC ĐỊNH TỪ LỊCH 20/12 - 31/12/2026 ---
DEFAULT_DATA = {
    "monthly_goal": "Phục hồi tay nghề Animation (chép pose, biểu cảm bất đối xứng, mổ xẻ file animator khác), ổn định giấc ngủ 7.5 tiếng (23:00 - 06:30), giữ nhịp Nhảy/Chạy & Thanh nhạc (mixbelt).",
    "standard_work_hours": 6.5,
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

# --- HÀM ĐỌC / LƯU DỮ LIỆU ---
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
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
    st.session_state.view = "month"  # month | week | day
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
    if st.button("📅 Bảng Tháng (Tổng quan)", use_container_width=True):
        st.session_state.view = "month"
        st.rerun()
    if st.button("📆 Bảng Tuần", use_container_width=True):
        st.session_state.view = "week"
        st.rerun()
    if st.button("📝 Chi tiết Ngày", use_container_width=True):
        st.session_state.view = "day"
        st.rerun()

    st.divider()
    st.caption("Dữ liệu lưu tự động vào `tracker_data.json`.")

# --- HIỂN THỊ MỤC TIÊU THÁNG ---
if show_goal:
    st.info(f"🎯 **Mục tiêu Tháng 12:** {data['monthly_goal']}")

# ==========================================
# 1. GIAO DIỆN THÁNG (MẶC ĐỊNH)
# ==========================================
if st.session_state.view == "month":
    st.title("📅 Lịch trình Tháng 12/2026 (20/12 – 31/12)")
    
    # Cho phép chỉnh sửa giờ làm tiêu chuẩn & mục tiêu
    with st.expander("✏️ Nhập khối lượng công việc / Cập nhật mục tiêu tháng"):
        new_goal = st.text_area("Mục tiêu tháng:", value=data["monthly_goal"])
        new_std_hours = st.number_input("Giờ làm việc tiêu chuẩn mỗi ngày:", min_value=0.0, max_value=14.0, value=float(data["standard_work_hours"]), step=0.5)
        if st.button("Lưu cập nhật"):
            data["monthly_goal"] = new_goal
            data["standard_work_hours"] = new_std_hours
            save_data(data)
            st.success("Đã lưu!")
            st.rerun()

    # Hiển thị bảng tổng quan từng tuần để click vào
    month_rows = []
    for w_name, days in data["weeks"].items():
        total_work = sum(d["work_hours"] for d in days)
        avg_eff = round(sum(calc_efficiency(d["tasks"]) for d in days) / len(days))
        row = {
            "Tuần": w_name,
            "Số ngày": len(days),
            "Hiệu quả TB": f"{avg_eff}%"
        }
        if show_work_hours:
            row["Tổng giờ làm"] = f"{total_work:.1f}h"
        month_rows.append(row)
    
    st.dataframe(pd.DataFrame(month_rows), use_container_width=True, hide_index=True)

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
    
    st.button("⬅️ Quay lại Bảng Tháng", on_click=lambda: setattr(st.session_state, "view", "month"))
    st.title(f"📆 {w_name}")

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
            "Hiệu quả": f"{eff}%"
        }
        if show_work_hours:
            row["Giờ làm"] = f"{d['work_hours']}h"
        week_rows.append(row)

    st.dataframe(pd.DataFrame(week_rows), use_container_width=True, hide_index=True)

    st.subheader("Chọn ngày để xem chi tiết & tick hoàn thành:")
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

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("🕒 Khung giờ & Nội dung tiêu chuẩn")
        st.markdown(f"**🌅 07:00 – 08:30 | Vẽ & Maya Study:** {day['morning']}")
        if show_work_hours:
            st.markdown(f"**💼 Công việc chính ({day['work_hours']}h):** {day['work']}")
        st.markdown(f"**🏃 17:00 – 17:45 | Vận động:** {day['fitness']}")
        st.markdown(f"**🎤 19:15 – 20:00 | Thanh nhạc:** {day['vocal']}")
        if day["claude"]:
            st.markdown(f"**🤖 20:15 – 20:45 | Claude:** {day['claude']}")
        st.markdown(f"**🌙 Mục tiêu đi ngủ:** {day['sleep']}")

        st.divider()
        new_work_h = st.number_input("Cập nhật khối lượng giờ làm thực tế hôm nay:", min_value=0.0, max_value=14.0, value=float(day["work_hours"]), step=0.5)
        new_note = st.text_area("Ghi chú hiệu quả / cảm nhận hôm nay:", value=day.get("efficiency_note", ""))
        if st.button("💾 Lưu giờ làm & ghi chú"):
            day["work_hours"] = new_work_h
            day["efficiency_note"] = new_note
            save_data(data)
            st.success("Đã cập nhật!")
            st.rerun()

    with col2:
        eff = calc_efficiency(day["tasks"])
        st.subheader(f"📊 Hiệu quả: {eff}%")
        st.progress(eff / 100)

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
