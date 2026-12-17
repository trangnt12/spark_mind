"""Đọc dữ liệu hướng 2 và điểm chấm cho bản đóng băng (CHỈ ĐỌC).

Không bao giờ lấy email, ip_hash, user_agent, session_token hay tên trường: chỉ lấy trường trong danh sách trắng.
Giờ hướng 2 trong MongoDB là giờ máy chủ Render (UTC), nên mốc cắt truyền vào đây đã đổi sang UTC.
Điểm chấm (ratings, ai_scores) làm SAU hạn nộp bài nên không áp mốc cắt, chỉ lọc theo người có trong bản.
"""
from datetime import datetime

COT_NGUOI = ("_id", "code_id", "source", "grade", "gender", "data_label", "started_at", "completed_at", "consent",
             "consent_at", "consent_version", "consent_text_revision", "consent_reconfirmed", "guardian_consent",
             "so_lan_sua", "sua_luc", "flags", "flag_count",
             # Loại khỏi mẫu (quyết định 17/12). Phân tích chạy HAI phiên bản: loại (bỏ loai_khoi_mau = true, là bản chính)
             # và không loại; phiên bản quy tắc nới bỏ thêm các mã trong outputs/loai_khoi_mau_toc_do_1o.csv (nối qua ma_tham_gia).
             "loai_khoi_mau", "ly_do_loai")


def _nguoi(db, moc: datetime) -> tuple:
    """Người bắt đầu trước mốc (kèm mã tham gia thay cho email). Hoàn thành sau mốc thì coi như chưa hoàn thành."""
    ma = {d["_id"]: d.get("code") for d in db["access_codes"].find({}, {"code": 1})}
    tat_ca = list(db["participants"].find({}, {c: 1 for c in COT_NGUOI}))
    giu = [d for d in tat_ca if d.get("started_at") is not None and d["started_at"] < moc]
    giu.sort(key=lambda d: (d["started_at"], str(d["_id"])))
    for d in giu:
        d["ma_tham_gia"] = ma.get(d.get("code_id"))
        if d.get("completed_at") and d["completed_at"] >= moc:
            d["completed_at"] = None
    return giu, len(tat_ca) - len(giu)


def _theo_thu_tu(db, bang: str, truong: str, khoa: list, loc=lambda d: True) -> list:
    """Bản ghi của bảng có `truong` nằm trong `khoa`, xếp theo đúng thứ tự của `khoa` rồi theo _id."""
    vi_tri = {k: i for i, k in enumerate(khoa)}
    docs = [d for d in db[bang].find() if d.get(truong) in vi_tri and loc(d)]
    return sorted(docs, key=lambda d: (vi_tri[d[truong]], str(d["_id"])))


def doc_h2(db, moc: datetime) -> tuple:
    """Trả ({tên bảng: danh sách bản ghi}, số người bị bỏ vì bắt đầu sau mốc)."""
    nguoi, bo = _nguoi(db, moc)
    ds = [d["_id"] for d in nguoi]
    bang = {"participants": nguoi}
    for ten in ("behavior_answers", "self_assessment"):
        bang[ten] = _theo_thu_tu(db, ten, "participant_id", ds)
    nop_kip = lambda d: d.get("submitted_at") is not None and d["submitted_at"] < moc
    bang["game_responses"] = _theo_thu_tu(db, "game_responses", "participant_id", ds, nop_kip)
    bang["rating_items"] = _theo_thu_tu(db, "rating_items", "participant_id", ds)
    ma_muc = [d["item_code"] for d in bang["rating_items"]]
    for ten in ("ratings", "ai_scores"):
        bang[ten] = _theo_thu_tu(db, ten, "item_code", ma_muc)
    ma_bai = [d["_id"] for d in bang["game_responses"]]   # điểm AI chấm toàn bộ: nối qua bài nộp
    bang["ai_scores_toan_bo"] = _theo_thu_tu(db, "ai_scores", "response_id", ma_bai,
                                             lambda d: d.get("nguon") == "toan_bo")
    cot = ("name", "data_label", "raters", "toi_da_y1", "locked")   # không lấy danh sách người của đợt
    bang["rating_batches"] = sorted(db["rating_batches"].find({}, {c: 1 for c in cot}), key=lambda d: str(d["name"]))
    return bang, bo
