"""Luật gắn cờ chống gian lận cho hướng 2 (web). Chỉ tính toán thuần túy, không đọc/ghi database.

CHỈ GẮN CỜ: không xóa dữ liệu, không báo cho người chơi. Mọi ngưỡng nằm ở config.py (CO_*).
Mỗi cờ là một chuỗi "mã:bước", ví dụ "lam_qua_nhanh:form_b". Các mã cờ:
  lam_qua_nhanh : nhiều câu trả lời quá nhanh, hoặc cả bước làm xong quá sớm
  mot_dap_an    : chọn cùng một mức cho mọi câu Likert của khối
  bi_gian_doan  : có khoảng nghỉ dài hoặc ẩn tab lâu (CHỈ THAM KHẢO, không tính vào flag_count)
  game2_chon_het_hoac_khong : (chỉ game 2) chọn tất cả các ý hoặc không chọn ý nào; KHÔNG dùng điểm đúng/sai (CHỈ THAM KHẢO, không tính vào flag_count)
  nop_tre       : (chỉ game 1) bài có dấu nop_tre (bài cũ: over_time), tức nộp quá giờ hơn 15 giây (CHỈ THAM KHẢO, không tính vào flag_count)
  game1_trong   : (chỉ game 1) bài đã nộp có 0 ý; chỉ xảy ra với bài nộp trước khi bắt buộc ít nhất 1 ý (CHỈ THAM KHẢO)
  copy_ai_goc   : (chỉ game 3) bài giữ >= 80% từ của câu gốc AI và có < 40% từ mới (config.CO_COPY_*)
Dữ liệu thời gian do trình duyệt gửi nên có thể bị giả: chỉ dùng để gắn cờ, không để loại người chơi.
"""
import re

from . import config

BUOC = ("form_b", "khoi_c", "game1", "game2", "game3")   # thứ tự cố định để kết quả luôn giống nhau mỗi lần tính


def ma_co(co: str) -> str:
    """"lam_qua_nhanh:form_b" -> "lam_qua_nhanh"."""
    return co.split(":", 1)[0]


def dem_co(cac_co: list) -> int:
    """flag_count: số cờ, KHÔNG tính cờ chỉ để tham khảo (config.CO_THAM_KHAO)."""
    return sum(1 for c in cac_co if ma_co(c) not in config.CO_THAM_KHAO)


def tat_ca_co_co_the() -> list:
    """Mọi chuỗi cờ có thể có (dùng cho bộ lọc và thống kê ở trang quản trị)."""
    return ([f"lam_qua_nhanh:{b}" for b in BUOC] + [f"mot_dap_an:{b}" for b in ("form_b", "khoi_c")]
            + [f"bi_gian_doan:{b}" for b in ("form_b", "khoi_c")] + ["game2_chon_het_hoac_khong:game2", "copy_ai_goc:game3", "nop_tre:game1", "game1_trong:game1"])


def _khoang(tg: dict | None) -> list:
    """Danh sách khoảng cách (mili giây) tới câu trước của từng câu đã đo."""
    return list(((tg or {}).get("khoang_ms") or {}).values())


def qua_nhanh_theo_cau(tg: dict | None) -> bool:
    """Tỉ lệ câu có khoảng cách dưới ngưỡng >= CO_TI_LE_CAU_NHANH. Ít câu đo được thì không xét."""
    khoang = _khoang(tg)
    if len(khoang) < config.CO_SO_CAU_TOI_THIEU:
        return False
    nhanh = sum(1 for k in khoang if k < config.CO_NGUONG_CAU_NHANH_MS)
    return nhanh / len(khoang) >= config.CO_TI_LE_CAU_NHANH


def qua_nhanh_tong(buoc: str, tong_giay: float | None) -> bool:
    """Tổng thời gian cả bước dưới ngưỡng riêng của bước. Không có số đo thì không xét."""
    return tong_giay is not None and tong_giay < config.CO_TONG_GIAY_TOI_THIEU[buoc]


