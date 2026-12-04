"""Đổi nhãn data_label "that" -> "thu" cho các mã tham gia chỉ định (dữ liệu thử lỡ mang nhãn that).

  python scripts/relabel_participants.py --codes MA1 MA2 --to thu            # mặc định chỉ XEM (dry-run), không ghi gì
  python scripts/relabel_participants.py --codes MA1 MA2 --to thu --apply    # ghi thật: cần sao lưu < 24 giờ và gõ DOI NHAN THU

Chỉ đổi một chiều that -> thu. Không xóa gì. Không in tên, email, IP, chuỗi kết nối.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, du_lieu_thu, relabel_codes as rc, relabel_pilot as rp
from sparkmind.db import lay_db

TEN_DB_THAT = "spark-mind"


def in_mot_ma(m: dict) -> None:
    """In tình trạng và cảnh báo của một mã."""
    print(f"\nMã {m['code']}: {'có tồn tại' if m['ton_tai'] else 'KHÔNG tồn tại'}")
    if m["ton_tai"]:
        print(f"  data_label: mã = {m['nhan_ma']}, người = {m['nhan_nguoi'] or '(không có người)'}")
        print(f"  source: {m['source']}  |  lô: {m['lo'] or '(không có)'}  |  consent_version: {m['consent'] or '-'}  |  hoàn thành: {'có' if m['xong'] else 'chưa'}")
        s, g, c = m["so"], m["so_game"], m["cham"]
        print(f"  participants {s['participants']}, access_codes {s['access_codes']}, form B {s['behavior_answers']}, C1-C5 {s['self_assessment']}")
        print(f"  game1 {g[1]}, game2 {g[2]}, game3 {g[3]}, scores {s['scores']}")
        print(f"  rating_items {c['rating_items']}, ratings {c['ratings']}, ai_scores {c['ai_scores']}")
        print(f"  sẽ đổi that -> thu: {sum(m['se_doi'].values())} bản ghi")
    for cb in m["canh_bao"]:
        print(f"  CẢNH BÁO: {cb}")


def in_anh_huong_xoa(db, kh: dict) -> None:
    """Cho biết nút "Xóa dữ liệu thử" sẽ xóa gì: đang có sẵn (thu + pilot) cộng thêm phần của các mã này."""
    hien_co = du_lieu_thu.xem_truoc(db)
    print("\nNút 'Xóa dữ liệu thử' (web quản trị) xóa TẤT CẢ nhãn thu và pilot, không chọn được theo mã:")
    print(f"{'bảng':<20}{'đang có thu/pilot':>20}{'thêm từ các mã này':>22}")
    for bang, n in hien_co.items():
        them = sum(m["se_doi"].get(bang, 0) for m in kh["ma"])
        print(f"{bang:<20}{n:>20}{them:>22}")
    print(f"Người nhãn pilot đang có: {db['participants'].count_documents({'data_label': 'pilot'})}")


def in_lenh(codes: list) -> None:
    """In các lệnh tiếp theo (chưa chạy)."""
    print("\nDRY-RUN: chưa ghi hay xóa gì. Các bước tiếp theo:")
    print("  1) Sao lưu:   python scripts/backup_mongo.py")
    print(f"  2) Đổi nhãn:  python scripts/relabel_participants.py --codes {' '.join(codes)} --to thu --apply")
    print("  3) Xóa: KHÔNG có script xóa; chức năng sẵn có là nút 'Xóa dữ liệu thử' ở trang tổng quan quản trị (gõ XOA).")
    print("     Đọc bảng ở trên trước: nút này xóa cả mọi bản ghi thu và pilot khác.")


def ghi_that(db, kh: dict) -> None:
    """Kiểm tra sao lưu, hỏi xác nhận, ghi và in kết quả."""
    if db.name != TEN_DB_THAT:
        sys.exit(f"Chỉ được ghi vào database {TEN_DB_THAT}, đang là {db.name}. Dừng.")
    if any(not m["ton_tai"] for m in kh["ma"]):
        sys.exit("Có mã không tồn tại. Kiểm tra lại danh sách mã, chưa ghi gì.")
    if rp.ban_sao_luu_gan_day(db) is None:
        sys.exit("Không thấy bản sao lưu trong 24 giờ gần nhất. Hãy chạy trước: python scripts/backup_mongo.py")
    if input(f"\nSẽ đổi nhãn {kh['tong']} bản ghi. Gõ {rc.CAU_XAC_NHAN} để xác nhận: ").strip() != rc.CAU_XAC_NHAN:
        sys.exit("Đã hủy, chưa ghi gì.")
    for bang, n in rc.ap_dung(db, kh).items():
        print(f"  {bang}: đã đổi {n}")


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Đổi nhãn that -> thu cho các mã tham gia chỉ định")
    p.add_argument("--codes", nargs="+", required=True, help="các mã tham gia, cách nhau bằng dấu cách")
    p.add_argument("--to", required=True, choices=[rc.NHAN_MOI], help="nhãn mới (chỉ cho phép: thu)")
    p.add_argument("--apply", action="store_true", help="ghi thật (cần sao lưu < 24 giờ và gõ xác nhận)")
    a = p.parse_args(argv)
    db = lay_db()
    kh = rc.ke_hoach(db, a.codes)
    print(f"Database: {config.MONGODB_DB}")
    for m in kh["ma"]:
        in_mot_ma(m)
    print(f"\nTổng số bản ghi sẽ đổi: {kh['tong']}")
    if not a.apply:
        in_anh_huong_xoa(db, kh)
        in_lenh([m["code"] for m in kh["ma"]])
    elif kh["tong"]:
        ghi_that(db, kh)
    else:
        print("Không còn gì để đổi.")


if __name__ == "__main__":
    main()
