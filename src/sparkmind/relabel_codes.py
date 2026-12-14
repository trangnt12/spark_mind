"""Đổi nhãn data_label "that" -> "thu" cho một DANH SÁCH MÃ THAM GIA (logic cho scripts/relabel_participants.py).

Dùng khi dữ liệu thử của nhóm nghiên cứu lỡ mang nhãn that. Quy tắc an toàn:
- Chỉ đổi một chiều that -> thu. Bản ghi thiếu nhãn coi như that. Bản ghi pilot hoặc thu không bị đụng.
- Chỉ đụng bản ghi thuộc đúng các mã được đưa vào. Mã có bản ghi pilot bị bỏ qua cả mã.
- Không đụng survey_form1, survey_clean, rating_batches, rating_items, ratings, ai_scores. Không xóa gì.
"""
from . import config, consent, research_store as kho
from .ai_scores_store import COL_AI, loc_toan_bo_cua_nguoi
from .audit import write_audit
from .game_store import COL_GAME
from .rating_store import COL_DIEM, COL_MUC

NHAN_CU, NHAN_MOI = config.NHAN_MAC_DINH, "thu"
COL_DIEM_CHAM = "scores"
CAU_XAC_NHAN = "DOI NHAN THU"
HANH_DONG_AUDIT = "relabel_codes_that_to_thu"
NGUOI_THUC_HIEN = {"username": "script:relabel_participants", "role": "script"}
THU_TU_GHI = (kho.COL_HANH_VI, kho.COL_TU_DANH_GIA, COL_GAME, COL_DIEM_CHAM, kho.COL_NGUOI, kho.COL_MA)
LA_THAT = {"data_label": {"$in": [NHAN_CU, None]}}   # None khớp cả bản ghi thiếu trường


def _bo_loc(db, ma: dict | None) -> dict:
    """{bảng: bộ lọc mọi bản ghi thuộc một mã} (chưa lọc theo nhãn)."""
    id_ma = [ma["_id"]] if ma else []
    ids = [n["_id"] for n in db[kho.COL_NGUOI].find({"code_id": {"$in": id_ma}}, {"_id": 1})]
    bai = [b["_id"] for b in db[COL_GAME].find({"participant_id": {"$in": ids}}, {"_id": 1})]
    loc = {b: {"participant_id": {"$in": ids}} for b in (kho.COL_HANH_VI, kho.COL_TU_DANH_GIA, COL_GAME, COL_MUC)}
    loc.update({kho.COL_MA: {"_id": {"$in": id_ma}}, kho.COL_NGUOI: {"_id": {"$in": ids}},
                COL_DIEM_CHAM: {"response_id": {"$in": bai}}})
    return loc


def _dem_cham(db, loc_muc: dict) -> dict:
    """Số mục chấm, điểm người chấm, điểm AI gắn với một mã, và nhãn của các mục chấm đó."""
    muc = list(db[COL_MUC].find(loc_muc, {"item_code": 1, "data_label": 1}))
    loc = {"item_code": {"$in": [m["item_code"] for m in muc]}}
    ai = db[COL_AI].count_documents(loc) + db[COL_AI].count_documents(loc_toan_bo_cua_nguoi(db, loc_muc["participant_id"]["$in"]))
    return {COL_MUC: len(muc), COL_DIEM: db[COL_DIEM].count_documents(loc), COL_AI: ai,
            "nhan_muc": sorted({m.get("data_label") or NHAN_CU for m in muc})}


def _nhan_cac_bang(db, loc: dict) -> set:
    """Tập nhãn đang có trên mọi bản ghi sẽ xét (thiếu nhãn tính là that)."""
    return {d.get("data_label") or NHAN_CU for b in THU_TU_GHI for d in db[b].find(loc[b], {"data_label": 1})}


