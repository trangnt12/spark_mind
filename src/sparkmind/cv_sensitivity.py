"""Độ nhạy của mô hình hướng 1 (CV 5x10): 3 bản dữ liệu x (đủ biến, bỏ 4 biến nền, bỏ mã A1 = 12).

Cờ chống gian lận, nộp trễ và dán chỉ có ở hướng 2 nên không áp cho bảng này.
"""
import pandas as pd

from . import modeling as M
from .cleaning import lay_ban
from .do_nhay import CAC_BAN
from .h2_validate import LOP_MA_12
from .q1_model import cot_dac_trung

MO_HINH = ("Random Forest", "XGBoost")


def chi_so_cv(ban: pd.DataFrame, bo_nen: bool = False) -> list:
    """[{mo_hinh, macro_f1, bal_acc}] trung bình 50 fold."""
    ban = ban.reset_index(drop=True)
    X, (y, _) = M.tao_dac_trung(ban)[cot_dac_trung(bo_nen)], M.tao_nhan(ban)
    chu = [c for c in M.COT_PHAN_LOAI if c in X.columns]
    mh = {k: v for k, v in M.tao_mo_hinh_phan_loai(M._cot_so(X), chu).items() if k in MO_HINH}
    tb = M.chay_cv(X, y, mh, M.tao_cac_lan_chia(y), "lop").groupby("mo_hinh", sort=False).mean()
    return [{"mo_hinh": ten, "macro_f1": float(r.macro_f1), "bal_acc": float(r.bal_acc)} for ten, r in tb.iterrows()]


def _phuong_an(ban: pd.DataFrame) -> list:
    """Ba phương án của một bản. Không có dòng nào mang mã 12 thì dùng lại kết quả đủ biến (không chạy lại)."""
    du = chi_so_cv(ban)
    khong_12 = ban[ban["lop_so"] != LOP_MA_12]
    return [("Đủ biến", len(ban), du), ("Bỏ 4 biến nền", len(ban), chi_so_cv(ban, bo_nen=True)),
            ("Bỏ mã A1 = 12", len(khong_12), du if len(khong_12) == len(ban) else chi_so_cv(khong_12))]


def bang(sach: pd.DataFrame) -> pd.DataFrame:
    dong = []
    for khoa, ten_ban in CAC_BAN:
        for ten, n, ket_qua in _phuong_an(lay_ban(sach, khoa)):
            dong += [{"ban": f"{ten_ban} (in_{khoa})", "phuong_an": ten, "n": n, **k} for k in ket_qua]
    return pd.DataFrame(dong)
