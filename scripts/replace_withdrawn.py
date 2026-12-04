"""Thay người đã rút dữ liệu khỏi một đợt chấm. Chạy SAU khi đã xóa người đó ở web quản trị (Người tham gia > Xóa).

  python scripts/replace_withdrawn.py --find-code MA_THAM_GIA    # chỉ ĐỌC: tìm ID người tham gia để dán vào ô tìm kiếm trên web
  python scripts/replace_withdrawn.py --batch TEN_DOT            # chỉ XEM (mặc định)
  python scripts/replace_withdrawn.py --batch TEN_DOT --apply    # ghi thật

--apply cần bản sao lưu < 24 giờ và gõ câu xác nhận. Chỉ in số lượng, mã bài và (với --find-code) ID người tham gia; không in tên, email, IP, mã tham gia.
"""
import argparse
import sys

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, rating_replace as rr, relabel_pilot as rp
from sparkmind.db import lay_db
from sparkmind.research_store import LoiNghiepVu

LOI = {"dot_khong_co": "không có đợt này", "dot_da_khoa": "đợt đang khóa, hãy mở khóa trên web rồi chạy lại",
       "dot_khong_co_thu_tu": "đợt này rút trước khi có danh sách thứ tự (ví dụ đợt chấm thử), không thay người được"}


def in_ke_hoach(kh: dict) -> None:
    dot = kh["dot"]
    print(f"Database: {config.MONGODB_DB} | đợt: {dot['name']} | nhãn: {dot['data_label']} | seed: {dot['seed']}")
    print(f"  Người trong mẫu: {len(dot['trong_mau'])}; đã rút dữ liệu (không còn trong database): {len(kh['rut'])}")
    print(f"  Sẽ thay: {len(kh['thay'])}; không thay được: {kh['khong_thay']}; dự bị còn lại sau khi thay: {kh['du_bi_sau']}")
    print(f"  Đã thay ở các lần trước: {dot['so_da_thay']}; không thay được: {dot['so_khong_thay']}")
    if kh["muc_sot"]:
        print(f"  CẢNH BÁO: còn {kh['muc_sot']} mục chấm của người đã rút (họ bị xóa không qua web quản trị?). Script không xóa gì.")


def ghi_that(db, kh: dict) -> None:
    """Kiểm tra sao lưu, hỏi xác nhận rồi ghi."""
    if rp.ban_sao_luu_gan_day(db) is None:
        sys.exit("Không thấy bản sao lưu trong 24 giờ gần nhất. Hãy chạy trước: python scripts/backup_mongo.py")
    if input(f"\nSẽ thay {len(kh['thay'])} người. Gõ {rr.CAU_XAC_NHAN} để xác nhận: ").strip() != rr.CAU_XAC_NHAN:
        sys.exit("Đã hủy, chưa ghi gì.")
    kq = rr.ap_dung(db, kh)
    print(f"Đã ghi: rút {kq['so_rut']}, thay {kq['so_thay']}, không thay được {kq['so_khong_thay']}.")
    if kq["bai_moi"]:
        print(f"Bài mới ở cuối đợt: {', '.join(kq['bai_moi'])}")
        print(f"Chấm AI cho bài mới: python scripts/ai_score.py --batch {kh['dot']['name']} --apply")


def in_nguoi(kq: dict | None) -> None:
    """Kết quả --find-code."""
    if not kq:
        sys.exit("Không thấy người tham gia nào dùng mã này.")
    print(f"ID người tham gia: {kq['id']}")
    print(f"Có trong đợt chấm: {', '.join(kq['dot']) or '(không có)'}")
    print("Bước tiếp: web quản trị > Người tham gia > dán ID vào ô tìm kiếm > mở bản ghi > Xóa.")


def main(argv=None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # Git Bash trên Windows cần dòng này để in tiếng Việt
    p = argparse.ArgumentParser(description="Thay người rút dữ liệu khỏi đợt chấm (mặc định chỉ xem)")
    viec = p.add_mutually_exclusive_group(required=True)
    viec.add_argument("--batch", help="tên đợt chấm cần thay người")
    viec.add_argument("--find-code", help="mã tham gia của người xin rút: chỉ tìm ID, không ghi gì")
    p.add_argument("--apply", action="store_true", help="ghi thật (cần sao lưu < 24 giờ và gõ xác nhận)")
    a = p.parse_args(argv)
    db = lay_db()
    if a.find_code:
        return in_nguoi(rr.tim_theo_ma(db, a.find_code))
    try:
        kh = rr.ke_hoach(db, a.batch)
        in_ke_hoach(kh)
        if not kh["rut"]:
            return print("\nKhông có ai cần thay.")
        if not a.apply:
            return print("\nDRY-RUN: chưa ghi gì. Thêm --apply để ghi thật (sau khi chạy python scripts/backup_mongo.py).")
        ghi_that(db, kh)
    except LoiNghiepVu as e:
        sys.exit(f"LỖI: {LOI.get(e.noi_dung, e.noi_dung)}. Dừng.")


if __name__ == "__main__":
    main()
