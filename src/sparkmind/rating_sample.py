"""Rút mẫu để chấm THEO NGƯỜI: mỗi "bài" là toàn bộ phần làm của MỘT người chơi (ẩn danh), gồm Phần 1 (các ý game 1) và Phần 2 (hai ô game 3).

Dùng chung cho nút trong trang quản trị và scripts/make_rating_sample.py. Cùng seed + cùng dữ liệu = cùng mẫu, cùng thứ tự bài.
Lần rút đầu của một đợt: trộn TOÀN BỘ người đủ điều kiện một lần theo seed rồi lấy N người đầu. Đợt (rating_batches) lưu seed,
danh sách thứ tự đầy đủ (thu_tu_rut), vị trí đã dùng (vi_tri) và người đang trong mẫu (trong_mau). Người đứng sau là dự bị.
Rút bổ sung và thay người (rating_replace.py) lấy tiếp trong đúng danh sách đó: người nộp bài sau lúc rút không vào được đợt.
Mỗi mục vẫn là một dòng rating_items (ghi ở rating_write.py). Mẫu thật phải chừa ít nhất 1 người dự bị.
Mẫu thật (nhãn that) mặc định LOẠI người đã chấm thử (họ là bộ chỉnh prompt AI, xem nguoi_da_cham_thu).
Người đã đánh dấu loai_khoi_mau (scripts/mark_excluded.py) không bao giờ được rút hay dùng để thay.
Mẫu thật CHỈ lấy người AI cũng chấm được (consent v2, hoặc v1 đã xác nhận lại v2) để mọi bài chấm tay đều có điểm AI; không có cách bỏ qua.
"""
import json
import random

from . import config, consent, game3_store, score_game1
from .audit import write_audit
from .rating_batch_admin import kiem_nguoi_cham
from .rating_store import COL_DOT, COL_MUC, MAU_TEN_DOT, dot_kieu_cu, lay_dot
from .rating_write import ghi_bai
from .research_store import COL_NGUOI, LoiNghiepVu
from .thoi_gian import utc_now


def _bo_loc_nhan(nhan: str) -> dict:
    """Nhãn "that" khớp cả bản ghi thiếu nhãn (coi như that), giống mọi nơi khác."""
    return {"$or": [{"data_label": nhan}, {"data_label": None}]} if nhan == config.NHAN_MAC_DINH else {"data_label": nhan}


def _la_so(x, thap: int, cao: int) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and thap <= x <= cao


def _kiem_tham_so(nhan, ten_dot, n_nguoi, toi_da_y1, seed) -> None:
    if nhan not in config.NHAN_HOP_LE:
        raise LoiNghiepVu(422, "nhan_khong_hop_le")
    if not MAU_TEN_DOT.match(ten_dot or ""):
        raise LoiNghiepVu(422, "ten_dot_khong_hop_le")
    if not _la_so(n_nguoi, 1, 5000) or not _la_so(seed, 0, 5000) or not (toi_da_y1 is None or _la_so(toi_da_y1, 1, 500)):
        raise LoiNghiepVu(422, "tham_so_khong_hop_le")


def _ten_do_vat() -> dict:
    with open(config.ROOT / "content" / "games" / "game1.json", encoding="utf-8") as f:
        return {d["id"]: d["ten"] for d in json.load(f)["do_vat"]}


def _y_hop_le_cua_bai(b: dict, ten: dict, nhieu_bai: bool) -> list:
    """Các ý hợp lệ của MỘT bài game 1: [(nguon_khoa 'y<số thứ tự>', prompt_id, nội dung)], theo thứ tự người chơi viết."""
    ten_do_vat = ten.get(b["prompt_id"], "")
    y = list(b.get("answer", {}).get("ideas", []))
    hop_le, da_lay, kq = set(score_game1.loc_y_hop_le(y, ten_do_vat)[0]), set(), []
    for i, chu in enumerate(y):
        if chu in hop_le and chu not in da_lay:   # ý đầu tiên của mỗi chữ hợp lệ (trùng đã bị bộ lọc loại)
            da_lay.add(chu)
            khoa = f"{b['prompt_id']}:y{i}" if nhieu_bai else f"y{i}"
            kq.append((khoa, b["prompt_id"], {"do_vat": ten.get(b["prompt_id"], b["prompt_id"]), "cong_dung": chu}))
    return kq


