"""Xóa mọi mã nhãn "thu" cùng dữ liệu người chơi của chúng.

  python scripts/delete_thu_data.py            # mặc định chỉ XEM (dry-run), không ghi gì
  python scripts/delete_thu_data.py --apply    # xóa thật: cần sao lưu < 24 giờ và gõ XOA DU LIEU THU

Không đụng nhãn that / pilot, đợt chấm hay survey_form1. Không in tên, email, IP, chuỗi kết nối.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, delete_thu_data as dt, relabel_pilot as rp
from sparkmind.db import lay_db

TEN_DB_THAT = "spark-mind"


def in_ke_hoach(kh: list) -> None:
    """In từng mã, số bản ghi liên quan và tổng theo bảng."""
    print(f"Database: {config.MONGODB_DB}")
    for m in kh:
        so = ", ".join(f"{b} {n}" for b, n in m["so"].items() if n)
        print(f"  {m['code']}: {so} => {'GIỮ: ' + '; '.join(m['tu_choi']) if m['tu_choi'] else 'xóa'}")
    print(f"Tổng: {len(kh)} mã nhãn thu, được xóa {sum(not m['tu_choi'] for m in kh)}.")
    print("Số bản ghi sẽ xóa:", dt.tong_so(kh))


def xoa_that(db, kh: list) -> None:
    """Kiểm tra database và sao lưu, hỏi xác nhận, xóa."""
    if db.name != TEN_DB_THAT:
        sys.exit(f"Chỉ được xóa trên database {TEN_DB_THAT}, đang là {db.name}. Dừng.")
    if rp.ban_sao_luu_gan_day(db) is None:
        sys.exit("Không thấy bản sao lưu trong 24 giờ gần nhất. Hãy chạy trước: python scripts/backup_mongo.py")
    if input(f"\nGõ {dt.CAU_XAC_NHAN} để xác nhận: ").strip() != dt.CAU_XAC_NHAN:
        sys.exit("Đã hủy, chưa xóa gì.")
    print("Đã xóa:", dt.ap_dung(db, kh))


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Xóa mã nhãn thu cùng dữ liệu người chơi")
    p.add_argument("--apply", action="store_true", help="xóa thật (cần sao lưu < 24 giờ và gõ xác nhận)")
    a = p.parse_args(argv)
    db = lay_db()
    kh = dt.ke_hoach(db)
    in_ke_hoach(kh)
    if not a.apply:
        print("DRY-RUN: chưa ghi hay xóa gì.")
    elif any(not m["tu_choi"] for m in kh):
        xoa_that(db, kh)
    else:
        print("Không có mã nào được xóa.")


if __name__ == "__main__":
    main()
