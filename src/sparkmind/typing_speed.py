"""Tiêu chí "toc_do_nhap": gõ Game 3 nhanh bất thường (logic cho scripts/find_fast_typing.py). CHỈ ĐỌC.

Một ô "quá nhanh" khi: đủ số ký tự tối thiểu, không có lần dán nào, và tốc độ (ký tự / thoi_gian_lam) vượt ngưỡng.
Quy tắc chính: CẢ HAI ô quá nhanh. Quy tắc nới (chỉ để phân tích độ nhạy): ÍT NHẤT MỘT ô quá nhanh.
thoi_gian_lam do trình duyệt đo: chỉ cộng lúc ô đang được chọn và tab đang hiện (xem web/game3.js).
"""
from . import config, rating_sample as rs
from .research_store import COL_MA, COL_NGUOI


def toc_do(o: dict) -> float:
    """Ký tự/giây của một ô. Ô có chữ mà đo được 0 giây thì coi là nhanh vô hạn."""
    so_ky_tu, giay = len(o["noi_dung"].strip()), o.get("thoi_gian_lam")
    if giay is None:
        return 0.0
    return so_ky_tu / giay if giay > 0 else float("inf")


def o_qua_nhanh(o: dict) -> bool:
    return (len(o["noi_dung"].strip()) >= config.TOC_DO_NHAP_KY_TU_TOI_THIEU and not o.get("so_lan_dan")
            and toc_do(o) > config.TOC_DO_NHAP_KY_TU_GIAY)


def cac_o_game3(db) -> dict:
    """{participant_id: [các ô game 3]} của mọi người nhãn that đã nộp game 3."""
    loc = {"game": 3, "submitted_at": {"$ne": None}, **rs._bo_loc_nhan(config.NHAN_MAC_DINH)}
    return {b["participant_id"]: b.get("answer", {}).get("tinh_huong", []) for b in db["game_responses"].find(loc)}


def chon_nguoi(cac_o: dict) -> tuple:
    """(người thỏa quy tắc chính, người thỏa quy tắc nới)."""
    hai_o = {p for p, ds in cac_o.items() if len(ds) >= 2 and all(o_qua_nhanh(o) for o in ds)}
    mot_o = {p for p, ds in cac_o.items() if any(o_qua_nhanh(o) for o in ds)}
    return hai_o, mot_o


def ma_cua_nguoi(db, pids: set) -> list:
    """Mã tham gia (đã sắp xếp) của các participant_id. Người không còn trong participants thì bỏ."""
    ma = {d["_id"]: d.get("code") for d in db[COL_MA].find({}, {"code": 1})}
    ds = db[COL_NGUOI].find(rs._bo_loc_nhan(config.NHAN_MAC_DINH), {"code_id": 1})
    return sorted(ma[p["code_id"]] for p in ds if p["_id"] in pids and ma.get(p.get("code_id")))
