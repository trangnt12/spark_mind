"""Lập bảng điểm game, mỗi người một dòng, kèm thứ hạng phần trăm trong cùng đồ vật. Không đụng MongoDB.

Đầu vào là danh sách bản ghi game_responses (đọc từ MongoDB hoặc từ bản đóng băng) và "diem" của một nguồn
(game_scores.diem_ai hoặc game_scores.diem_nguoi).
Thứ hạng phần trăm tính trong ĐÚNG những người có trong bảng: muốn đổi nhóm so sánh thì lọc người trước khi lập bảng.
"""
import json

import pandas as pd

from . import config, game_scores as gs
from .h2_export import ma_an_danh
from .score_game1 import loc_y_hop_le

COT = ("ma_an_danh", "do_vat", "g1_troi_chay", "g1_linh_hoat", "g2_diem", "g3_diem")
COT_HANG = ("g1_troi_chay", "g1_linh_hoat")   # ba đồ vật không so trực tiếp được nên thêm thứ hạng


def ten_do_vat() -> dict:
    with open(config.ROOT / "content" / "games" / "game1.json", encoding="utf-8") as f:
        return {d["id"]: d["ten"] for d in json.load(f)["do_vat"]}


def khoa_y(bai: dict, ten: str) -> list:
    """Khóa "y<số thứ tự>" của các ý qua bộ lọc (ý đầu tiên của mỗi chữ), giống rút mẫu và AI chấm."""
    ideas = bai.get("answer", {}).get("ideas", [])
    con, kq = set(loc_y_hop_le(ideas, ten)[0]), []
    for i, y in enumerate(ideas):
        if y in con:
            con.discard(y)
            kq.append(f"y{i}")
    return kq


def _game1(bai: dict, ten: dict, diem: dict, khoa_mau: dict | None) -> dict:
    """khoa_mau (người chấm): chỉ những ý được đưa vào mẫu; None (AI): mọi ý qua bộ lọc."""
    ten_vat = ten.get(bai["prompt_id"], "")
    can = khoa_y(bai, ten_vat) if khoa_mau is None else khoa_mau.get(bai["_id"], [])
    return {"do_vat": bai["prompt_id"], "g1_troi_chay": gs.do_troi_chay(bai["answer"]["ideas"], ten_vat),
            "g1_linh_hoat": gs.do_linh_hoat(bai["_id"], can, diem)}


def _game3(bai: dict, diem: dict) -> dict:
    can = [o["tinh_huong_id"] for o in bai.get("answer", {}).get("tinh_huong", [])]
    return {"g3_diem": gs.diem_game3(bai["_id"], can, diem)}


def _mot_nguoi(cac_bai: dict, ten: dict, diem: dict, khoa_mau: dict | None) -> dict:
    """cac_bai = {số game: bản ghi đã nộp}."""
    dong = {}
    if 1 in cac_bai:
        dong.update(_game1(cac_bai[1], ten, diem, khoa_mau))
    if 2 in cac_bai:
        dong["g2_diem"] = cac_bai[2]["answer"]["score"]   # giữ cách tính đã có (score_game2)
    if 3 in cac_bai:
        dong.update(_game3(cac_bai[3], diem))
    return dong


def them_thu_hang(bang: pd.DataFrame) -> pd.DataFrame:
    """Thêm cột <điểm>_hang: thứ hạng phần trăm (0-1, bằng điểm thì lấy hạng trung bình) trong cùng đồ vật."""
    bang = bang.copy()
    for cot in COT_HANG:
        so = pd.to_numeric(bang[cot], errors="coerce")
        bang[f"{cot}_hang"] = so.groupby(bang["do_vat"]).rank(pct=True)
    return bang


def lap_bang(ids_nguoi: list, game_responses: list, diem: dict, khoa_mau: dict | None = None) -> pd.DataFrame:
    """Bảng điểm của các người trong ids_nguoi, xếp theo mã ẩn danh."""
    can, theo_nguoi = set(ids_nguoi), {}
    for b in game_responses:
        if b["participant_id"] in can and b.get("submitted_at") is not None:
            theo_nguoi.setdefault(b["participant_id"], {})[b["game"]] = b
    ten = ten_do_vat()
    dong = [{"ma_an_danh": ma_an_danh(p), **_mot_nguoi(theo_nguoi.get(p, {}), ten, diem, khoa_mau)} for p in ids_nguoi]
    bang = pd.DataFrame(dong, columns=list(COT)).sort_values("ma_an_danh", ignore_index=True)
    return them_thu_hang(bang)
