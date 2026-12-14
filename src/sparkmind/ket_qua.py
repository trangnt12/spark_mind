"""Gom các số chính của một lần chạy reproduce_all vào ket_qua.json (đọc lại từ bảng và meta vừa tạo)."""
import json
from pathlib import Path

import pandas as pd

from . import nguon

BANG_CV = {"chat (bản chính)": "T6_cv_classification_strict.csv", "chinh (bản rộng)": "T6b_cv_classification_main.csv",
           "rat_chat (bản rất chặt)": "T6b_cv_classification_very_strict.csv"}


def _json(duong: Path) -> dict:
    return json.loads(duong.read_text(encoding="utf-8"))


def _cv(tables: Path) -> dict:
    """macro-F1 của Random Forest và XGBoost trên từng bản."""
    kq = {}
    for ban, tep in BANG_CV.items():
        b = pd.read_csv(tables / tep, encoding="utf-8-sig").set_index("mo_hinh")["macro_f1_tb"]
        kq[ban] = {m: float(b[m]) for m in ("Random Forest", "XGBoost")}
    return kq


def gom(out: Path) -> dict:
    """Đọc số từ out/ và ghi out/ket_qua.json."""
    t2 = pd.read_csv(out / "data" / "T2_filter_steps.csv", encoding="utf-8-sig")
    b4 = _json(out / "models" / "model_b4_meta.json")
    kq = {"du_lieu": nguon.thong_tin_dong_bang().get("du_lieu_dong_bang", "file Excel gốc"),
          "bang_loc_form": [int(x) for x in t2["con_lai"]], "macro_f1_cv_5x10": _cv(out / "tables"),
          "b4_cv_5x10": {k: v["tb"] for nhom in ("phan_loai", "hoi_quy") for k, v in b4["cv_5x10"][nhom].items()},
          "b4_dung_khoang_x_tren_10": b4["dung_khoang_x_tren_10"],
          "nguong_do_lon": _json(out / "models" / "do_lon.json")["nguong"]}
    (out / "ket_qua.json").write_text(json.dumps(kq, ensure_ascii=False, indent=2), encoding="utf-8")
    return kq


def in_duong_dan(out: Path) -> None:
    """In nơi tìm từng loại kết quả."""
    print("\nĐường dẫn kết quả:")
    for ten, duong in (("Số chính", out / "ket_qua.json"), ("Bảng", out / "tables"), ("Hình", out / "figures"),
                       ("Ma trận nhầm lẫn (3 bản)", out / "tables" / "T6d_confusion_*.csv"),
                       ("Mô hình", out / "models"), ("Dữ liệu đã làm sạch", out / "data"),
                       ("Notebook đã chạy", out / "notebooks"), ("Kiểm chứng hướng 2", out / "h2" / "h2_validation.md"),
                       ("Bảng Q1, kappa, độ nhạy, thời gian, điểm game", out / "tables_md")):
        if "*" in str(duong) or duong.exists():
            print(f"  {ten}: {duong}")
