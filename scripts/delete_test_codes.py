"""Xóa mã tham gia thử (data_label = thu, chưa có bản ghi liên quan) khỏi access_codes.

  python scripts/delete_test_codes.py --codes MA1 MA2            # mặc định chỉ XEM (dry-run), không ghi gì
  python scripts/delete_test_codes.py --codes MA1 MA2 --apply    # xóa thật: cần sao lưu < 24 giờ và gõ XOA MA THU

Chỉ xóa trong access_codes. Không in tên, email, IP, chuỗi kết nối.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, delete_codes as dc, relabel_pilot as rp
from sparkmind.db import lay_db

TEN_DB_THAT = "spark-mind"


def in_mot_ma(m: dict) -> None:
    """In tình trạng, số bản ghi liên quan và kết luận của một mã."""
    print(f"\nMã {m['code']}: {'có tồn tại' if m['ton_tai'] else 'KHÔNG tồn tại'}")
    if m["ton_tai"]:
        print(f"  data_label: {m['nhan']}  |  source: {m['source']}  |  lô: {m['lo'] or '(không có)'}"
              f"  |  đã dùng: {'có' if m['da_dung'] else 'chưa'}")
        print("  " + ", ".join(f"{b} {n}" for b, n in m["so"].items()))
    for ly_do in m["tu_choi"]:
        print(f"  CẢNH BÁO: {ly_do}")
    print(f"  => {'KHÔNG xóa' if m['tu_choi'] else 'ĐƯỢC xóa'}")


def xoa_that(db, kh: list, so_duoc: int) -> None:
    """Kiểm tra database và sao lưu, hỏi xác nhận, xóa."""
    if db.name != TEN_DB_THAT:
        sys.exit(f"Chỉ được xóa trên database {TEN_DB_THAT}, đang là {db.name}. Dừng.")
    if rp.ban_sao_luu_gan_day(db) is None:
        sys.exit("Không thấy bản sao lưu trong 24 giờ gần nhất. Hãy chạy trước: python scripts/backup_mongo.py")
    if input(f"\nSẽ xóa {so_duoc} mã. Gõ {dc.CAU_XAC_NHAN} để xác nhận: ").strip() != dc.CAU_XAC_NHAN:
        sys.exit("Đã hủy, chưa xóa gì.")
    print(f"Đã xóa {dc.ap_dung(db, kh)} mã khỏi access_codes.")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Xóa mã tham gia thử khỏi access_codes")
    p.add_argument("--codes", nargs="+", required=True, help="các mã tham gia, cách nhau bằng dấu cách")
    p.add_argument("--apply", action="store_true", help="xóa thật (cần sao lưu < 24 giờ và gõ xác nhận)")
    a = p.parse_args(argv)
    db = lay_db()
    kh = dc.ke_hoach(db, a.codes)
    print(f"Database: {config.MONGODB_DB}")
    for m in kh:
        in_mot_ma(m)
    so_duoc = sum(not m["tu_choi"] for m in kh)
    print(f"\nTổng: {len(kh)} mã, được xóa {so_duoc}, không xóa {len(kh) - so_duoc}.")
    if not a.apply:
        print("DRY-RUN: chưa ghi hay xóa gì.")
    elif so_duoc:
        xoa_that(db, kh, so_duoc)
    else:
        print("Không có mã nào được xóa.")


if __name__ == "__main__":
    main()
