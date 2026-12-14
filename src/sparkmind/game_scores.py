"""Điểm game của hướng 2 (docs/decisions.md, quyết định 14/12, mục 6 và 7). Hàm thuần, không đụng MongoDB.

- Game 1, độ trôi chảy: số ý qua bộ lọc luật (score_game1), KỂ CẢ ý bị chấm X.
- Game 1, độ linh hoạt: số nhóm A-H khác nhau, không tính X.
- Game 3: mỗi tình huống lấy trung bình các tiêu chí không phải X; rồi trung bình 2 tình huống.
  Một tình huống X toàn bộ thì lấy tình huống còn lại; cả hai X thì để trống.
- "Chưa chấm" khác "X": còn mục chưa có điểm thì điểm của người đó để trống, không tính trên phần đã chấm.

"diem" trong các hàm dưới là {(response_id, khoa): scores} của MỘT nguồn: AI hoặc một người chấm.
"""
from statistics import mean

from .score_game1 import dem_y_hop_le

X = "X"


def do_troi_chay(ideas: list, ten_do_vat: str) -> int:
    return dem_y_hop_le(ideas, ten_do_vat)


def do_linh_hoat(response_id, khoa_can: list, diem: dict) -> int | None:
    """khoa_can: các ý của người này mà nguồn điểm phải chấm. Thiếu một ý thì trả None."""
    if any((response_id, k) not in diem for k in khoa_can):
        return None
    return len({diem[(response_id, k)]["nhom"] for k in khoa_can} - {X})


def diem_tinh_huong(scores: dict) -> float | None:
    """Trung bình các tiêu chí không phải X; X toàn bộ thì None."""
    so = [v for v in scores.values() if v != X]
    return mean(so) if so else None


def diem_game3(response_id, khoa_can: list, diem: dict) -> float | None:
    """Trung bình các tình huống còn điểm. None khi chưa chấm đủ hoặc mọi tình huống đều X."""
    if not khoa_can or any((response_id, k) not in diem for k in khoa_can):
        return None
    so = [d for d in (diem_tinh_huong(diem[(response_id, k)]) for k in khoa_can) if d is not None]
    return mean(so) if so else None


def diem_ai(docs: list, model: str, prompt_version: str) -> dict:
    """Bản ghi ai_scores chấm toàn bộ (status ok, đúng mô hình và phiên bản prompt) -> "diem"."""
    return {(d["response_id"], d["khoa"]): d["scores"] for d in docs
            if d.get("nguon") == "toan_bo" and d.get("status") == "ok"
            and d.get("model") == model and d.get("prompt_version") == prompt_version}


def diem_nguoi(rating_items: list, ratings: list, game_responses: list, rater: str) -> tuple:
    """Điểm đã chấm xong của một người chấm -> ("diem", {response_id: [khóa được đưa vào mẫu]})."""
    bai = {(b["participant_id"], b["game"]): b["_id"] for b in game_responses}
    cho = {r["item_code"]: r["diem"] for r in ratings if r["rater"] == rater and r.get("hoan_tat")}
    diem, khoa_can = {}, {}
    for m in rating_items:
        rid = bai.get((m["participant_id"], m["game"]))
        if rid is None:
            continue
        khoa_can.setdefault(rid, []).append(m["nguon_khoa"])
        if m["item_code"] in cho:
            diem[(rid, m["nguon_khoa"])] = cho[m["item_code"]]
    return diem, khoa_can
