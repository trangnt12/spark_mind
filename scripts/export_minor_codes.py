"""Xuất mã của người dưới 18 tuổi (đồng ý v1, chưa xác nhận lại, chưa rút) ra outputs/minor_codes_pending.txt.

  python scripts/export_minor_codes.py

CHỈ ĐỌC database. File có mã tham gia (bí mật, nằm trong outputs/, không commit). Terminal chỉ in số đếm và đường dẫn.
Định dạng file: mỗi dòng một mã, đúng cái reconfirm_consent.py --codes-file đọc.
"""
import sys
from pathlib import Path

import _boot  # noqa: F401  (cho phép import sparkmind)
from sparkmind import config, consent_minors as cm, consent_reconfirm as cr, research_store as kho
from sparkmind.db import lay_db
from sparkmind.report_chung import LOC_THAT

DUONG_RA = Path(__file__).resolve().parents[1] / "outputs" / "minor_codes_pending.txt"


def so_da_rut(db) -> int:
    """Mã nhãn that đã dùng nhưng không còn bản ghi participants (người bị xóa khi rút dữ liệu). Không biết được tuổi hay bản v1."""
    con = {n["code_id"] for n in db[kho.COL_NGUOI].find({}, {"code_id": 1})}
    return sum(1 for m in db[kho.COL_MA].find({**LOC_THAT, "is_used": True}, {"_id": 1}) if m["_id"] not in con)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    db = lay_db()
    ma_theo_id = {m["_id"]: m["code"] for m in db[kho.COL_MA].find({}, {"code": 1})}
    kq = cm.loc_can_xac_nhan(cr.chon_nguoi(db), ma_theo_id)
    DUONG_RA.parent.mkdir(exist_ok=True)
    DUONG_RA.write_text("".join(m + "\n" for m in kq["ma"]), encoding="utf-8")
    print(f"Database: {config.MONGODB_DB}")
    print(f"Tổng người v1: {kq['tong_v1']}\nDưới 18: {kq['duoi_18']}\nĐã xác nhận lại: {kq['da_xac_nhan_lai']}")
    print(f"Đã rút (mã đã dùng, không còn participants): {so_da_rut(db)}\nKhông xác định tuổi: {kq['khong_ro_tuoi']}")
    print(f"Số mã ghi ra file: {len(kq['ma'])}\nFile: {DUONG_RA}")


if __name__ == "__main__":
    main()
