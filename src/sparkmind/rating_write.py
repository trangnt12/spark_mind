"""Ghi các bài vào một đợt chấm (rating_items), nối vào cuối đợt. Dùng chung cho rút mẫu và thay người rút dữ liệu.

Mã bài (B-0001), mã mục (G1-0001, G3-0001) và thứ tự cấp theo thứ tự danh sách đã trộn nên không suy ra được người chơi.
"""
from pymongo.errors import DuplicateKeyError

from . import code_counters
from .rating_store import COL_MUC
from .research_store import LoiNghiepVu
from .thoi_gian import utc_now


def _muc_cua_bai(bai: dict) -> list:
    """Các mục của một bài theo thứ tự: Phần 1 (game 1) rồi Phần 2 (game 3). Mỗi mục: (game, khóa, prompt, nội dung)."""
    return [(1, *y) for y in bai["y1"]] + [(3, *o) for o in bai["o3"]]


def _chen_muc(db, muc: dict) -> None:
    try:
        db[COL_MUC].insert_one(muc)
    except DuplicateKeyError:
        raise LoiNghiepVu(409, "trung_ma_muc")


def _ghi_mot_bai(db, bai: dict, so: dict, chung: dict) -> None:
    """Ghi một bài rồi tăng các số đếm trong `so` (sửa tại chỗ)."""
    for game, khoa, prompt, noi_dung in _muc_cua_bai(bai):
        loai = "g1" if game == 1 else "g3"
        _chen_muc(db, {**chung, "item_code": f"G{game}-{so[loai]:04d}", "bai_ma": f"B-{so['bai']:04d}", "thu_tu_bai": so["thu_tu_bai"],
                       "game": game, "noi_dung": noi_dung, "participant_id": bai["pid"], "nguon_khoa": khoa, "prompt_id": prompt,
                       "thu_tu": so["thu_tu"]})
        so[loai] += 1
        so["thu_tu"] += 1
    so["bai"] += 1
    so["thu_tu_bai"] += 1


def ghi_bai(db, bai_ds: list, nhan: str, ten_dot: str, seed: int) -> None:
    """Ghi các bài [{pid, y1, o3}] theo đúng thứ tự đã cho."""
    if not bai_ds:
        return
    so = code_counters.cap_so(db, ten_dot, len(bai_ds), sum(len(b["y1"]) for b in bai_ds), sum(len(b["o3"]) for b in bai_ds))
    chung = {"data_label": nhan, "rating_batch": ten_dot, "rut_luc": utc_now(), "seed": seed}
    for bai in bai_ds:
        _ghi_mot_bai(db, bai, so, chung)
