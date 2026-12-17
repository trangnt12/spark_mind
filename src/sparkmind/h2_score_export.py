"""Bảng điểm game theo người, định danh bằng MÃ THAM GIA (không email, không tên).

Gồm mọi người nhãn that đã hoàn thành. Thứ hạng phần trăm ở bảng này tính trong toàn bộ những người trong bảng
(trong cùng đồ vật); phân tích Q1 tính lại hạng trong nhóm Q1.
"""
import pandas as pd

from . import game_score_table as bd, q1_analysis as q1
from .h2_export import ma_an_danh


def bang(dl) -> pd.DataFrame:
    ids = sorted(dl.nguoi, key=ma_an_danh)
    kq = bd.lap_bang(ids, dl.bai, dl.diem_ai)
    theo_ma = {ma_an_danh(p): p for p in ids}
    pid = kq["ma_an_danh"].map(theo_ma)
    nhom = set(q1.nhom_q1(dl))
    kq.insert(0, "ma_tham_gia", pid.map(lambda p: dl.nguoi[p].get("ma_tham_gia")))
    kq["thuoc_nhom_q1"] = pid.map(lambda p: "có" if p in nhom else "không")
    kq["so_co"] = pid.map(lambda p: dl.nguoi[p].get("flag_count") or 0)
    kq["do_vat"] = kq["do_vat"].map(lambda k: bd.ten_do_vat().get(k, k))
    return kq.drop(columns="ma_an_danh").sort_values("ma_tham_gia", ignore_index=True)