def _phan1_theo_nguoi(db, nhan: str) -> dict:
    """{participant_id: [ý hợp lệ]} của người đã nộp game 1."""
    ten, theo_nguoi = _ten_do_vat(), {}
    for b in db["game_responses"].find({"game": 1, "submitted_at": {"$ne": None}, **_bo_loc_nhan(nhan)}).sort("prompt_id", 1):
        theo_nguoi.setdefault(b["participant_id"], []).append(b)
    return {pid: [y for b in ds for y in _y_hop_le_cua_bai(b, ten, len(ds) > 1)] for pid, ds in theo_nguoi.items()}


def _phan2_theo_nguoi(db, nhan: str) -> dict:
    """{participant_id: [ô game 3 theo thứ tự đề]}; chỉ giữ người có ĐỦ các ô tình huống (g3_t1, g3_t2)."""
    th = [(t["id"], t) for t in game3_store.noi_dung_game3()["tinh_huong"]]
    kq = {}
    for b in db["game_responses"].find({"game": 3, "submitted_at": {"$ne": None}, **_bo_loc_nhan(nhan)}):
        tra_loi = {m["tinh_huong_id"]: m["noi_dung"] for m in b.get("answer", {}).get("tinh_huong", [])}
        if all(ma in tra_loi for ma, _ in th):
            kq[b["participant_id"]] = [(ma, ma, {"tinh_huong": t["tieu_de"], "ai_goc": t["ai_goc"], "y_tuong": tra_loi[ma]}) for ma, t in th]
    return kq


def _ung_vien(db, nhan: str) -> list:
    """Người chơi đủ điều kiện (đã nộp game 1 có ít nhất một ý hợp lệ VÀ game 3 đủ ô), sắp xếp cố định để cùng seed ra cùng mẫu."""
    p1, p2 = _phan1_theo_nguoi(db, nhan), _phan2_theo_nguoi(db, nhan)
    return sorted(({"pid": pid, "y1": p1[pid], "o3": p2[pid]} for pid in p1 if p1[pid] and pid in p2), key=lambda u: str(u["pid"]))


def _da_co(db, ten_dot: str) -> set:
    return set(db[COL_MUC].distinct("participant_id", {"rating_batch": ten_dot}))


def nguoi_da_cham_thu(db) -> set:
    """participant_id có mục trong một đợt chấm thử (rating_items nhãn pilot). Tính theo dữ liệu, không ghi cứng mã hay tên đợt.
    Đổi nhãn pilot -> that không đụng rating_items nên vẫn nhận ra họ; XÓA đợt chấm thử thì mất dấu."""
    return set(db[COL_MUC].distinct("participant_id", {"data_label": config.NHAN_CHAM_THU}))


def nguoi_ai_cham_duoc(db) -> set:
    """participant_id của người đã đồng ý bản có điều khoản AI (cùng luật với ai_score.py). Chỉ đọc 2 trường đồng ý."""
    ds = db[COL_NGUOI].find({}, {"consent_version": 1, "consent_reconfirmed": 1})
    return {p["_id"] for p in ds if consent.co_dieu_khoan_ai(p)}


def nguoi_bi_loai(db) -> set:
    """participant_id đã đánh dấu loai_khoi_mau (scripts/mark_excluded.py): không vào mẫu chấm tay, AI vẫn chấm."""
    return {p["_id"] for p in db[COL_NGUOI].find({"loai_khoi_mau": True}, {"_id": 1})}


def _ung_vien_rut(db, nhan: str, loai_cham_thu: bool) -> tuple:
    """(ứng viên được phép rút, số đếm). Chỉ mẫu nhãn that mới loại người đã chấm thử và người AI không được chấm."""
    tat_ca, that = _ung_vien(db, nhan), nhan == config.NHAN_MAC_DINH
    thu = nguoi_da_cham_thu(db) if loai_cham_thu and that else set()
    sau_thu = [u for u in tat_ca if u["pid"] not in thu]
    ai = nguoi_ai_cham_duoc(db) if that else None
    co_ai = [u for u in sau_thu if ai is None or u["pid"] in ai]
    bo = nguoi_bi_loai(db)
    con = [u for u in co_ai if u["pid"] not in bo]
    return con, {"du_dieu_kien_truoc_loai": len(tat_ca), "loai_cham_thu": len(tat_ca) - len(sau_thu),
                 "loai_khong_ai": len(sau_thu) - len(co_ai), "loai_khoi_mau": len(co_ai) - len(con), "du_dieu_kien": len(con)}


