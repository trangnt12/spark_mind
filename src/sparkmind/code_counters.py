"""Cấp số cho mã bài, mã mục và thứ tự trong đợt: số đã cấp KHÔNG BAO GIỜ cấp lại, kể cả khi người giữ số lớn nhất bị xóa.

Mốc cao nhất lưu ở collection rating_counters (tách khỏi rating_items nên xóa người hay xóa đợt không làm lùi mốc):
- {_id: "ma", bai, g1, g3}: mã B-xxxx, G1-xxxx, G3-xxxx (dùng chung cả database).
- {_id: "dot:<tên đợt>", thu_tu_bai, thu_tu}: thứ tự bài và thứ tự mục trong một đợt.
Mọi chỗ xóa mục chấm phải gọi luu_moc(db) TRƯỚC khi xóa.
"""
from pymongo import ReturnDocument

from .rating_store import COL_DIEM, COL_MUC

COL_DEM = "rating_counters"
KHOA_MA = "ma"


def _lon_nhat(ds, tien_to: str) -> int:
    """Số lớn nhất trong các mã dạng "<tiền tố>-0001"; 0 nếu không có."""
    return max((int(m.split("-")[1]) for m in ds if isinstance(m, str) and m.startswith(tien_to + "-")), default=0)


def _ma_dang_co(db) -> dict:
    """Mốc theo dữ liệu đang có: mã bài ở rating_items, mã mục ở rating_items và ratings."""
    muc = list(db[COL_MUC].find({}, {"item_code": 1, "bai_ma": 1}))
    ma_muc = [m.get("item_code") for m in muc] + [d.get("item_code") for d in db[COL_DIEM].find({}, {"item_code": 1})]
    return {"bai": _lon_nhat((m.get("bai_ma") for m in muc), "B"), "g1": _lon_nhat(ma_muc, "G1"), "g3": _lon_nhat(ma_muc, "G3")}


def _thu_tu_dang_co(db) -> dict:
    """{tên đợt: {thu_tu_bai, thu_tu}} lớn nhất đang có."""
    kq: dict = {}
    for m in db[COL_MUC].find({}, {"rating_batch": 1, "thu_tu_bai": 1, "thu_tu": 1}):
        moc = kq.setdefault(m.get("rating_batch"), {"thu_tu_bai": 0, "thu_tu": 0})
        for k in moc:
            moc[k] = max(moc[k], m.get(k) or 0)
    return kq


def luu_moc(db) -> None:
    """Ghi lại mốc cao nhất đang có (chỉ nâng lên, không bao giờ hạ). Chỉ ghi vào rating_counters."""
    db[COL_DEM].update_one({"_id": KHOA_MA}, {"$max": _ma_dang_co(db)}, upsert=True)
    for ten, moc in _thu_tu_dang_co(db).items():
        db[COL_DEM].update_one({"_id": f"dot:{ten}"}, {"$max": moc}, upsert=True)


def _giu_cho(db, khoa: str, them: dict) -> dict:
    """Giữ chỗ một dải số liên tiếp cho mỗi trường; trả số ĐẦU TIÊN của từng dải."""
    sau = db[COL_DEM].find_one_and_update({"_id": khoa}, {"$inc": them}, upsert=True, return_document=ReturnDocument.AFTER)
    return {k: sau[k] - so + 1 for k, so in them.items()}


def cap_so(db, ten_dot: str, so_bai: int, so_g1: int, so_g3: int) -> dict:
    """Số bắt đầu để ghi thêm bài vào một đợt: {bai, g1, g3, thu_tu_bai, thu_tu}."""
    luu_moc(db)
    ma = _giu_cho(db, KHOA_MA, {"bai": so_bai, "g1": so_g1, "g3": so_g3})
    return {**ma, **_giu_cho(db, f"dot:{ten_dot}", {"thu_tu_bai": so_bai, "thu_tu": so_g1 + so_g3})}
