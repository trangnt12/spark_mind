"""Kiểm tra các chỉ số độ tin cậy trên dữ liệu giả biết trước đáp án (không cần MongoDB)."""
import numpy as np
import pandas as pd

from sparkmind import reliability as r
from sparkmind.stats_desc import cronbach_alpha

CAU = [f"C{i}" for i in range(1, 6)]


def _mot_nhan_to(n: int = 20000) -> pd.DataFrame:
    """Mỗi câu = nhân tố chung + nhiễu cùng phương sai 1: tương quan 0.5, alpha = omega = 25/30."""
    rng = np.random.default_rng(1)
    return pd.DataFrame(rng.normal(size=(n, 1)) + rng.normal(size=(n, 5)), columns=CAU)


def test_nam_cau_giong_het_alpha_bang_1():
    x = pd.DataFrame({c: [1, 2, 3, 4, 5, 3] for c in CAU})
    kq = r.phan_tich(x, so_lan=200)
    assert np.isclose(kq["alpha"], 1) and np.isclose(kq["ci_duoi"], 1) and np.isclose(kq["ci_tren"], 1)
    assert np.allclose(kq["tung_cau"]["item_total_hieu_chinh"], 1)


def test_dap_an_ly_thuyet_alpha_va_omega():
    x = _mot_nhan_to()
    assert abs(cronbach_alpha(x)[0] - 25 / 30) < 0.01
    assert abs(r.omega_mcdonald(x) - 25 / 30) < 0.01


def test_cau_nhieu_keo_alpha_xuong():
    x = _mot_nhan_to(2000)
    x["C5"] = np.random.default_rng(2).normal(size=len(x))   # C5 không liên quan các câu khác
    t = r.bang_tung_cau(x).set_index("cau")
    assert t.loc["C5", "alpha_khi_bo_cau"] > cronbach_alpha(x)[0]
    assert abs(t.loc["C5", "item_total_hieu_chinh"]) < 0.1


def test_bootstrap_lap_lai_duoc_va_chua_alpha():
    x = _mot_nhan_to(200)
    ci = r.bootstrap_ci(x, so_lan=500)
    assert ci == r.bootstrap_ci(x, so_lan=500)
    assert ci[0] < cronbach_alpha(x)[0] < ci[1]


def test_bo_nguoi_thieu_cau_va_tap_rong():
    x = _mot_nhan_to(50)
    x.iloc[:3, 0] = np.nan
    kq = r.phan_tich(x, so_lan=100)
    assert (kq["n_tong"], kq["n"], kq["n_bo"]) == (50, 47, 3)
    rong = r.phan_tich(pd.DataFrame(columns=CAU))
    assert rong["n"] == 0 and np.isnan(rong["alpha"])
