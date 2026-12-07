"""Lọc người dưới 18 tuổi đồng ý bản v1 mà chưa xác nhận lại (logic thuần cho scripts/export_minor_codes.py).

Chỉ ĐỌC và tính toán, không ghi database. Tuổi suy từ mã A1 (grade): 1–7 là lớp 6–12 (dưới 18), 8 trở lên là từ 18.
Khác consent_reconfirm.la_duoi_18: ở đây thiếu hoặc lạ grade là "không xác định" (không đưa vào file, chỉ đếm riêng).
"""
from . import research_store as kho


def nhom_tuoi(nguoi: dict) -> str:
    """'duoi_18' | 'tu_18' | 'khong_ro'."""
    try:
        return "duoi_18" if int(nguoi.get("grade")) <= kho.LOP_DUOI_18 else "tu_18"
    except (TypeError, ValueError):
        return "khong_ro"


def loc_can_xac_nhan(nguoi_v1: list, ma_theo_id: dict) -> dict:
    """nguoi_v1: người nhãn that có consent v1. ma_theo_id: {code_id: mã}. Trả số đếm và danh sách mã cần ghi ra file."""
    nhom = {"duoi_18": [], "tu_18": [], "khong_ro": []}
    for n in nguoi_v1:
        nhom[nhom_tuoi(n)].append(n)
    da_xn = [n for n in nhom["duoi_18"] if n.get("consent_reconfirmed")]
    can = [n for n in nhom["duoi_18"] if not n.get("consent_reconfirmed")]
    ma = sorted({ma_theo_id[n["code_id"]] for n in can if n.get("code_id") in ma_theo_id})
    return {"tong_v1": len(nguoi_v1), "duoi_18": len(nhom["duoi_18"]), "da_xac_nhan_lai": len(da_xn),
            "khong_ro_tuoi": len(nhom["khong_ro"]), "ma": ma}
