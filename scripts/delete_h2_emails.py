"""Xóa email người tham gia hướng 2 (chạy ngày 23/12/2026). KHÔNG HOÀN TÁC được trên database.

  python scripts/delete_h2_emails.py --dry-run   # chỉ đếm, không ghi gì (cũng là mặc định khi không có tham số)
  python scripts/delete_h2_emails.py --apply     # xóa thật: hỏi xác nhận, tự sao lưu TRƯỚC, rồi mới xóa

Bản sao lưu trước khi xóa nằm ở backups/truoc_xoa_email/<ngày_giờ>/ (CÒN email): backup_mongo.py không tự dọn thư mục này.
Phải xóa nó sau khi hoàn tất đề án và công bố liên quan (docs/decisions.md, mục 14/12/2026).
Chỉ in số đếm, không in email hay chuỗi kết nối.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import backup, config, h2_email
from sparkmind.db import lay_db

TEN_DB_THAT = "spark-mind"


def sao_luu_truoc(db, tong: int) -> None:
    """Sao lưu rồi đối chiếu số người trong bản sao lưu; lệch thì dừng, chưa xóa gì."""
    thu_muc = backup.sao_luu(db, goc=backup.THU_MUC_SAO_LUU / "truoc_xoa_email")
    da_luu = backup.doc_manifest(thu_muc)["collections"].get("participants", {}).get("so_ban_ghi")
    if da_luu != tong:
        sys.exit(f"Bản sao lưu có {da_luu} người, database có {tong}. Dừng, chưa xóa gì.")
    print(f"Đã sao lưu vào {thu_muc}")


def xoa_that(db, so: dict) -> None:
    if db.name != TEN_DB_THAT:
        sys.exit(f"Chỉ được ghi vào database {TEN_DB_THAT}, đang là {db.name}. Dừng.")
    cau = h2_email.CAU_XAC_NHAN
    if input(f"\nSẽ xóa email của {so['con_email']} bản ghi, không hoàn tác được. Gõ {cau} để xác nhận: ").strip() != cau:
        sys.exit("Đã hủy, chưa ghi gì.")
    sao_luu_truoc(db, so["tong"])
    print(f"Đã xóa email của {h2_email.xoa(db)} bản ghi.")
    print(f"Còn lại có email: {h2_email.dem(db)['con_email']} (đúng là 0).")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Xóa email người tham gia hướng 2")
    nhom = p.add_mutually_exclusive_group()
    nhom.add_argument("--dry-run", action="store_true", help="chỉ đếm, không ghi gì (mặc định)")
    nhom.add_argument("--apply", action="store_true", help="xóa thật (tự sao lưu trước, phải gõ xác nhận)")
    a = p.parse_args(argv)
    db = lay_db()
    so = h2_email.dem(db)
    print(f"Database: {config.MONGODB_DB}")
    print(f"Người tham gia: {so['tong']} | bản ghi sẽ bị xóa email: {so['con_email']}")
    if not a.apply:
        print("DRY-RUN: chưa ghi gì. Xóa thật (ngày 23/12): python scripts/delete_h2_emails.py --apply")
    elif so["con_email"]:
        xoa_that(db, so)
    else:
        print("Không còn email nào để xóa.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")   # Git Bash trên Windows cần dòng này để in tiếng Việt
    main()
