"""So điểm AI (ai_scores) với điểm người chấm (ratings). CHỈ ĐỌC. Dùng cho scripts/ai_vs_human.py (chỉnh prompt, không phải số báo cáo).

Hàm kappa, tỷ lệ đồng ý, bảng nhầm lẫn dùng lại từ rating_agreement.py. "Đồng thuận của hai người" = chỉ những mục (game 3: từng tiêu chí)
mà CẢ HAI người chấm cùng chọn đúng một giá trị; game 3 bỏ cặp có X ở tiêu chí đó, giống rating_agreement.
"""
from scipy.stats import spearmanr

from . import config, rating_content as nd, rating_agreement as ra
from .ai_scores_store import COL_AI
from .rating_store import COL_DIEM, COL_DOT, COL_MUC

X = nd.X
DONG_THUAN = "dong_thuan_2_nguoi"


def doc_dong(db, ten_dot: str, model: str, prompt_version: str) -> tuple:
    """(danh sách người chấm của đợt, các dòng [{item_code, game, noi_dung, thu_tu, ai, nguoi: {tên: điểm}}] chỉ gồm mục có điểm AI ok)."""
    dot = db[COL_DOT].find_one({"name": ten_dot}) or {}
    ai = {d["item_code"]: d for d in db[COL_AI].find({"model": model, "prompt_version": prompt_version, "status": "ok"})}
    nguoi, ly_do = {}, {}
    for r in db[COL_DIEM].find({"rating_batch": ten_dot, "hoan_tat": True}):
        nguoi.setdefault(r["item_code"], {})[r["rater"]] = r["diem"]
        ly_do.setdefault(r["item_code"], {})[r["rater"]] = r.get("group_note", "")   # lý do chọn H (bản cũ chưa có thì "")
    raters = dot.get("raters") or sorted({t for d in nguoi.values() for t in d})   # đợt có danh sách người chấm thì chỉ lấy họ (loại người chấm thử giao diện)
    dong = []
    for m in db[COL_MUC].find({"rating_batch": ten_dot, "item_code": {"$in": list(ai)}}).sort("thu_tu", 1):
        dong.append({"item_code": m["item_code"], "game": m["game"], "noi_dung": m["noi_dung"], "ai": ai[m["item_code"]],
                     "nguoi": {t: d for t, d in nguoi.get(m["item_code"], {}).items() if t in raters},
                     "ly_do_h": {t: n for t, n in ly_do.get(m["item_code"], {}).items() if t in raters}})
    return raters, dong


def _cap_g1(dong: list, nhan: str) -> list:
    """[(điểm AI, điểm người)] game 1. nhan = tên người chấm hoặc DONG_THUAN."""
    kq = []
    for d in (x for x in dong if x["game"] == 1):
        h = _diem_nhan(d["nguoi"], nhan, "nhom")
        if h is not None:
            kq.append((d["ai"]["scores"]["nhom"], h))
    return kq


def _diem_nhan(nguoi: dict, nhan: str, truong: str):
    """Điểm của một người; hoặc điểm chung nếu cả hai người cùng chọn (DONG_THUAN); None nếu không có."""
    if nhan != DONG_THUAN:
        return nguoi[nhan][truong] if nhan in nguoi and truong in nguoi[nhan] else None
    v = {d[truong] for d in nguoi.values() if truong in d}
    return v.pop() if len(nguoi) >= 2 and len(v) == 1 else None


def _cap_g3(dong: list, nhan: str, tc: str) -> list:
    kq = []
    for d in (x for x in dong if x["game"] == 3):
        h, a = _diem_nhan(d["nguoi"], nhan, tc), d["ai"]["scores"][tc]
        if h is not None and X not in (h, a):
            kq.append((a, h))
    return kq


def _spearman(cap: list):
    a, h = [c[0] for c in cap], [c[1] for c in cap]
    if len(cap) < 3 or len(set(a)) < 2 or len(set(h)) < 2:
        return None
    return float(spearmanr(a, h)[0])


