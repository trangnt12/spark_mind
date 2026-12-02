"""Chấm theo BÀI: mỗi bài là toàn bộ phần làm của một người chơi (ẩn danh), gồm Phần 1 (các ý game 1) rồi Phần 2 (hai ô game 3).

Chỉ trả cho người chấm: mã bài (B-0001), mã mục, nội dung, và điểm của CHÍNH người này. Không participant_id, nhãn, seed, điểm người kia.
Điểm vẫn lưu theo từng mục (rating_store). Đợt rút kiểu cũ (mục không có bai_ma) bị bỏ qua hoàn toàn.
Trạng thái bài: "xong" khi MỌI mục đã chấm đủ; "dang_do" khi đã lưu gì đó nhưng chưa đủ; "chua" khi chưa lưu gì.
"""
from . import rating_content as nd
from . import rating_store as rs
from .research_store import LoiNghiepVu

TT_XONG, TT_DANG_DO, TT_CHUA = "xong", "dang_do", "chua"
RONG = {"bai": [], "tong": 0, TT_XONG: 0, TT_DANG_DO: 0, TT_CHUA: 0, "tb_giay": None, "con_lai_giay": None, "tiep_ma": None, "dot": []}   # chưa được giao bài nào


def _trang_thai(muc: list, diem: dict) -> str:
    if muc and all(diem.get(m["item_code"], {}).get("hoan_tat") for m in muc):
        return TT_XONG
    return TT_DANG_DO if any(m["item_code"] in diem for m in muc) else TT_CHUA


def _gom(db, username: str) -> tuple:
    """Trả (đợt, danh sách bài theo thứ tự: đợt rồi thu_tu_bai, điểm của người này theo mã mục). Mỗi bài: {bai_ma, dot, muc: [...]}."""
    dot = rs.dot_cua_nguoi_cham(db, username)
    muc = list(db[rs.COL_MUC].find({"rating_batch": {"$in": [d["name"] for d in dot]}, "bai_ma": {"$exists": True}},
                                   {"item_code": 1, "game": 1, "rating_batch": 1, "bai_ma": 1}).sort([("rating_batch", 1), ("thu_tu_bai", 1), ("thu_tu", 1)]))
    diem = {r["item_code"]: r for r in db[rs.COL_DIEM].find({"rater": username, "item_code": {"$in": [m["item_code"] for m in muc]}})}
    bai = {}
    for m in muc:
        bai.setdefault(m["bai_ma"], {"bai_ma": m["bai_ma"], "dot": m["rating_batch"], "muc": []})["muc"].append(m)
    ds = list(bai.values())
    return [d for d in dot if any(b["dot"] == d["name"] for b in ds)], ds, diem


gom_bai = _gom   # tên công khai cho các module thống kê chỉ đọc (rater_thong_ke)


def _tom_tat_bai(b: dict, diem: dict, vi_tri: int) -> dict:
    """Một dòng trong danh sách bài (không có nội dung)."""
    muc = b["muc"]
    return {"bai_ma": b["bai_ma"], "dot": b["dot"], "vi_tri": vi_tri, "so_y1": sum(1 for m in muc if m["game"] == 1), "so_bai2": sum(1 for m in muc if m["game"] == 3),
            "tong_muc": len(muc), "so_cham": sum(1 for m in muc if diem.get(m["item_code"], {}).get("hoan_tat")), "trang_thai": _trang_thai(muc, diem)}


def _giay_cua_bai(b: dict, diem: dict) -> int:
    return sum(diem.get(m["item_code"], {}).get("thoi_gian_cham_giay", 0) for m in b["muc"])


def tiep_theo_chua_xong(ds: list, sau_ma: str | None = None) -> str | None:
    """Mã bài chưa xong kế tiếp sau `sau_ma` (rồi vòng lại từ đầu, bỏ chính nó); None nếu mọi bài đã xong. ds: các dòng tóm tắt theo thứ tự."""
    vi_tri = next((i for i, b in enumerate(ds) if b["bai_ma"] == sau_ma), -1)
    for b in ds[vi_tri + 1:] + ds[:max(vi_tri, 0)]:
        if b["trang_thai"] != TT_XONG and b["bai_ma"] != sau_ma:
            return b["bai_ma"]
    return None


def danh_sach_bai(db, username: str) -> dict:
    """Danh sách bài của người này kèm tiến độ và thống kê cá nhân (thời gian trung bình mỗi bài, ước tính còn lại)."""
    dot, bai, diem = _gom(db, username)
    ds = [_tom_tat_bai(b, diem, i + 1) for i, b in enumerate(bai)]
    dem = {t: sum(1 for b in ds if b["trang_thai"] == t) for t in (TT_XONG, TT_DANG_DO, TT_CHUA)}
    giay = [_giay_cua_bai(b, diem) for b, d in zip(bai, ds) if d["trang_thai"] == TT_XONG]
    tb = round(sum(giay) / len(giay)) if giay else None
    con = dem[TT_DANG_DO] + dem[TT_CHUA]
    return {"bai": ds, "tong": len(ds), **dem, "tb_giay": tb, "con_lai_giay": None if tb is None else tb * con,
            "tiep_ma": next((b["bai_ma"] for b in ds if b["trang_thai"] != TT_XONG), None),
            "dot": [{"name": d["name"], "locked": bool(d.get("locked"))} for d in dot]}


