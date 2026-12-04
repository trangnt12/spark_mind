"""Phần dùng chung của báo cáo số liệu (scripts/data_report.py). CHỈ ĐỌC database.

Không trả về tên, email, IP, mã tham gia: chỉ giữ các trường cần để đếm.
"""
from datetime import timedelta

from . import config, consent
from .game_store import COL_GAME
from .research_store import COL_HANH_VI, COL_MA, COL_NGUOI, COL_TU_DANH_GIA

LECH_VN = timedelta(hours=7)
LOC_THAT = {"data_label": {"$in": [config.NHAN_MAC_DINH, None]}}   # thiếu nhãn coi như "that"
PHIEN_BAN = ("v1", "v2")


def gio_vn(utc):
    """Đổi giờ UTC (cách server Render lưu) sang giờ Việt Nam."""
    return utc + LECH_VN if utc else None


def bang(cot: list, dong: list) -> str:
    """Bảng markdown."""
    ra = ["| " + " | ".join(str(c) for c in cot) + " |", "|" + "---|" * len(cot)]
    ra += ["| " + " | ".join(str(x) for x in d) + " |" for d in dong]
    return "\n".join(ra) + "\n"


def dem(ds: list, dieu_kien) -> int:
    return sum(1 for x in ds if dieu_kien(x))


def theo_phien_ban(ds: list, dieu_kien) -> list:
    """[số người v1, số người v2, tổng] thỏa điều kiện."""
    so = [dem(ds, lambda n, v=v: n["v"] == v and dieu_kien(n)) for v in PHIEN_BAN]
    return so + [dem(ds, dieu_kien)]


def _theo_nguoi(db, bang_con: str, truong: dict) -> dict:
    return {d["participant_id"]: d for d in db[bang_con].find({}, {"participant_id": 1, **truong})}


def _game_da_nop(db) -> dict:
    """{participant_id: {số game đã nộp}}."""
    kq = {}
    for b in db[COL_GAME].find({"submitted_at": {"$ne": None}}, {"participant_id": 1, "game": 1}):
        kq.setdefault(b["participant_id"], set()).add(b["game"])
    return kq


def nguoi_that(db) -> list:
    """Người tham gia nhãn that, kèm câu trả lời Likert và game đã nộp."""
    truong_hv = {"a4": 1, **{f"b4_{i}": 1 for i in range(1, 8)}}
    hv = _theo_nguoi(db, COL_HANH_VI, truong_hv)
    tdg = _theo_nguoi(db, COL_TU_DANH_GIA, {f"c{i}": 1 for i in range(1, 6)})
    game = _game_da_nop(db)
    can = {"source": 1, "consent_version": 1, "consent_reconfirmed": 1, "started_at": 1, "completed_at": 1, "flags": 1, "flag_count": 1, "code_id": 1}
    return [{"id": p["_id"], "source": p.get("source") or "(thiếu)", "v": consent.phien_ban(p), "ai": consent.co_dieu_khoan_ai(p),
             "bat_dau": gio_vn(p.get("started_at")), "xong_luc": gio_vn(p.get("completed_at")),
             "xong": bool(p.get("completed_at")), "flags": p.get("flags") or [], "flag_count": p.get("flag_count"),
             "code_id": p.get("code_id"), "hv": hv.get(p["_id"]), "tdg": tdg.get(p["_id"]), "game": game.get(p["_id"], set())}
            for p in db[COL_NGUOI].find(LOC_THAT, can)]


def ma_that(db) -> list:
    return list(db[COL_MA].find(LOC_THAT, {"is_used": 1, "source": 1}))


def lech_gio_started_at(db) -> dict:
    """{số giờ lệch giữa started_at và giờ UTC nằm trong ObjectId: số người}. Toàn 0 nghĩa là started_at lưu theo UTC."""
    kq = {}
    for p in db[COL_NGUOI].find(LOC_THAT, {"started_at": 1}):
        if p.get("started_at") and hasattr(p["_id"], "generation_time"):
            lech = round((p["started_at"] - p["_id"].generation_time.replace(tzinfo=None)).total_seconds() / 3600)
            kq[lech] = kq.get(lech, 0) + 1
    return kq
