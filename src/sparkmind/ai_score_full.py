"""AI chấm TOÀN BỘ bài nộp hướng 2, chấm thẳng từ game_responses (không tạo đợt chấm, người chấm không thấy).

Điểm vẫn nằm trong collection ai_scores nhưng mang nguon = "toan_bo" để tách khỏi điểm AI của đợt mẫu.
Nối với bài nộp bằng response_id (= game_responses._id) và khoa ("y3" = ý thứ tư của game 1, "g3_t1" = tình huống 1),
không lưu participant_id. Người đã rút dữ liệu không còn trong participants nên không được chấm.
"""
from . import ai_prompt as ap, ai_scores_store as store, config, consent, game3_store, rating_sample as rs

NGUON = store.NGUON_TOAN_BO


def nguoi_duoc_cham(db, nhan: str) -> set:
    """_id người đúng nhãn, đã hoàn thành cả 3 game và có cho phép AI chấm."""
    cot = {"completed_at": 1, "consent_version": 1, "consent_reconfirmed": 1}
    ds = db["participants"].find(rs._bo_loc_nhan(nhan), cot)
    return {p["_id"] for p in ds if p.get("completed_at") and consent.co_dieu_khoan_ai(p)}


def _muc(bai: dict, khoa: str, task: str, noi_dung: dict) -> dict:
    """Một mục cần chấm. "them" là các trường ghi thêm vào ai_scores; "pid" chỉ dùng để xếp thứ tự, không lưu."""
    return {"item_code": f"TB:{bai['_id']}:{khoa}", "task": task, "noi_dung": noi_dung, "pid": bai["participant_id"],
            "them": {"nguon": NGUON, "response_id": bai["_id"], "khoa": khoa}}


def _muc_game1(bai: dict, ten: dict) -> list:
    """Các ý qua bộ lọc luật (cùng hàm với rút mẫu người chấm)."""
    return [_muc(bai, khoa, "g1", noi_dung) for khoa, _, noi_dung in rs._y_hop_le_cua_bai(bai, ten, False)]


def _muc_game3(bai: dict, th: dict) -> list:
    kq = []
    for o in bai.get("answer", {}).get("tinh_huong", []):
        t = th[o["tinh_huong_id"]]
        noi_dung = {"tinh_huong": t["tieu_de"], "ai_goc": t["ai_goc"], "y_tuong": o["noi_dung"]}
        kq.append(_muc(bai, o["tinh_huong_id"], "g3", noi_dung))
    return kq


def nguoi_trong_mau(db, nhan: str) -> set:
    """_id người thuộc mẫu chấm tay (có mục chấm của đợt cùng nhãn)."""
    return set(db["rating_items"].distinct("participant_id", rs._bo_loc_nhan(nhan)))


def tat_ca_muc(db, nhan: str, tasks: tuple = ("g1", "g3")) -> list:
    """Mọi mục cần chấm, xếp cố định: người trong mẫu chấm tay trước, rồi người còn lại;
    trong mỗi nhóm: hết game 1 rồi game 3 (để phần hướng dẫn được cache liên tục)."""
    nguoi = nguoi_duoc_cham(db, nhan)
    ten = rs._ten_do_vat()
    th = {t["id"]: t for t in game3_store.noi_dung_game3()["tinh_huong"]}
    bai = db["game_responses"].find({"game": {"$in": [1, 3]}, "submitted_at": {"$ne": None}})
    kq = []
    for b in bai:
        if b["participant_id"] in nguoi:
            kq += _muc_game1(b, ten) if b["game"] == 1 else _muc_game3(b, th)
    mau = nguoi_trong_mau(db, nhan)
    khoa = lambda m: (m["pid"] not in mau, m["task"], m["item_code"])
    return sorted((m for m in kq if m["task"] in tasks), key=khoa)


def chua_cham(db, muc: list, model: str) -> list:
    """[(mục, mô hình)] chưa có điểm ok cùng phiên bản prompt. Mục từng lỗi được chạy lại."""
    loc = {"nguon": NGUON, "model": model, "prompt_version": ap.PROMPT_VERSION, "status": "ok"}
    xong = {d["item_code"] for d in db[store.COL_AI].find(loc, {"item_code": 1})}
    return [(m, model) for m in muc if m["item_code"] not in xong]


def token_thuc_do(db, model: str) -> dict:
    """{task: số token TRUNG BÌNH mỗi lần gọi đã đo thật (mọi lần chạy ok cùng prompt)}; task chưa có thì vắng mặt."""
    cot = ("input_tokens", "output_tokens", "cache_read_tokens", "cache_write_tokens")
    kq = {}
    for task in ("g1", "g3"):
        loc = {"task": task, "model": model, "prompt_version": ap.PROMPT_VERSION, "status": "ok"}
        ds = list(db[store.COL_AI].find(loc, {c: 1 for c in cot}))
        if ds:
            kq[task] = {c: sum(d.get(c) or 0 for d in ds) / len(ds) for c in cot} | {"so_mau": len(ds)}
    return kq


def phi_thuc_do(viec: list, tb: dict) -> dict | None:
    """Token ước tính cho các việc còn lại theo số đo thật. None nếu thiếu số đo của một game cần chấm."""
    tong = {"vao": 0.0, "ra": 0.0, "cache_doc": 0.0, "cache_ghi": 0.0}
    for m, _ in viec:
        t = tb.get(m["task"])
        if not t:
            return None
        tong["vao"] += t["input_tokens"]
        tong["ra"] += t["output_tokens"]
        tong["cache_doc"] += t["cache_read_tokens"]
        tong["cache_ghi"] += t["cache_write_tokens"]
    return {k: int(v) for k, v in tong.items()}


def phi_khong_cache(tb: dict, viec: list, model: str) -> float | None:
    """Cận trên (USD): mọi token đầu vào tính giá thường, không được giảm nhờ cache."""
    c = config.AI_MODELS[model]
    tong = 0.0
    for m, _ in viec:
        t = tb.get(m["task"])
        if not t:
            return None
        vao = t["input_tokens"] + t["cache_read_tokens"] + t["cache_write_tokens"]
        tong += vao * c["gia_vao"] + t["output_tokens"] * c["gia_ra"]
    return tong / 1_000_000
