"""Báo cáo số liệu, mục 8: GIẢ ĐỊNH áp luật làm sạch của hướng 1 lên hướng 2. CHỈ ĐỌC, không ghi gì.

Không viết lại luật: dựng bảng đúng khóa chuẩn rồi gọi cleaning.clean().
"""
import json

import pandas as pd

from . import config
from .cleaning import clean
from .columns import B4, CC
from .report_chung import bang, theo_phien_ban

DONG = (("Nền: dùng AI (A4 = 1, 2) và đủ B4 + C1-C5", "nen"),
        ("Một mức cho cả 12 câu", "co_mot_muc_12"),
        ("Một mức cả khối C", "co_mot_muc_C"),
        ("Một mức cả khối B4", "co_mot_muc_B"),
        ("Một mức ở C hoặc B4", "mot_muc_CB"),
        ("Mâu thuẫn B4_3 >= 4 và B4_4 >= 4", "co_mau_thuan"),
        ("Còn lại theo luật bản rộng (như hướng 1)", "in_chinh"),
        ("Còn lại theo luật bản chặt (như hướng 1)", "in_chat"),
        ("Còn lại theo luật bản rất chặt (như hướng 1)", "in_rat_chat"))


def _chu_a4() -> dict:
    """{mã A4: chữ trên form}, lấy từ content/form_b.json."""
    with open(config.ROOT / "content" / "form_b.json", encoding="utf-8") as f:
        cau = next(c for c in json.load(f)["phan_a_thong_tin"] if c["id"] == "A4")
    return {str(o["ma"]): o["text"] for o in cau["options"]}


def _dong_goc(n: dict, a4: dict) -> dict:
    hv, tdg = n["hv"] or {}, n["tdg"] or {}
    return {"thoi_gian": n["bat_dau"], "A4": a4.get(str(hv.get("a4"))),
            **{c: hv.get(c.lower()) for c in B4}, **{c: tdg.get(c.lower()) for c in CC}}


def co_theo_nguoi(ds: list) -> dict:
    """{participant_id: các cờ giả định} cho những người trong ds."""
    if not ds:
        return {}
    a4 = _chu_a4()
    sach = clean(pd.DataFrame([_dong_goc(n, a4) for n in ds]))
    sach["nen"] = sach["dung_ai"] & sach["du_lieu_day_du"]
    sach["mot_muc_CB"] = sach["co_mot_muc_C"] | sach["co_mot_muc_B"]
    for cot in ("co_mot_muc_12", "co_mot_muc_C", "co_mot_muc_B", "mot_muc_CB", "co_mau_thuan"):
        sach[cot] = sach[cot] & sach["nen"]   # chỉ đếm cờ trong nhóm nền
    return {n["id"]: r for n, r in zip(ds, sach.to_dict("records"))}


def muc_8(ds: list) -> str:
    xong = [n for n in ds if n["xong"]]
    co = co_theo_nguoi(xong)
    dong = [["Người hoàn thành", *theo_phien_ban(xong, lambda n: True)]]
    dong += [[ten, *theo_phien_ban(xong, lambda n, k=k: bool(co[n["id"]][k]))] for ten, k in DONG]
    return ("## 8. GIẢ ĐỊNH: áp luật 3 bản dữ liệu của hướng 1 lên hướng 2\n\n"
            "> **Giả định, chưa dùng cho báo cáo.** Chỉ tính trên người hoàn thành, nhãn that. Các dòng cờ có thể trùng người.\n"
            "> Không so trực tiếp với số của hướng 1 (khác phiên bản dữ liệu).\n\n"
            + bang(["Giả định", "v1", "v2", "Tổng"], dong))
