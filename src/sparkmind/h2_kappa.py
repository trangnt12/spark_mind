"""Đồng thuận trên mẫu chấm tay: giữa hai người chấm, và giữa AI (điểm chấm toàn bộ) với từng người.

Game 1: Cohen's kappa trên nhóm A-H và X. Game 3: kappa trọng số bậc hai cho từng tiêu chí, bỏ cặp có X.
Công thức dùng lại rating_agreement. Tên người chấm ghi thành "Người chấm 1", "Người chấm 2".
"""
import pandas as pd

from . import rating_agreement as ra, rating_content as nd

COT = ["cap_so_sanh", "game", "tieu_chi", "so_muc", "so_muc_bo_vi_X", "ty_le_dong_y", "kappa"]


def diem_theo_muc(dl) -> dict:
    """{tên nguồn: {item_code: điểm}} cho từng người chấm và cho AI."""
    nguon = {f"Người chấm {i}": {r["item_code"]: r["diem"] for r in dl.cham
                                 if r["rater"] == ten and r.get("hoan_tat")}
             for i, ten in enumerate(dl.nguoi_cham, 1)}
    bai = {(b["participant_id"], b["game"]): b["_id"] for b in dl.bai}
    khoa = {m["item_code"]: (bai.get((m["participant_id"], m["game"])), m["nguon_khoa"]) for m in dl.muc_cham}
    nguon["AI"] = {ma: dl.diem_ai[k] for ma, k in khoa.items() if k in dl.diem_ai}
    return nguon


def _dong(ten: str, game: int, tieu_chi: str, cap: list, tat_ca: int) -> dict:
    nhan = nd.ma_nhom_game1() if game == 1 else nd.thang_diem_game3()
    trong_so = None if game == 1 else "quadratic"
    return {"cap_so_sanh": ten, "game": game, "tieu_chi": tieu_chi, "so_muc": len(cap),
            "so_muc_bo_vi_X": tat_ca - len(cap), "ty_le_dong_y": ra.ti_le_dong_y(cap),
            "kappa": ra.kappa(cap, nhan, trong_so)}


def _mot_cap(ten: str, a: dict, b: dict, game_cua: dict) -> list:
    """Các dòng của một cặp nguồn, chỉ trên mục cả hai đều có điểm."""
    chung = [m for m in a if m in b and m in game_cua]
    g1 = [(a[m]["nhom"], b[m]["nhom"]) for m in chung if game_cua[m] == 1]
    dong = [_dong(ten, 1, "nhóm công dụng", g1, len(g1))] if g1 else []
    g3 = [m for m in chung if game_cua[m] == 3]
    for tc in nd.ma_tieu_chi_game3() if g3 else []:
        cap = [(a[m][tc], b[m][tc]) for m in g3 if nd.X not in (a[m][tc], b[m][tc])]
        dong.append(_dong(ten, 3, tc, cap, len(g3)))
    return dong


def bang(dl) -> pd.DataFrame:
    nguon, game_cua = diem_theo_muc(dl), {m["item_code"]: m["game"] for m in dl.muc_cham}
    nguoi = [t for t in nguon if t != "AI"]
    cap = [(nguoi[i], nguoi[j]) for i in range(len(nguoi)) for j in range(i + 1, len(nguoi))]
    cap += [("AI", t) for t in nguoi]
    dong = [d for x, y in cap for d in _mot_cap(f"{x} - {y}", nguon[x], nguon[y], game_cua)]
    return pd.DataFrame(dong, columns=COT)
