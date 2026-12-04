"""Ghi nhận người đồng ý bản v1 đã đọc và đồng ý lại bản v2 (thêm trường consent_reconfirmed).

  python scripts/reconfirm_consent.py --expect 28 --date 2026-12-03 --method "gặp trực tiếp"            # chỉ XEM (dry-run)
  python scripts/reconfirm_consent.py --expect 28 --date 2026-12-03 --method "gặp trực tiếp" --apply    # ghi thật

--include-minors: nâng cả người dưới 18 tuổi (chỉ có lời khai của người tham gia là cha mẹ đồng ý).
--codes-file FILE: chỉ nâng đúng những mã trong file (mỗi dòng một mã), dùng cho người đã được PHỤ HUYNH XÁC NHẬN TRỰC TIẾP;
  người dưới 18 trong file được ghi guardian = phụ huynh xác nhận trực tiếp. --expect = số mã trong file.
  File chứa mã tham gia: đặt trong data/processed/ (không lên GitHub). Không dùng chung với --include-minors.
--apply cần bản sao lưu < 24 giờ và gõ câu xác nhận. Chỉ in số lượng, không in tên, email, IP, mã tham gia.
"""
import argparse
import sys
from datetime import date

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, consent_reconfirm as cr, relabel_pilot as rp
from sparkmind.db import lay_db


def in_ke_hoach(kh: dict) -> None:
    """In số người được chọn, sẽ nâng, bỏ qua; tách theo source."""
    nhom = (("Được chọn (nhãn that, consent v1)", "chon"), ("Sẽ nâng lên v2", "nang"),
            ("Bỏ qua vì dưới 18 tuổi", "bo_qua_duoi_18"), ("Đã xác nhận lại từ trước", "da_co"))
    for ten, khoa in nhom:
        chi_tiet = ", ".join(f"{s}: {c}" for s, c in sorted(cr.theo_source(kh[khoa]).items()))
        print(f"{ten}: {len(kh[khoa])}" + (f"  ({chi_tiet})" if chi_tiet else ""))
    print(f"Trong nhóm sẽ nâng có {sum(cr.la_duoi_18(n) for n in kh['nang'])} người dưới 18 tuổi.")


def ghi_that(db, kh: dict, a) -> None:
    """Kiểm tra sao lưu, hỏi xác nhận rồi ghi."""
    if not kh["nang"]:
        return print("Không còn ai để ghi.")
    if rp.ban_sao_luu_gan_day(db) is None:
        sys.exit("Không thấy bản sao lưu trong 24 giờ gần nhất. Hãy chạy trước: python scripts/backup_mongo.py")
    if kh.get("guardian"):
        print(f"Người dưới 18 trong danh sách sẽ ghi guardian = {kh['guardian']}.")
    if input(f"\nSẽ ghi {len(kh['nang'])} người. Gõ {cr.CAU_XAC_NHAN} để xác nhận: ").strip() != cr.CAU_XAC_NHAN:
        sys.exit("Đã hủy, chưa ghi gì.")
    so = cr.ap_dung(db, kh, a.date, a.method)
    print(f"Đã ghi: từ 18 tuổi {so['tu_18']}, dưới 18 tuổi {so['duoi_18']}.")


def doc_tham_so(argv):
    p = argparse.ArgumentParser(description="Ghi nhận xác nhận lại đồng ý v2 cho người v1 (mặc định dry-run)")
    p.add_argument("--expect", type=int, required=True, help="số người phải được chọn; khác số này thì dừng")
    p.add_argument("--date", required=True, help="ngày xác nhận lại, dạng YYYY-MM-DD")
    p.add_argument("--method", required=True, help="hình thức, vd: gặp trực tiếp, đọc trang Xem chi tiết v2")
    nhom = p.add_mutually_exclusive_group()
    nhom.add_argument("--include-minors", action="store_true", help="nâng cả người dưới 18 tuổi (chỉ có lời khai)")
    nhom.add_argument("--codes-file", help="file mã của người đã được phụ huynh xác nhận trực tiếp, mỗi dòng một mã")
    p.add_argument("--apply", action="store_true", help="ghi thật (cần sao lưu < 24 giờ và gõ xác nhận)")
    a = p.parse_args(argv)
    try:
        date.fromisoformat(a.date)
    except ValueError:
        p.error("--date phải có dạng YYYY-MM-DD")
    if not a.method.strip():
        p.error("--method không được để trống")
    return a


def lap_ke_hoach(db, a) -> dict:
    """Chọn người theo --codes-file (nếu có) hoặc toàn bộ nhóm v1. File sai thì dừng, không in mã."""
    if not a.codes_file:
        return cr.ke_hoach(db, a.include_minors)
    try:
        ma_ds = cr.doc_file_ma(a.codes_file)
    except (OSError, UnicodeError):
        sys.exit(f"LỖI: không đọc được file mã {a.codes_file}. Dừng, chưa ghi gì.")
    kh = cr.ke_hoach_theo_ma(db, ma_ds)
    if kh["dong_loi"]:
        sys.exit(f"LỖI: mã ở dòng {kh['dong_loi']} của file không thuộc người nhãn that có consent v1. Dừng, chưa ghi gì.")
    return kh


def main(argv=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # Git Bash trên Windows cần dòng này để in tiếng Việt
    a = doc_tham_so(argv)
    db = lay_db()
    kh = lap_ke_hoach(db, a)
    gom = "theo file mã" if a.codes_file else ("có" if a.include_minors else "không")
    print(f"Database: {config.MONGODB_DB} | ngày: {a.date} | gồm dưới 18: {gom}")
    in_ke_hoach(kh)
    if len(kh["chon"]) != a.expect:
        sys.exit(f"LỖI: chọn được {len(kh['chon'])} người, khác --expect {a.expect}. Dừng, chưa ghi gì.")
    if not a.apply:
        return print("\nDRY-RUN: chưa ghi gì. Thêm --apply để ghi thật (sau khi chạy python scripts/backup_mongo.py).")
    ghi_that(db, kh, a)


if __name__ == "__main__":
    main()
