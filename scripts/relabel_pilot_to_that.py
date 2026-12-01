"""Đổi nhãn data_label "pilot" -> "that" cho người pilot ĐÃ HOÀN THÀNH (cùng toàn bộ dữ liệu con và mã tham gia của họ).

  python scripts/relabel_pilot_to_that.py                         # mặc định chỉ XEM (dry-run), không ghi gì
  python scripts/relabel_pilot_to_that.py --apply                 # ghi thật: cần có bản sao lưu < 24 giờ và gõ DOI NHAN PILOT
  python scripts/relabel_pilot_to_that.py --apply --xoa-ma-chua-dung   # đồng thời xóa mã pilot CHƯA dùng

Chạy SAU khi người chấm thử xong. Không đụng survey_form1, nhãn thu/that, người chưa hoàn thành, và đợt chấm thử
(rating_items, ratings, rating_batches giữ nhãn pilot). Chạy lại nhiều lần vẫn an toàn. Không in email, tên, IP, chuỗi kết nối.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, relabel_pilot as rp
from sparkmind.db import lay_db


def in_ke_hoach(kh: dict, xoa: bool) -> None:
    """In kế hoạch: số bản ghi theo bảng, số người, người chưa xong, mã chưa dùng."""
    print(f"Database: {config.MONGODB_DB}")
    print(f"{'bảng':<20}{'sẽ đổi pilot -> that':>22}")
    for bang, n in kh["so_ban_ghi"].items():
        print(f"{bang:<20}{n:>22}")
    print(f"Số người pilot đã hoàn thành sẽ đổi: {kh['so_nguoi']}  (lô mã: {', '.join(kh['lo']) or 'không có'})")
    print(f"Người pilot CHƯA hoàn thành (giữ nhãn pilot, bạn tự quyết): {len(kh['chua_xong'])}")
    for c in kh["chua_xong"]:
        print(f"  người số {c['so']}: dừng ở bước {c['buoc_dung']}")
    ma = kh["ma_chua_dung"]
    print(f"Mã pilot CHƯA dùng: {ma['tong']}" + (" (sẽ bị XÓA vì có --xoa-ma-chua-dung)" if xoa and ma["tong"] else " (giữ nguyên)"))
    for lo, n in sorted(ma["theo_lo"].items()):
        print(f"  lô {lo}: {n} mã")
    print("rating_items, ratings, rating_batches của đợt chấm thử: GIỮ nhãn pilot (không đổi).")


def kiem_tra_truoc_khi_ghi(db) -> None:
    """Dừng nếu không có bản sao lưu của database này trong 24 giờ gần nhất."""
    if rp.ban_sao_luu_gan_day(db) is None:
        sys.exit("Không thấy bản sao lưu nào trong backups/ trong 24 giờ gần nhất. Hãy chạy trước: python scripts/backup_mongo.py")


def thuc_hien(db, kh: dict, xoa: bool) -> None:
    """Ghi thật (đã qua kiểm tra sao lưu và xác nhận), rồi in kết quả tự kiểm tra."""
    if kh["tong"]:
        kq = rp.ap_dung(db, kh)
        for bang, n in kq["da_doi"].items():
            print(f"  {bang}: đã đổi {n}")
        print("Tự kiểm tra: " + ("ĐẠT (không còn pilot đã hoàn thành, tổng số khớp, cờ và thời gian còn nguyên)" if not kq["loi"] else "CÓ LỖI"))
        for loi in kq["loi"]:
            print(f"  LỖI: {loi}")
    if xoa:
        print(f"Đã xóa {rp.xoa_ma_chua_dung(db)} mã pilot chưa dùng.")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Đổi nhãn pilot -> that cho người pilot đã hoàn thành")
    p.add_argument("--apply", action="store_true", help="ghi thật (cần sao lưu < 24 giờ và gõ xác nhận)")
    p.add_argument("--xoa-ma-chua-dung", action="store_true", help="xóa mã pilot CHƯA dùng (mặc định không xóa)")
    a = p.parse_args(argv)
    db = lay_db()
    kh = rp.ke_hoach(db)
    in_ke_hoach(kh, a.xoa_ma_chua_dung)
    can_xoa = a.xoa_ma_chua_dung and kh["ma_chua_dung"]["tong"] > 0
    if not kh["tong"] and not can_xoa:
        print("\nKhông còn gì để đổi.")
        return
    if not a.apply:
        print(f"\nDRY-RUN: chưa ghi gì. Sẽ đổi nhãn {kh['tong']} bản ghi của {kh['so_nguoi']} người.")
        return
    kiem_tra_truoc_khi_ghi(db)
    if input(f"\nSẽ đổi nhãn {kh['tong']} bản ghi. Gõ {rp.CAU_XAC_NHAN} để xác nhận: ").strip() != rp.CAU_XAC_NHAN:
        sys.exit("Đã hủy, chưa ghi gì.")
    thuc_hien(db, kh, can_xoa)


if __name__ == "__main__":
    main()
