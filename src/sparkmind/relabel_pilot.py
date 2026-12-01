"""Đổi nhãn dữ liệu pilot -> that cho nhóm người pilot ĐÃ HOÀN THÀNH (logic dùng cho scripts/relabel_pilot_to_that.py).

Quy tắc an toàn (cố ý cứng, không có tham số để đổi):
- Chỉ đổi đúng một chiều "pilot" -> "that". Mọi bộ lọc đều có data_label = "pilot", nên nhãn thu/that không bao giờ bị đụng.
- Chỉ người có completed_at và toàn bộ dữ liệu con của họ. Người chưa hoàn thành giữ nguyên nhãn pilot (chỉ liệt kê).
- Không đụng survey_form1, survey_clean, rating_items, ratings, rating_batches (đợt chấm thử giữ nhãn pilot). Không xóa gì.
- Thứ tự ghi: bảng con, mã, scores rồi participants CUỐI CÙNG. Nếu bị ngắt giữa chừng, chạy lại vẫn tìm ra đủ người
  (vì người còn nhãn pilot) và đổi nốt phần còn lại.
"""
from datetime import datetime, timedelta
from pathlib import Path

from . import config, progress, research_store as kho
from .audit import write_audit
from .backup import MAU_TEN_BAN, THU_MUC_SAO_LUU, doc_manifest
from .game_store import COL_GAME

NHAN_CU, NHAN_MOI = "pilot", config.NHAN_MAC_DINH   # that
COL_DIEM_CHAM = "scores"
CAU_XAC_NHAN = "DOI NHAN PILOT"
TUOI_TOI_DA_SAO_LUU = timedelta(hours=24)
HANH_DONG_AUDIT = "relabel_pilot_to_that"
NGUOI_THUC_HIEN = {"username": "script:relabel_pilot_to_that", "role": "script"}   # không phải người thật, không có email/tên
BANG_CON_THEO_NGUOI = (kho.COL_HANH_VI, kho.COL_TU_DANH_GIA, COL_GAME)   # có participant_id
# Thứ tự ghi: participants phải là bảng cuối cùng (xem docstring đầu file)
THU_TU_GHI = (*BANG_CON_THEO_NGUOI, COL_DIEM_CHAM, kho.COL_MA, kho.COL_NGUOI)


def _loc_pilot(**them) -> dict:
    return {"data_label": NHAN_CU, **them}


def tim_pham_vi(db) -> dict:
    """Chỉ ĐỌC. Trả bộ lọc đúng cho từng bảng + danh sách người chưa xong + mã pilot chưa dùng."""
    xong = list(db[kho.COL_NGUOI].find(_loc_pilot(completed_at={"$ne": None}), {"code_id": 1}))
    ids = [n["_id"] for n in xong]
    id_bai = [b["_id"] for b in db[COL_GAME].find({"participant_id": {"$in": ids}}, {"_id": 1})]
    loc = {kho.COL_NGUOI: _loc_pilot(_id={"$in": ids}),
           kho.COL_MA: _loc_pilot(_id={"$in": [n["code_id"] for n in xong if n.get("code_id") is not None]}),
           COL_DIEM_CHAM: _loc_pilot(response_id={"$in": id_bai})}
    loc.update({b: _loc_pilot(participant_id={"$in": ids}) for b in BANG_CON_THEO_NGUOI})
    return {"loc": loc, "so_nguoi": len(ids)}


def nguoi_chua_xong(db) -> list:
    """Người pilot CHƯA có completed_at: [{"so": số thứ tự, "buoc_dung": bước đang dở}]. Không có email, tên, ID."""
    ds = db[kho.COL_NGUOI].find(_loc_pilot(completed_at=None)).sort("started_at", 1)
    return [{"so": i, "buoc_dung": progress.tien_do(db, n)["next"]} for i, n in enumerate(ds, 1)]


def ma_chua_dung(db) -> dict:
    """Mã pilot chưa dùng: {"tong": số mã, "theo_lo": {tên lô: số mã}}. Chỉ đếm, không lộ mã."""
    theo_lo = {}
    for m in db[kho.COL_MA].find(_loc_pilot(is_used={"$ne": True}), {"batch": 1}):
        lo = m.get("batch") or "(không có lô)"
        theo_lo[lo] = theo_lo.get(lo, 0) + 1
    return {"tong": sum(theo_lo.values()), "theo_lo": theo_lo}


def ke_hoach(db) -> dict:
    """Chỉ ĐỌC: số bản ghi SẼ đổi theo từng bảng, số người, người chưa xong, mã chưa dùng, mã lô của các mã sẽ đổi."""
    pv = tim_pham_vi(db)
    so = {b: db[b].count_documents(pv["loc"][b]) for b in THU_TU_GHI}
    lo = sorted({m.get("batch") for m in db[kho.COL_MA].find(pv["loc"][kho.COL_MA], {"batch": 1}) if m.get("batch")})
    return {"so_ban_ghi": so, "so_nguoi": pv["so_nguoi"], "chua_xong": nguoi_chua_xong(db),
            "ma_chua_dung": ma_chua_dung(db), "lo": lo, "tong": sum(so.values()), "loc": pv["loc"]}


