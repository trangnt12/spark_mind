"""Đọc bản đóng băng h2 thành một gói dữ liệu cho phần phân tích (không kết nối MongoDB).

Chỉ lấy người nhãn that. "Người đủ điều kiện" = đã hoàn thành và đang dùng AI (A4 = 1 hoặc 2), như h2_export.
"""
from dataclasses import dataclass

import pandas as pd

from . import ai_prompt as ap, config, consent, freeze_load, game_scores as gs, game_score_table as bd, h2_export
from .modeling import MUC_THU_TU


@dataclass
class DuLieuH2:
    manifest: dict
    nguoi: dict          # pid -> participants (nhãn that, đã hoàn thành, mọi A4)
    bai: list            # game_responses nhãn that
    diem_ai: dict        # {(response_id, khoa): scores} chấm toàn bộ
    dac_trung: pd.DataFrame  # 35 đặc trưng của người đủ điều kiện, chỉ số = pid
    muc_c: dict          # pid -> mức 0/1/2 từ C1-C5
    co_ban: pd.DataFrame  # in_chinh, in_chat, in_rat_chat, chỉ số = pid
    muc_cham: list       # rating_items nhãn that (mẫu chấm tay)
    cham: list           # ratings của các mục đó
    nguoi_cham: list     # tên người chấm của các đợt nhãn that
    hanh_vi: dict        # pid -> behavior_answers
    tu_cham: dict        # pid -> self_assessment


def _that(thu_muc, ten: str) -> list:
    return [d for d in freeze_load.doc_bang(thu_muc, ten) if d.get("data_label") in (config.NHAN_MAC_DINH, None)]


def _theo_pid(thu_muc, ten: str) -> dict:
    return {d["participant_id"]: d for d in _that(thu_muc, ten)}


def _nguoi_cham(thu_muc, cham: list) -> list:
    """Người chấm được giao ở đợt nhãn that; bản đóng băng không có danh sách đợt thì lấy từ điểm đã chấm."""
    if "rating_batches.jsonl" in freeze_load.doc_manifest(thu_muc)["tep"]:
        ten = {r for d in _that(thu_muc, "rating_batches") for r in d.get("raters") or []}
        if ten:
            return sorted(ten)
    return sorted({r["rater"] for r in cham})


def _dac_trung(thu_muc) -> tuple:
    """(đặc trưng, mức C, ba cờ bản), chỉ số là participant_id."""
    ds = freeze_load.doc_nguoi_h2(thu_muc)
    x, y, co = h2_export.lap_bang(ds)
    pid = [p["_id"] for _, p, _, _ in ds]
    x.index, co.index = pid, pid
    muc = {i: (MUC_THU_TU.index(m) if m in MUC_THU_TU else None) for i, m in zip(pid, y["muc"])}
    return x, muc, co


def doc(thu_muc) -> DuLieuH2:
    if "ai_scores_toan_bo.jsonl" not in freeze_load.doc_manifest(thu_muc)["tep"]:
        raise ValueError("Bản đóng băng h2 này tạo bằng code cũ (chưa có điểm AI toàn bộ). Hãy đóng băng lại.")
    x, muc_c, co = _dac_trung(thu_muc)
    nguoi = {d["_id"]: d for d in _that(thu_muc, "participants") if d.get("completed_at")}
    muc_cham = _that(thu_muc, "rating_items")
    ma = {m["item_code"] for m in muc_cham}
    cham = [r for r in freeze_load.doc_bang(thu_muc, "ratings") if r["item_code"] in ma]
    diem_ai = gs.diem_ai(freeze_load.doc_bang(thu_muc, "ai_scores_toan_bo"), config.AI_MODEL_MAC_DINH[0],
                         ap.PROMPT_VERSION)
    return DuLieuH2(freeze_load.doc_manifest(thu_muc), nguoi, _that(thu_muc, "game_responses"), diem_ai, x, muc_c,
                    co, muc_cham, cham, _nguoi_cham(thu_muc, cham), _theo_pid(thu_muc, "behavior_answers"),
                    _theo_pid(thu_muc, "self_assessment"))


def can_cham(bai: dict, ten: dict) -> list:
    """Các khóa AI phải chấm của một bài game 1 hoặc 3."""
    if bai["game"] == 1:
        return bd.khoa_y(bai, ten.get(bai["prompt_id"], ""))
    return [o["tinh_huong_id"] for o in bai.get("answer", {}).get("tinh_huong", [])]


def ai_cham_du(dl: DuLieuH2) -> set:
    """pid cho phép AI chấm VÀ mọi ý, mọi tình huống của họ đã có điểm AI."""
    ten, thieu = bd.ten_do_vat(), set()
    for b in dl.bai:
        if b["game"] in (1, 3) and any((b["_id"], k) not in dl.diem_ai for k in can_cham(b, ten)):
            thieu.add(b["participant_id"])
    return {p for p, d in dl.nguoi.items() if consent.co_dieu_khoan_ai(d)} - thieu
