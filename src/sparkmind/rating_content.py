"""Hướng dẫn chấm đọc từ content/rating_guide.json (không viết cứng trong code). Là nguồn DUY NHẤT cho mã nhóm và tiêu chí."""
import json
import re
from functools import lru_cache

from . import config

X = "X"   # "không chấm được" (mã X ở cả game 1 và game 3)
MA_LOI_MUC = ("diem_khong_hop_le", "thieu_ly_do_h", "ly_do_h_qua_dai")   # mã lỗi hợp lệ khi kiểm tra một mục
RE_KHOANG_TRANG = re.compile(r"[\s\x00-\x1f\x7f]+")   # xuống dòng, tab, ký tự điều khiển -> một dấu cách (lý do chỉ một dòng)


@lru_cache
def huong_dan() -> dict:
    with open(config.ROOT / "content" / "rating_guide.json", encoding="utf-8") as f:
        return json.load(f)


@lru_cache
def huong_dan_nguoi_cham() -> dict:
    """Chữ trang Hướng dẫn chấm (content/rater_guide.json). Bảng nhóm và bảng mốc KHÔNG nằm ở đây: lấy từ huong_dan() để chỉ có một nguồn."""
    with open(config.ROOT / "content" / "rater_guide.json", encoding="utf-8") as f:
        return json.load(f)


def ma_nhom_game1() -> list:
    """Các mã hợp lệ của game 1: A–H và X (đúng thứ tự trong content)."""
    return [n["ma"] for n in huong_dan()["game1"]["nhom"]] + [X]


def ma_tieu_chi_game3() -> list:
    return [t["ma"] for t in huong_dan()["game3"]["tieu_chi"]]


def thang_diem_game3() -> list:
    g = huong_dan()["game3"]
    return list(range(g["diem_toi_thieu"], g["diem_toi_da"] + 1))


def kiem_tra_diem(game: int, diem) -> dict:
    """Kiểm tra điểm người chấm gửi lên. Trả (diem đã chuẩn hóa, hoàn_tất). Sai thì ném ValueError("diem_khong_hop_le")."""
    if not isinstance(diem, dict):
        raise ValueError("diem_khong_hop_le")
    if game == 1:
        return _diem_game1(diem)
    return _diem_game3(diem)


def can_ly_do(game: int, diem_sach: dict) -> bool:
    """True nếu điểm này bắt buộc ghi lý do: game 1 chọn H hoặc X; game 3 có ít nhất một tiêu chí X."""
    if game == 1:
        return diem_sach.get("nhom") in (huong_dan()["game1"]["ly_do_h"]["ma_nhom"], X)
    return X in diem_sach.values()


def ly_do(game: int, diem_sach: dict, group_note) -> str:
    """Lý do khi chọn H hoặc X. Không thuộc trường hợp bắt buộc: trả "" và BỎ QUA lý do gửi lên (không lưu).
    Bắt buộc: lý do một dòng, độ dài trong khoảng ở rating_guide.json (game1.ly_do_h); thiếu thì ném ValueError("thieu_ly_do_h"), dài quá thì "ly_do_h_qua_dai".
    Chỉ làm sạch khoảng trắng; không đổi ký tự HTML (giao diện chỉ hiện bằng textContent nên không chèn mã được)."""
    cau_hinh = huong_dan()["game1"]["ly_do_h"]
    if not can_ly_do(game, diem_sach):
        return ""
    chu = RE_KHOANG_TRANG.sub(" ", group_note if isinstance(group_note, str) else "").strip()
    if len(chu) < cau_hinh["toi_thieu"]:
        raise ValueError("thieu_ly_do_h")
    if len(chu) > cau_hinh["toi_da"]:
        raise ValueError("ly_do_h_qua_dai")
    return chu


def kiem_tra_muc(game: int, diem, group_note="") -> tuple:
    """Kiểm tra một mục người chấm gửi lên. Trả (điểm sạch, hoàn_tất, lý do H/X đã làm sạch hoặc ""). Sai thì ném ValueError(mã lỗi)."""
    sach, hoan_tat = kiem_tra_diem(game, diem)
    return sach, hoan_tat, ly_do(game, sach, group_note)


def _diem_game1(diem: dict) -> tuple:
    if set(diem) - {"nhom"} or (diem.get("nhom") is not None and diem["nhom"] not in ma_nhom_game1()):
        raise ValueError("diem_khong_hop_le")
    return ({"nhom": diem["nhom"]} if diem.get("nhom") else {}), bool(diem.get("nhom"))


def _diem_game3(diem: dict) -> tuple:
    ma, thang = ma_tieu_chi_game3(), thang_diem_game3()
    if set(diem) - set(ma):
        raise ValueError("diem_khong_hop_le")
    sach = {}
    for k, v in diem.items():
        if v is None:
            continue
        if v != X and not (isinstance(v, int) and not isinstance(v, bool) and v in thang):
            raise ValueError("diem_khong_hop_le")
        sach[k] = v
    return sach, set(sach) == set(ma)
