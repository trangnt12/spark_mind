"""Cờ ba bản cho hướng 2 và kiểm chứng ngoài mẫu. Không dùng MongoDB."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RE / "scripts"))
sys.path.insert(0, str(RE / "src"))
import validate_h2  # noqa: E402
from sparkmind import h2_predict, h2_validate, modeling as M  # noqa: E402
from sparkmind.h2_features import dac_trung  # noqa: E402
from sparkmind.h2_flags import co_ba_ban  # noqa: E402

A = {"grade": "5", "gender": "2"}


def hv(**sua):
    return {"a4": "1", "b1": "1", "b2_frequency": "1", **{f"b4_{i}": 2 + i % 3 for i in range(1, 8)}, **sua}


def c(*muc):
    return {f"c{i}": v for i, v in enumerate(muc, 1)}


def test_ba_ban_theo_luat_huong1():
    co = lambda h, t: tuple(co_ba_ban(A, h, t).values())
    assert co(hv(), c(3, 4, 5, 4, 3)) == (True, True, True)
    assert co(hv(), c(4, 4, 4, 4, 4)) == (True, False, False)                       # một mức ở khối C
    assert co(hv(b4_3=4, b4_4=5), c(3, 4, 5, 4, 3)) == (True, True, False)          # mâu thuẫn
    assert co(hv(**{f"b4_{i}": 4 for i in range(1, 8)}), c(4, 4, 4, 4, 4)) == (False, False, False)
    assert co(hv(a4="3"), c(3, 4, 5, 4, 3)) == (False, False, False)


def test_ma_tran_giong_tien_xu_ly_luc_huan_luyen():
    """So với đúng bộ tiền xử lý của notebook (điền trung vị + one-hot) học trên cùng một bảng."""
    rng = np.random.default_rng(0)
    x = pd.DataFrame({cot: rng.integers(0, 5, 60).astype(float) for cot in M.DAC_TRUNG})
    x["cap_hoc"] = rng.choice(["THCS", "THPT", "Đại học"], 60)
    x.loc[3, "B7_sao_chep"] = np.nan
    tx = M._tien_xu_ly(M._cot_so(x), False).fit(x)
    cot = [t.split("__", 1)[1] for t in tx.get_feature_names_out()]
    meta = {"cot_mo_hinh_theo_thu_tu": cot, "cap_hoc_cac_gia_tri": ["THCS", "THPT", "Đại học"],
            "trung_vi_dien_thieu": dict(zip(M._cot_so(x), tx.named_transformers_["so"].named_steps["dien"].statistics_))}
    assert np.allclose(h2_predict.dung_ma_tran(x, meta).to_numpy(), tx.transform(x))


def test_chay_mo_hinh_that_va_bo_ma_12(tmp_path):
    x = pd.DataFrame([{"ma_an_danh": f"H2-{i}", **dac_trung({"grade": g, "gender": "1"}, hv())}
                      for i, g in enumerate(("5", "8", "12"))])
    y = pd.DataFrame({"ma_an_danh": x.ma_an_danh, "muc": ["Thap", "Trung_binh", "Cao"]})
    co = pd.DataFrame({"ma_an_danh": x.ma_an_danh, "in_chinh": True, "in_chat": [True, True, False], "in_rat_chat": False})
    for ten, b in (("features", x), ("labels", y), ("flags", co)):
        b.to_csv(tmp_path / f"h2_{ten}.csv", index=False, encoding="utf-8-sig")
    kq = h2_validate.bang_ket_qua(h2_validate.gop(x, y, co))
    assert list(kq["n"]) == [3, 2, 3, 2, 2, 2, 0, 0]
    validate_h2.main(tmp_path)
    assert "áp luật hướng 1 lên hướng 2" in (tmp_path / "h2_validation.md").read_text("utf-8")