def mot_dap_an(cac_muc: list | None) -> bool:
    """Trả lời đủ cả khối và chọn cùng một mức cho mọi câu."""
    if not cac_muc or any(m is None for m in cac_muc):
        return False
    return len(cac_muc) >= 2 and len(set(cac_muc)) == 1


def bi_gian_doan(tg: dict | None) -> bool:
    """Có khoảng cách (đã trừ thời gian ẩn tab) dài hơn ngưỡng, hoặc tổng thời gian ẩn tab dài hơn ngưỡng."""
    if not tg:
        return False
    dai = any(k > config.CO_KHOANG_GIAN_DOAN_MS for k in _khoang(tg))
    return dai or (tg.get("an_tab_ms") or 0) > config.CO_AN_TAB_GIAN_DOAN_MS


def co_cua_khoi(buoc: str, cac_muc: list | None, tg: dict | None, tong_giay: float | None) -> list:
    """Cờ của một khối Likert (form_b hoặc khoi_c). cac_muc = mức đã chọn của từng câu Likert; None nếu khối chưa làm/bỏ qua."""
    if cac_muc is None:
        return []
    co = []
    if qua_nhanh_theo_cau(tg) or qua_nhanh_tong(buoc, tong_giay):
        co.append(f"lam_qua_nhanh:{buoc}")
    if mot_dap_an(cac_muc):
        co.append(f"mot_dap_an:{buoc}")
    if bi_gian_doan(tg):
        co.append(f"bi_gian_doan:{buoc}")
    return co


def co_cua_game(buoc: str, tong_giay: float | None) -> list:
    """Cờ của một game đã nộp: chỉ xét tổng thời gian (do máy chủ đo)."""
    return [f"lam_qua_nhanh:{buoc}"] if qua_nhanh_tong(buoc, tong_giay) else []


def game2_chon_het_hoac_khong(da_chon: list | None, so_y: int | None) -> bool:
    """Chọn tất cả các ý hoặc không chọn ý nào (không xét đúng/sai). Không biết tổng số ý thì không xét."""
    if not so_y:
        return False
    so_chon = len(set(da_chon or []))
    return so_chon == 0 or so_chon == so_y


def tach_tu(chu: str) -> list:
    """Từ đã chuẩn hóa: chữ thường, bỏ dấu câu (giữ chữ có dấu tiếng Việt và số)."""
    return re.findall(r"\w+", (chu or "").lower())


def do_do_copy(bai: str, goc: str) -> tuple:
    """(ty_le_giu_tu_goc, ty_le_tu_moi). Giữ = tỉ lệ từ của câu gốc AI có trong bài; mới = tỉ lệ từ của bài KHÔNG có trong câu gốc.
    Thêm chữ cho đủ số từ làm tỉ lệ từ mới tăng nhưng không làm giảm tỉ lệ giữ từ gốc. Rỗng thì (0, 0)."""
    tu_bai, tu_goc = tach_tu(bai), tach_tu(goc)
    if not tu_bai or not tu_goc:
        return 0.0, 0.0
    giu = sum(1 for t in tu_goc if t in set(tu_bai)) / len(tu_goc)
    moi = sum(1 for t in tu_bai if t not in set(tu_goc)) / len(tu_bai)
    return giu, moi


def la_copy_ai_goc(bai: str, goc: str) -> bool:
    """Giữ nhiều từ gốc VÀ ít từ mới (hai ngưỡng ở config.py)."""
    giu, moi = do_do_copy(bai, goc)
    return giu >= config.CO_COPY_GIU_TU_GOC and moi < config.CO_COPY_TU_MOI_TOI_DA


