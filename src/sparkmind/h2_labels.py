"""Nhãn của người hướng 2: mức tự đánh giá sáng tạo (muc) tính từ C1-C5. Tách riêng khỏi đặc trưng.

Công thức điểm và ngưỡng chia mức chỉ nằm ở cleaning.py; ở đây chỉ gọi lại.
"""
import pandas as pd

from .cleaning import clean
from .columns import CC
from .h2_features import THOI_GIAN_GIA


def nhan_muc(tu_danh_gia: dict | None):
    """Nhận bản ghi self_assessment; trả "Thap" / "Trung_binh" / "Cao", hoặc None nếu thiếu bất kỳ câu C1-C5 nào."""
    goc = {"thoi_gian": THOI_GIAN_GIA, **{c: (tu_danh_gia or {}).get(c.lower()) for c in CC}}
    muc = clean(pd.DataFrame([goc]))["muc"].iloc[0]
    return muc if isinstance(muc, str) else None
