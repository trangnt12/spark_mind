"""Xóa email người tham gia hướng 2 (chỉ trường email của participants). Script gọi: scripts/delete_h2_emails.py.

Chỉ xóa đúng một trường, không xóa bản ghi nào, không đụng bảng khác (trừ một dòng nhật ký chỉ ghi số lượng).
Không đọc, không in giá trị email.
"""
from .audit import write_audit
from .research_store import COL_NGUOI

LOC_CON_EMAIL = {"email": {"$exists": True}}
CAU_XAC_NHAN = "XOA EMAIL"
NGUOI_THUC_HIEN = {"username": "script:delete_h2_emails", "role": "script"}   # không phải người thật


def dem(db) -> dict:
    """{"tong": số người tham gia, "con_email": số bản ghi còn trường email}. Chỉ đếm."""
    return {"tong": db[COL_NGUOI].count_documents({}), "con_email": db[COL_NGUOI].count_documents(LOC_CON_EMAIL)}


def xoa(db) -> int:
    """Xóa trường email của mọi người tham gia, ghi nhật ký. Trả số bản ghi đã sửa. Chạy lại lần hai trả 0."""
    n = db[COL_NGUOI].update_many(LOC_CON_EMAIL, {"$unset": {"email": ""}}).modified_count
    if n:
        write_audit(db, NGUOI_THUC_HIEN, "delete_h2_emails", COL_NGUOI, None, {"so_ban_ghi": n})
    return n
