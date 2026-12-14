"""Tái lập toàn bộ kết quả hướng 1 bằng MỘT lệnh: làm sạch -> mô hình -> SHAP -> bảng, hình.

  python scripts/reproduce_all.py                                        # file Excel gốc (460 form)
  python scripts/reproduce_all.py --du-lieu outputs/freeze/<bản h1>      # bản đóng băng hướng 1
  python scripts/reproduce_all.py --du-lieu <bản h1> --h2 <bản h2>       # thêm hướng 2: kiểm chứng, Q1, kappa, độ nhạy...

Mọi file ghi vào outputs/reproduce/<ngày_giờ>/ (hoặc --out). KHÔNG đụng models/ đang chạy trên web,
không ghi MongoDB. Cần: pip install -r requirements.txt (có jupyter). Chạy mất vài phút đến hơn chục phút.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import _boot  # noqa: F401  (cho phép import sparkmind)
import nbformat
from nbclient import NotebookClient

import make_contrib_thresholds
import train_b4
import train_rf
import validate_h2
import export_h2_features
import analyze_h2
from sparkmind import config, freeze_load, h2_export, h2_predict, ket_qua, nguon

NOTEBOOKS = ("01_data_cleaning", "02_descriptive_stats", "03_models", "04_shap")


def chay_notebook(ten: str, out: Path) -> None:
    """Chạy một notebook từ đầu đến cuối; bản đã chạy (có kết quả) lưu vào out/notebooks, bản gốc giữ nguyên."""
    bat_dau = time.time()
    nb = nbformat.read(config.ROOT / "notebooks" / f"{ten}.ipynb", as_version=4)
    NotebookClient(nb, timeout=None, kernel_name="python3",
                   resources={"metadata": {"path": str(config.ROOT / "notebooks")}}).execute()
    (out / "notebooks").mkdir(parents=True, exist_ok=True)
    nbformat.write(nb, out / "notebooks" / f"{ten}.ipynb")
    print(f"  xong notebook {ten} ({time.time() - bat_dau:.0f} giây)", flush=True)


def mo_hinh_phu(out: Path) -> None:
    """Mô hình B4, Random Forest và ngưỡng nhỏ/vừa/lớn, ghi vào out/models (XGBoost đủ biến do notebook 04 ghi)."""
    thu_muc = out / "models"
    train_b4.main(thu_muc)
    train_rf.main(thu_muc)
    make_contrib_thresholds.main(thu_muc)


def kiem_chung_h2(thu_muc_h2: str, out: Path) -> None:
    """Xuất đặc trưng từ bản đóng băng h2 rồi kiểm chứng bằng mô hình vừa tái lập (out/models)."""
    h2 = out / "h2"
    export_h2_features.luu(*h2_export.lap_bang(freeze_load.doc_nguoi_h2(thu_muc_h2)), h2)
    cu, h2_predict.THU_MUC_MODELS = h2_predict.THU_MUC_MODELS, out / "models"
    try:
        validate_h2.main(h2)
    finally:
        h2_predict.THU_MUC_MODELS = cu


def tham_so(argv=None):
    p = argparse.ArgumentParser(description="Tái lập bảng, hình, mô hình từ một lệnh")
    p.add_argument("--du-lieu", type=Path, help="thư mục bản đóng băng h1 (mặc định: file Excel gốc)")
    p.add_argument("--h2", type=Path, help="thư mục bản đóng băng h2 (không bắt buộc)")
    p.add_argument("--out", type=Path, help="thư mục kết quả (mặc định outputs/reproduce/<ngày_giờ>)")
    return p.parse_args(argv)


def main(argv=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    a = tham_so(argv)
    dau = "" if analyze_h2.la_chinh_thuc(a.du_lieu, a.h2) else "TEST_"   # có bản chạy thử thì ghi rõ ở tên thư mục
    out = (a.out or config.ROOT / "outputs" / "reproduce" / f"{dau}{datetime.now():%Y%m%d_%H%M%S}").resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ[nguon.ENV_KET_QUA] = str(out)          # notebook (tiến trình con) đọc hai biến này
    os.environ[nguon.ENV_DU_LIEU] = str(a.du_lieu.resolve()) if a.du_lieu else ""
    print(f"Nguồn: {a.du_lieu or config.RAW_EXCEL}\nKết quả ghi vào: {out}", flush=True)
    for ten in NOTEBOOKS:
        chay_notebook(ten, out)
    mo_hinh_phu(out)
    if a.h2:
        kiem_chung_h2(str(a.h2), out)
        analyze_h2.chay(a.h2, a.du_lieu, out / "tables_md", out / "tables" / "T12_sensitivity_wording.csv")
    print(json.dumps(ket_qua.gom(out), ensure_ascii=False, indent=2))
    ket_qua.in_duong_dan(out)


if __name__ == "__main__":
    main()
