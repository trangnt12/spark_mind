"""Báo cáo số liệu, mục cuối: những chỗ chưa chắc hoặc cần Trang xác nhận. CHỈ ĐỌC."""
from datetime import date, datetime

from . import report_huong1
from .report_chung import lech_gio_started_at
from .report_co_mau import id_da_cham_thu, id_du_dieu_kien

NGAY_MO_THU = date(2026, 12, 3)        # lịch mở thu thật, docs/decisions.md mục 29/11
# Giờ Việt Nam Render lên chữ đồng ý mới (docs/decisions.md, mục "Đổi nhãn pilot sang that"). Trước mốc B là bản A.
LEN_BAN_B = datetime(2026, 11, 26, 23, 16)
LEN_BAN_C = datetime(2026, 11, 28, 21, 11)


def _gio(db) -> str:
    lech = lech_gio_started_at(db)
    chu = ", ".join(f"lệch {k} giờ: {v} người" for k, v in sorted(lech.items())) or "không có dữ liệu"
    return (f"**Múi giờ.** So `started_at` với giờ UTC trong `_id`: {chu}. Lệch 0 nghĩa là lưu theo UTC, báo cáo cộng 7 giờ. "
            "Nếu có người lệch khác 0 thì ngày của người đó có thể sai.")


def _cham_thu(db) -> str:
    thu, du = id_da_cham_thu(db), id_du_dieu_kien(db)
    return (f"**{len(thu)} người đã chấm thử bị loại khỏi mẫu chấm thật** ({len(thu & du)} người trong số đó đủ điều kiện). "
            "`rating_sample.py` nhận ra họ qua các mục nhãn pilot trong `rating_items`: nếu đợt chấm thử bị xóa thì không còn loại được.")


def _truoc_ngay_mo(nguoi: list) -> str:
    som = [n for n in nguoi if n["source"] == "volunteer" and n["bat_dau"].date() < NGAY_MO_THU]
    v1 = sum(n["v"] == "v1" for n in som)
    return (f"**{len(som)} người volunteer bắt đầu TRƯỚC ngày mở thu {NGAY_MO_THU:%d/%m} ({v1} người consent v1)**, đang mang nhãn that. "
            "Trang xác nhận họ là người thật và được tính vào mẫu. Người v1 không được AI chấm và không nằm trong dữ liệu công bố.")


def _pilot(nguoi: list) -> list:
    """Giờ bắt đầu (giờ VN) của nhóm pilot: source hired_team, bắt đầu trước ngày mở thu thật."""
    return [n["bat_dau"] for n in nguoi if n["source"] == "hired_team" and n["bat_dau"] and n["bat_dau"].date() < NGAY_MO_THU]


def _ngay_pilot(nguoi: list) -> str:
    gio = _pilot(nguoi)
    if not gio:
        return f"**Pilot.** Không có người source hired_team bắt đầu trước {NGAY_MO_THU:%d/%m}."
    return (f"**Pilot bắt đầu ngày {min(gio):%d/%m}** (người cuối bắt đầu {max(gio):%d/%m}; {len(gio)} người hired_team, "
            "tính theo `started_at`, giờ Việt Nam).")


def _dong_y_pilot(nguoi: list) -> str:
    """Số người pilot theo bản chữ đồng ý đã thấy, suy từ giờ bắt đầu so với giờ Render lên bản mới."""
    gio = _pilot(nguoi)
    a, c = sum(g < LEN_BAN_B for g in gio), sum(g >= LEN_BAN_C for g in gio)
    return (f"**Văn bản đồng ý của pilot:** bản A: {a} người, bản B: {len(gio) - a - c} người, bản C: {c} người "
            f"(bản B lên Render {LEN_BAN_B:%d/%m %H:%M}, bản C {LEN_BAN_C:%d/%m %H:%M}). Mô tả từng bản và phần v2 thêm: "
            "docs/decisions.md; phải ghi trong báo cáo nếu gộp.")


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
            "**Mục 8** coi A4 = 3 (đã từng dùng) là KHÔNG dùng AI, đúng như luật `dung_ai` của hướng 1. Trang xác nhận có muốn vậy cho hướng 2."]


def muc_cuoi(db, nguoi: list) -> str:
    ds = [_cham_thu(db), _truoc_ngay_mo(nguoi), _huong1(db), _ngay_pilot(nguoi), _dong_y_pilot(nguoi), _gio(db), *_co_dinh()]
    return "## Chỗ chưa chắc, cần Trang xác nhận\n\n" + "".join(f"{i}. {c}\n" for i, c in enumerate(ds, 1))
