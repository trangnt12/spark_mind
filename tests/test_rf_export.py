"""Random Forest lưu dạng JSON nén: dự đoán bằng numpy phải trùng sklearn; kiểm chứng ngoài mẫu có cả hai mô hình."""
import json

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from sparkmind import h2_predict, rf_export, modeling as M


def test_nap_lai_trung_sklearn(tmp_path):
    rng = np.random.default_rng(1)
    x, y = rng.random((120, 6)), rng.integers(0, 3, 120)
    rung = RandomForestClassifier(n_estimators=30, min_samples_leaf=3, class_weight="balanced_subsample", random_state=42).fit(x, y)
    rf_export.luu(rf_export.xuat(rung), tmp_path / "a.json.gz")
    moi = rng.random((50, 6))
    assert np.abs(rf_export.xac_suat(rf_export.nap(tmp_path / "a.json.gz"), moi) - rung.predict_proba(moi)).max() < 1e-9


def test_mo_hinh_da_luu_dung_cau_hinh_da_so_sanh():
    meta = h2_predict.doc_meta_rf()
    xgb = h2_predict.doc_meta()
    assert meta["tham_so"]["n_estimators"] == 500 and meta["tham_so"]["min_samples_leaf"] == 3
    assert meta["tham_so"]["class_weight"] == "balanced_subsample" and meta["tham_so"]["random_state"] == 42
    assert meta["so_dong"] == xgb["so_dong"] and meta["cot_mo_hinh_theo_thu_tu"] == xgb["cot_mo_hinh_theo_thu_tu"]
    for ten in ("Random Forest", "XGBoost"):
        assert abs(meta["macro_f1_cv_5x10"][ten] - xgb["macro_f1_cv_5x10"][ten]) < 0.005    # tái lập đúng số đã so sánh
    assert len(rf_export.nap(h2_predict.THU_MUC_MODELS / h2_predict.FILE_RF)["cay"]) == 500


def test_du_doan_rf_tren_dau_vao_h2():
    x = pd.DataFrame([{c: 1.0 for c in M.DAC_TRUNG} | {"cap_hoc": "THPT"}] * 3)
    kq = h2_predict.du_doan_muc_rf(x)
    assert len(kq) == 3 and set(kq) <= {0, 1, 2}
