"""Xem câu trả lời của MỘT mã tham gia (chỉ admin). Dữ liệu có sẵn trong database, không ghi gì ở đây.

RIÊNG TƯ: chỉ nhận diện bằng mã tham gia. Chỉ lấy các trường trong DANH SÁCH TRẮNG bên dưới nên không bao giờ có participant_id, email,
số điện thoại, IP (băm), tên, session_token. Email và số điện thoại lẫn trong văn bản tự do được che bằng ai_prompt.che_thong_tin (dùng lại).
"""
from . import admin_registry as reg, flags
from .admin_crud import can_co
from .ai_prompt import che_thong_tin
from .game_store import COL_GAME
from .research_store import COL_HANH_VI, COL_NGUOI, COL_TU_DANH_GIA

TRUONG_B = ("a4", "b1", "b1_other", "b2_frequency", "b3", "b3_other") + tuple(f"b4_{i}" for i in range(1, 8)) + \
           ("b5_duration", "b6_prompting", "b6_other", "b7_after_answer", "duration_sec")
TRUONG_C = tuple(f"c{i}" for i in range(1, 6)) + ("c6", "creativity_score")
TRUONG_G3 = ("tinh_huong_id", "noi_dung", "so_tu", "so_lan_dan", "so_lan_roi_tab", "thoi_gian_lam")
TRUONG_GAME = ("duration_sec", "over_time")   # có thêm da_nop (đã nộp hay chưa)


def che_van_ban(v):
    """Che email và số điện thoại trong mọi chuỗi (đệ quy qua list và dict)."""
    if isinstance(v, str):
        return che_thong_tin(v)[0]
    if isinstance(v, list):
        return [che_van_ban(x) for x in v]
    if isinstance(v, dict):
        return {k: che_van_ban(x) for k, x in v.items()}
    return v


def _nhan_bang(ten_bang: str) -> dict:
    """Nhãn tiếng Việt của các cột, lấy từ registry (không viết lại)."""
    cfg = reg.BANG[ten_bang]
    return {**cfg["chi_tiet"], **{k: n for k, n, _ in cfg["cot"]}}


def _danh_sach_truong(doc: dict | None, truong: tuple, ten_bang: str) -> list | None:
    """[{khoa, nhan, gia_tri}] theo danh sách trắng và thứ tự cố định; None nếu người này chưa làm phần đó."""
    if not doc:
        return None
    nhan = _nhan_bang(ten_bang)
    return [{"khoa": k, "nhan": nhan.get(k, k), "gia_tri": doc.get(k)} for k in truong]


def _game(ban_ghi: dict | None) -> dict | None:
    """Một game: các số đo cơ bản (danh sách trắng) và câu trả lời (game 3 chỉ lấy đúng các trường trong TRUONG_G3)."""
    if not ban_ghi:
        return None
    tra_loi = dict(ban_ghi.get("answer") or {})
    if "tinh_huong" in tra_loi:
        tra_loi["tinh_huong"] = [{k: m.get(k) for k in TRUONG_G3} for m in tra_loi["tinh_huong"]]
    return {"da_nop": ban_ghi.get("submitted_at") is not None, **{k: ban_ghi.get(k) for k in TRUONG_GAME}, "tra_loi": tra_loi}


def _phan(db, ten_cot: str, pid, truong: tuple, ten_bang: str) -> list | None:
    return _danh_sach_truong(db[ten_cot].find_one({"participant_id": pid}) if pid else None, truong, ten_bang)


def xem_theo_ma(db, id_ma: str) -> tuple:
    """Trả (dữ liệu để xem, bản ghi mã). Mã không có thì LoiNghiepVu 404. Chưa ai dùng mã: các phần là None."""
    ma_doc = can_co(db, "access_codes", id_ma)
    nguoi = db[COL_NGUOI].find_one({"code_id": ma_doc["_id"]}, {"data_label": 1, "flags": 1, "completed_at": 1})
    pid = nguoi["_id"] if nguoi else None
    game = {b["game"]: b for b in db[COL_GAME].find({"participant_id": pid, "game": {"$in": [1, 2, 3]}})} if pid else {}
    cac_co = (nguoi or {}).get("flags") or []
    kq = {"ma": ma_doc["code"], "nhan": (nguoi or ma_doc).get("data_label") or "that", "da_dung": bool(nguoi), "hoan_thanh": bool((nguoi or {}).get("completed_at")),
          "co": cac_co, "so_co": flags.dem_co(cac_co),
          "form_b": _phan(db, COL_HANH_VI, pid, TRUONG_B, "behavior_answers"), "tu_danh_gia": _phan(db, COL_TU_DANH_GIA, pid, TRUONG_C, "self_assessment"),
          "game1": _game(game.get(1)), "game2": _game(game.get(2)), "game3": _game(game.get(3))}
    return che_van_ban(kq), ma_doc
