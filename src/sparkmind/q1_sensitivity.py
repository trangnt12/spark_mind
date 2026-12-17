"""Độ nhạy của Q1 (quyết định 14/12, mục 8). Không đổi ngưỡng nhãn, không đổi ngưỡng cờ.

Mỗi phương án đổi ĐÚNG MỘT thứ so với phương án chính; thứ hạng phần trăm tính lại trong nhóm của phương án.
"""
import pandas as pd

from . import q1_analysis as q1
from .h2_validate import LOP_MA_12

CHINH = "Chính (bản chặt, đủ người)"


def _so_co(dl, pid) -> int:
    return dl.nguoi[pid].get("flag_count") or 0


def bai_tre_hoac_dan(bai: dict) -> bool:
    """Bài game 1 hoặc 3 nộp trễ, hoặc có dán chữ."""
    return bai["game"] in (1, 3) and bool(bai.get("over_time") or bai.get("nop_tre") or (bai.get("paste_count") or 0) > 0)


def cac_phuong_an(dl) -> list:
    """[(tên, tham số cho q1.bang_nhom)]."""
    chat = q1.nhom_q1(dl)
    loc = lambda dk: [p for p in chat if dk(p)]
    ds = [(CHINH, {"ids": chat}),
          ("Bản rộng", {"ids": q1.nhom_q1(dl, "chinh"), "ban": "chinh"}),
          ("Bản rất chặt", {"ids": q1.nhom_q1(dl, "rat_chat"), "ban": "rat_chat"}),
          ("Bỏ người có từ 1 cờ", {"ids": loc(lambda p: _so_co(dl, p) < 1)}),
          ("Bỏ người có từ 2 cờ", {"ids": loc(lambda p: _so_co(dl, p) < 2)}),
          ("Bỏ 4 biến nền", {"ids": chat, "bo_nen": True}),
          ("Bỏ mã A1 = 12", {"ids": loc(lambda p: dl.dac_trung.at[p, "lop_so"] != LOP_MA_12)}),
          ("Bỏ bài nộp trễ hoặc có dán", {"ids": chat, "bai": [b for b in dl.bai if not bai_tre_hoac_dan(b)]})]
    return ds


def bang(dl, mo_hinh) -> pd.DataFrame:
    """Mọi phương án x điểm x biến. so_nguoi_nhom: số người của phương án; n: số người có điểm đó."""
    ds = []
    for ten, ts in cac_phuong_an(dl):
        kq = q1.tuong_quan(q1.bang_nhom(dl, mo_hinh, **ts))
        ds.append(kq.assign(phuong_an=ten, so_nguoi_nhom=len(ts["ids"])))
    cot = ["phuong_an", "so_nguoi_nhom", "diem", "bien", "n", "rho", "ci_thap", "ci_cao"]
    return pd.concat(ds, ignore_index=True)[cot]


def theo_muc_co(dl, mo_hinh) -> pd.DataFrame:
    """Nhóm Q1 chia ba mức cờ (0, 1, từ 2): số người và trung bình từng điểm (hạng tính trong cả nhóm Q1)."""
    ids = q1.nhom_q1(dl)
    b = q1.bang_nhom(dl, mo_hinh, ids)
    muc = {q1.ma_an_danh(p): min(_so_co(dl, p), 2) for p in ids}
    b["muc_co"] = b["ma_an_danh"].map(muc)
    dong = []
    for m, ten in enumerate(("0 cờ", "1 cờ", "từ 2 cờ")):
        g = b[b["muc_co"] == m]
        dong.append({"muc_co": ten, "so_nguoi": len(g),
                     **{f"tb_{c}": pd.to_numeric(g[c], errors="coerce").mean() for c, _ in q1.DIEM}})
    return pd.DataFrame(dong)