def _bai_hoac_404(db, username: str, bai_ma: str) -> tuple:
    """Trả (đợt, bài, các dòng tóm tắt, điểm). Bài không có hoặc không được giao: cùng một lỗi 404 (không đoán được qua mã)."""
    dot, bai, diem = _gom(db, username)
    ds = [_tom_tat_bai(b, diem, i + 1) for i, b in enumerate(bai)]
    vt = next((i for i, b in enumerate(bai) if b["bai_ma"] == bai_ma), None)
    if vt is None:
        raise LoiNghiepVu(404, "bai_khong_co")
    return next(d for d in dot if d["name"] == bai[vt]["dot"]), vt, bai, ds, diem


def _muc_day_du(db, bai: dict, diem: dict) -> list:
    """Nội dung từng mục của bài (danh sách trắng) kèm điểm của CHÍNH người này."""
    goc = {m["item_code"]: m for m in db[rs.COL_MUC].find({"item_code": {"$in": [m["item_code"] for m in bai["muc"]]}})}
    kq = []
    for m in bai["muc"]:
        r = diem.get(m["item_code"])
        cua_toi = {"diem": r["diem"], "ghi_chu": r.get("ghi_chu", ""), "group_note": r.get("group_note", ""), "hoan_tat": r["hoan_tat"]} if r else None
        kq.append({**rs.muc_cho_nguoi_cham(goc[m["item_code"]]), "rating": cua_toi})
    return kq


def lay_bai(db, username: str, bai_ma: str) -> dict:
    """Nội dung một bài để chấm: các mục (Phần 1 rồi Phần 2), điểm của chính người này, vị trí và bài trước/sau."""
    dot, vt, bai, ds, diem = _bai_hoac_404(db, username, bai_ma)
    return {"bai_ma": bai_ma, "vi_tri": vt + 1, "tong_bai": len(bai), "locked": bool(dot.get("locked")), "trang_thai": ds[vt]["trang_thai"],
            "truoc_ma": ds[vt - 1]["bai_ma"] if vt > 0 else None, "sau_ma": ds[vt + 1]["bai_ma"] if vt + 1 < len(ds) else None,
            "muc": _muc_day_du(db, bai[vt], diem)}


def _kiem_muc_gui(bai: dict, muc_gui: list) -> dict:
    """Mọi mục gửi lên phải thuộc bài, không trùng, điểm hợp lệ. Trả {item_code: (game, điểm sạch...)}; sai thì ném lỗi TRƯỚC khi ghi gì."""
    game = {m["item_code"]: m["game"] for m in bai["muc"]}
    thay = {}
    for m in muc_gui:
        ma = m.get("item_code")
        if ma not in game:
            raise LoiNghiepVu(404, "muc_khong_co")
        if ma in thay:
            raise LoiNghiepVu(422, "diem_khong_hop_le")
        try:
            nd.kiem_tra_muc(game[ma], m.get("diem"), m.get("group_note", ""))
        except ValueError as e:   # điểm sai, hoặc nhóm H thiếu / quá dài lý do
            raise LoiNghiepVu(422, e.args[0] if e.args and e.args[0] in nd.MA_LOI_MUC else "diem_khong_hop_le")
        thay[ma] = m
    return thay


def luu_bai(db, username: str, bai_ma: str, muc_gui: list) -> dict:
    """Lưu điểm các mục (đã đổi) của một bài. Hoặc ghi hết, hoặc không ghi gì nếu có mục sai. Đợt khóa thì 423.
    Trả trạng thái bài SAU khi lưu, số mục đã chấm đủ và mã bài chưa xong kế tiếp (None = mọi bài đã xong)."""
    dot, vt, bai, _, _ = _bai_hoac_404(db, username, bai_ma)
    if dot.get("locked"):
        raise LoiNghiepVu(423, "dot_da_khoa")
    thay = _kiem_muc_gui(bai[vt], muc_gui)
    for ma, m in thay.items():
        rs.luu_diem(db, username, ma, m.get("diem"), m.get("ghi_chu", ""), m.get("thoi_gian_cham_giay"), m.get("group_note", ""))
    _, _, _, ds, _ = _bai_hoac_404(db, username, bai_ma)
    return {"ok": True, "trang_thai": ds[vt]["trang_thai"], "so_cham": ds[vt]["so_cham"], "tong_muc": ds[vt]["tong_muc"], "tiep_ma": tiep_theo_chua_xong(ds, bai_ma)}
