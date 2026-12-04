"""Cờ ba bản dữ liệu cho người hướng 2: ÁP LUẬT HƯỚNG 1 (cleaning.clean) LÊN HƯỚNG 2.

Chỉ để đối chiếu (báo cáo trên cả 3 bản). KHÔNG phải đặc trưng, nằm ở file riêng.
Đây không phải cờ chống gian lận của hướng 2 (participants.flags).
"""
import pandas as pd

from .cleaning import VERSIONS, clean
from .columns import CC
from .db import df_sang_docs
from .h2_features import chu_nhu_huong1

COT_CO = [f"in_{ten}" for ten in VERSIONS]   # in_chinh (bản rộng), in_chat (bản chính), in_rat_chat (bản rất chặt)


def co_ba_ban(nguoi: dict, hanh_vi: dict, tu_danh_gia: dict | None) -> dict:
    """{"in_chinh": bool, "in_chat": bool, "in_rat_chat": bool} cho một người, đúng luật lọc của hướng 1."""
    goc = {**chu_nhu_huong1(nguoi, hanh_vi), **{c: (tu_danh_gia or {}).get(c.lower()) for c in CC}}
    return df_sang_docs(clean(pd.DataFrame([goc]))[COT_CO])[0]
