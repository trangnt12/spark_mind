"""Dùng mô hình đủ biến của hướng 1 (models/xgb_clf.json, đã lưu, KHÔNG huấn luyện lại) dự đoán mức cho hướng 2.

Dựng đầu vào đúng như lúc huấn luyện, theo models/model_meta.json: điền thiếu bằng trung vị của dữ liệu
huấn luyện, tách cap_hoc thành các cột 0/1, xếp đúng thứ tự cột.
"""
import json

import numpy as np
import pandas as pd
import xgboost as xgb

from . import config
from .modeling import MUC_THU_TU

THU_MUC_MODELS = config.ROOT / "models"


def doc_meta() -> dict:
    return json.loads((THU_MUC_MODELS / "model_meta.json").read_text(encoding="utf-8"))


def dung_ma_tran(x: pd.DataFrame, meta: dict) -> pd.DataFrame:
    """Bảng 35 đặc trưng -> bảng cột đúng thứ tự mô hình. Cấp học lạ ("Không rõ") thì cả ba cột = 0."""
    kq = pd.DataFrame(index=x.index)
    for cot, trung_vi in meta["trung_vi_dien_thieu"].items():
        kq[cot] = pd.to_numeric(x[cot], errors="coerce").fillna(trung_vi).astype(float)
    for cap in meta["cap_hoc_cac_gia_tri"]:
        kq[f"cap_hoc_{cap}"] = (x["cap_hoc"] == cap).astype(float)
    return kq[meta["cot_mo_hinh_theo_thu_tu"]]


def du_doan_muc(x: pd.DataFrame) -> np.ndarray:
    """Mức dự đoán (0 = Thap, 1 = Trung_binh, 2 = Cao) cho từng người."""
    bo = xgb.Booster()
    bo.load_model(str(THU_MUC_MODELS / "xgb_clf.json"))
    xac_suat = bo.predict(xgb.DMatrix(dung_ma_tran(x, doc_meta())))
    return np.asarray(xac_suat).reshape(len(x), len(MUC_THU_TU)).argmax(axis=1)
