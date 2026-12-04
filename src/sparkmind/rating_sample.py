"""Rút mẫu để chấm THEO NGƯỜI: mỗi "bài" là toàn bộ phần làm của MỘT người chơi (ẩn danh), gồm Phần 1 (các ý game 1) và Phần 2 (hai ô game 3).

Dùng chung cho nút trong trang quản trị và scripts/make_rating_sample.py. Cùng seed + cùng dữ liệu = cùng mẫu, cùng thứ tự bài.
Mỗi mục vẫn là một dòng rating_items (điểm vẫn lưu theo từng mục). Mã bài (B-0001) và mã mục (G1-0001, G3-0001) cấp SAU khi trộn nên không suy ra được người chơi.
Không rút lại người đã có trong cùng đợt (rút bổ sung thì nối thêm bài mới vào cuối).
Mẫu thật (nhãn that) mặc định LOẠI người đã chấm thử (họ là bộ chỉnh prompt AI, xem nguoi_da_cham_thu).
"""
import json
import random

from pymongo.errors import DuplicateKeyError

from . import config, game3_store, score_game1
from .audit import write_audit
from .rating_batch_admin import kiem_nguoi_cham
from .rating_store import COL_DOT, COL_MUC, MAU_TEN_DOT, dot_kieu_cu, lay_dot
from .research_store import LoiNghiepVu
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


def _ung_vien_rut(db, nhan: str, loai_cham_thu: bool) -> tuple:
    """(ứng viên được phép rút, số đếm). Chỉ mẫu nhãn that mới loại người đã chấm thử."""
    tat_ca = _ung_vien(db, nhan)
    thu = nguoi_da_cham_thu(db) if loai_cham_thu and nhan == config.NHAN_MAC_DINH else set()
    con = [u for u in tat_ca if u["pid"] not in thu]
    return con, {"du_dieu_kien_truoc_loai": len(tat_ca), "loai_cham_thu": len(tat_ca) - len(con), "du_dieu_kien": len(con)}


def _gioi_han_y(rng, y1: list, toi_da: int | None) -> list:
    """Tối đa `toi_da` ý ngẫu nhiên (theo rng); giữ nguyên thứ tự người chơi viết."""
    if toi_da is None or len(y1) <= toi_da:
        return y1
    giu = set(rng.sample(range(len(y1)), toi_da))
    return [y for i, y in enumerate(y1) if i in giu]


def _chon_bai(db, ung_vien, ten_dot, n_nguoi, toi_da_y1, rng) -> list:
    """Danh sách bài đã rút và đã TRỘN thứ tự: [{pid, y1, o3}]. Chưa ghi gì."""
    da_co = _da_co(db, ten_dot)
    con = [u for u in ung_vien if u["pid"] not in da_co]
    chon = rng.sample(con, min(n_nguoi, len(con)))
    bai = [{**u, "y1": _gioi_han_y(rng, u["y1"], toi_da_y1)} for u in chon]
    rng.shuffle(bai)
    return bai


def _so_tiep_theo(db, truong: str, tien_to: str) -> int:
    """Số kế tiếp của một loại mã (lớn nhất đang có + 1) trong cả database."""
    so = [int(m[truong].split("-")[1]) for m in db[COL_MUC].find({truong: {"$regex": f"^{tien_to}-"}}, {truong: 1})]
    return max(so, default=0) + 1


def _muc_cua_bai(bai: dict) -> list:
    """Các mục của một bài theo thứ tự: Phần 1 (game 1) rồi Phần 2 (game 3). Mỗi mục: (game, khóa, prompt, nội dung)."""
    return [(1, *y) for y in bai["y1"]] + [(3, *o) for o in bai["o3"]]


