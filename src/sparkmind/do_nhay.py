"""Phân tích độ nhạy theo phiên bản câu chữ của form (quyết định 14/12): mỗi nhóm chạy CV riêng.

Làm sạch chạy trên TOÀN BỘ dữ liệu trước (cleaning.py), ở đây chỉ chia nhóm theo giờ nộp rồi đo lại.
"""
import numpy as np
import pandas as pd

from . import config, modeling as M
from .cleaning import lay_ban

CAC_BAN = (("chinh", "rộng"), ("chat", "chính"), ("rat_chat", "rất chặt"))
NHOM_CU, NHOM_MOI = "cau_chu_cu", "cau_chu_moi"


def chia_nhom(ban: pd.DataFrame) -> dict:
    """{nhóm: các dòng}. Phiếu nộp giữa hai mốc (nếu có) không thuộc nhóm nào."""
    gio = pd.to_datetime(ban["thoi_gian"])
    return {NHOM_CU: ban[gio < pd.Timestamp(config.CAU_CHU_CU_TRUOC)],
            NHOM_MOI: ban[gio >= pd.Timestamp(config.CAU_CHU_MOI_TU)]}


def _chi_so(nhom: pd.DataFrame) -> list:
    """CV 5x10 trên một nhóm: mỗi mô hình một dict {macro_f1, bal_acc, và r2, mae nếu có hồi quy}."""
    nhom = nhom.reset_index(drop=True)
    X, (y_lop, y_diem) = M.tao_dac_trung(nhom), M.tao_nhan(nhom)
    if len(nhom) == 0 or np.bincount(y_lop, minlength=3).min() < M.N_FOLD:
        return [{"mo_hinh": "(quá ít dòng, không chạy)"}]
    cot, chia = M._cot_so(X), M.tao_cac_lan_chia(y_lop)
    lop = M.chay_cv(X, y_lop, M.tao_mo_hinh_phan_loai(cot), chia, "lop").groupby("mo_hinh", sort=False).mean()
    hq = M.tao_mo_hinh_hoi_quy(cot)
    hq = {k: hq[k] for k in ("Random Forest", "XGBoost")}
    diem = M.chay_cv(X, y_diem, hq, chia, "diem").groupby("mo_hinh").mean()
    return [{"mo_hinh": ten, "macro_f1": r.macro_f1, "bal_acc": r.bal_acc,
             **({"r2": diem.loc[ten, "r2"], "mae": diem.loc[ten, "mae"]} if ten in diem.index else {})}
            for ten, r in lop.iterrows()]


def bang_do_nhay(sach: pd.DataFrame) -> pd.DataFrame:
    """Bảng T12: 3 bản dữ liệu x 2 nhóm câu chữ x các mô hình; kèm số dòng và phân bố mức."""
    dong = []
    for khoa, ten_ban in CAC_BAN:
        for ten_nhom, nhom in chia_nhom(lay_ban(sach, khoa)).items():
            muc = nhom["muc"].value_counts()
            chung = {"ban": khoa, "ten_ban": ten_ban, "nhom": ten_nhom, "n": len(nhom),
                     **{f"n_{m}": int(muc.get(m, 0)) for m in M.MUC_THU_TU}}
            dong += [{**chung, **d} for d in _chi_so(nhom)]
    return pd.DataFrame(dong)
