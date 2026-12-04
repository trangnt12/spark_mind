"""Thay người đã rút dữ liệu khỏi một đợt chấm (logic cho scripts/replace_withdrawn.py).

"Đã rút" = đang trong mẫu của đợt nhưng không còn trong participants (đã bị xóa qua web quản trị).
Người thay là người kế tiếp trong ĐÚNG danh sách thứ tự lưu lúc rút (thu_tu_rut) mà còn đủ điều kiện (mẫu that: AI chấm được,
không chấm thử). Người nộp bài sau lúc rút không có trong danh sách nên không bao giờ được dùng. Bài thay nối vào cuối đợt.
Khi ghi, mã của người không còn trong database được bỏ khỏi danh sách lưu ở đợt.
"""
from . import config, rating_sample as rs
from .audit import write_audit
from .rating_store import COL_DOT, COL_MUC, lay_dot
from .rating_write import ghi_bai
from .research_store import COL_MA, COL_NGUOI, LoiNghiepVu, chuan_hoa_ma
from .thoi_gian import utc_now

CAU_XAC_NHAN = "THAY NGUOI RUT"
HANH_DONG_AUDIT = "rating_replace_withdrawn"
NGUOI_THUC_HIEN = {"username": "script:replace_withdrawn", "role": "script"}


def tim_theo_ma(db, ma: str) -> dict | None:
    """Chỉ ĐỌC. Từ mã tham gia người rút gửi tới: {"id": ID người tham gia, "dot": [đợt chấm đang có người này]}; None nếu không thấy."""
    ban_ghi = db[COL_MA].find_one({"code": chuan_hoa_ma(ma)}, {"_id": 1})
    nguoi = db[COL_NGUOI].find_one({"code_id": ban_ghi["_id"]}, {"_id": 1}) if ban_ghi else None
    if not nguoi:
        return None
    return {"id": str(nguoi["_id"]), "dot": sorted(db[COL_MUC].distinct("rating_batch", {"participant_id": nguoi["_id"]}))}


def _dot_thay_duoc(db, ten_dot: str) -> dict:
    """Đợt phải có, có danh sách thứ tự (đợt cũ như đợt chấm thử thì không) và đang mở."""
    dot = lay_dot(db, ten_dot)
    if not dot:
        raise LoiNghiepVu(404, "dot_khong_co")
    if "thu_tu_rut" not in dot:
        raise LoiNghiepVu(409, "dot_khong_co_thu_tu")
    if dot.get("locked"):
        raise LoiNghiepVu(423, "dot_da_khoa")
    return dot


def _con_trong_db(db, ids: list) -> set:
    return {p["_id"] for p in db[COL_NGUOI].find({"_id": {"$in": ids}}, {"_id": 1})}


def ke_hoach(db, ten_dot: str) -> dict:
    """Chỉ ĐỌC. Ai đã rút, ai sẽ thay, còn bao nhiêu dự bị."""
    dot = _dot_thay_duoc(db, ten_dot)
    trong, thu_tu = dot["trong_mau"], dot["thu_tu_rut"]
    con = _con_trong_db(db, [*thu_tu, *trong])
    rut = [p for p in trong if p not in con]
    hop_le = {u["pid"]: u for u in rs._ung_vien_rut(db, dot["data_label"], True)[0]}
    thay, vi_tri = rs.lay_tiep(thu_tu, dot["vi_tri"], hop_le, set(trong), len(rut)) if rut else ([], dot["vi_tri"])
    return {"dot": dot, "con": con, "rut": rut, "thay": thay, "vi_tri": vi_tri, "hop_le": hop_le,
            "khong_thay": len(rut) - len(thay), "du_bi_sau": rs.dem_du_bi(thu_tu, vi_tri, hop_le, set(trong)),
            "muc_sot": db[COL_MUC].count_documents({"rating_batch": ten_dot, "participant_id": {"$in": rut}})}


def _cap_nhat_dot(db, kh: dict) -> None:
    """Lưu danh sách mới (bỏ người không còn), vị trí đã dùng, người trong mẫu và số người thay / không thay được."""
    dot, con = kh["dot"], kh["con"]
    so = {"luc": utc_now(), "so_rut": len(kh["rut"]), "so_thay": len(kh["thay"]), "so_khong_thay": kh["khong_thay"]}
    moi = {"thu_tu_rut": [p for p in dot["thu_tu_rut"] if p in con], "vi_tri": sum(1 for p in dot["thu_tu_rut"][:kh["vi_tri"]] if p in con),
           "trong_mau": [p for p in dot["trong_mau"] if p in con] + kh["thay"]}
    db[COL_DOT].update_one({"_id": dot["_id"]}, {"$set": moi, "$inc": {"so_da_thay": so["so_thay"], "so_khong_thay": so["so_khong_thay"]},
                                                  "$push": {"thay_the": so}})


def ap_dung(db, kh: dict) -> dict:
    """GHI: thêm bài của người thay vào cuối đợt, cập nhật đợt, ghi audit_log (chỉ số đếm). Trả {so_rut, so_thay, so_khong_thay, bai_moi}."""
    dot, ten = kh["dot"], kh["dot"]["name"]
    da_ghi = rs._da_co(db, ten)   # lần chạy trước bị ngắt giữa chừng: không ghi bài hai lần
    bai = [rs.lap_bai(kh["hop_le"][p], dot["seed"], dot["toi_da_y1"]) for p in kh["thay"] if p not in da_ghi]
    ghi_bai(db, bai, dot["data_label"], ten, dot["seed"])
    _cap_nhat_dot(db, kh)
    so = {"so_rut": len(kh["rut"]), "so_thay": len(kh["thay"]), "so_khong_thay": kh["khong_thay"]}
    write_audit(db, NGUOI_THUC_HIEN, HANH_DONG_AUDIT, COL_DOT, ten, {**so, "database": config.MONGODB_DB})
    moi = db[COL_MUC].distinct("bai_ma", {"rating_batch": ten, "participant_id": {"$in": kh["thay"]}})
    return {**so, "bai_moi": sorted(moi)}
