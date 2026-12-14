"""Mức dự đoán (0/1/2) của Random Forest học trên hướng 1, áp cho người hướng 2.

Đúng cấu hình đã so sánh ở notebook 03 (modeling.tao_mo_hinh_phan_loai, seed 42). Học lại từ dữ liệu hướng 1
đang dùng (bản đóng băng), không đụng models/ của web.
"""
import pandas as pd

from . import modeling as M
from .cleaning import lay_ban

TEN = "Random Forest"


def cot_dac_trung(bo_nen: bool) -> list:
    """35 đặc trưng, hoặc 31 khi bỏ 4 biến nền."""
    return [c for c in M.DAC_TRUNG if not (bo_nen and c in M.NHOM_NEN)]


class MoHinhQ1:
    """Nhớ lại mô hình đã học theo (bản dữ liệu, có bỏ biến nền không) để không học lại nhiều lần."""

    def __init__(self, sach_h1: pd.DataFrame):
        self.sach, self._nho = sach_h1, {}

    def _hoc(self, ban: str, bo_nen: bool):
        b = lay_ban(self.sach, ban).reset_index(drop=True)
        X, (y, _) = M.tao_dac_trung(b)[cot_dac_trung(bo_nen)], M.tao_nhan(b)
        chu = [c for c in M.COT_PHAN_LOAI if c in X.columns]
        return M.tao_mo_hinh_phan_loai(M._cot_so(X), chu)[TEN].fit(X, y)

    def du_doan(self, x_h2: pd.DataFrame, ban: str, bo_nen: bool = False) -> dict:
        """{chỉ số dòng của x_h2: mức dự đoán}."""
        if not len(x_h2):
            return {}
        if (ban, bo_nen) not in self._nho:
            self._nho[(ban, bo_nen)] = self._hoc(ban, bo_nen)
        X = x_h2[cot_dac_trung(bo_nen)]
        M.kiem_tra_cot_cam(X.columns)
        X = X.apply(lambda c: c if c.name in M.COT_PHAN_LOAI else pd.to_numeric(c, errors="coerce"))
        return dict(zip(x_h2.index, self._nho[(ban, bo_nen)].predict(X).astype(int)))
