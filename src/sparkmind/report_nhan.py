"""Báo cáo số liệu, mục 2 và 7: lịch sử đổi nhãn (audit_log) và dữ liệu còn nhãn thu/pilot. CHỈ ĐỌC.

Từ audit_log chỉ lấy thời điểm, hành động, số đếm và nhãn; không đọc email, trường, tên người thao tác.
"""
from . import config
from .ai_scores_store import COL_AI
from .audit import COL_AUDIT
from .data_label import BANG_CO_NHAN
from .game_store import COL_GAME
from .rating_store import COL_DIEM, COL_DOT, COL_MUC
from .report_chung import bang, gio_vn
from .research_store import COL_HANH_VI, COL_MA, COL_NGUOI, COL_TU_DANH_GIA

HANH_DONG = ("relabel_pilot_to_that", "delete_unused_pilot_codes", "relabel_codes_that_to_thu",
             "data_delete", "test_data_delete", "delete_test_codes")
BANG_NHAN = (*BANG_CO_NHAN, COL_DOT, COL_MUC)


def _luc(utc) -> str:
    return gio_vn(utc).strftime("%d/%m/%Y %H:%M")


def _mo_ta(a: dict) -> str | None:
    """Một câu tóm tắt một dòng audit_log; None nếu không liên quan người tham gia hay mã."""
    d, ten = a.get("detail") or {}, a["action"]
    if ten.startswith("relabel"):
        so = d.get("so_ban_ghi") or {}
        return f"{d.get('nhan_cu')} -> {d.get('nhan_moi')}: " + ", ".join(f"{k} {v}" for k, v in so.items() if v)
    if ten == "delete_unused_pilot_codes":
        return f"xóa {d.get('so_ban_ghi')} mã pilot chưa dùng"
    if ten == "delete_test_codes":
        return f"xóa {d.get('so_ma_xoa')} mã thử"
    if ten == "data_delete" and a.get("collection") in (COL_NGUOI, COL_MA):
        return f"xóa 1 bản ghi {a['collection']} (nhãn {(d.get('tom_tat') or {}).get('data_label')})"
    if ten == "test_data_delete":
        return "bấm nút Xóa dữ liệu thử"
    return None


def lich_su(db) -> list:
    ds = db[COL_AUDIT].find({"action": {"$in": list(HANH_DONG)}}, {"at": 1, "action": 1, "collection": 1, "detail": 1}).sort("at", 1)
    return [[_luc(a["at"]), a["action"], m] for a in ds if (m := _mo_ta(a))]


def so_doi_pilot(db) -> list:
    """[(thời điểm UTC, số người)] của mỗi lần đổi pilot -> that."""
    ds = db[COL_AUDIT].find({"action": "relabel_pilot_to_that"}, {"at": 1, "detail.so_nguoi": 1}).sort("at", 1)
    return [(a["at"], (a.get("detail") or {}).get("so_nguoi", 0)) for a in ds]


def tien_do_cham_thu(db) -> str:
    """Số mục chấm xong của từng người chấm trong đợt pilot, và giờ lưu cuối, để đối chiếu với lúc đổi nhãn."""
    muc = [m["item_code"] for m in db[COL_MUC].find({"data_label": "pilot"}, {"item_code": 1})]
    cham = {}
    for r in db[COL_DIEM].find({"item_code": {"$in": muc}}, {"rater": 1, "hoan_tat": 1, "tao_luc": 1, "sua_luc": 1}):
        cham.setdefault(r["rater"], []).append(r)
    dong = []
    for ten, ds in sorted(cham.items()):
        cuoi = max((t for r in ds for t in (r.get("tao_luc"), r.get("sua_luc")) if t), default=None)
        dong.append([ten, f"{sum(bool(r.get('hoan_tat')) for r in ds)}/{len(muc)}", _luc(cuoi) if cuoi else "-"])
    return "Tiến độ đợt chấm thử:\n\n" + bang(["Tài khoản chấm", "Mục chấm xong", "Lưu lần cuối (VN)"], dong)


