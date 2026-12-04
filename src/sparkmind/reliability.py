"""Độ tin cậy nội tại của một thang đo: bootstrap alpha, item-total hiệu chỉnh, alpha khi bỏ câu, omega.
Chỉ TÍNH trên bảng số đưa vào; không đọc, không ghi dữ liệu. Công thức alpha dùng lại ở stats_desc.py."""
import numpy as np
import pandas as pd
from sklearn.decomposition import FactorAnalysis

from .stats_desc import cronbach_alpha

HAT_NGAU_NHIEN = 42      # hạt ngẫu nhiên cố định: chạy lại ra đúng cùng khoảng tin cậy
SO_LAN_BOOTSTRAP = 5000
MIN_N_OMEGA = 10         # ít hơn số người này thì không khớp mô hình một nhân tố


def bootstrap_ci(items: pd.DataFrame, so_lan: int = SO_LAN_BOOTSTRAP, hat: int = HAT_NGAU_NHIEN) -> tuple:
    """Khoảng tin cậy 95% của alpha: lấy mẫu lại người trả lời (có hoàn lại), lấy phân vị 2.5% và 97.5%."""
    x = items.dropna().to_numpy(dtype=float)
    n, k = x.shape
    rng = np.random.default_rng(hat)
    mau = x[rng.integers(0, n, size=(so_lan, n))]          # (số lần, n người, k câu)
    tong_ps_cau = mau.var(axis=1, ddof=1).sum(axis=1)
    ps_tong = mau.sum(axis=2).var(axis=1, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):   # mẫu lại mà mọi người cùng tổng điểm thì bỏ qua
        a = k / (k - 1) * (1 - tong_ps_cau / ps_tong)
    a = a[np.isfinite(a)]
    return float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))


def bang_tung_cau(items: pd.DataFrame) -> pd.DataFrame:
    """Mỗi câu: tương quan Pearson với tổng các câu CÒN LẠI, và alpha khi bỏ câu đó."""
    x = items.dropna().astype(float)
    ra = []
    for c in x.columns:
        con_lai = x.drop(columns=c)
        ra.append({"cau": c, "trung_binh": x[c].mean(), "do_lech_chuan": x[c].std(ddof=1),
                   "item_total_hieu_chinh": x[c].corr(con_lai.sum(axis=1)),
                   "alpha_khi_bo_cau": cronbach_alpha(con_lai)[0]})
    return pd.DataFrame(ra)


def omega_mcdonald(items: pd.DataFrame) -> float:
    """Omega tổng từ mô hình MỘT nhân tố (ước lượng hợp lý cực đại, scikit-learn):
    omega = (tổng hệ số tải)^2 / ((tổng hệ số tải)^2 + tổng phương sai riêng). Không tính được thì trả NaN."""
    x = items.dropna().to_numpy(dtype=float)
    if len(x) < MIN_N_OMEGA or (x.std(axis=0) == 0).any():
        return float("nan")
    fa = FactorAnalysis(n_components=1, tol=1e-8, max_iter=10000, svd_method="lapack").fit(x)
    chung = fa.components_[0].sum() ** 2
    return float(chung / (chung + fa.noise_variance_.sum()))


def phan_tich(items: pd.DataFrame, so_lan: int = SO_LAN_BOOTSTRAP) -> dict:
    """Gộp mọi chỉ số cho một tập. Chỉ dùng người trả lời ĐỦ mọi câu; ghi số người bị bỏ."""
    x = items.dropna().astype(float)
    kq = {"n_tong": len(items), "n": len(x), "n_bo": len(items) - len(x)}
    if len(x) < 3 or x.sum(axis=1).var(ddof=1) == 0:       # quá ít người hoặc không ai khác ai: không tính
        return {**kq, "alpha": np.nan, "ci_duoi": np.nan, "ci_tren": np.nan, "omega": np.nan, "tung_cau": None}
    duoi, tren = bootstrap_ci(x, so_lan)
    return {**kq, "alpha": cronbach_alpha(x)[0], "ci_duoi": duoi, "ci_tren": tren,
            "omega": omega_mcdonald(x), "tung_cau": bang_tung_cau(x)}