def _thong_ke_g1(cap: list) -> dict:
    nhan = nd.ma_nhom_game1()
    return {"so_muc": len(cap), "dong_y_tho": ra.ti_le_dong_y(cap), "kappa": ra.kappa(cap, nhan), "nhan": nhan, "bang_nham": ra.ma_tran_cheo(cap, nhan)}


def _thong_ke_g3(cap: list) -> dict:
    thang = nd.thang_diem_game3()
    return {"so_muc": len(cap), "dong_y_tho": ra.ti_le_dong_y(cap), "kappa_trong_so": ra.kappa(cap, thang, "quadratic"), "spearman": _spearman(cap)}


def so_sanh(dong: list, raters: list) -> dict:
    """{'g1': {nhãn: thống kê}, 'g3': {tiêu chí: {nhãn: thống kê}}}; nhãn = từng người chấm và DONG_THUAN. Hàng thứ nhất của bảng nhầm lẫn là AI, cột là người."""
    nhans = list(raters) + [DONG_THUAN]
    return {"g1": {n: _thong_ke_g1(_cap_g1(dong, n)) for n in nhans},
            "g3": {tc: {n: _thong_ke_g3(_cap_g3(dong, n, tc)) for n in nhans} for tc in nd.ma_tieu_chi_game3()}}


def _lech_g3(ai: dict, h: dict) -> bool:
    for tc in nd.ma_tieu_chi_game3():
        if tc in h and ((ai[tc] == X) != (h[tc] == X) or (X not in (ai[tc], h[tc]) and abs(ai[tc] - h[tc]) >= config.RATING_NGUONG_LECH_GAME3)):
            return True
    return False


def muc_lech(dong: list) -> list:
    """Mục AI lệch khỏi ÍT NHẤT MỘT người chấm (game 1: khác nhóm; game 3: lệch từ RATING_NGUONG_LECH_GAME3 điểm ở một tiêu chí, hoặc một bên X)."""
    kq = []
    for d in dong:
        s = d["ai"]["scores"]
        lech = any((h.get("nhom") not in (None, s["nhom"])) if d["game"] == 1 else _lech_g3(s, h) for h in d["nguoi"].values())
        if lech:
            kq.append(d)
    return kq


def _rut_gon(nd_muc: dict, dai: int = 80) -> str:
    chu = " | ".join(str(v) for v in nd_muc.values())
    return chu if len(chu) <= dai else chu[:dai - 1] + "…"


def dong_csv(dong: list, raters: list) -> list:
    """Bảng chi tiết cho CSV: mỗi mục một dòng, điểm AI, điểm từng người, đồng thuận hai người, cờ lệch, ghi chú AI."""
    lech = {d["item_code"] for d in muc_lech(dong)}
    kq = []
    for d in dong:
        tr = ["nhom"] if d["game"] == 1 else nd.ma_tieu_chi_game3()
        r = {"item_code": d["item_code"], "game": d["game"], "noi_dung": _rut_gon(d["noi_dung"], 200), "lech": int(d["item_code"] in lech)}
        for t in tr:
            r[f"ai_{t}"] = d["ai"]["scores"][t]
            for n in list(raters) + [DONG_THUAN]:
                r[f"{n}_{t}"] = _diem_nhan(d["nguoi"], n, t)
        r["ai_note"] = d["ai"].get("note")
        for n in raters:   # cột MỚI ở cuối (không đổi cột cũ): lý do người chấm chọn H, chỉ có ở game 1
            la_h = d["game"] == 1 and d["nguoi"].get(n, {}).get("nhom") == nd.huong_dan()["game1"]["ly_do_h"]["ma_nhom"]
            r[f"{n}_ly_do_h"] = (d.get("ly_do_h", {}).get(n) or None) if la_h else None
        kq.append(r)
    return kq
