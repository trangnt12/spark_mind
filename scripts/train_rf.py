"""Huấn luyện Random Forest đủ biến (đúng cấu hình đã so sánh ở notebook 03) và lưu vào models/.

  python scripts/train_rf.py            # ghi models/rf_clf.json.gz và models/model_rf_meta.json
  python scripts/train_rf.py --du-lieu outputs/freeze/<bản h1> --out <thư mục khác>   # học trên bản đóng băng

KHÔNG đụng các file XGBoost đã lưu. Dữ liệu: form hướng 1 (Excel gốc, hoặc bản đóng băng), bản config.BAN_CHINH, giống notebook 04.
"""
import json
from datetime import date

import numpy as np
import sklearn

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, h2_predict, modeling as M, nguon, rf_export
from sparkmind.cleaning import lay_ban

TEN = "Random Forest"


def do_cv(X, y) -> dict:
    """macro-F1 trung bình của CV 5 lớp x 10 lần, cùng các lần chia cho cả hai mô hình."""
    mo_hinh = {k: v for k, v in M.tao_mo_hinh_phan_loai(M._cot_so(X)).items() if k in (TEN, "XGBoost")}
    folds = M.chay_cv(X, y, mo_hinh, M.tao_cac_lan_chia(y), "lop")
    return {k: float(v) for k, v in folds.groupby("mo_hinh")["macro_f1"].mean().items()}


def huan_luyen(X, y) -> tuple:
    """(pipeline đã học trên toàn bản chính, danh sách cột sau one-hot)."""
    pipe = M.tao_mo_hinh_phan_loai(M._cot_so(X))[TEN].fit(X, y)
    cot = [t.split("__", 1)[1] for t in pipe.named_steps["tien_xu_ly"].get_feature_names_out()]
    return pipe, cot


def tao_meta(pipe, cot: list, X, f1_cv: dict) -> dict:
    tx, rung = pipe.named_steps["tien_xu_ly"], pipe.named_steps["mo_hinh"]
    tham_so = ("n_estimators", "min_samples_leaf", "class_weight", "random_state", "max_features")
    return {"ngay": date.today().isoformat(), "ten_ban_du_lieu": f"{config.BAN_CHINH} (bản chính của báo cáo)", "so_dong": len(X),
            "cot_mo_hinh_theo_thu_tu": cot,
            "trung_vi_dien_thieu": dict(zip(M._cot_so(X), map(float, tx.named_transformers_["so"].named_steps["dien"].statistics_))),
            "cap_hoc_cac_gia_tri": [str(c) for c in tx.named_transformers_["chu"].categories_[0]],
            "anh_xa_muc": {str(i): m for i, m in enumerate(M.MUC_THU_TU)},
            "tham_so": {k: rung.get_params()[k] for k in tham_so},
            "phien_ban": {"sklearn": sklearn.__version__, "numpy": np.__version__}, "macro_f1_cv_5x10": f1_cv,
            "ghi_chu": "Mô hình dự đoán năng lực sáng tạo TỰ NHẬN THỨC. Chỉ dùng cho phân tích cục bộ, server không dùng."}


def main(thu_muc=None, du_lieu=None) -> None:
    thu_muc = thu_muc or h2_predict.THU_MUC_MODELS
    thu_muc.mkdir(parents=True, exist_ok=True)
    ban = lay_ban(nguon.sach_hop_le(du_lieu), config.BAN_CHINH).reset_index(drop=True)
    X, (y, _) = M.tao_dac_trung(ban), M.tao_nhan(ban)
    f1_cv = do_cv(X, y)
    pipe, cot = huan_luyen(X, y)
    rf_export.luu(rf_export.xuat(pipe.named_steps["mo_hinh"]), thu_muc / h2_predict.FILE_RF)
    meta = {**tao_meta(pipe, cot, X, f1_cv), **nguon.thong_tin_dong_bang(du_lieu)}
    (thu_muc / h2_predict.FILE_RF_META).write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    lech = np.abs(rf_export.xac_suat(rf_export.nap(thu_muc / h2_predict.FILE_RF), h2_predict.dung_ma_tran(X, meta))
                  - pipe.predict_proba(X)).max()
    if not lech < 1e-9:
        raise AssertionError(f"Mô hình nạp lại dự đoán khác bản gốc: lệch {lech:.2e}")
    print(f"n = {len(X)} | macro-F1 CV 5x10: " + ", ".join(f"{k} {v:.3f}" for k, v in f1_cv.items()))
    print(f"Nạp lại khớp bản gốc (lệch {lech:.1e}). File: {(thu_muc / h2_predict.FILE_RF).stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    a = nguon.tham_so_huan_luyen("Huấn luyện Random Forest đủ biến")
    main(a.out, a.du_lieu)
