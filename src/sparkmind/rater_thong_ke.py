"""Số liệu thêm cho trang chủ người chấm: số bài chấm xong mỗi ngày (7 ngày gần nhất) và tiến độ riêng Phần 1 / Phần 2.

Chỉ ĐỌC, chỉ của chính người gọi. Không đổi cách chấm, cách lưu điểm hay cách rút mẫu.
Một bài tính vào ngày mục cuối cùng của bài được chấm lần đầu (giờ Việt Nam, UTC+7), nên sửa điểm về sau không làm nhảy ngày.
"""
from datetime import datetime, timedelta, timezone

from . import rating_bai
from .thoi_gian import utc_now

MUI_GIO_VN = timezone(timedelta(hours=7))
SO_NGAY = 7


def _ngay_vn(gio_utc: datetime) -> str:
    """Ngày (YYYY-MM-DD) theo giờ Việt Nam của một mốc UTC không kèm múi giờ."""
    return gio_utc.replace(tzinfo=timezone.utc).astimezone(MUI_GIO_VN).date().isoformat()


def _ngay_xong(b: dict, diem: dict) -> str | None:
    """Ngày bài này xong (None nếu chưa xong): ngày của lần chấm đầu muộn nhất trong các mục."""
    if not b["muc"] or not all(diem.get(m["item_code"], {}).get("hoan_tat") for m in b["muc"]):
        return None
    moc = [diem[m["item_code"]].get("tao_luc") for m in b["muc"]]
    return _ngay_vn(max(moc)) if all(moc) else None


def _phan(bai: list, diem: dict, game: int) -> dict:
    """Tiến độ một phần: số mục của game đó đã chấm đủ / tổng số mục."""
    muc = [m for b in bai for m in b["muc"] if m["game"] == game]
    return {"xong": sum(1 for m in muc if diem.get(m["item_code"], {}).get("hoan_tat")), "tong": len(muc)}


def thong_ke(db, username: str, bay_gio: datetime | None = None) -> dict:
    """{theo_ngay: [{ngay, n}] x7 (cũ -> mới), hom_nay, phan1: {xong, tong}, phan2: {xong, tong}}."""
    _, bai, diem = rating_bai.gom_bai(db, username)
    hom_nay = (bay_gio or utc_now()).replace(tzinfo=timezone.utc).astimezone(MUI_GIO_VN).date()
    ngay = [(hom_nay - timedelta(days=SO_NGAY - 1 - i)).isoformat() for i in range(SO_NGAY)]
    dem = {n: 0 for n in ngay}
    for b in bai:
        n = _ngay_xong(b, diem)
        if n in dem:
            dem[n] += 1
    return {"theo_ngay": [{"ngay": n, "n": dem[n]} for n in ngay], "hom_nay": dem[ngay[-1]], "phan1": _phan(bai, diem, 1), "phan2": _phan(bai, diem, 3)}


RONG = {"theo_ngay": [], "hom_nay": 0, "phan1": {"xong": 0, "tong": 0}, "phan2": {"xong": 0, "tong": 0}}   # admin xem thử: không có bài
