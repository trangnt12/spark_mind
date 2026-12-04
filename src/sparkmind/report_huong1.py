"""Báo cáo số liệu, mục 9: hướng 1 (survey_form1, survey_clean) theo nguồn và đợt. CHỈ ĐỌC.

thoi_gian của hướng 1 là giờ Việt Nam (Excel, Apps Script và web đều ghi giờ VN). Đợt tính bằng cleaning.gan_dot().
"""
from datetime import datetime

import pandas as pd

from . import config
from .cleaning import gan_dot
from .report_chung import bang

MOC_MOI = datetime(2026, 11, 20)
NGUON_MOI = ("web", "google_form")


def _doc_goc(db) -> pd.DataFrame:
    df = pd.DataFrame(list(db[config.COL_RAW].find({}, {"thoi_gian": 1, "nguon": 1})))
    if df.empty:
        return pd.DataFrame(columns=["_id", "thoi_gian", "nguon", "dot"])
    df["thoi_gian"] = pd.to_datetime(df["thoi_gian"])
    df["dot"] = gan_dot(df)
    return df


def _bang_goc(df: pd.DataFrame) -> str:
    dong = [[ng, dot, len(x), x["thoi_gian"].min().strftime("%d/%m/%Y"), x["thoi_gian"].max().strftime("%d/%m/%Y %H:%M")]
            for (ng, dot), x in df.groupby(["nguon", "dot"], dropna=False)]
    dong.append(["**Tổng**", "", len(df), "", ""])
    return bang(["nguon", "đợt", "Số form", "Sớm nhất", "Muộn nhất"], dong)


def _doc_sach(db) -> pd.DataFrame:
    truong = {"data_label": 1, "nguon": 1, "dot": 1, "thoi_gian": 1, "in_chinh": 1, "in_chat": 1, "in_rat_chat": 1}
    df = pd.DataFrame(list(db[config.COL_CLEAN].find({}, truong)))
    if df.empty:
        return pd.DataFrame(columns=["_id", *truong])
    df["data_label"] = df["data_label"].fillna(config.NHAN_MAC_DINH)
    return df


def _bang_sach(df: pd.DataFrame) -> str:
    that = df[df["data_label"] == config.NHAN_MAC_DINH]
    dong = [[ng, dot, len(x), int(x["in_chinh"].sum()), int(x["in_chat"].sum()), int(x["in_rat_chat"].sum())]
            for (ng, dot), x in that.groupby(["nguon", "dot"], dropna=False)]
    dong.append(["**Tổng**", "", len(that), *(int(that[c].sum()) for c in ("in_chinh", "in_chat", "in_rat_chat"))])
    return bang(["nguon", "đợt", "Số form", "bản rộng", "bản chính (chặt)", "bản rất chặt"], dong)


def ban_ghi_moi(df: pd.DataFrame) -> pd.DataFrame:
    """Bản ghi từ web hoặc Google Form, thời gian từ 20/11/2026."""
    if df.empty:
        return df
    return df[df["nguon"].isin(NGUON_MOI) & (pd.to_datetime(df["thoi_gian"]) >= MOC_MOI)]


def _cau_moi(goc: pd.DataFrame, sach: pd.DataFrame) -> str:
    moi_goc, moi_sach = ban_ghi_moi(goc), ban_ghi_moi(sach)
    cau = f"- `survey_form1`: **{len(moi_goc)}** bản ghi web / Google Form từ 20/11/2026.\n"
    cau += f"- `survey_clean`: **{len(moi_sach)}** bản ghi web / Google Form từ 20/11/2026"
    if len(moi_sach):
        chi_tiet = [f"{ng}, nhãn {nh}, ngày {pd.Timestamp(t).strftime('%d/%m/%Y')}"
                    for ng, nh, t in zip(moi_sach["nguon"], moi_sach["data_label"], moi_sach["thoi_gian"])]
        cau += " (" + "; ".join(chi_tiet[:20]) + ")"
    thieu = len(set(goc["_id"]) - set(sach["_id"]))
    thua = len(set(sach[sach["data_label"] == config.NHAN_MAC_DINH]["_id"]) - set(goc["_id"]))
    return cau + f".\n- Form gốc chưa có bản sạch: {thieu}. Bản sạch nhãn that không có form gốc: {thua}.\n"


def muc_9(db) -> str:
    goc, sach = _doc_goc(db), _doc_sach(db)
    return ("## 9. Hướng 1\n\n### 9.1. survey_form1 (dữ liệu gốc, không có nhãn nên lấy tất cả)\n\n" + _bang_goc(goc)
            + "\n### 9.2. survey_clean, nhãn that\n\n" + _bang_sach(sach)
            + "\n### 9.3. Có bản ghi mới từ web hoặc Google Form từ 20/11 không?\n\n" + _cau_moi(goc, sach))
