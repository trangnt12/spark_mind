"""Đánh dấu (hoặc gỡ đánh dấu) người bị loại khỏi diện rút mẫu và phân tích hướng 2.

  python scripts/mark_excluded.py --file outputs/loai_khoi_mau_toc_do.csv                 # mặc định chỉ XEM (dry-run)
  python scripts/mark_excluded.py --file outputs/loai_khoi_mau_toc_do.csv --apply         # ghi thật
  python scripts/mark_excluded.py --file outputs/loai_khoi_mau_toc_do.csv --undo --apply  # gỡ đánh dấu

Nên chạy scripts/backup_mongo.py trước khi --apply. Không đổi data_label, không xóa gì. Không in mã, tên, email, IP.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import exclude
from sparkmind.db import lay_db


def in_ke_hoach(kh: dict, undo: bool) -> None:
    """Chỉ in số đếm."""
    print(f"Số mã đọc được: {kh['doc']}")
    print(f"Khớp người tham gia (nhãn that): {kh['khop']}")
    print(f"Không tìm thấy: {kh['khong_thay']}")
    for ly_do, so in kh["theo_ly_do"].items():
        print(f"  Lý do {ly_do}: {so}")
    print(f"Số người sẽ được {'gỡ đánh dấu' if undo else 'đánh dấu loại'}: {len(kh['doi'])}")


def main(argv=None, db=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Đánh dấu người bị loại khỏi mẫu hướng 2")
    p.add_argument("--file", required=True, help="CSV có cột ma_tham_gia, ly_do")
    p.add_argument("--apply", action="store_true", help="ghi thật (mặc định chỉ xem)")
    p.add_argument("--undo", action="store_true", help="gỡ đánh dấu cho các mã trong file")
    a = p.parse_args(argv)
    try:
        ly_do = exclude.doc_file(a.file)
    except (OSError, ValueError) as loi:
        sys.exit(f"Không đọc được file: {loi}")
    db = db if db is not None else lay_db()
    kh = exclude.ke_hoach(db, ly_do, a.undo)
    print(f"Database: {db.name}")
    in_ke_hoach(kh, a.undo)
    if not a.apply:
        return print("DRY-RUN: chưa ghi gì. Thêm --apply để ghi thật.")
    print(f"Đã cập nhật {exclude.ap_dung(db, kh, a.undo)} người.")


if __name__ == "__main__":
    main()
