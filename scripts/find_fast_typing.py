"""Lập danh sách người gõ Game 3 nhanh bất thường (tiêu chí "toc_do_nhap"). CHỈ ĐỌC MongoDB.

  python scripts/find_fast_typing.py

Ghi hai file CSV (ma_tham_gia, ly_do) vào outputs/ (không lên GitHub), ghi đè file cũ:
  loai_khoi_mau_toc_do.csv     quy tắc chính (cả hai ô): dùng cho scripts/mark_excluded.py
  loai_khoi_mau_toc_do_1o.csv  quy tắc nới (ít nhất một ô): CHỈ để phân tích độ nhạy, không đánh dấu
Màn hình chỉ in số đếm, không in mã. Chạy lại sau khi thu xong và trước khi rút mẫu.
"""
import csv
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
import numpy as np

from sparkmind import config, rating_sample, typing_speed as ts
from sparkmind.db import lay_db

THU_MUC = config.ROOT / "outputs"
TEN_CHINH, TEN_NOI = "loai_khoi_mau_toc_do.csv", "loai_khoi_mau_toc_do_1o.csv"


def ghi_csv(duong, cac_ma: list) -> None:
    with open(duong, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ma_tham_gia", "ly_do"])
        w.writerows([ma, config.LY_DO_TOC_DO_NHAP] for ma in cac_ma)


def in_phan_vi(cac_o: dict) -> None:
    """Phân vị tốc độ của các ô đủ số ký tự tối thiểu."""
    ds = [ts.toc_do(o) for o_cua in cac_o.values() for o in o_cua
          if len(o["noi_dung"].strip()) >= config.TOC_DO_NHAP_KY_TU_TOI_THIEU]
    huu_han = [x for x in ds if np.isfinite(x)]
    print(f"\nSố ô đủ {config.TOC_DO_NHAP_KY_TU_TOI_THIEU} ký tự: {len(ds)} (đo được 0 giây: {len(ds) - len(huu_han)})")
    print("| Phân vị | Ký tự/giây |\n|---|---|")
    for p in (50, 75, 90, 95, 99):
        print(f"| {p}% | {np.percentile(huu_han, p):.2f} |" if huu_han else f"| {p}% | - |")


def main(db=None, thu_muc=THU_MUC) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    db = db if db is not None else lay_db()
    cac_o = ts.cac_o_game3(db)
    hai_o, mot_o = ts.chon_nguoi(cac_o)
    du_dk = rating_sample.nguoi_vao_mau_that(db)
    print(f"Database: {db.name} | người nhãn that đã nộp game 3: {len(cac_o)}")
    print(f"Đủ điều kiện rút mẫu hiện tại (đã trừ người đã đánh dấu loại): {len(du_dk)}")
    print("| Quy tắc | Toàn bộ | Trong số đủ điều kiện rút | Đủ điều kiện còn lại |\n|---|---|---|---|")
    for ten, nhom, tep in (("Chính (hai ô)", hai_o, TEN_CHINH), ("Nới (ít nhất một ô)", mot_o, TEN_NOI)):
        print(f"| {ten} | {len(nhom)} | {len(nhom & du_dk)} | {len(du_dk - nhom)} |")
        ghi_csv(thu_muc / tep, ts.ma_cua_nguoi(db, nhom))
    in_phan_vi(cac_o)
    print(f"\nĐã ghi: {thu_muc / TEN_CHINH}\nĐã ghi: {thu_muc / TEN_NOI}")


if __name__ == "__main__":
    main()
