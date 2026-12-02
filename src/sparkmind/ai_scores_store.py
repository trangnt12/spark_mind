"""Collection ai_scores: điểm do AI chấm, TÁCH HẲN khỏi điểm người chấm (ratings).

Không module nào của người chấm (rating_*, rater_*, rate_api, page-rate*.js) được đọc collection này (có test quét mã nguồn).
Không lưu participant_id, email, mã tham gia, IP. Khóa duy nhất: (item_code, model, prompt_version).
Chỉ ĐỌC rating_items (lấy nội dung mục để chấm); không sửa gì ngoài ai_scores và audit_log.
"""
from .thoi_gian import utc_now

COL_AI = "ai_scores"
COL_MUC = "rating_items"   # chỉ đọc
GAME_THEO_TASK = {"g1": 1, "g3": 3}


def tao_chi_muc(db) -> None:
    db[COL_AI].create_index([("item_code", 1), ("model", 1), ("prompt_version", 1)], unique=True)


def muc_cua_dot(db, ten_dot: str, tasks: list, limit: int | None = None) -> list:
    """Mục của một đợt theo thứ tự thu_tu: [{item_code, task, noi_dung}]. Chỉ lấy 3 trường này (không mã người, không nhãn)."""
    game = [GAME_THEO_TASK[t] for t in tasks]
    cur = db[COL_MUC].find({"rating_batch": ten_dot, "game": {"$in": game}}, {"item_code": 1, "game": 1, "noi_dung": 1}).sort("thu_tu", 1)
    if limit:
        cur = cur.limit(limit)
    return [{"item_code": m["item_code"], "task": "g1" if m["game"] == 1 else "g3", "noi_dung": m["noi_dung"]} for m in cur]


def trang_thai(db, item_code: str, model: str, prompt_version: str) -> str | None:
    """'ok', 'error' hoặc None (chưa có)."""
    d = db[COL_AI].find_one({"item_code": item_code, "model": model, "prompt_version": prompt_version}, {"status": 1})
    return d["status"] if d else None


def ghi(db, doc: dict) -> None:
    """Ghi (hoặc ghi đè) theo khóa duy nhất. Chạy lại không tạo trùng."""
    khoa = {k: doc[k] for k in ("item_code", "model", "prompt_version")}
    db[COL_AI].replace_one(khoa, {**doc, "created_at": utc_now()}, upsert=True)
