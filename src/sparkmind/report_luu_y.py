"""Báo cáo số liệu, mục cuối: những chỗ chưa chắc hoặc cần Trang xác nhận. CHỈ ĐỌC."""
from datetime import date

from . import report_huong1
from .report_chung import lech_gio_started_at
from .report_co_mau import id_da_cham_thu, id_du_dieu_kien

NGAY_MO_THU = date(2026, 12, 3)        # lịch mở thu thật, docs/decisions.md mục 29/11
NGAY_PILOT_THEO_TAI_LIEU = date(2026, 11, 26)


def _gio(db) -> str:
    lech = lech_gio_started_at(db)
    chu = ", ".join(f"lệch {k} giờ: {v} người" for k, v in sorted(lech.items())) or "không có dữ liệu"
    return (f"**Múi giờ.** So `started_at` với giờ UTC trong `_id`: {chu}. Lệch 0 nghĩa là lưu theo UTC, báo cáo cộng 7 giờ. "
            "Nếu có người lệch khác 0 thì ngày của người đó có thể sai.")


def _cham_thu(db) -> str:
    thu, du = id_da_cham_thu(db), id_du_dieu_kien(db)
    return (f"**Loại {len(thu)} người đã chấm thử.** Mình lấy những người có bài trong đợt nhãn pilot. `docs/decisions.md` (01/12) lại ghi "
            f"sau khi đổi nhãn họ \"đủ điều kiện vào mẫu chấm thật\", và `rating_sample.py` KHÔNG tự loại họ ({len(thu & du)} người đang nằm "
            "trong danh sách đủ điều kiện). Trang cần chốt loại hay giữ; nếu loại thì phải sửa code trước khi rút mẫu ngày 21/12.")


def _truoc_ngay_mo(nguoi: list) -> str:
    som = [n for n in nguoi if n["source"] == "volunteer" and n["bat_dau"].date() < NGAY_MO_THU]
    v1 = sum(n["v"] == "v1" for n in som)
    return (f"**{len(som)} người volunteer bắt đầu TRƯỚC ngày mở thu {NGAY_MO_THU:%d/%m} ({v1} người consent v1)**, đang mang nhãn that. "
            "Trang xác nhận họ là người thật và được tính vào mẫu. Người v1 không được AI chấm và không nằm trong dữ liệu công bố.")


def _ngay_pilot(nguoi: list) -> str:
    thue = [n["bat_dau"].date() for n in nguoi if n["source"] == "hired_team"]
    if not thue:
        return "**Nhóm thuê.** Không có người source hired_team."
    return (f"**Nhóm hired_team bắt đầu từ {min(thue):%d/%m} đến {max(thue):%d/%m}**, còn docs/decisions.md ghi nhóm pilot làm từ "
            f"{NGAY_PILOT_THEO_TAI_LIEU:%d/%m}. Trang kiểm tra lại ngày trước khi ghi vào báo cáo.")


def _huong1(db) -> str:
    goc = report_huong1._doc_goc(db)
    if len(report_huong1.ban_ghi_moi(goc)):
        return "**Google Form / web.** Có bản ghi mới từ 20/11, xem mục 9."
    cuoi = goc["thoi_gian"].max().strftime("%d/%m/%Y") if len(goc) else "không có"
    return (f"**Google Form không có bản ghi nào từ 20/11** (form gốc mới nhất: {cuoi}). Theo kế hoạch hướng 1 vẫn thu bằng Google Form đến hết "
            "tháng 12. Trang kiểm tra tab Responses của form: nếu có câu trả lời mới thì Apps Script chưa gửi được sang server.")


def _co_dinh() -> list:
    return ["**\"Mã đã tạo\"** chỉ đếm mã còn trong database; mã đã xóa (pilot chưa dùng, mã thử) xem ở mục 2.",
            "**consent v1/v2** của mã chưa ai dùng không xác định được, nên nằm ở cột \"Chưa gắn người\".",
            "**Số người ban đầu nhãn pilot** lấy từ audit_log của lần đổi. Người pilot bị xóa mà không ghi audit_log (nếu có) thì không thấy được.",
            "**\"Người\" là một mã tham gia**, chưa chắc là một con người: chưa kiểm tra trùng email hay thiết bị (báo cáo không đọc email, IP).",
            "**Dữ liệu thử có thể còn lẫn trong nhãn that.** Báo cáo chỉ tin nhãn; Trang xác nhận không còn mã của nhóm nghiên cứu trong nhãn that.",
            "**Câu kiểm tra chú ý KT1/KT2** (có trong content/form_b.json): web hướng 2 chưa lưu câu trả lời nào, nên không có số liệu chú ý.",
            "**Mục 8** coi A4 = 3 (đã từng dùng) là KHÔNG dùng AI, đúng như luật `dung_ai` của hướng 1. Trang xác nhận có muốn vậy cho hướng 2.",
            "**Văn bản đồng ý** của nhóm pilot là bản trước hai lần cập nhật 26/11 và 28/11 (docs/decisions.md); phải ghi trong báo cáo nếu gộp."]


def muc_cuoi(db, nguoi: list) -> str:
    ds = [_cham_thu(db), _truoc_ngay_mo(nguoi), _huong1(db), _ngay_pilot(nguoi), _gio(db), *_co_dinh()]
    return "## Chỗ chưa chắc, cần Trang xác nhận\n\n" + "".join(f"{i}. {c}\n" for i, c in enumerate(ds, 1))