def _thong_tin_nguoi(db, ma: dict, loc: dict) -> dict:
    """Thông tin KHÔNG định danh của mã: nhãn, nguồn, phiên bản đồng ý, đã hoàn thành chưa."""
    nguoi = db[kho.COL_NGUOI].find_one(loc[kho.COL_NGUOI])
    return {"nhan_ma": ma.get("data_label") or "(thiếu, coi như that)", "source": ma.get("source"), "lo": ma.get("batch"),
            "da_dung": bool(ma.get("is_used")), "co_nguoi": nguoi is not None,
            "nhan_nguoi": (nguoi.get("data_label") or "(thiếu, coi như that)") if nguoi else None,
            "consent": consent.phien_ban(nguoi) if nguoi else None, "xong": bool(nguoi and nguoi.get("completed_at"))}


def _canh_bao(tt: dict, nhan: set, cham: dict) -> list:
    """Các cảnh báo bằng tiếng Việt cho một mã đang tồn tại."""
    cb = []
    if nhan != {NHAN_CU}:
        cb.append(f"nhãn hiện tại không thuần that: {', '.join(sorted(nhan))}")
    if "pilot" in nhan:
        cb.append("có bản ghi pilot: BỎ QUA cả mã này")
    if not tt["co_nguoi"]:
        cb.append("mã chưa có người tham gia")
    if cham[COL_DIEM] or cham[COL_AI]:
        cb.append(f"đã có ratings ({cham[COL_DIEM]}) hoặc ai_scores ({cham[COL_AI]})")
    if cham[COL_MUC]:
        cb.append(f"đã nằm trong mẫu chấm: {cham[COL_MUC]} mục (nhãn {', '.join(cham['nhan_muc'])}), script KHÔNG đổi nhãn mục chấm")
    return cb


def xem_ma(db, code: str) -> dict:
    """Chỉ ĐỌC: tình trạng một mã, số bản ghi liên quan, số bản ghi SẼ đổi và cảnh báo."""
    code = kho.chuan_hoa_ma(code)
    ma = db[kho.COL_MA].find_one({"code": code})
    if not ma:
        return {"code": code, "ton_tai": False, "canh_bao": ["mã KHÔNG tồn tại"], "se_doi": {}}
    loc = _bo_loc(db, ma)
    tt, nhan, cham = _thong_tin_nguoi(db, ma, loc), _nhan_cac_bang(db, loc), _dem_cham(db, loc[COL_MUC])
    so = {b: db[b].count_documents(loc[b]) for b in THU_TU_GHI}
    so_game = {g: db[COL_GAME].count_documents({**loc[COL_GAME], "game": g}) for g in (1, 2, 3)}
    se_doi = {} if "pilot" in nhan else {b: db[b].count_documents({**loc[b], **LA_THAT}) for b in THU_TU_GHI}
    return {"code": code, "ton_tai": True, **tt, "so": so, "so_game": so_game, "cham": cham, "se_doi": se_doi,
            "loc": loc, "canh_bao": _canh_bao(tt, nhan, cham)}


def ke_hoach(db, codes: list) -> dict:
    """Chỉ ĐỌC: {"ma": [xem_ma...], "tong": tổng số bản ghi sẽ đổi}. Mã lặp chỉ tính một lần."""
    ds = [xem_ma(db, c) for c in dict.fromkeys(kho.chuan_hoa_ma(c) for c in codes if c.strip())]
    return {"ma": ds, "tong": sum(sum(m["se_doi"].values()) for m in ds)}


def ap_dung(db, kh: dict) -> dict:
    """GHI: đổi that -> thu theo kế hoạch. Trả {bảng: số đã đổi}; ghi một dòng audit_log (mã đã che)."""
    da_doi = {b: 0 for b in THU_TU_GHI}
    doi = [m for m in kh["ma"] if sum(m["se_doi"].values())]
    for m in doi:
        for b in THU_TU_GHI:
            da_doi[b] += db[b].update_many({**m["loc"][b], **LA_THAT}, {"$set": {"data_label": NHAN_MOI}}).modified_count
    write_audit(db, NGUOI_THUC_HIEN, HANH_DONG_AUDIT, None, None,
                {"so_ban_ghi": da_doi, "ma": [m["code"][:2] + "******" for m in doi], "nhan_cu": NHAN_CU, "nhan_moi": NHAN_MOI})
    return da_doi
