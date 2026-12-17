"""Chọn gợi ý thói quen dùng AI từ điểm gốc 7 câu B4. Hàm thuần: không đọc file, không đọc/ghi database.

Nội dung và ngưỡng nằm ở content/suggestions_v1.json; nơi gọi đọc file rồi truyền vào.
Đây là quy tắc cố định, KHÔNG dùng mô hình và không khẳng định nhân quả.
"""
CAU_B4 = tuple(f"B4_{i}" for i in range(1, 8))


def _la_diem(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 5


def thoa(goi_y: dict, b4: dict) -> bool:
    """Câu B4 của gợi ý có đạt ngưỡng không (tu_diem: từ mức này trở lên; den_diem: trở xuống)."""
    diem = b4.get(goi_y["cau"])
    if not _la_diem(diem):
        return False
    return diem >= goi_y["tu_diem"] if "tu_diem" in goi_y else diem <= goi_y["den_diem"]


def chon_goi_y(b4: dict | None, noi_dung: dict) -> dict | None:
    """Trả khu vực gợi ý để trang web hiện, hoặc None nếu không có câu trả lời B4 nào.

    Gợi ý thỏa điều kiện được xếp theo uu_tien, lấy tối đa noi_dung["toi_da"]; không câu nào thỏa thì chỉ có gợi ý chung.
    """
    if not b4 or not any(_la_diem(b4.get(c)) for c in CAU_B4):
        return None
    chon = sorted((g for g in noi_dung["goi_y"] if thoa(g, b4)), key=lambda g: g["uu_tien"])
    chon = chon[:noi_dung["toi_da"]] or [noi_dung["goi_y_chung"]]
    muc = [{"bieu_tuong": g["bieu_tuong"], "noi_dung": g["noi_dung"], "nguon": noi_dung["nhan_nguon"].format(nguon=g["nguon"])} for g in chon]
    dau = {k: noi_dung[k] for k in ("bieu_tuong", "tieu_de", "ghi_chu")}
    return {**dau, "muc": muc}
