"""Loại một người khỏi diện rút mẫu chấm tay và phân tích hướng 2 (logic cho scripts/mark_excluded.py).

Không đổi data_label, không xóa gì: chỉ thêm hai trường vào participants (loai_khoi_mau, ly_do_loai).
Bài làm vẫn còn nguyên và AI vẫn chấm. Gỡ đánh dấu (undo) là bỏ hai trường đó.
"""
import csv
from collections import Counter

from . import config, rating_sample as rs
from .audit import write_audit
from .research_store import COL_MA, COL_NGUOI, chuan_hoa_ma

NGUOI_THUC_HIEN = {"username": "script:mark_excluded", "role": "script"}
COT_BAT_BUOC = ("ma_tham_gia", "ly_do")


def doc_file(duong) -> dict:
    """{mã tham gia: lý do} từ CSV có cột ma_tham_gia, ly_do. Thiếu cột hay thiếu giá trị thì báo lỗi."""
    with open(duong, encoding="utf-8-sig", newline="") as f:
        doc = csv.DictReader(f)
        if not set(COT_BAT_BUOC) <= set(doc.fieldnames or []):
            raise ValueError("File CSV cần có cột ma_tham_gia và ly_do")
        kq = {}
        for i, dong in enumerate(doc, start=2):
            ma, ly_do = chuan_hoa_ma(dong["ma_tham_gia"] or ""), (dong["ly_do"] or "").strip()
            if not ma or not ly_do:
                raise ValueError(f"Dòng {i} thiếu mã hoặc lý do")
            kq[ma] = ly_do
    return kq


def _tim_nguoi(db, ma: str) -> list:
    """participants nhãn that dùng mã này (thường đúng một người)."""
    ban_ghi = db[COL_MA].find_one({"code": ma}, {"_id": 1})
    if not ban_ghi:
        return []
    loc = {"code_id": ban_ghi["_id"], **rs._bo_loc_nhan(config.NHAN_MAC_DINH)}
    return list(db[COL_NGUOI].find(loc, {"loai_khoi_mau": 1}))


def ke_hoach(db, ly_do: dict, undo: bool = False) -> dict:
    """Chỉ ĐỌC. Người sẽ đổi và các số đếm. Gỡ (undo) chỉ đụng người đang bị đánh dấu."""
    doi, khop, khong_thay = [], 0, 0
    for ma, ld in ly_do.items():
        nguoi = _tim_nguoi(db, ma)
        khop += bool(nguoi)
        khong_thay += not nguoi
        doi += [(p["_id"], ld) for p in nguoi if bool(p.get("loai_khoi_mau")) is undo]
    return {"doc": len(ly_do), "khop": khop, "khong_thay": khong_thay, "theo_ly_do": dict(Counter(ly_do.values())), "doi": doi}


def ap_dung(db, kh: dict, undo: bool = False) -> int:
    """GHI: đánh dấu hoặc gỡ đánh dấu, ghi một dòng audit_log (chỉ số đếm). Trả số người đã đổi."""
    for pid, ly_do in kh["doi"]:
        lenh = {"$unset": {"loai_khoi_mau": "", "ly_do_loai": ""}} if undo else {"$set": {"loai_khoi_mau": True, "ly_do_loai": ly_do}}
        db[COL_NGUOI].update_one({"_id": pid}, lenh)
    chi_tiet = {"doc": kh["doc"], "khop": kh["khop"], "khong_thay": kh["khong_thay"], "theo_ly_do": kh["theo_ly_do"],
                "da_doi": len(kh["doi"]), "database": db.name}
    write_audit(db, NGUOI_THUC_HIEN, "unmark_excluded" if undo else "mark_excluded", COL_NGUOI, None, chi_tiet)
    return len(kh["doi"])