def muc_2(db) -> str:
    doi = so_doi_pilot(db)
    cau = "".join(f"- Ngày {_luc(at)} (giờ VN): đổi **{n} người** pilot -> that.\n" for at, n in doi) or "- Chưa có lần đổi nào.\n"
    con = {nhan: db[COL_NGUOI].count_documents({"data_label": nhan}) for nhan in config.NHAN_DU_LIEU_THU}
    return ("## 2. Pilot chuyển sang that (tra audit_log)\n\n" + cau
            + f"- Hiện còn: **{con['pilot']}** người nhãn pilot, **{con['thu']}** người nhãn thu.\n\n"
            + tien_do_cham_thu(db) + "\n"
            + "Mọi lần đổi nhãn hoặc xóa người/mã có ghi trong audit_log:\n\n"
            + bang(["Lúc (VN)", "Hành động", "Nội dung (chỉ số đếm)"], lich_su(db)))


def _dem_nhan(db, ten: str) -> list:
    c = db[ten]
    return [ten, c.count_documents({}), c.count_documents({"data_label": "thu"}),
            c.count_documents({"data_label": "pilot"}), c.count_documents({"data_label": None})]


def _dem_theo_muc(db, ten: str) -> list:
    """ratings và ai_scores không có data_label: suy ra từ rating_items qua item_code."""
    nhan = {m["item_code"]: m.get("data_label") for m in db[COL_MUC].find({}, {"item_code": 1, "data_label": 1})}
    bai = {b["_id"]: b.get("data_label") for b in db[COL_GAME].find({}, {"data_label": 1})}   # AI chấm toàn bộ
    ds = [bai.get(d["response_id"], "mo_coi") if d.get("response_id") else nhan.get(d.get("item_code"), "mo_coi")
          for d in db[ten].find({}, {"item_code": 1, "response_id": 1})]
    return [f"{ten} (nhãn suy từ rating_items)", len(ds), ds.count("thu"), ds.count("pilot"), ds.count(None) + ds.count("mo_coi")]


def lech_nhan_con(db) -> list:
    """Mỗi bảng con: số bản ghi khác nhãn người làm bài, và số bản ghi không còn người."""
    nguoi = {p["_id"]: p.get("data_label") or config.NHAN_MAC_DINH for p in db[COL_NGUOI].find({}, {"data_label": 1})}
    dong = []
    for ten in (COL_HANH_VI, COL_TU_DANH_GIA, COL_GAME):
        ds = list(db[ten].find({}, {"participant_id": 1, "data_label": 1}))
        lech = sum(1 for d in ds if d["participant_id"] in nguoi and (d.get("data_label") or config.NHAN_MAC_DINH) != nguoi[d["participant_id"]])
        dong.append([ten, lech, sum(1 for d in ds if d["participant_id"] not in nguoi)])
    ma = {m["_id"] for m in db[COL_MA].find({"is_used": True}, {"_id": 1})}
    co = {p.get("code_id") for p in db[COL_NGUOI].find({}, {"code_id": 1})}
    dong.append(["access_codes đã dùng nhưng không có người", "-", len(ma - co)])
    dong.append(["participants có mã không nằm trong mã đã dùng", "-", len(co - ma)])
    return dong


def muc_7(db) -> str:
    dong = [_dem_nhan(db, b) for b in BANG_NHAN] + [_dem_theo_muc(db, b) for b in (COL_DIEM, COL_AI)]
    cot = ["Collection", "Tổng", "thu", "pilot", "Thiếu nhãn / không suy được"]
    return ("## 7. Dữ liệu còn nhãn thu / pilot\n\n" + bang(cot, dong)
            + "\n`survey_form1` (dữ liệu gốc) không có data_label theo thiết kế.\n\nKiểm tra khớp nhau:\n\n"
            + bang(["Kiểm tra", "Khác nhãn người làm bài", "Mồ côi / không khớp"], lech_nhan_con(db)))
