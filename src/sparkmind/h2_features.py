"""Đổi một bản ghi hướng 2 thành đúng 35 đặc trưng của mô hình hướng 1 (modeling.DAC_TRUNG).

Cách làm: đổi MÃ lựa chọn của hướng 2 thành CHỮ y hệt bản ghi hướng 1 (chữ lấy từ content/form_b.json),
rồi gọi cleaning.clean. Logic mã hóa (lớp, đảo thứ tự B2, tách câu chọn nhiều...) chỉ nằm ở cleaning.py.
File này KHÔNG đọc C1-C5, điểm sáng tạo, thời gian làm bài hay cờ. Nhãn nằm ở h2_labels.py.
"""
from datetime import datetime

import pandas as pd

from .cleaning import clean
from .columns import B4
from .db import df_sang_docs
from .form1_web import lam_sach_chu, lua_chon
from .modeling import DAC_TRUNG, kiem_tra_cot_cam

# cleaning.clean cần cột thời gian để gán đợt thu; đợt không phải đặc trưng nên dùng một mốc giả cố định
THOI_GIAN_GIA = datetime(2000, 1, 1)
# Chọn "Mục khác:" mà không gõ chữ: dùng chuỗi giữ chỗ không chứa từ khóa nào (đã trả lời, nhưng không tính phương án nào)
CHU_KHAC_TRONG = "Mục khác:"
# tên cột trong participants / behavior_answers -> tên câu hỏi
COT_CHON_MOT_NGUOI = {"A1": "grade", "A2": "gender"}
COT_CHON_MOT = {"A4": "a4", "B2": "b2_frequency", "B5": "b5_duration", "B7": "b7_after_answer"}
COT_CHON_NHIEU = {"B1": ("b1", "b1_other"), "B3": ("b3", "b3_other"), "B6": ("b6_prompting", "b6_other")}


def _trong(v) -> bool:
    return v is None or str(v).strip() == ""


def _cac_ma(id_cau: str, chuoi) -> set:
    """ "1,3" -> {1, 3}. Mã không có trong form thì báo lỗi (không đoán)."""
    ma = {int(x) for x in str(chuoi).split(",")}
    la = ma - set(lua_chon()[id_cau]["thu_tu"])
    if la:
        raise ValueError(f"Mã lựa chọn không có trong form_b.json ở câu {id_cau}: {sorted(la)}")
    return ma


def chu_chon_mot(id_cau: str, gia_tri):
    """Mã (chuỗi) -> chữ của đáp án. Câu trống -> None."""
    if _trong(gia_tri):
        return None
    ma = _cac_ma(id_cau, gia_tri)
    if len(ma) != 1:
        raise ValueError(f"Câu {id_cau} chỉ được chọn một đáp án")
    return lua_chon()[id_cau]["chu"][ma.pop()]


def chu_chon_nhieu(id_cau: str, chuoi, chu_khac):
    """ "1,3" -> các chữ nối bằng ", " theo thứ tự đáp án; "Mục khác:" thay bằng chữ người dùng gõ (như hướng 1)."""
    if _trong(chuoi):
        return None
    lc, chon = lua_chon()[id_cau], _cac_ma(id_cau, chuoi)
    khac = lam_sach_chu(chu_khac) or CHU_KHAC_TRONG
    return ", ".join(khac if m == lc["khac"] else lc["chu"][m] for m in lc["thu_tu"] if m in chon)


def chu_nhu_huong1(nguoi: dict, hanh_vi: dict) -> dict:
    """Câu trả lời phần A, B của một người hướng 2, viết lại theo đúng dạng bản ghi gốc hướng 1."""
    goc = {"thoi_gian": THOI_GIAN_GIA}
    goc.update({cau: chu_chon_mot(cau, nguoi.get(cot)) for cau, cot in COT_CHON_MOT_NGUOI.items()})
    goc.update({cau: chu_chon_mot(cau, hanh_vi.get(cot)) for cau, cot in COT_CHON_MOT.items()})
    goc.update({cau: chu_chon_nhieu(cau, hanh_vi.get(c), hanh_vi.get(k)) for cau, (c, k) in COT_CHON_NHIEU.items()})
    goc.update({cau: hanh_vi.get(cau.lower()) for cau in B4})   # thang 1-5 giữ số gốc, không đảo chiều
    return goc


def dac_trung(nguoi: dict, hanh_vi: dict) -> dict:
    """Nhận bản ghi participants và behavior_answers; trả dict đúng 35 cột theo DAC_TRUNG (thiếu = None)."""
    sach = clean(pd.DataFrame([chu_nhu_huong1(nguoi, hanh_vi)]))
    kiem_tra_cot_cam(DAC_TRUNG)
    return df_sang_docs(sach[DAC_TRUNG])[0]
