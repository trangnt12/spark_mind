"""Phiếu SUS: tính điểm, dựng và lưu một phiếu vào collection sus_responses.

Không thu và không lưu họ tên, email, IP, mã tham gia: phiếu không gắn được với người nào.
"""
import json

from . import config
from .ai_prompt import che_thong_tin
from .thoi_gian import utc_now

COL_SUS = "sus_responses"
CAU = tuple(f"c2_{i}" for i in range(1, 11))   # 10 nhận định, đúng thứ tự của thang SUS
NGUON_TRANG_KET_QUA, NGUON_LIEN_KET = "trang_ket_qua", "lien_ket"


def doc_form() -> dict:
    """Chữ và danh sách câu của phiếu (content/sus_form.json)."""
    with open(config.ROOT / "content" / "sus_form.json", encoding="utf-8") as f:
        return json.load(f)


def tinh_diem(phieu: dict) -> float:
    """Điểm SUS 0–100: câu lẻ lấy (điểm − 1), câu chẵn lấy (5 − điểm), cộng lại rồi nhân 2,5."""
    tong = sum(phieu[c] - 1 if so % 2 else 5 - phieu[c] for so, c in enumerate(CAU, start=1))
    return tong * 2.5


def tao_ban_ghi(bai: dict) -> dict:
    """Đổi bài gửi đã kiểm tra thành bản ghi. Email và số điện thoại trong góp ý được che trước khi lưu."""
    gop_y, _ = che_thong_tin(bai.get("gop_y", "").strip())
    ban_ghi = {"nhom_doi_tuong": bai["nhom_doi_tuong"], **{c: bai[c] for c in CAU}}
    ban_ghi.update(diem_sus=tinh_diem(bai), gui_luc=utc_now(),
                   nguon=NGUON_TRANG_KET_QUA if bai.get("src") == "ket_qua" else NGUON_LIEN_KET,
                   data_label="thu" if bai.get("thu") else config.NHAN_MAC_DINH)
    if gop_y:
        ban_ghi["gop_y"] = gop_y
    return ban_ghi


def luu(db, bai: dict) -> None:
    """Thêm một phiếu. Chỉ thêm mới, không sửa, không xóa."""
    db[COL_SUS].insert_one(tao_ban_ghi(bai))
