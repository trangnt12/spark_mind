"""Xóa mã tham gia THỬ khỏi access_codes (logic cho scripts/delete_test_codes.py).

Quy tắc an toàn:
- Chỉ xóa mã tồn tại và có data_label đúng bằng "thu". Thiếu nhãn coi như that: từ chối.
- Mã còn bản ghi liên quan (người tham gia, form B, game, điểm, mục chấm...) thì giữ lại.
- Chỉ xóa trong access_codes; chỉ ghi thêm một dòng audit_log. Không đụng bảng khác.
"""
from . import research_store as kho
from .audit import write_audit
from .relabel_codes import xem_ma
from .thoi_gian import utc_now

NHAN_DUOC_XOA = "thu"
BANG_LIEN_QUAN = ("participants", "behavior_answers", "self_assessment", "game_responses",
                  "scores", "rating_items", "ratings", "ai_scores")
LY_DO = "mã test của nhóm nghiên cứu"
CAU_XAC_NHAN = "XOA MA THU"
HANH_DONG_AUDIT = "delete_test_codes"
NGUOI_THUC_HIEN = {"username": "script:delete_test_codes", "role": "script"}


def xet_ma(db, code: str) -> dict:
    """Chỉ ĐỌC: một mã có được xóa không. "tu_choi" rỗng nghĩa là được xóa."""
    m = xem_ma(db, code)
    if not m["ton_tai"]:
        return {"code": m["code"], "ton_tai": False, "tu_choi": ["mã KHÔNG tồn tại"]}
    tat_ca = {**m["so"], **m["cham"]}
    so = {b: tat_ca[b] for b in BANG_LIEN_QUAN}
    tu_choi = []
    if m["nhan_ma"] != NHAN_DUOC_XOA:
        tu_choi.append(f"data_label = {m['nhan_ma']}, chỉ được xóa mã nhãn {NHAN_DUOC_XOA}")
    con = [f"{b} ({n})" for b, n in so.items() if n]
    if con:
        tu_choi.append(f"còn bản ghi liên quan: {', '.join(con)}")
    return {"code": m["code"], "ton_tai": True, "nhan": m["nhan_ma"], "source": m["source"], "lo": m["lo"],
            "da_dung": m["da_dung"], "so": so, "tu_choi": tu_choi, "loc": m["loc"]["access_codes"]}


def ke_hoach(db, codes: list) -> list:
    """Chỉ ĐỌC: danh sách xet_ma. Mã lặp chỉ tính một lần."""
    return [xet_ma(db, c) for c in dict.fromkeys(kho.chuan_hoa_ma(c) for c in codes if c.strip())]


def ap_dung(db, kh: list) -> int:
    """GHI: xóa các mã được phép (kiểm tra lại ngay trước khi xóa), ghi một dòng audit_log. Trả số mã đã xóa."""
    da_xoa = 0
    for m in kh:
        moi = xet_ma(db, m["code"])
        if not moi["tu_choi"]:
            loc = {**moi["loc"], "data_label": NHAN_DUOC_XOA}
            da_xoa += db[kho.COL_MA].delete_one(loc).deleted_count
    write_audit(db, NGUOI_THUC_HIEN, HANH_DONG_AUDIT, kho.COL_MA, None,
                {"so_ma_xoa": da_xoa, "ngay": utc_now().date().isoformat(), "ly_do": LY_DO})
    return da_xoa
