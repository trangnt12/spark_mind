"""Kiểm chứng ngoài mẫu: mô hình hướng 1 trên người hướng 2, theo 3 bản và có/không bỏ nhóm mã A1 = 12.

Chỉ làm việc trên các bảng đã xuất (đặc trưng, nhãn, cờ); không đọc MongoDB.
"""
import numpy as np
import pandas as pd

from .h2_flags import COT_CO
from . import h2_predict
from .modeling import MUC_THU_TU, do_phan_loai

LOP_MA_12 = 17   # mã A1 = 12 "Sinh viên năm 5 trở lên / Khác"; dữ liệu huấn luyện (bản chặt) chỉ có lớp 6-16
TEN_BAN = {None: "Tất cả người đã xuất", "in_chinh": "Bản rộng (in_chinh)",
           "in_chat": "Bản chính (in_chat)", "in_rat_chat": "Bản rất chặt (in_rat_chat)"}


def gop(x: pd.DataFrame, y: pd.DataFrame, co: pd.DataFrame) -> pd.DataFrame:
    """Ghép ba bảng theo mã ẩn danh; thiếu người ở bảng nào thì báo lỗi (các file không cùng một lần xuất)."""
    bang = x.merge(y, on="ma_an_danh").merge(co, on="ma_an_danh")
    if not len(bang) == len(x) == len(y) == len(co):
        raise ValueError("Ba file CSV không khớp nhau. Chạy lại scripts/export_h2_features.py.")
    return bang[bang["muc"].notna()].reset_index(drop=True)


def _duong_co_so(that: np.ndarray) -> float:
    """macro-F1 cao nhất khi đoán MỘT mức duy nhất cho tất cả mọi người."""
    return max(do_phan_loai(that, np.full(len(that), i))["macro_f1"] for i in range(len(MUC_THU_TU)))


def _mot_dong(nhom: pd.DataFrame, du_doan) -> dict:
    if nhom.empty:
        return {"n": 0, "macro_f1": np.nan, "bal_acc": np.nan, "acc": np.nan, "co_so_macro_f1": np.nan}
    that = nhom["muc"].map({m: i for i, m in enumerate(MUC_THU_TU)}).to_numpy()
    return {"n": len(nhom), **do_phan_loai(that, du_doan(nhom)), "co_so_macro_f1": _duong_co_so(that)}


def bang_ket_qua(bang: pd.DataFrame, du_doan=None) -> pd.DataFrame:
    """Mỗi bản hai dòng: đủ người, và bỏ người có lop_so = 17. du_doan: hàm dự đoán mức (mặc định XGBoost)."""
    du_doan = du_doan or h2_predict.du_doan_muc
    dong = []
    for cot in (None, *COT_CO):
        ban = bang if cot is None else bang[bang[cot].astype(bool)]
        for ten, nhom in (("đủ", ban), ("bỏ mã A1 = 12", ban[ban["lop_so"] != LOP_MA_12])):
            dong.append({"ban": TEN_BAN[cot], "nhom": ten, **_mot_dong(nhom, du_doan)})
    return pd.DataFrame(dong)