def co_cua_game3(cac_muc: list, ai_goc: dict | None, tong_giay: float | None = None) -> list:
    """Cờ game 3. cac_muc = các tình huống đã nộp (answer.tinh_huong); ai_goc = {id tình huống: câu trả lời gốc của AI};
    tong_giay = thời gian cả game do server tính (duration_sec).
    lam_qua_nhanh: BẤT KỲ ô nào dùng dưới ngưỡng giây (thoi_gian_lam, trình duyệt đo theo từng ô), HOẶC cả game dưới ngưỡng tổng.
    copy_ai_goc: BẤT KỲ tình huống nào giống quá ngưỡng. Chỉ gắn cờ."""
    co = []
    nhanh_o = any(m.get("thoi_gian_lam") is not None and m["thoi_gian_lam"] < config.CO_TONG_GIAY_TOI_THIEU["game3"] for m in cac_muc)
    if nhanh_o or (tong_giay is not None and tong_giay < config.CO_GAME3_TONG_GIAY_TOI_THIEU):
        co.append("lam_qua_nhanh:game3")
    if ai_goc and any(la_copy_ai_goc(m.get("noi_dung"), ai_goc.get(m.get("tinh_huong_id"))) for m in cac_muc):
        co.append("copy_ai_goc:game3")
    return co


def co_tham_khao_game1(bai: dict) -> list:
    """Hai cờ tham khảo của game 1. Bài cũ chưa có dấu nop_tre thì xét over_time (cùng ngưỡng trễ hơn 15 giây).
    Chỉ ĐỌC bản ghi bài làm, không sửa."""
    co = ["nop_tre:game1"] if bai.get("nop_tre") or bai.get("over_time") else []
    if (bai.get("answer") or {}).get("n_ideas") == 0:
        co.append("game1_trong:game1")
    return co


def tinh_co(hanh_vi: dict | None, tu_danh_gia: dict | None, game: dict, ai_goc: dict | None = None, so_y_game2: int | None = None) -> list:
    """Toàn bộ cờ của một người từ dữ liệu đã lưu. `game` = {1: bản ghi game 1 đã nộp, 2: ..., 3: ...} (chỉ game đã nộp).
    `ai_goc` = {id tình huống game 3: câu gốc của AI}; không truyền thì bỏ qua cờ copy_ai_goc.
    `so_y_game2` = tổng số ý của game 2 (từ content); không truyền thì bỏ qua cờ game2_chon_het_hoac_khong.

    Thuần túy và có thứ tự cố định nên tính lại bao nhiêu lần cũng ra cùng kết quả (idempotent).
    """
    co = []
    if hanh_vi:
        co += co_cua_khoi("form_b", _muc_b4(hanh_vi), hanh_vi.get("thoi_gian_cau"), hanh_vi.get("duration_sec"))
    if tu_danh_gia:
        tg = tu_danh_gia.get("thoi_gian_cau")
        tong = (tg or {}).get("tong_ms")
        co += co_cua_khoi("khoi_c", [tu_danh_gia.get(f"c{i}") for i in range(1, 6)], tg, None if tong is None else tong / 1000)
    for so in (1, 2):
        if so in game:
            co += co_cua_game(f"game{so}", game[so].get("duration_sec"))
    if 1 in game:
        co += co_tham_khao_game1(game[1])
    if 2 in game and game2_chon_het_hoac_khong((game[2].get("answer") or {}).get("selected_ids"), so_y_game2):
        co.append("game2_chon_het_hoac_khong:game2")
    if 3 in game:
        co += co_cua_game3((game[3].get("answer") or {}).get("tinh_huong") or [], ai_goc, game[3].get("duration_sec"))
    return co


def _muc_b4(hanh_vi: dict) -> list | None:
    """Bảy mức B4.1..B4.7; None nếu người này chọn "Chưa bao giờ sử dụng" (A4 = 4, bỏ qua phần B)."""
    muc = [hanh_vi.get(f"b4_{i}") for i in range(1, 8)]
    return None if all(m is None for m in muc) else muc