def nguoi_vao_mau_that(db) -> set:
    """participant_id đang rút được vào mẫu chấm thật (đủ bài làm, AI chấm được, không chấm thử). Dùng cho báo cáo số liệu."""
    return {u["pid"] for u in _ung_vien_rut(db, config.NHAN_MAC_DINH, True)[0]}


def _gioi_han_y(rng, y1: list, toi_da: int | None) -> list:
    """Tối đa `toi_da` ý ngẫu nhiên (theo rng); giữ nguyên thứ tự người chơi viết."""
    if toi_da is None or len(y1) <= toi_da:
        return y1
    giu = set(rng.sample(range(len(y1)), toi_da))
    return [y for i, y in enumerate(y1) if i in giu]


def thu_tu_theo_seed(ung_vien: list, seed: int) -> list:
    """participant_id của TOÀN BỘ ứng viên, trộn một lần theo seed. Cùng seed + cùng dữ liệu = đúng cùng danh sách."""
    ds = sorted((u["pid"] for u in ung_vien), key=str)
    random.Random(seed).shuffle(ds)
    return ds


def lay_tiep(thu_tu: list, vi_tri: int, hop_le: dict, bo: set, so_can: int) -> tuple:
    """Đi tiếp trong danh sách từ vi_tri, lấy tối đa so_can người còn đủ điều kiện (có trong hop_le, không nằm trong bo).
    Trả (người được lấy, vị trí đã dùng mới). Người bị bỏ qua cũng tính là đã dùng."""
    chon = []
    while vi_tri < len(thu_tu) and len(chon) < so_can:
        pid = thu_tu[vi_tri]
        if pid in hop_le and pid not in bo:
            chon.append(pid)
        vi_tri += 1
    return chon, vi_tri


def dem_du_bi(thu_tu: list, vi_tri: int, hop_le: dict, bo: set) -> int:
    """Số người phía sau vị trí đã dùng còn lấy được."""
    return sum(1 for pid in thu_tu[vi_tri:] if pid in hop_le and pid not in bo)


def lap_bai(u: dict, seed: int, toi_da_y1: int | None) -> dict:
    """Bài của một người. Việc chọn bớt ý chỉ phụ thuộc seed và người đó, nên rút trước hay thay sau đều ra như nhau."""
    return {**u, "y1": _gioi_han_y(random.Random(f"{seed}:{u['pid']}"), u["y1"], toi_da_y1)}


def _chon_bai(db, ung_vien: list, dot: dict | None, ten_dot: str, n_nguoi: int, toi_da_y1: int | None, seed: int) -> tuple:
    """Chưa ghi gì. Trả (các bài theo thứ tự danh sách, {thu_tu_rut, vi_tri}, số người dự bị còn lại)."""
    thu_tu = dot["thu_tu_rut"] if dot else thu_tu_theo_seed(ung_vien, seed)
    hop_le, bo = {u["pid"]: u for u in ung_vien}, _da_co(db, ten_dot)
    chon, vi_tri = lay_tiep(thu_tu, dot["vi_tri"] if dot else 0, hop_le, bo, n_nguoi)
    bai = [lap_bai(hop_le[p], seed, toi_da_y1) for p in chon]
    return bai, {"thu_tu_rut": thu_tu, "vi_tri": vi_tri}, dem_du_bi(thu_tu, vi_tri, hop_le, bo)


def _chuan_bi_dot(db, nhan: str, ten_dot: str, toi_da_y1: int | None, seed: int) -> dict | None:
    """Đợt đã có: phải cùng nhãn, chưa khóa, có danh sách thứ tự và cùng seed, cùng số ý tối đa. Trả đợt (None nếu chưa có)."""
    dot = lay_dot(db, ten_dot)
    if not dot:
        return None
    if dot["data_label"] != nhan:
        raise LoiNghiepVu(409, "dot_khac_nhan")
    if dot.get("locked"):
        raise LoiNghiepVu(423, "dot_da_khoa")
    if dot_kieu_cu(db, ten_dot):
        raise LoiNghiepVu(409, "dot_kieu_cu")
    if "thu_tu_rut" not in dot:
        raise LoiNghiepVu(409, "dot_khong_co_thu_tu")
    if (dot["seed"], dot["toi_da_y1"]) != (seed, toi_da_y1):
        raise LoiNghiepVu(409, "dot_khac_tham_so")
    return dot