def _ghi_bai(db, bai_ds: list, nhan: str, ten_dot: str, seed: int) -> None:
    """Ghi các bài theo thứ tự đã trộn; mã bài, mã mục cấp theo thứ tự này."""
    so_bai, so_g1, so_g3 = _so_tiep_theo(db, "bai_ma", "B"), _so_tiep_theo(db, "item_code", "G1"), _so_tiep_theo(db, "item_code", "G3")
    thu_tu_bai = len(db[COL_MUC].distinct("bai_ma", {"rating_batch": ten_dot}))
    thu_tu, luc = db[COL_MUC].count_documents({"rating_batch": ten_dot}), utc_now()
    for bai in bai_ds:
        thu_tu_bai += 1
        for game, khoa, prompt, noi_dung in _muc_cua_bai(bai):
            thu_tu += 1
            ma = f"G{game}-{(so_g1 if game == 1 else so_g3):04d}"
            so_g1, so_g3 = so_g1 + (game == 1), so_g3 + (game == 3)
            _chen_muc(db, {"item_code": ma, "bai_ma": f"B-{so_bai:04d}", "thu_tu_bai": thu_tu_bai, "game": game, "noi_dung": noi_dung,
                           "participant_id": bai["pid"], "nguon_khoa": khoa, "prompt_id": prompt, "data_label": nhan, "rating_batch": ten_dot,
                           "thu_tu": thu_tu, "rut_luc": luc, "seed": seed})
        so_bai += 1


def _chen_muc(db, muc: dict) -> None:
    try:
        db[COL_MUC].insert_one(muc)
    except DuplicateKeyError:
        raise LoiNghiepVu(409, "trung_ma_muc")


def _chuan_bi_dot(db, nhan: str, ten_dot: str) -> dict | None:
    """Đợt đã có: phải cùng nhãn, chưa khóa và không phải đợt kiểu cũ (rút theo mục). Trả đợt (hoặc None nếu chưa có)."""
    dot = lay_dot(db, ten_dot)
    if dot and dot["data_label"] != nhan:
        raise LoiNghiepVu(409, "dot_khac_nhan")
    if dot and dot.get("locked"):
        raise LoiNghiepVu(423, "dot_da_khoa")
    if dot and dot_kieu_cu(db, ten_dot):
        raise LoiNghiepVu(409, "dot_kieu_cu")
    return dot


def _tom_tat(bai: list, n_nguoi: int, dry_run: bool) -> dict:
    """Số liệu hiện ra cho admin: số người rút được, tổng ý Phần 1, tổng bài Phần 2, số ý trung bình mỗi người, số người còn thiếu."""
    y1, o3 = sum(len(b["y1"]) for b in bai), sum(len(b["o3"]) for b in bai)
    return {"dry_run": dry_run, "so_nguoi": len(bai), "thieu": n_nguoi - len(bai), "tong_y1": y1, "tong_bai2": o3,
            "tb_y1": round(y1 / len(bai), 1) if bai else 0, "tong": y1 + o3}


def rut_mau(db, nhan: str, ten_dot: str, n_nguoi: int, toi_da_y1: int | None, seed: int, dry_run: bool = False,
            user: dict | None = None, raters: list | None = None, loai_cham_thu: bool = True) -> dict:
    """Rút n_nguoi người chơi (mỗi người một bài). toi_da_y1=None: lấy hết ý hợp lệ. dry_run=True: chỉ tính, không ghi gì (kể cả audit).
    loai_cham_thu=True: mẫu nhãn that không lấy người đã chấm thử; số người bị loại có trong kết quả và audit_log."""
    _kiem_tham_so(nhan, ten_dot, n_nguoi, toi_da_y1, seed)
    dot = _chuan_bi_dot(db, nhan, ten_dot)
    ten_nguoi_cham = kiem_nguoi_cham(db, raters or [])   # tên phải là rater thật, đang hoạt động (kể cả khi xem trước)
    ung_vien, so_dem = _ung_vien_rut(db, nhan, loai_cham_thu)
    bai = _chon_bai(db, ung_vien, ten_dot, n_nguoi, toi_da_y1, random.Random(seed))
    kq = {**_tom_tat(bai, n_nguoi, dry_run), **so_dem}
    if dry_run:
        return kq
    if not dot:
        db[COL_DOT].insert_one({"name": ten_dot, "data_label": nhan, "raters": ten_nguoi_cham, "locked": False, "locked_at": None, "created_at": utc_now()})
    _ghi_bai(db, bai, nhan, ten_dot, seed)
    write_audit(db, user, "rating_sample", COL_MUC, ten_dot, {"nhan": nhan, "seed": seed, "yeu_cau": {"nguoi": n_nguoi, "toi_da_y1": toi_da_y1},
                                                              "da_rut": {"nguoi": kq["so_nguoi"], "y1": kq["tong_y1"], "bai2": kq["tong_bai2"]}, "thieu": kq["thieu"], "raters": ten_nguoi_cham,
                                                              "loai_cham_thu": {"bat": loai_cham_thu, "so_nguoi": kq["loai_cham_thu"]}})
    return kq
