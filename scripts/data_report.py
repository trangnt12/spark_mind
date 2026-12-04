"""Báo cáo số liệu thu thập (CHỈ ĐỌC MongoDB): in ra màn hình và lưu outputs/data_report.md.

  python scripts/data_report.py                       # lưu vào outputs/data_report.md
  python scripts/data_report.py --out <đường_dẫn.md>  # lưu chỗ khác

Chỉ in số tổng hợp, không in tên, email, IP, mã tham gia. Mặc định chỉ tính nhãn that (thiếu nhãn coi như that).
"""
import argparse
import sys
from pathlib import Path

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, report_chung as rc, report_co_mau, report_gia_dinh, report_huong1
from sparkmind import report_luong, report_luu_y, report_nhan
from sparkmind.db import lay_db
from sparkmind.thoi_gian import utc_now

FILE_MAC_DINH = config.ROOT / "outputs" / "data_report.md"


def dau_trang(db_ten: str, luc_vn) -> str:
    return ("# Báo cáo số liệu SparkMind\n\n"
            f"- **Đọc lúc: {luc_vn:%d/%m/%Y %H:%M:%S} (giờ Việt Nam)**\n"
            f"- Database: `{db_ten}`. Chỉ đọc, không ghi hay xóa gì.\n"
            "- Hướng 2 chỉ tính `data_label = that` (thiếu nhãn coi như that), trừ mục 2 và 7.\n"
            "- Tạo lại: `python scripts/data_report.py`\n")


def lap_bao_cao(db, luc_vn) -> str:
    """Ghép toàn bộ báo cáo thành một chuỗi markdown."""
    ds, ma = rc.nguoi_that(db), rc.ma_that(db)
    phan = [dau_trang(db.name, luc_vn), "# HƯỚNG 2\n",
            report_luong.muc_1(ds), report_nhan.muc_2(db), report_luong.muc_3(ds, ma),
            report_co_mau.muc_4(db, ds), report_co_mau.muc_5(db, ds), report_luong.muc_6(ds, luc_vn.date()),
            report_nhan.muc_7(db), report_gia_dinh.muc_8(ds),
            "# HƯỚNG 1\n", report_huong1.muc_9(db), report_luu_y.muc_cuoi(db, ds)]
    return "\n".join(phan)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Báo cáo số liệu thu thập (chỉ đọc)")
    p.add_argument("--out", type=Path, default=FILE_MAC_DINH, help="file markdown kết quả")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # Git Bash trên Windows cần dòng này để in tiếng Việt
    bao_cao = lap_bao_cao(lay_db(), rc.gio_vn(utc_now()))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(bao_cao, encoding="utf-8")
    print(bao_cao)
    print(f"Đã lưu: {a.out}")


if __name__ == "__main__":
    main()
