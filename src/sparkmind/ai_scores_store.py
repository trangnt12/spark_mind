"""Collection ai_scores: điểm do AI chấm, TÁCH HẲN khỏi điểm người chấm (ratings).

Không module nào của người chấm (rating_*, rater_*, rate_api, page-rate*.js) được đọc collection này (có test quét mã nguồn).
Không lưu participant_id, email, mã tham gia, IP. Khóa duy nhất: (item_code, model, prompt_version).
Chỉ ĐỌC rating_items (lấy nội dung mục để chấm); không sửa gì ngoài ai_scores và audit_log.
"""
from . import consent
from .thoi_gian import utc_now

COL_AI = "ai_scores"
COL_MUC = "rating_items"   # chỉ đọc
COL_NGUOI = "participants"   # chỉ đọc (chỉ lấy consent_version, consent_reconfirmed)
GAME_THEO_TASK = {"g1": 1, "g3": 3}
NGUON_TOAN_BO = "toan_bo"   # trường nguon của điểm AI chấm thẳng từ bài nộp (đợt mẫu không có trường này)
LOC_DOT_MAU = {"nguon": {"$ne": NGUON_TOAN_BO}}


def loc_toan_bo_cua_nguoi(db, ids_nguoi: list) -> dict:
    """Bộ lọc điểm AI chấm toàn bộ của các người này (nối qua game_responses). Gọi TRƯỚC khi xóa bài của họ."""
    bai = [b["_id"] for b in db["game_responses"].find({"participant_id": {"$in": ids_nguoi}}, {"_id": 1})]
    return {"response_id": {"$in": bai}}


def tao_chi_muc(db) -> None:
    db[COL_AI].create_index([("item_code", 1), ("model", 1), ("prompt_version", 1)], unique=True)


def muc_cua_dot(db, ten_dot: str, tasks: list, limit: int | None = None) -> list:
    """Mục của một đợt theo thứ tự thu_tu: [{item_code, task, noi_dung}]. Chỉ lấy 3 trường này (không mã người, không nhãn)."""
    game = [GAME_THEO_TASK[t] for t in tasks]
    cur = db[COL_MUC].find({"rating_batch": ten_dot, "game": {"$in": game}}, {"item_code": 1, "game": 1, "noi_dung": 1}).sort("thu_tu", 1)
    if limit:
        cur = cur.limit(limit)
    return [{"item_code": m["item_code"], "task": "g1" if m["game"] == 1 else "g3", "noi_dung": m["noi_dung"]} for m in cur]


def loc_theo_consent(db, ten_dot: str, muc: list) -> tuple:
    """(mục được phép gửi cho AI, số mục bị bỏ vì người làm bài chưa đồng ý bản có điều khoản AI).
    Chỉ đọc. Mục không tìm thấy người làm bài thì bỏ (an toàn). Không đưa participant_id ra ngoài hàm này."""
    ma_muc = [m["item_code"] for m in muc]
    pid = {d["item_code"]: d.get("participant_id") for d in db[COL_MUC].find({"rating_batch": ten_dot, "item_code": {"$in": ma_muc}}, {"item_code": 1, "participant_id": 1})}
    nguoi = {n["_id"]: n for n in db[COL_NGUOI].find({"_id": {"$in": [p for p in pid.values() if p is not None]}}, {"consent_version": 1, "consent_reconfirmed": 1})}
    duoc = [m for m in muc if consent.co_dieu_khoan_ai(nguoi.get(pid.get(m["item_code"])))]
    return duoc, len(muc) - len(duoc)


def dem_ai_scores_theo_consent(db) -> dict:
    """Chỉ đọc: số mục trong ai_scores (status ok hoặc lỗi, mọi mô hình) theo phiên bản consent của người làm bài, vd {'v1': 12, 'v2': 0}.
    Chỉ tính điểm của các đợt mẫu. Đi từ item_code sang rating_items rồi participants; mục không tìm được người làm bài tính vào 'khong_ro'."""
    pid = {d["item_code"]: d.get("participant_id") for d in db[COL_MUC].find({}, {"item_code": 1, "participant_id": 1})}
    nguoi = {n["_id"]: n for n in db[COL_NGUOI].find({}, {"consent_version": 1})}
    kq: dict = {}
    for d in db[COL_AI].find(LOC_DOT_MAU, {"item_code": 1}):
        p = pid.get(d["item_code"])
        khoa = consent.phien_ban(nguoi[p]) if p in nguoi else "khong_ro"
        kq[khoa] = kq.get(khoa, 0) + 1
    return kq


def trang_thai(db, item_code: str, model: str, prompt_version: str) -> str | None:
    """'ok', 'error' hoặc None (chưa có)."""
    d = db[COL_AI].find_one({"item_code": item_code, "model": model, "prompt_version": prompt_version}, {"status": 1})
    return d["status"] if d else None


def ghi(db, doc: dict) -> None:
    """Ghi (hoặc ghi đè) theo khóa duy nhất. Chạy lại không tạo trùng."""
    khoa = {k: doc[k] for k in ("item_code", "model", "prompt_version")}
    db[COL_AI].replace_one(khoa, {**doc, "created_at": utc_now()}, upsert=True)
