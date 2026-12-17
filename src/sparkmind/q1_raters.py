"""Kiểm tra độ vững Q1 trên mẫu chấm tay: điểm trung bình của hai người chấm.

Độ linh hoạt và điểm game 3 tính RIÊNG từng người chấm rồi lấy trung bình hai số (quyết định 14/12, mục 7).
Độ trôi chảy không cần người chấm. Kèm dòng AI trên ĐÚNG cùng những người này để so.
"""
import pandas as pd

from . import game_scores as gs, game_score_table as bd, q1_analysis as q1

COT_CHAM = ("g1_linh_hoat", "g3_diem")


def _bang_mot_nguoi_cham(dl, ids: list, rater: str) -> pd.DataFrame:
    diem, khoa = gs.diem_nguoi(dl.muc_cham, dl.cham, dl.bai, rater)
    return bd.lap_bang(ids, dl.bai, diem, khoa).set_index("ma_an_danh")


def trung_binh_hai_nguoi(dl, ids: list) -> pd.DataFrame:
    """Bảng điểm trung bình; người thiếu điểm của một trong hai người chấm thì để trống."""
    a, b = (_bang_mot_nguoi_cham(dl, ids, r) for r in dl.nguoi_cham)
    for cot in COT_CHAM:
        hai = pd.concat([pd.to_numeric(a[cot]), pd.to_numeric(b[cot])], axis=1)
        a[cot] = hai.mean(axis=1, skipna=False)
    return bd.them_thu_hang(a.reset_index())


def nhom_cham_tay(dl) -> list:
    """Người thuộc nhóm Q1 và mẫu chấm tay mà CẢ HAI người chấm đã chấm xong mọi mục."""
    if len(dl.nguoi_cham) != 2:
        return []
    xong = {(r["rater"], r["item_code"]) for r in dl.cham if r.get("hoan_tat")}
    mau = {m["participant_id"] for m in dl.muc_cham}
    thieu = {m["participant_id"] for m in dl.muc_cham
             if any((r, m["item_code"]) not in xong for r in dl.nguoi_cham)}
    return [p for p in q1.nhom_q1(dl) if p in mau - thieu]


def bang(dl, mo_hinh) -> pd.DataFrame:
    """Hai nguồn điểm (người chấm trung bình, AI) x điểm x biến."""
    cot = ["nguon_diem", "diem", "bien", "n", "rho", "ci_thap", "ci_cao"]
    ids = nhom_cham_tay(dl)
    if not ids:
        return pd.DataFrame(columns=cot)
    ai = q1.bang_nhom(dl, mo_hinh, ids)
    nguoi = trung_binh_hai_nguoi(dl, ids)
    for c in ("du_doan", "muc_c"):
        nguoi[c] = nguoi["ma_an_danh"].map(ai.set_index("ma_an_danh")[c])
    ds = [q1.tuong_quan(nguoi).assign(nguon_diem="Trung bình 2 người chấm"),
          q1.tuong_quan(ai).assign(nguon_diem="AI (cùng những người này)")]
    return pd.concat(ds, ignore_index=True)[cot]
