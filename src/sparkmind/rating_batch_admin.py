"""Quản lý đợt chấm (chỉ admin): sửa danh sách người chấm và xóa đợt.

Quy tắc xóa đợt (đã chốt, xem docs/decisions.md):
  - Đợt đang khóa: không xóa, không sửa người chấm.
  - Đợt rỗng, hoặc có mục nhưng chưa có điểm: xóa được (kèm các mục).
  - Đợt đã có điểm: chỉ xóa được nếu nhãn là thu/pilot (xóa kèm mục và điểm). Nhãn that (hoặc thiếu nhãn) KHÔNG BAO GIỜ xóa qua web.
  - Không bao giờ đụng game_responses, participants, survey_form1.
Sửa người chấm không bao giờ xóa điểm đã chấm.
"""
from . import code_counters, config
from .rating_store import COL_DIEM, COL_DOT, COL_MUC, lay_dot
from .research_store import LoiNghiepVu
from .user_store import COL_USERS, chuan_hoa_username


def _dot_mo_hoac_loi(db, ten: str) -> dict:
    """Lấy đợt; 404 nếu không có, 423 nếu đang khóa."""
    dot = lay_dot(db, ten)
    if not dot:
        raise LoiNghiepVu(404, "dot_khong_co")
    if dot.get("locked"):
        raise LoiNghiepVu(423, "dot_da_khoa")
    return dot


def nhan_cua_dot(dot: dict) -> str:
    """Đợt thiếu nhãn coi như that (an toàn: không bao giờ xóa nhầm)."""
    return dot.get("data_label") or config.NHAN_MAC_DINH


# ---------- Sửa danh sách người chấm ----------

def danh_sach_rater(db) -> list:
    """Tên đăng nhập (chỉ username) của mọi tài khoản rater đang hoạt động, để admin chọn trong ô chọn người chấm."""
    return sorted(u["username"] for u in db[COL_USERS].find({"role": "rater", "is_active": True}, {"username": 1}))


def kiem_nguoi_cham(db, ten_goc: list) -> list:
    """Danh sách sạch đã sắp xếp; có tên không hợp lệ thì 422 kèm danh sách tên sai. Dùng cho cả rút mẫu và sửa đợt."""
    sach, sai = chuan_hoa_nguoi_cham(db, ten_goc)
    if sai:
        raise LoiNghiepVu(422, "nguoi_cham_khong_hop_le", {"ten": sai})
    return sach


def chuan_hoa_nguoi_cham(db, ten_goc: list) -> tuple:
    """Trả (danh sách sạch đã sắp xếp, danh sách tên không hợp lệ). Hợp lệ = tài khoản có thật, vai trò rater, đang hoạt động."""
    sach, sai = set(), []
    for t in ten_goc:
        ten = chuan_hoa_username(t)
        if not ten:
            continue
        u = db[COL_USERS].find_one({"username": ten, "role": "rater", "is_active": True}, {"_id": 1})
        (sach.add(ten) if u else sai.append(ten))
    return sorted(sach), sai


def nguoi_da_cham_bi_bo(db, dot: dict, moi: list) -> dict:
    """{tên: số điểm đã chấm} của những người đã có điểm trong đợt nhưng sẽ không còn thấy đợt (danh sách mới rỗng = mọi người thấy)."""
    if not moi:
        return {}
    da_cham = {}
    for r in db[COL_DIEM].find({"rating_batch": dot["name"]}, {"rater": 1}):
        da_cham[r["rater"]] = da_cham.get(r["rater"], 0) + 1
    return {t: n for t, n in sorted(da_cham.items()) if t not in moi}


def sua_nguoi_cham(db, ten_dot: str, ten_goc: list, xac_nhan_bo: bool) -> dict:
    """Lưu danh sách người chấm của đợt (rỗng = mọi người chấm). Không xóa điểm nào.
    Trả {name, raters, cu, bo_da_cham}. Lỗi: 422 có danh sách tên sai (chi_tiet), 409 nếu bỏ người đã chấm mà chưa xác nhận."""
    dot = _dot_mo_hoac_loi(db, ten_dot)
    moi = kiem_nguoi_cham(db, ten_goc)
    bo = nguoi_da_cham_bi_bo(db, dot, moi)
    if bo and not xac_nhan_bo:
        raise LoiNghiepVu(409, "bo_nguoi_da_cham", {"ten": bo})
    db[COL_DOT].update_one({"name": ten_dot}, {"$set": {"raters": moi}})
    return {"name": ten_dot, "raters": moi, "cu": sorted(dot.get("raters", [])), "bo_da_cham": bo}


# ---------- Xóa đợt ----------

def dem_noi_dung_dot(db, ten: str) -> dict:
    """Số mục, mã mục và số điểm của đợt (điểm tính theo đợt hoặc theo mã mục)."""
    ma = [m["item_code"] for m in db[COL_MUC].find({"rating_batch": ten}, {"item_code": 1})]
    so_diem = db[COL_DIEM].count_documents({"$or": [{"rating_batch": ten}, {"item_code": {"$in": ma}}]})
    return {"ma": ma, "so_muc": len(ma), "so_diem": so_diem}


def kiem_duoc_xoa(dot: dict, so_diem: int) -> None:
    """Đợt đã có điểm mà nhãn không phải thu/pilot thì cấm hẳn (409)."""
    if so_diem and nhan_cua_dot(dot) not in config.NHAN_DU_LIEU_THU:
        raise LoiNghiepVu(409, "dot_that_co_diem")


def xoa_dot(db, ten_dot: str, xac_nhan: str) -> dict:
    """Xóa đợt (và mục, điểm theo quy tắc ở đầu file). Phải gõ lại đúng tên đợt. Trả {name, so_muc, so_diem, nhan} đã xóa."""
    dot = _dot_mo_hoac_loi(db, ten_dot)
    if xac_nhan != ten_dot:
        raise LoiNghiepVu(422, "xac_nhan_ten_dot_sai")
    kiem_duoc_xoa(dot, dem_noi_dung_dot(db, ten_dot)["so_diem"])
    # Xóa đợt TRƯỚC để người chấm không lưu thêm điểm được nữa; đếm lại rồi mới xóa mục/điểm.
    # Nếu vừa có điểm lọt vào mà đợt không được phép xóa thì dựng lại đợt (không mất gì).
    db[COL_DOT].delete_one({"name": ten_dot, "locked": {"$ne": True}})
    nd = dem_noi_dung_dot(db, ten_dot)
    try:
        kiem_duoc_xoa(dot, nd["so_diem"])
    except LoiNghiepVu:
        db[COL_DOT].insert_one(dot)
        raise
    code_counters.luu_moc(db)   # giữ mốc để mã của đợt đã xóa không cấp lại
    db[COL_DIEM].delete_many({"$or": [{"rating_batch": ten_dot}, {"item_code": {"$in": nd["ma"]}}]})
    db[COL_MUC].delete_many({"rating_batch": ten_dot})
    return {"name": ten_dot, "nhan": nhan_cua_dot(dot), "so_muc": nd["so_muc"], "so_diem": nd["so_diem"]}
