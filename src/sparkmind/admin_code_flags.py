"""Cờ chống gian lận của từng MÃ THAM GIA (bảng access_codes) cho trang quản trị.

CHỈ ĐỌC cờ đã lưu ở participants.flags (do flags_store.py ghi mỗi lần người chơi nộp bài). Không tính lại, không ghi gì.
Loại cờ lấy từ flags.tat_ca_co_co_the(): không có loại cờ riêng của file này.
"""
from .research_store import COL_NGUOI

CO_BAT_KY = "any"   # giá trị bộ lọc "Có cờ bất kỳ" (kể cả cờ chỉ để tham khảo)
CO_KHONG = "none"   # giá trị bộ lọc "Không bị đánh cờ" (kể cả mã chưa ai dùng); ngược lại hoàn toàn với "any"
KHOA_LOC = "co"     # tên bộ lọc trong registry (tham số URL f.co)


def loc_theo_co(db, gia_tri: str) -> list:
    """Điều kiện (để thêm vào $and) giữ các mã mà người dùng của mã đó đang bị gắn cờ. Rỗng = Tất cả (có cờ và không có cờ).
    "none" = mã mà người dùng không bị cờ nào, hoặc chưa có người dùng.
    gia_tri đã được kiểm tra là "any", "none" hoặc một chuỗi cờ hợp lệ (admin_query.loc_theo_truong)."""
    if not gia_tri:
        return []
    co_co = {"flags": {"$exists": True, "$ne": []}}
    if gia_tri == CO_KHONG:
        return [{"_id": {"$nin": db[COL_NGUOI].distinct("code_id", co_co)}}]
    dieu_kien = co_co if gia_tri == CO_BAT_KY else {"flags": gia_tri}
    return [{"_id": {"$in": db[COL_NGUOI].distinct("code_id", dieu_kien)}}]


def bo_sung_co(db, docs: list, dong: list) -> None:
    """Thêm khóa "flags" (danh sách cờ đã lưu; [] nếu mã chưa dùng hoặc không bị cờ) vào từng dòng của danh sách mã. docs và dong cùng thứ tự."""
    theo_ma = {n["code_id"]: n.get("flags") or [] for n in db[COL_NGUOI].find({"code_id": {"$in": [d["_id"] for d in docs]}}, {"code_id": 1, "flags": 1})}
    for doc, d in zip(docs, dong):
        d["flags"] = theo_ma.get(doc["_id"], [])