def _tom_tat(bai: list, n_nguoi: int, dry_run: bool) -> dict:
    """Số liệu hiện ra cho admin: số người rút được, tổng ý Phần 1, tổng bài Phần 2, số ý trung bình mỗi người, số người còn thiếu."""
    y1, o3 = sum(len(b["y1"]) for b in bai), sum(len(b["o3"]) for b in bai)
    return {"dry_run": dry_run, "so_nguoi": len(bai), "thieu": n_nguoi - len(bai), "tong_y1": y1, "tong_bai2": o3,
            "tb_y1": round(y1 / len(bai), 1) if bai else 0, "tong": y1 + o3}


def _luu_dot(db, nhan: str, ten_dot: str, seed: int, toi_da_y1: int | None, raters: list, bai: list, trang_thai: dict, moi: bool) -> None:
    """Tạo đợt (nếu mới) kèm danh sách thứ tự, ghi bài, rồi cập nhật vị trí đã dùng và người trong mẫu."""
    if moi:
        db[COL_DOT].insert_one({"name": ten_dot, "data_label": nhan, "raters": raters, "locked": False, "locked_at": None, "created_at": utc_now(),
                                "seed": seed, "toi_da_y1": toi_da_y1, "thu_tu_rut": trang_thai["thu_tu_rut"], "vi_tri": 0, "trong_mau": [],
                                "so_da_thay": 0, "so_khong_thay": 0, "thay_the": []})
    ghi_bai(db, bai, nhan, ten_dot, seed)
    db[COL_DOT].update_one({"name": ten_dot}, {"$set": {"vi_tri": trang_thai["vi_tri"]}, "$push": {"trong_mau": {"$each": [b["pid"] for b in bai]}}})


def _chi_tiet_audit(nhan: str, seed: int, n_nguoi: int, toi_da_y1: int | None, raters: list, loai: bool, kq: dict) -> dict:
    """Nội dung audit_log của một lần rút: chỉ tham số và số đếm."""
    return {"nhan": nhan, "seed": seed, "yeu_cau": {"nguoi": n_nguoi, "toi_da_y1": toi_da_y1},
            "da_rut": {"nguoi": kq["so_nguoi"], "y1": kq["tong_y1"], "bai2": kq["tong_bai2"]}, "thieu": kq["thieu"], "du_bi": kq["du_bi"],
            "raters": raters, "loai_cham_thu": {"bat": loai, "so_nguoi": kq["loai_cham_thu"]}, "loai_khong_ai": kq["loai_khong_ai"],
            "loai_khoi_mau": kq["loai_khoi_mau"]}


def rut_mau(db, nhan: str, ten_dot: str, n_nguoi: int, toi_da_y1: int | None, seed: int, dry_run: bool = False,
            user: dict | None = None, raters: list | None = None, loai_cham_thu: bool = True) -> dict:
    """Rút n_nguoi người chơi (mỗi người một bài). toi_da_y1=None: lấy hết ý hợp lệ. dry_run=True: chỉ tính, không ghi gì (kể cả audit).
    loai_cham_thu=True: mẫu nhãn that không lấy người đã chấm thử; số người bị loại có trong kết quả và audit_log.
    Mẫu nhãn that: n_nguoi phải nhỏ hơn số người còn rút được (chừa dự bị), nếu không thì 422 khi rút thật."""
    _kiem_tham_so(nhan, ten_dot, n_nguoi, toi_da_y1, seed)
    dot = _chuan_bi_dot(db, nhan, ten_dot, toi_da_y1, seed)
    ten_nguoi_cham = kiem_nguoi_cham(db, raters or [])   # tên phải là rater thật, đang hoạt động (kể cả khi xem trước)
    ung_vien, so_dem = _ung_vien_rut(db, nhan, loai_cham_thu)
    bai, trang_thai, du_bi = _chon_bai(db, ung_vien, dot, ten_dot, n_nguoi, toi_da_y1, seed)
    can_du_bi = nhan == config.NHAN_MAC_DINH
    kq = {**_tom_tat(bai, n_nguoi, dry_run), **so_dem, "du_bi": du_bi, "can_du_bi": can_du_bi}
    if dry_run:
        return kq
    if can_du_bi and not du_bi:
        raise LoiNghiepVu(422, "khong_con_du_bi")
    _luu_dot(db, nhan, ten_dot, seed, toi_da_y1, ten_nguoi_cham, bai, trang_thai, dot is None)
    write_audit(db, user, "rating_sample", COL_MUC, ten_dot, _chi_tiet_audit(nhan, seed, n_nguoi, toi_da_y1, ten_nguoi_cham, loai_cham_thu, kq))
    return kq
