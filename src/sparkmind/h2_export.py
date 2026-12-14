"""Đọc người hướng 2 đủ điều kiện từ MongoDB và lập ba bảng: đặc trưng, nhãn, cờ ba bản. CHỈ ĐỌC.

Điều kiện: data_label "that" (thiếu nhãn coi như that), đã hoàn thành (completed_at), đang dùng AI (A4 = 1 hoặc 2).
Không đọc tên, email, IP, mã tham gia, tên trường.
"""
import hashlib

import pandas as pd

from . import config
from .h2_features import dac_trung
from .h2_flags import COT_CO, co_ba_ban
from .h2_labels import nhan_muc
from .modeling import DAC_TRUNG
from .report_chung import LOC_THAT
from .research_store import COL_HANH_VI, COL_NGUOI, COL_TU_DANH_GIA

A4_DANG_DUNG = config.A4_DANG_DUNG_AI   # A4 = 3 "đã từng dùng" không tính là đang dùng (giống hướng 1)
COT_MA = "ma_an_danh"
TRUONG_HANH_VI = ("participant_id", "a4", "b1", "b1_other", "b2_frequency", "b3", "b3_other", "b5_duration",
                  "b6_prompting", "b6_other", "b7_after_answer", *(f"b4_{i}" for i in range(1, 8)))
TRUONG_C = ("participant_id", *(f"c{i}" for i in range(1, 6)))


def ma_an_danh(participant_id) -> str:
    """Mã giả danh ổn định giữa các lần xuất, băm từ _id (không phải mã tham gia, email hay tên)."""
    return "H2-" + hashlib.sha256(f"h2:{participant_id}".encode()).hexdigest()[:12]


def _theo_nguoi(db, bang: str, truong: tuple) -> dict:
    return {d["participant_id"]: d for d in db[bang].find(LOC_THAT, {t: 1 for t in truong})}


def doc_nguoi(db) -> list:
    """[(mã ẩn danh, participants, behavior_answers, self_assessment)] của người đủ điều kiện, xếp theo mã ẩn danh."""
    nguoi = db[COL_NGUOI].find(LOC_THAT, {"grade": 1, "gender": 1, "completed_at": 1})
    return loc_nguoi(nguoi, _theo_nguoi(db, COL_HANH_VI, TRUONG_HANH_VI), _theo_nguoi(db, COL_TU_DANH_GIA, TRUONG_C))


def loc_nguoi(nguoi, hanh_vi: dict, tu_cham: dict) -> list:
    """Giữ người đủ điều kiện; dùng chung cho MongoDB và bản đóng băng h2."""
    kq = []
    for p in nguoi:
        hv = hanh_vi.get(p["_id"])
        if p.get("completed_at") and hv and str(hv.get("a4")) in A4_DANG_DUNG:
            kq.append((ma_an_danh(p["_id"]), p, hv, tu_cham.get(p["_id"])))
    return sorted(kq, key=lambda x: x[0])


def lap_bang(ds: list) -> tuple:
    """(đặc trưng: mã + 35 cột; nhãn: mã + muc; cờ: mã + in_chinh, in_chat, in_rat_chat)."""
    x = pd.DataFrame([{COT_MA: ma, **dac_trung(p, hv)} for ma, p, hv, _ in ds], columns=[COT_MA, *DAC_TRUNG])
    y = pd.DataFrame([{COT_MA: ma, "muc": nhan_muc(c)} for ma, _, _, c in ds], columns=[COT_MA, "muc"])
    co = pd.DataFrame([{COT_MA: ma, **co_ba_ban(p, hv, c)} for ma, p, hv, c in ds], columns=[COT_MA, *COT_CO])
    return x, y, co


def so_thieu(x: pd.DataFrame) -> dict:
    """{cột đặc trưng: số người thiếu giá trị}. cap_hoc "Không rõ" cũng tính là thiếu."""
    thieu = {c: int(x[c].isna().sum()) for c in DAC_TRUNG}
    thieu["cap_hoc"] += int((x["cap_hoc"] == "Không rõ").sum())
    return thieu