def _anh_chup(db, loc: dict) -> dict:
    """{bảng: {_id: bản ghi bỏ trường data_label}}: để so sánh sau khi đổi (cờ, thời gian... không được mất)."""
    return {b: {d["_id"]: {k: v for k, v in d.items() if k != "data_label"} for d in db[b].find(loc[b])} for b in THU_TU_GHI}


def dem_theo_nhan(db) -> dict:
    """{bảng: {"tong": n, "pilot": n, "that": n}} cho các bảng sẽ đổi (dùng để đối chiếu trước/sau)."""
    return {b: {"tong": db[b].count_documents({}), NHAN_CU: db[b].count_documents({"data_label": NHAN_CU}),
                NHAN_MOI: db[b].count_documents({"data_label": NHAN_MOI})} for b in THU_TU_GHI}


def ap_dung(db, kh: dict) -> dict:
    """GHI: đổi nhãn theo kế hoạch `kh` (kết quả của ke_hoach), rồi tự kiểm tra. Trả {"da_doi": {bảng: n}, "loi": [...]}."""
    loc, truoc, anh = kh["loc"], dem_theo_nhan(db), _anh_chup(db, kh["loc"])
    da_doi = {b: db[b].update_many(loc[b], {"$set": {"data_label": NHAN_MOI}}).modified_count for b in THU_TU_GHI}
    loi = tu_kiem_tra(db, kh, truoc, anh, da_doi)
    write_audit(db, NGUOI_THUC_HIEN, HANH_DONG_AUDIT, None, None,
                {"so_ban_ghi": da_doi, "so_nguoi": kh["so_nguoi"], "lo": kh["lo"], "nhan_cu": NHAN_CU, "nhan_moi": NHAN_MOI})
    return {"da_doi": da_doi, "loi": loi}


def tu_kiem_tra(db, kh: dict, truoc: dict, anh: dict, da_doi: dict) -> list:
    """Đối chiếu sau khi đổi. Trả danh sách lỗi bằng tiếng Việt (rỗng là tốt)."""
    loi, sau = [], dem_theo_nhan(db)
    for b in THU_TU_GHI:
        if sau[b]["tong"] != truoc[b]["tong"]:
            loi.append(f"{b}: tổng số bản ghi đổi ({truoc[b]['tong']} -> {sau[b]['tong']})")
        if sau[b][NHAN_MOI] - truoc[b][NHAN_MOI] != da_doi[b] or truoc[b][NHAN_CU] - sau[b][NHAN_CU] != da_doi[b]:
            loi.append(f"{b}: số bản ghi pilot/that không khớp số đã đổi")
        con_lai = db[b].count_documents({**kh["loc"][b], "data_label": NHAN_CU})
        if con_lai:
            loi.append(f"{b}: còn {con_lai} bản ghi pilot đã hoàn thành chưa đổi")
        sau_anh = {d["_id"]: {k: v for k, v in d.items() if k != "data_label"} for d in db[b].find({"_id": {"$in": list(anh[b])}})}
        if sau_anh != anh[b]:
            loi.append(f"{b}: có trường khác (cờ, thời gian...) bị thay đổi hoặc mất")
    return loi


def ban_sao_luu_gan_day(db, goc: Path = THU_MUC_SAO_LUU, bay_gio: datetime = None) -> Path | None:
    """Thư mục sao lưu của ĐÚNG database này, mới trong vòng 24 giờ (có manifest.json); không có thì None."""
    bay_gio, goc = bay_gio or datetime.now(), Path(goc)
    for p in sorted((p for p in goc.iterdir() if p.is_dir()), reverse=True) if goc.exists() else []:
        if not MAU_TEN_BAN.match(p.name) or not (p / "manifest.json").exists():
            continue
        tuoi = bay_gio - datetime.strptime(p.name, "%Y%m%d_%H%M%S")
        if timedelta(0) <= tuoi <= TUOI_TOI_DA_SAO_LUU and doc_manifest(p).get("database") == db.name:
            return p
    return None


def xoa_ma_chua_dung(db) -> int:
    """XÓA mã pilot CHƯA dùng (nhãn pilot VÀ is_used khác true). Mã đã dùng, nhãn thu/that không bao giờ khớp. Trả số mã đã xóa."""
    loc = _loc_pilot(is_used={"$ne": True})
    theo_lo = ma_chua_dung(db)["theo_lo"]
    n = db[kho.COL_MA].delete_many(loc).deleted_count
    if n:
        write_audit(db, NGUOI_THUC_HIEN, "delete_unused_pilot_codes", kho.COL_MA, None, {"so_ban_ghi": n, "lo": sorted(theo_lo)})
    return n
