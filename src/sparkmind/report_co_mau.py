"""Báo cáo số liệu, mục 4 và 5: cờ chất lượng và mẫu chấm. CHỈ ĐỌC."""
from . import ai_scores_store, config, flags, flags_store, rating_sample
from .report_chung import bang, dem, theo_phien_ban


def _nhom(ds: list) -> list:
    """[(tên cột, người)] theo từng cặp source x consent đang có, thêm cột Tổng."""
    cap = sorted({(n["source"], n["v"]) for n in ds})
    return [(f"{s} {v}", [n for n in ds if (n["source"], n["v"]) == (s, v)]) for s, v in cap] + [("Tổng", ds)]


def _bang_nhom(ds: list, ten_cot: str, dong: list) -> str:
    """dong = [(tên dòng, điều kiện)] -> bảng đếm theo source x consent."""
    nhom = _nhom(ds)
    return bang([ten_cot, *(t for t, _ in nhom)], [[ten, *(dem(x, dk) for _, x in nhom)] for ten, dk in dong])


def _ma(n: dict) -> set:
    return {flags.ma_co(c) for c in n["flags"]}


def _chi_tham_khao(n: dict) -> bool:
    return bool(n["flags"]) and _ma(n) <= set(config.CO_THAM_KHAO)


def _dong_flag_count() -> list:
    return [("flag_count = 0", lambda n: n["flag_count"] == 0),
            ("flag_count = 1", lambda n: n["flag_count"] == 1),
            ("flag_count >= 2", lambda n: (n["flag_count"] or 0) >= 2),
            ("Chưa có flag_count", lambda n: n["flag_count"] is None),
            ("Không có cờ nào (kể cả tham khảo)", lambda n: not n["flags"]),
            ("CHỈ dính cờ tham khảo", _chi_tham_khao),
            ("Tổng số người", lambda n: True),
            ("- trong đó hoàn thành", lambda n: n["xong"]),
            ("- hoàn thành và flag_count = 0", lambda n: n["xong"] and n["flag_count"] == 0)]


def _dong_loai_co(ds: list) -> list:
    loai = sorted({m for n in ds for m in _ma(n)})
    chi_tiet = [c for c in flags.tat_ca_co_co_the() if any(c in n["flags"] for n in ds)]
    ra = [(m + (" (tham khảo)" if m in config.CO_THAM_KHAO else ""), lambda n, m=m: m in _ma(n)) for m in loai]
    return ra + [(f"- chi tiết {c}", lambda n, c=c: c in n["flags"]) for c in chi_tiet]


def so_co_lech(db, ds: list) -> int:
    """Số người có cờ đang lưu khác cờ tính lại theo luật hiện tại (chỉ tính trong bộ nhớ, không ghi)."""
    return dem(ds, lambda n: flags_store.tinh_cho_nguoi(db, n["id"]) != n["flags"])


def muc_4(db, ds: list) -> str:
    tham_khao = [(f"- chỉ tham khảo, có {m}", lambda n, m=m: _chi_tham_khao(n) and m in _ma(n)) for m in config.CO_THAM_KHAO]
    return ("## 4. Cờ chất lượng (đọc từ participants.flags đã lưu)\n\n"
            + _bang_nhom(ds, "Số cờ tính (flag_count)", _dong_flag_count() + tham_khao)
            + "\nSố người theo loại cờ (một người có thể dính nhiều loại):\n\n"
            + _bang_nhom(ds, "Loại cờ", _dong_loai_co(ds))
            + f"\nKiểm tra: số người có cờ lưu khác cờ tính lại theo luật hiện tại: **{so_co_lech(db, ds)}**.\n")


def id_du_dieu_kien(db) -> set:
    """Người đủ điều kiện vào mẫu chấm, đúng hàm của rating_sample.py."""
    return {u["pid"] for u in rating_sample._ung_vien(db, config.NHAN_MAC_DINH)}


def id_da_cham_thu(db) -> set:
    """Người có bài trong đợt chấm nhãn pilot."""
    return rating_sample.nguoi_da_cham_thu(db)


def _dong_ai(mau: set) -> list:
    """Các dòng về người AI chấm được (v2 hoặc v1 đã xác nhận lại) và người rút được vào mẫu chấm tay."""
    return [("**AI chấm được (v2, hoặc v1 đã xác nhận lại) và hoàn thành**", lambda n: n["xong"] and n["ai"]),
            ("- trong đó là v1 đã xác nhận lại", lambda n: n["xong"] and n["ai"] and n["v"] == "v1"),
            ("- trong đó vào được mẫu chấm tay", lambda n: n["xong"] and n["id"] in mau),
            ("**Vào được mẫu chấm tay (đủ bài làm, AI chấm được, không chấm thử)**", lambda n: n["id"] in mau)]


def muc_5(db, ds: list) -> str:
    du, thu = id_du_dieu_kien(db), id_da_cham_thu(db)
    dong = [("Đủ điều kiện (game 1 có >= 1 ý hợp lệ và đủ hai ô game 3)", lambda n: n["id"] in du),
            ("- trong đó có completed_at", lambda n: n["id"] in du and n["xong"]),
            ("- trong đó flag_count = 0", lambda n: n["id"] in du and n["flag_count"] == 0),
            (f"Người đã chấm thử (có trong đợt nhãn pilot): {len(thu)}", lambda n: n["id"] in thu),
            ("- trong đó đang đủ điều kiện", lambda n: n["id"] in thu and n["id"] in du),
            ("**Đủ điều kiện SAU khi loại người đã chấm thử**", lambda n: n["id"] in du - thu),
            ("Hoàn thành nhưng KHÔNG đủ điều kiện", lambda n: n["xong"] and n["id"] not in du),
            *_dong_ai(rating_sample.nguoi_vao_mau_that(db))]
    cu = ai_scores_store.dem_ai_scores_theo_consent(db)
    chu = ", ".join(f"{k}: {v}" for k, v in sorted(cu.items())) or "không có"
    return ("## 5. Mẫu chấm tay và mẫu AI chấm\n\n"
            + bang(["Nhóm", "v1", "v2", "Tổng"], [[t, *theo_phien_ban(ds, dk)] for t, dk in dong])
            + f"\nĐã có trong `ai_scores` (số MỤC, theo consent của người làm bài; đây là đợt pilot): {chu}.\n")
