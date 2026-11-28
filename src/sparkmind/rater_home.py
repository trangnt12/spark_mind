"""Trang chủ người chấm: tiến độ từng phần và thống kê cá nhân. CHỈ dữ liệu của chính người gọi.

Không có điểm đã cho (tránh người chấm tự ép điểm), không có điểm người kia, điểm AI, kappa, người chơi, nhãn dữ liệu hay seed.
Phần 1 = game 1 (xếp công dụng vào nhóm), Phần 2 = game 3 (chấm ý tưởng). Nháp = đã lưu nhưng chưa đủ điểm.
"""
from datetime import timedelta

from . import rating_store as rs
from .thoi_gian import utc_now
from .user_store import COL_USERS

PHAN = {1: "phan1", 3: "phan2"}   # game -> khóa phần trả cho giao diện
LECH_GIO_VN = timedelta(hours=7)  # "hôm nay" tính theo giờ Việt Nam


def _dem_phan(muc: list, diem: dict) -> dict:
    """Đếm xong / nháp / chưa chấm của một danh sách mục (đã sắp theo thứ tự chấm)."""
    xong = [m for m in muc if diem.get(m["item_code"], {}).get("hoan_tat")]
    nhap = [m for m in muc if m["item_code"] in diem and not diem[m["item_code"]].get("hoan_tat")]
    chua_xong = [m for m in muc if not diem.get(m["item_code"], {}).get("hoan_tat")]
    return {"tong": len(muc), "xong": len(xong), "nhap": len(nhap), "chua": len(muc) - len(xong) - len(nhap),
            "ma_dau": muc[0]["item_code"], "ma_tiep": (chua_xong or muc)[0]["item_code"]}


def _the_dot(dot: dict, muc: list, diem: dict) -> dict:
    phan = []
    for game, khoa in PHAN.items():
        ds = [m for m in muc if m["rating_batch"] == dot["name"] and m["game"] == game]
        if ds:
            phan.append({"ma": khoa, "game": game, **_dem_phan(ds, diem)})
    return {"name": dot["name"], "locked": bool(dot.get("locked")), "phan": phan}


def _tb_giay(diem: dict, game_cua_ma: dict, game: int) -> float | None:
    """Thời gian chấm trung bình mỗi mục (giây) của các mục đã chấm xong ở một game; None nếu chưa có."""
    gia_tri = [d.get("thoi_gian_cham_giay", 0) for c, d in diem.items() if d.get("hoan_tat") and game_cua_ma.get(c) == game]
    return sum(gia_tri) / len(gia_tri) if gia_tri else None


def _ca_nhan(muc: list, diem: dict) -> dict:
    game_cua_ma = {m["item_code"]: m["game"] for m in muc}
    ca_nhan = {}
    for game, khoa in PHAN.items():
        tb = _tb_giay(diem, game_cua_ma, game)
        con = sum(1 for m in muc if m["game"] == game and not diem.get(m["item_code"], {}).get("hoan_tat"))
        ca_nhan[khoa] = {"tb_giay": None if tb is None else round(tb), "con_lai_giay": None if tb is None else round(tb * con)}
    lan = [d["sua_luc"] for d in diem.values() if d.get("sua_luc")]
    dau_ngay = (utc_now() + LECH_GIO_VN).replace(hour=0, minute=0, second=0, microsecond=0) - LECH_GIO_VN
    ca_nhan["lan_cuoi"] = max(lan).isoformat() if lan else None
    ca_nhan["hom_nay"] = sum(1 for d in diem.values() if d.get("hoan_tat") and d.get("sua_luc") and d["sua_luc"] >= dau_ngay)
    return ca_nhan


def trang_chu(db, user: dict) -> dict:
    """Dữ liệu trang chủ của người chấm `user` (chỉ đọc các đợt được giao cho người này)."""
    ten = user["username"]
    dot = rs.dot_cua_nguoi_cham(db, ten) if user.get("role") == "rater" else []   # admin xem thử trang nhưng không được giao bài
    muc = list(db[rs.COL_MUC].find({"rating_batch": {"$in": [d["name"] for d in dot]}}, {"item_code": 1, "game": 1, "rating_batch": 1})
               .sort([("rating_batch", 1), ("thu_tu", 1)]))
    diem = {r["item_code"]: r for r in db[rs.COL_DIEM].find({"rater": ten, "item_code": {"$in": [m["item_code"] for m in muc]}})}
    return {"ten": user.get("display_name") or ten, "dot": [_the_dot(d, muc, diem) for d in dot if any(m["rating_batch"] == d["name"] for m in muc)],
            "co_dot": bool(dot), "ca_nhan": _ca_nhan(muc, diem), "da_xem_huong_dan": bool(user.get("rater_guide_seen_at"))}


def danh_dau_da_xem(db, user: dict) -> dict:
    """Ghi nhớ theo tài khoản: đã xem hướng dẫn (lần đầu thì ghi giờ, các lần sau giữ nguyên)."""
    db[COL_USERS].update_one({"_id": user["_id"], "rater_guide_seen_at": None}, {"$set": {"rater_guide_seen_at": utc_now()}})
    return {"ok": True}
