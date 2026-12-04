"""Lưu và nạp lại Random Forest KHÔNG dùng pickle/joblib: ghi cấu trúc từng cây ra JSON nén (.json.gz), dự đoán bằng numpy.

Chỉ dùng cho phân tích cục bộ (kiểm chứng ngoài mẫu hướng 2). Server không dùng file này.
"""
import gzip
import json

import numpy as np


def _mot_cay(cay) -> dict:
    """Một cây sklearn -> các mảng: con trái, con phải, biến chia, ngưỡng, xác suất lớp ở mỗi nút."""
    t = cay.tree_
    gia_tri = t.value[:, 0, :]
    gia_tri = gia_tri / gia_tri.sum(axis=1, keepdims=True)
    return {"trai": t.children_left.tolist(), "phai": t.children_right.tolist(), "bien": t.feature.tolist(),
            "nguong": t.threshold.tolist(), "gia_tri": gia_tri.tolist()}


def xuat(rung) -> dict:
    """RandomForestClassifier đã huấn luyện -> dict thuần số."""
    return {"lop": [int(c) for c in rung.classes_], "so_bien": int(rung.n_features_in_),
            "cay": [_mot_cay(c) for c in rung.estimators_]}


def luu(rf: dict, duong_dan) -> None:
    """Ghi JSON nén; mtime=0 để cùng mô hình cho cùng một file."""
    duong_dan.write_bytes(gzip.compress(json.dumps(rf, separators=(",", ":")).encode("utf-8"), mtime=0))


def nap(duong_dan) -> dict:
    return json.loads(gzip.decompress(duong_dan.read_bytes()).decode("utf-8"))


def _la_cua_cay(cay: dict, x: np.ndarray) -> np.ndarray:
    """Cho mỗi dòng đi từ gốc xuống lá; trả xác suất lớp ở lá."""
    trai, phai, bien, nguong = (np.asarray(cay[k]) for k in ("trai", "phai", "bien", "nguong"))
    nut, dong = np.zeros(len(x), dtype=int), np.arange(len(x))
    while True:
        con_di = trai[nut] != -1
        if not con_di.any():
            return np.asarray(cay["gia_tri"])[nut]
        sang_trai = x[dong, np.where(con_di, bien[nut], 0)] <= nguong[nut]
        nut = np.where(con_di, np.where(sang_trai, trai[nut], phai[nut]), nut)


def xac_suat(rf: dict, x) -> np.ndarray:
    """Xác suất từng lớp = trung bình các cây (như sklearn). x: ma trận đã điền thiếu, đúng thứ tự cột."""
    x = np.asarray(x, dtype=np.float32)          # sklearn so ngưỡng trên số float32
    if x.shape[1] != rf["so_bien"] or np.isnan(x).any():
        raise ValueError("Đầu vào sai số cột hoặc còn giá trị thiếu.")
    return sum(_la_cua_cay(c, x) for c in rf["cay"]) / len(rf["cay"])
