"""Xóa MỌI mã nhãn "thu" cùng dữ liệu người chơi của chúng (logic cho scripts/delete_thu_data.py).

Quy tắc an toàn:
- Chỉ xét mã có data_label đúng bằng "thu" (không đụng that, pilot, mã thiếu nhãn).
- Mã có bản ghi con không mang nhãn "thu", hoặc đã có mục chấm / điểm chấm / điểm AI: giữ lại cả mã.
- Không đụng survey_form1, survey_clean, rating_batches, rating_items, ratings, ai_scores.
"""
from . import research_store as kho
from .audit import write_audit
from .relabel_codes import THU_TU_GHI, xem_ma

NHAN = "thu"
CAU_XAC_NHAN = "XOA DU LIEU THU"
HANH_DONG_AUDIT = "delete_thu_data"
NGUOI_THUC_HIEN = {"username": "script:delete_thu_data", "role": "script"}


def xet_ma(db, code: str) -> dict:
    """Chỉ ĐỌC: số bản ghi sẽ xóa của một mã. "tu_choi" rỗng nghĩa là được xóa."""
    m = xem_ma(db, code)
    tu_choi = []
    for bang in THU_TU_GHI:   # mọi bản ghi của mã phải mang đúng nhãn thu
        khac = db[bang].count_documents({**m["loc"][bang], "data_label": {"$ne": NHAN}})
        if khac:
            tu_choi.append(f"{bang} có {khac} bản ghi không mang nhãn {NHAN}")
    tu_choi += [f"đã có {b} ({n})" for b, n in m["cham"].items() if b != "nhan_muc" and n]
    return {"code": m["code"], "so": m["so"], "loc": m["loc"], "tu_choi": tu_choi}


def ke_hoach(db) -> list:
    """Chỉ ĐỌC: xét từng mã đang mang nhãn thu."""
    return [xet_ma(db, d["code"]) for d in db[kho.COL_MA].find({"data_label": NHAN}, {"code": 1})]


def tong_so(kh: list) -> dict:
    """{bảng: số bản ghi sẽ xóa} của các mã được phép."""
    return {b: sum(m["so"][b] for m in kh if not m["tu_choi"]) for b in THU_TU_GHI}


def ap_dung(db, kh: list) -> dict:
    """GHI: xóa bản ghi con trước, mã sau (kiểm tra lại ngay trước khi xóa). Ghi một dòng audit_log."""
    da_xoa = {b: 0 for b in THU_TU_GHI}
    for m in kh:
        moi = xet_ma(db, m["code"])
        if moi["tu_choi"]:
            continue
        for bang in THU_TU_GHI:   # bộ lọc đã tính sẵn, thêm nhãn thu để chặn lần nữa
            da_xoa[bang] += db[bang].delete_many({**moi["loc"][bang], "data_label": NHAN}).deleted_count
    write_audit(db, NGUOI_THUC_HIEN, HANH_DONG_AUDIT, None, None, {"so_ban_ghi": da_xoa, "nhan": NHAN})
    return da_xoa
