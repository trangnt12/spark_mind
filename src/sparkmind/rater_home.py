"""Trang chủ người chấm: tiến độ theo BÀI và thống kê cá nhân. CHỈ dữ liệu của chính người gọi.

Không có điểm đã cho (tránh người chấm tự ép điểm), không có điểm người kia, điểm AI, kappa, người chơi, nhãn dữ liệu hay seed.
Bài đang dở = đã lưu nhưng chưa chấm đủ mọi mục. Thời gian ước tính dựa vào thời gian chấm của CHÍNH người này.
"""
from . import rater_thong_ke, rating_bai
from .thoi_gian import utc_now
from .user_store import COL_USERS

TRUONG_TRANG_CHU = ("tong", "xong", "dang_do", "chua", "tb_giay", "con_lai_giay", "tiep_ma", "dot")   # danh sách trắng: không trả danh sách bài


def trang_chu(db, user: dict) -> dict:
    """Dữ liệu trang chủ của người chấm `user` (chỉ đọc các đợt được giao cho người này)."""
    co_bai = user.get("role") == "rater"   # admin xem thử trang nhưng không được giao bài
    d = rating_bai.danh_sach_bai(db, user["username"]) if co_bai else rating_bai.RONG
    them = rater_thong_ke.thong_ke(db, user["username"]) if co_bai else rater_thong_ke.RONG
    return {"ten": user.get("display_name") or user["username"], **{k: d[k] for k in TRUONG_TRANG_CHU}, **them, "co_dot": bool(d["tong"]),
            "da_xem_huong_dan": bool(user.get("rater_guide_seen_at"))}


def danh_dau_da_xem(db, user: dict) -> dict:
    """Ghi nhớ theo tài khoản: đã xem hướng dẫn (lần đầu thì ghi giờ, các lần sau giữ nguyên)."""
    db[COL_USERS].update_one({"_id": user["_id"], "rater_guide_seen_at": None}, {"$set": {"rater_guide_seen_at": utc_now()}})
    return {"ok": True}
