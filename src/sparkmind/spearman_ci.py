"""Tương quan Spearman kèm khoảng tin cậy 95% bằng bootstrap theo NGƯỜI (2000 lần, seed 42)."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

N_BOOT, SEED = 2000, 42


def _rho(a: np.ndarray, b: np.ndarray) -> float:
    """NaN khi quá ít người hoặc một biến chỉ có một giá trị."""
    if len(a) < 3 or np.ptp(a) == 0 or np.ptp(b) == 0:
        return np.nan
    return float(spearmanr(a, b)[0])


def spearman_ci(a, b, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Bỏ người thiếu một trong hai giá trị. Lần lấy lại mẫu không tính được rho thì bỏ qua."""
    cap = pd.DataFrame({"a": list(a), "b": list(b)}).apply(pd.to_numeric, errors="coerce").dropna()
    x, y = cap["a"].to_numpy(float), cap["b"].to_numpy(float)
    rho = _rho(x, y)
    if np.isnan(rho):
        return {"n": len(cap), "rho": np.nan, "ci_thap": np.nan, "ci_cao": np.nan}
    chon = np.random.default_rng(seed).integers(0, len(x), size=(n_boot, len(x)))
    lap = np.array([_rho(x[i], y[i]) for i in chon])
    thap, cao = np.nanpercentile(lap, [2.5, 97.5])
    return {"n": len(cap), "rho": rho, "ci_thap": float(thap), "ci_cao": float(cao)}
